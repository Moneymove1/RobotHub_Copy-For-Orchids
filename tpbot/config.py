"""Paramètres de la stratégie, du risque et du marché. Chargés depuis un fichier TOML."""
from dataclasses import dataclass, fields
import tomllib


@dataclass
class Config:
    # --- stratégie : 5 confirmations notées sur 20, total sur 100
    ema_fast: int = 20
    ema_mid: int = 50
    ema_slow: int = 200
    rsi_n: int = 14
    adx_n: int = 14
    atr_n: int = 14
    vol_n: int = 20
    htf: str = "4h"              # unité de temps supérieure
    htf_ema: int = 50
    threshold: int = 70          # score minimal pour entrer
    opp_max: int = 40            # score maximal toléré du côté opposé
    vol_window: int = 500        # fenêtre du rang de volatilité
    vol_rank_max: float = 0.90   # au-dessus : marché trop agité, on attend
    allow_short: bool = True
    # --- sortie
    atr_stop: float = 1.5        # stop à N x ATR
    t1_r: float = 1.0            # première cible, en multiples du risque
    t2_r: float = 2.0            # deuxième cible
    t1_frac: float = 0.5         # part fermée à la première cible
    breakeven_after_t1: bool = True
    max_bars: int = 96           # sortie au temps (96 barres de 15 min = 24 h)
    # --- risque
    start_equity: float = 10000.0
    risk_pct: float = 1.0        # risque par trade, % du capital
    daily_loss_pct: float = 3.0  # perte réalisée max par jour : plus d'entrée ensuite
    max_dd_pct: float = 15.0     # coupe-circuit : arrêt complet au-delà de ce recul
    max_trades_day: int = 6
    cooldown_bars: int = 4       # pause après une perte
    max_leverage: float = 5.0    # plafond notionnel / capital
    # --- marché et frais
    fx: float = 1.0              # conversion devise de cotation -> devise du compte
    spread: float = 0.0          # en unités de prix
    slippage: float = 0.0        # par exécution au marché, en unités de prix
    spread_bps: float = 0.0      # écart relatif, en points de base du prix (s'ajoute à spread)
    slippage_bps: float = 0.0    # glissement relatif par exécution au marché
    commission_bps: float = 0.0  # par exécution, en points de base du notionnel
    swap_long: float = 0.0       # par unité et par nuit (négatif = coût)
    swap_short: float = 0.0
    size_step: float = 0.0001
    min_size: float = 0.0001
    periods_per_year: int = 252  # 252 marché fermé la fin de semaine, 365 crypto

    @classmethod
    def load(cls, path=None, **over):
        d = {}
        if path:
            with open(path, "rb") as f:
                raw = tomllib.load(f)
            for v in raw.values():
                d.update(v) if isinstance(v, dict) else None
            d.update({k: v for k, v in raw.items() if not isinstance(v, dict)})
        d.update(over)
        known = {f.name for f in fields(cls)}
        bad = set(d) - known
        if bad:
            raise ValueError(f"Paramètres inconnus : {sorted(bad)}")
        return cls(**d)
