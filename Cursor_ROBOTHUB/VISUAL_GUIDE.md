# 📸 Guide Visuel - Nouvelle Organisation

## Page Robot (`/robot`)

```
┌─────────────────────────────────────────────────────────────┐
│  🤖 Trading Robot                                           │
│  Live automated trading system                              │
│                                                              │
│  [Risk: 1%] [Timeframe: M15] [Max Trades: 5] [Symbol: XAUUSD] │
│                                                              │
│  [Configuration] [Performance] [⏸️ Stop Robot]               │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  📈 Live Market          XAUUSD ▼    M15 ▼                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│                 TRADINGVIEW CHART                            │
│                   (Full Width)                               │
│                                                              │
│              🤖 ROBOT ACTIVE - LIVE TRADING                  │
│                   (si robot running)                         │
│                                                              │
│                                                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  📊 Live Orders (2)  |  📜 History (5)                      │
├─────────────────────────────────────────────────────────────┤
│ Symbol │ Type │ Volume │ Open  │ Current │ SL   │ TP   │ Profit │
│ XAUUSD │ BUY  │ 0.01   │ 2050  │ 2052    │ 2045 │ 2060 │ +18.00 │
│ XAUUSD │ SELL │ 0.01   │ 2048  │ 2047    │ 2053 │ 2040 │ +11.00 │
└─────────────────────────────────────────────────────────────┘
```

---

## Page Configuration (`/robot/configuration`)

```
┌─────────────────────────────────────────────────────────────┐
│  [← Back to Robot]                                          │
│                                                              │
│  ⚙️ Robot Configuration                                     │
│  Adjust safe parameters to customize your trading strategy  │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Risk Management                                        🔓   │
├─────────────────────────────────────────────────────────────┤
│  Risk per Trade (%):  [=====|====] 1.0%                    │
│  Max Trades per Day:  [5          ]                         │
│  Max Drawdown (%):    [======|===] 10%                     │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Trading Settings                                       🔓   │
├─────────────────────────────────────────────────────────────┤
│  Timeframe:          [M15 ▼]                                │
│  Trading Symbols:    [XAUUSD, XAGUSD]                       │
│  Trailing Stop:      [ON  ] Distance: 20 pips               │
│  News Filter:        [ON  ]                                 │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Protected Strategy Parameters                          🔒   │
├─────────────────────────────────────────────────────────────┤
│  🔒 Entry Logic - Proprietary algorithm                     │
│  🔒 Exit Logic - Optimized exit strategy                    │
│  🔒 Position Sizing - Internal risk calculator              │
│  🔒 Technical Indicators - EMA, RSI parameters              │
└─────────────────────────────────────────────────────────────┘

│  [Reset]  [Save Configuration]                              │
```

---

## Page Performance (`/robot/performance`)

```
┌─────────────────────────────────────────────────────────────┐
│  [← Back to Robot]                                          │
│                                                              │
│  📊 Robot Performance                                       │
│  Detailed analytics and performance metrics                 │
└─────────────────────────────────────────────────────────────┘

┌────────┬────────┬────────┬────────┐
│ Total  │  Win   │ Total  │  Max   │
│ Trades │  Rate  │ Profit │ DD     │
│  247   │ 68.5%  │$2847   │ 8.2%   │
└────────┴────────┴────────┴────────┘

┌─────────────────────┬─────────────────────┐
│ Performance Overview│ Execution Quality   │
├─────────────────────┼─────────────────────┤
│ Avg Win:  +$42.30   │ Exec Time:   45ms   │
│ Avg Loss: -$18.50   │ Slippage:   0.8pips │
│ Profit Factor: 2.28 │ Success Rate: 98.5% │
│                     │ Uptime:      99.9%  │
└─────────────────────┴─────────────────────┘
```

---

## Terminal Page (`/terminal`)

```
┌─────────────────────────────────────────────────────────────┐
│  🖥️ MT5 Cloud Terminal                                     │
│  Access your MetaTrader 5 terminal directly in your browser │
│                                                              │
│  [Setup Guide]  [Launch Terminal]                           │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  HOW IT WORKS                                               │
├─────────────────────────────────────────────────────────────┤
│  1. Connect MT5 Account: Add credentials in platform        │
│  2. Launch Terminal: Click button above                     │
│  3. Trade: Use full MT5 interface in browser                │
│  4. Sync: All trades sync automatically with robot          │
│                                                              │
│  ✓ No Download    ✓ Real-Time Sync    ✓ Secure             │
│                                                              │
│  [Launch MT5 Terminal]                                      │
└─────────────────────────────────────────────────────────────┘
```

**Quand lancé**:

