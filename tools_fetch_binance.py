"""Télécharge l'historique 15 minutes public de Binance (data.binance.vision) et l'assemble en CSV.
Usage : python tools_fetch_binance.py BTCUSDT 2021-01 2026-11 data/BTCUSDT_15m.csv"""
import io, subprocess, sys, zipfile
import pandas as pd

sym, start, end, out = sys.argv[1:5]
months = pd.period_range(start, end, freq="M")
parts, missing = [], []
for m in months:
    url = f"https://data.binance.vision/data/spot/monthly/klines/{sym}/15m/{sym}-15m-{m}.zip"
    r = subprocess.run(["curl", "-s", "-f", "-m", "60", "--retry", "2", url], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        missing.append(str(m)); continue
    z = zipfile.ZipFile(io.BytesIO(r.stdout))
    d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=range(6), names=["time", "open", "high", "low", "close", "volume"])
    d = d[pd.to_numeric(d.time, errors="coerce").notna()].astype(float)
    d["time"] = (d.time // 1000).where(d.time > 1e14, d.time).astype("int64")   # microsecondes depuis 2025
    parts.append(d)
df = pd.concat(parts).drop_duplicates("time").sort_values("time")
df.to_csv(out, index=False)
print(sym, len(df), pd.to_datetime(df.time.iloc[0], unit="ms"), "->", pd.to_datetime(df.time.iloc[-1], unit="ms"), "| mois manquants:", missing)
