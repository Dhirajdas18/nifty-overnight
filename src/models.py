from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

try:
    from xgboost import XGBClassifier, XGBRegressor
    HAS_XGB = True
except Exception:
    HAS_XGB = False

def build_models():
    models = {
        "ridge": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", Ridge(alpha=10.0))
        ]),
        "logistic": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(C=0.1, max_iter=2000))
        ]),
        "hist_gbr": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", HistGradientBoostingRegressor(
                max_iter=150, learning_rate=0.04, max_leaf_nodes=7,
                l2_regularization=5.0, random_state=42
            ))
        ]),
        "hist_gbc": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", HistGradientBoostingClassifier(
                max_iter=150, learning_rate=0.04, max_leaf_nodes=7,
                l2_regularization=5.0, random_state=42
            ))
        ])
    }
    if HAS_XGB:
        models["xgb_reg"] = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", XGBRegressor(
                n_estimators=250, max_depth=2, learning_rate=0.025,
                subsample=0.8, colsample_bytree=0.8, reg_lambda=10,
                objective="reg:squarederror", random_state=42, n_jobs=2
            ))
        ])
        models["xgb_clf"] = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", XGBClassifier(
                n_estimators=250, max_depth=2, learning_rate=0.025,
                subsample=0.8, colsample_bytree=0.8, reg_lambda=10,
                eval_metric="logloss", random_state=42, n_jobs=2
            ))
        ])
    return models

def feature_columns(df):
    excluded = {
        "Open", "High", "Low", "Close", "Volume",
        "target_gap", "target_direction", "target_date"
    }
    return [c for c in df.columns
            if c not in excluded and not c.startswith("OTHER_")]
