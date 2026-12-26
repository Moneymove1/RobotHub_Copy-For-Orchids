"""Calendrier économique : chargement, mise à jour, fenêtres de blocage autour des annonces.

Source : calendrier Forex Factory republié chaque jour (historique depuis 2007 et événements à venir), heures GMT.
"""
import csv
import io
import time
import urllib.request
from pathlib import Path
import numpy as np
import pandas as pd

URL = "https://github.com/janickfarrell/newfac/releases/download/calendar-data/forexfactory_calendar.csv"


def refresh(path, url=URL, max_age_h=12) -> bool:
    """Télécharge le calendrier s'il est absent ou trop vieux. Retourne True si le fichier a été mis à jour."""
    p = Path(path)
    if p.exists() and time.time() - p.stat().st_mtime < max_age_h * 3600:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "tpbot"}), timeout=60) as r:
        raw = r.read()
    if len(raw) < 100_000 or b"currency" not in raw[:200]:
        raise ValueError("Calendrier téléchargé illisible")
    p.write_bytes(raw)
    return True


def load(path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str).fillna("")
    timed = df[df["time"].str.match(r"^\d{1,2}:\d{2}$")].copy()
    timed["t"] = pd.to_datetime(timed["date"] + " " + timed["time"], format="%a %b %d %Y %H:%M", utc=True, errors="coerce")
    timed = timed.dropna(subset=["t"]).sort_values("t").reset_index(drop=True)
    return timed[["t", "currency", "impact", "event", "actual", "forecast", "previous"]]


def select(cal: pd.DataFrame, currencies=("USD",), impacts=("High",)) -> pd.DataFrame:
    return cal[cal.currency.isin(currencies) & cal.impact.isin(impacts)]


def blackout(index: pd.DatetimeIndex, cal: pd.DataFrame, before_min=30, after_min=30, currencies=("USD",), impacts=("High",)) -> np.ndarray:
    """Vrai pour chaque barre qui tombe dans la fenêtre [annonce - before, annonce + after]."""
    ev = select(cal, currencies, impacts).t.values.astype("datetime64[ns]").astype("int64")
    t = index.values.astype("datetime64[ns]").astype("int64")
    if not len(ev):
        return np.zeros(len(t), bool)
    b, a = before_min * 60 * 10**9, after_min * 60 * 10**9
    nxt = np.searchsorted(ev, t, side="left")                      # prochaine annonce à venir
    to_next = np.where(nxt < len(ev), ev[np.minimum(nxt, len(ev) - 1)] - t, np.iinfo("int64").max)
    since = np.where(nxt > 0, t - ev[np.maximum(nxt - 1, 0)], np.iinfo("int64").max)
    return (to_next <= b) | (since <= a)


def window(cal: pd.DataFrame, now_s: int, back_h=6, ahead_h=96, currencies=("USD",)) -> list:
    """Événements autour de maintenant, pour le tableau de bord."""
    t0, t1 = pd.Timestamp(now_s - back_h * 3600, unit="s", tz="UTC"), pd.Timestamp(now_s + ahead_h * 3600, unit="s", tz="UTC")
    w = cal[(cal.t >= t0) & (cal.t <= t1) & cal.currency.isin(currencies) & cal.impact.isin(("High", "Medium"))]
    return [{"t": int(r.t.timestamp()), "currency": r.currency, "impact": r.impact, "event": r.event, "actual": r.actual, "forecast": r.forecast, "previous": r.previous} for r in w.itertuples()]


def state(cal: pd.DataFrame, now_s: int, before_min=30, after_min=30) -> dict:
    """Sommes-nous dans une fenêtre de blocage ? Quelle est la prochaine annonce majeure ?"""
    hi = select(cal).t
    now = pd.Timestamp(now_s, unit="s", tz="UTC")
    past, fut = hi[hi <= now], hi[hi > now]
    blocked, why = False, None
    if len(fut) and (fut.iloc[0] - now).total_seconds() <= before_min * 60:
        blocked, why = True, "annonce majeure dans moins de %d min" % before_min
    elif len(past) and (now - past.iloc[-1]).total_seconds() <= after_min * 60:
        blocked, why = True, "annonce majeure il y a moins de %d min" % after_min
    nxt = None
    if len(fut):
        row = cal.loc[fut.index[0]]
        nxt = {"t": int(row.t.timestamp()), "event": row.event, "in_min": int((row.t - now).total_seconds() // 60)}
    return {"blocked": blocked, "reason": why, "next": nxt}


def prepare(cal: pd.DataFrame) -> dict:
    """Tableau trié des annonces USD majeures, pour des vérifications rapides à chaque itération."""
    hi = select(cal)
    return {"t": (hi.t.values.astype("datetime64[s]").astype("int64")), "ev": hi.event.tolist()}


def state_fast(prep: dict, now_s: int, before_min=30, after_min=30) -> dict:
    t = prep["t"]
    i = int(np.searchsorted(t, now_s, side="right"))          # nombre d'annonces passées
    blocked, why = False, None
    if i < len(t) and t[i] - now_s <= before_min * 60:
        blocked, why = True, "annonce majeure dans moins de %d min" % before_min
    elif i > 0 and now_s - t[i - 1] <= after_min * 60:
        blocked, why = True, "annonce majeure il y a moins de %d min" % after_min
    nxt = {"t": int(t[i]), "event": prep["ev"][i], "in_min": int((t[i] - now_s) // 60)} if i < len(t) else None
    return {"blocked": blocked, "reason": why, "next": nxt}