```
┌─────────────────────────────────────────────────────────────┐
│  🟢 Terminal Active    [Connected]     [Fullscreen] [Disconnect] │
├─────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────┐ │
│ │                                                         │ │
│ │              MT5 TERMINAL (GUACAMOLE)                   │ │
│ │                                                         │ │
│ │        [Full MetaTrader 5 Interface Here]               │ │
│ │                                                         │ │
│ │                                              🟢 Live    │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                              │
│  ✅ Cloud Terminal Active - All trades synced real-time     │
└─────────────────────────────────────────────────────────────┘
```

---

## Admin Sandbox (`/admin/sandbox`)

```
┌─────────────────────────────────────────────────────────────┐
│  🧪 Admin Sandbox                                           │
│  Test robot configurations safely before deploying          │
│                                                              │
│  [Reset]  [Publish to All Users]                            │
└─────────────────────────────────────────────────────────────┘

┌────────┬────────┬────────┬────────┐
│ Test   │ Test   │  Win   │  Max   │
│ Trades │ Profit │  Rate  │  DD    │
│   12   │ +847   │ 66.7%  │ -3.2%  │
└────────┴────────┴────────┴────────┘

┌────────────────────────────┬──────────────────────────┐
│  📈 Live Market Data       │  🎛️ Test Configuration   │
│  XAUUSD ▼   M15 ▼          │  [TESTING]               │
├────────────────────────────┤                          │
│                            │  [Start Sandbox Test]    │
│   TRADINGVIEW CHART        │                          │
│                            │  ── Configuration ──     │
│                            │  Risk: [===|=] 1.0%     │
│                            │  Timeframe: [M15▼]      │
│                            │  ...                     │
└────────────────────────────┴──────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Test Trades                                                │
├─────────────────────────────────────────────────────────────┤
│  [BUY]  XAUUSD     +55.00 USD    10:45 AM                   │
│  [SELL] XAUUSD     +37.00 USD    10:30 AM                   │
└─────────────────────────────────────────────────────────────┘
```

---

## Navigation Flow

```
Utilisateur entre sur /robot
    ↓
Voit Chart pleine largeur
Orders/History en dessous
Petites cartes info en haut
    ↓
Clique "Configuration"
    ↓
Redirigé vers /robot/configuration
Voit SEULEMENT paramètres (pas de chart)
Modifie settings
Sauve
    ↓
Clique "Back to Robot"
    ↓
Retour à /robot avec nouveau chart
    ↓
Aussi peut cliquer "Performance"
    ↓
Redirigé vers /robot/performance
Voit analytics
    ↓
Back to Robot
    ↓
Clique "Start Robot"
    ↓
Status → "RUNNING"
Overlay "ROBOT ACTIVE" apparaît sur chart
Orders commencent à apparaître dans table
```

---

## MT5 Connection Flow

```
User va sur /mt5-accounts
    ↓
Clique "Add MT5 Account"
    ↓
MODAL OUVRE
    ├─ Step 1: Enter Credentials
    │   - Broker: [IC Markets▼]
    │   - Type: [Demo ◉] [Live ○]
    │   - Login: [12345678]
    │   - Password: [********]
    │   - Server: [ICMarketsSC-Demo] (auto-fill)
    │   [Test Connection]
    │
    ├─ Step 2: Test Results
    │   ✅ Connection Successful!
    │   Balance: $10,000.00
    │   Equity: $10,000.00
    │   Leverage: 1:500
    │   Currency: USD
    │   [Save Account]
    │
    ↓
Compte sauvegardé
Apparaît dans liste
[CONNECTED] tag vert
    ↓
User va sur /robot
Robot peut maintenant trader
```

---

## Admin Workflow

```
Admin login
    ↓
Va sur /admin/sandbox
    ↓
Modifie paramètres
    ↓
Clique "Start Sandbox Test"
    ↓
Progress bar 0% → 100%
Trades simulés apparaissent
Stats calculées en temps réel
    ↓
Test complet
    ↓
Review résultats:
- Win Rate: 68.5%
- Profit: +$847
- Max DD: -3.2%
    ↓
Si satisfait:
Clique "Publish to All Users"
    ↓
Configuration devient nouvelle version
Tous les users peuvent l'utiliser
```

---

## Points Clés

1. **Page Robot = Vue propre**
   - Chart large
   - Orders/History dessous
   - Configuration → page séparée

2. **Configuration = Page dédiée**
   - Pas de chart
   - Focus sur paramètres
   - Back button pour retourner

3. **Terminal = MT5 dans navigateur**
   - Guacamole iframe
   - Setup guide complet
   - Launch/Disconnect

4. **Sandbox = Test safe**
   - Simulation avant prod
   - Stats temps réel
   - Publish quand prêt

5. **Tout est sécurisé**
   - Passwords cryptés
   - Configs signées
   - Audit trail

---

**🎉 TOUT EST PRÊT À UTILISER !** 🚀
