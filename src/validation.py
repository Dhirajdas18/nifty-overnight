import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    brier_score_loss,
    log_loss,
    mean_absolute_error,
    mean_squared_error,
    roc_auc_score,
)

from .models import build_models, feature_columns


def safe_auc(y, p):
    try:
        return roc_auc_score(y, p) if len(np.unique(y)) == 2 else np.nan
    except Exception:
        return np.nan

def walk_forward(df: pd.DataFrame, initial_fraction=0.60, refit_every=20, models=None,
                 egarch: bool = True):
    """
    Expanding-window one-step-ahead validation.
    At forecast origin t, only rows j for which target_gap[j] is known
    by t are included in training. Because target_gap[j] is next-session
    open / close[j], the latest train row is normally t-1.
    """
    d = df.copy()
    feats = feature_columns(d)
    d = d.dropna(subset=["target_gap", "target_direction"])
    n = len(d)
    start = max(250, int(n * initial_fraction))
    if start >= n - 5:
        raise ValueError("Not enough observations for the requested walk-forward split.")

    models = build_models() if models is None else models
    fitted = {}
    rows = []

    for i in range(start, n):
        # Training observations strictly before forecast origin.
        train = d.iloc[:i].dropna(subset=["target_gap", "target_direction"])
        test_row = d.iloc[[i]]
        if len(train) < 200:
            continue

        if (i - start) % refit_every == 0 or not fitted:
            for name, model in models.items():
                reg_names = {"ridge", "hist_gbr", "xgb_reg"}
                clf_names = {"logistic", "hist_gbc", "xgb_clf"}
                if name in reg_names:
                    model.fit(train[feats], train["target_gap"])
                    fitted[name] = model
                elif name in clf_names and train["target_direction"].nunique() > 1:
                    model.fit(train[feats], train["target_direction"])
                    fitted[name] = model

            # EGARCH is a conditional-variance forecast, not a direction model.
            # Fit only to overnight gaps already observed by this forecast origin.
            if egarch:
                try:
                    from arch import arch_model
                    garch_y = train["target_gap"].dropna() * 100.0
                    if len(garch_y) >= 250:
                        am = arch_model(
                            garch_y, mean="Zero", vol="EGARCH",
                            p=1, o=1, q=1, dist="t", rescale=False
                        )
                        garch_fit = am.fit(disp="off", show_warning=False)
                        garch_var = float(garch_fit.forecast(horizon=1).variance.iloc[-1, 0])
                        fitted["_egarch_var"] = max(garch_var, 0.0) / 10000.0
                except Exception:
                    fitted["_egarch_var"] = np.nan

        actual = float(test_row["target_gap"].iloc[0])
        direction = int(test_row["target_direction"].iloc[0])
        record = {
            "date": test_row.index[0],
            "actual_gap": actual,
            "actual_direction": direction,
            "close": float(test_row["Close"].iloc[0])
        }

        # Benchmarks: no-gap and expanding historical mean.
        record["pred_zero"] = 0.0
        record["pred_hist_mean"] = float(train["target_gap"].mean())

        for name, model in fitted.items():
            if name == "_egarch_var":
                record["egarch_variance"] = model
                record["egarch_volatility"] = np.sqrt(model)
            elif name in {"ridge", "hist_gbr", "xgb_reg"}:
                record[f"pred_{name}"] = float(model.predict(test_row[feats])[0])
            elif hasattr(model, "predict_proba"):
                p = float(model.predict_proba(test_row[feats])[0, 1])
                record[f"prob_{name}"] = p

        # A direction probability can be generated from the regression
        # forecast only as a sign, not a calibrated probability.
        rows.append(record)

    return pd.DataFrame(rows).set_index("date")

def score_predictions(pred: pd.DataFrame) -> pd.DataFrame:
    rows = []
    reg_cols = [c for c in pred.columns if c.startswith("pred_")]
    for col in reg_cols:
        valid = pred[[col, "actual_gap"]].dropna()
        if valid.empty:
            continue
        err = valid[col] - valid["actual_gap"]
        denom = np.sum(valid["actual_gap"] ** 2)
        r2_zero = 1 - np.sum(err ** 2) / denom if denom > 0 else np.nan
        rows.append({
            "model": col.replace("pred_", ""),
            "n": len(valid),
            "MAE_bps": mean_absolute_error(valid["actual_gap"], valid[col]) * 10000,
            "RMSE_bps": np.sqrt(mean_squared_error(valid["actual_gap"], valid[col])) * 10000,
            "OOS_R2_vs_zero": r2_zero
        })

    for col in [c for c in pred.columns if c.startswith("prob_")]:
        valid = pred[[col, "actual_direction"]].dropna()
        if valid.empty:
            continue
        y = valid["actual_direction"].astype(int)
        p = valid[col].clip(1e-6, 1 - 1e-6)
        rows.append({
            "model": col.replace("prob_", ""),
            "n": len(valid),
            "Accuracy_at_50pct": accuracy_score(y, p >= 0.5),
            "Balanced_accuracy": balanced_accuracy_score(y, p >= 0.5),
            "ROC_AUC": safe_auc(y, p),
            "Brier": brier_score_loss(y, p),
            "Log_loss": log_loss(y, p, labels=[0, 1])
        })
    # Illustrative close-to-open underlying proxy using logistic probabilities.
    # Long if P(up) >= 55%, short if P(up) <= 45%, otherwise stay flat.
    if "prob_logistic" in pred.columns:
        valid = pred[["prob_logistic", "actual_gap"]].dropna()
        if len(valid):
            signal = np.where(valid["prob_logistic"] >= 0.55, 1,
                     np.where(valid["prob_logistic"] <= 0.45, -1, 0))
            gross = signal * valid["actual_gap"].to_numpy()
            # Illustrative one-way round-trip cost assumption: 2 bps.
            net = gross - (np.abs(signal) * 0.0002)
            equity = np.exp(np.cumsum(net))
            rows.append({
                "model": "logistic_signal_strategy",
                "n": len(valid),
                "active_days": int(np.sum(signal != 0)),
                "gross_mean_bps_per_day": float(np.mean(gross) * 10000),
                "net_mean_bps_per_day": float(np.mean(net) * 10000),
                "net_total_return_pct": float((equity[-1] - 1) * 100),
                "net_sharpe_annualized": float(
                    np.mean(net) / np.std(net, ddof=1) * np.sqrt(252)
                ) if np.std(net, ddof=1) > 0 else np.nan
            })
    return pd.DataFrame(rows)

def latest_fit_forecast(df: pd.DataFrame):
    d = df.dropna(subset=["target_gap", "target_direction"]).copy()
    feats = feature_columns(d)
    # Latest row with predictors, even though its target is unknown.
    all_rows = df.dropna(subset=feats, how="all")
    latest = all_rows.iloc[[-1]]
    train = d
    out = {"forecast_origin": latest.index[0],
           "last_close": float(latest["Close"].iloc[0])}
    models = build_models()
    for name, model in models.items():
        if name in {"ridge", "hist_gbr", "xgb_reg"}:
            model.fit(train[feats], train["target_gap"])
            yhat = float(model.predict(latest[feats])[0])
            out[f"expected_gap_{name}"] = yhat
            out[f"opening_level_{name}"] = out["last_close"] * np.exp(yhat)
        else:
            if train["target_direction"].nunique() > 1:
                model.fit(train[feats], train["target_direction"])
                p = float(model.predict_proba(latest[feats])[0, 1])
                out[f"prob_positive_{name}"] = p
    return pd.DataFrame([out])
