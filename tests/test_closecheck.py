import pandas as pd

from src.closecheck import run


def test_closecheck_split_by_regime(tmp_path):
    days = [
        pd.Timestamp(d)
        for d in ("2026-12-02", "2026-12-03", "2026-12-08", "2026-12-09", "2026-12-10")
    ]
    pd.DataFrame(
        {
            "date": days,
            "index": "Nifty 50",
            "open": 100.0,
            "high": 100.0,
            "low": 100.0,
            "close": 100.0,
        }
    ).to_parquet(tmp_path / "index_daily.parquet")
    bars = []
    for d, c in zip(days, [100.0, 100.01, 100.1, 100.1, 100.1], strict=True):
        bars += [
            (d + pd.Timedelta(hours=15, minutes=20), 1, 1, 1, 50.0),
            (d + pd.Timedelta(hours=15, minutes=25), 1, 1, 1, c),
        ]
    pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close"]).to_parquet(
        tmp_path / "nifty_5m.parquet"
    )
    md = run(tmp_path, tmp_path / "res")
    t = pd.read_csv(tmp_path / "res" / "close.csv", index_col=0)
    assert t.groupby("regime").size().to_dict() == {"cas_20min": 2, "cas_10min": 3}
    assert "cas_10min" in md and "cas_20min" in md
