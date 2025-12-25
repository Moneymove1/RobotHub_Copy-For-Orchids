# 🚀 Guide de Démarrage Rapide - RobotTraderHub

## ⚡ Démarrage en 5 Minutes

### 1. Backend (Terminal 1)
```bash
cd backend

# Activer environnement virtuel
source venv/bin/activate

# Installer dépendances (si pas déjà fait)
pip install -r requirements.txt

# Créer robot par défaut
python scripts/seed_robot.py

#Lancer serveur
uvicorn app.main:app --reload --port 3001
```

**Serveur Backend**: http://localhost:3001  
**API Docs**: http://localhost:3001/docs

---

### 2. Frontend (Terminal 2)
```bash
cd frontend

# Installer dépendances
npm install

# Lancer dev server
npm run dev
```

**Application**: http://localhost:3002

---

## 📝 Premier Test - Connexion MT5

### Option A: Avec Compte MT5 Démo Réel

1. **Ouvrir**: http://localhost:3002/mt5-accounts
2. **Cliquer**: "Add MT5 Account"
3. **Remplir**:
   - Broker: IC Markets (ou votre broker)
   - Type: Demo Account
   - Login: [Votre login MT5]
   - Password: [Votre password MT5]
   - Server: [Auto-rempli]
4. **Cliquer**: "Test Connection"
5. **Si succès**: "Save Account"

### Option B: Test Sans Compte MT5

1. **Ouvrir**: http://localhost:3002/robot
2. **Explorer**: Interface split-screen
3. **Modifier**: Paramètres (risk, timeframe)
4. **Tester**: Load preset "Conservative"
5. **Sauvegarder**: Save configuration
6. **Simuler**: Cliquer "Start Robot" (UI fonctionne)

---

## 🎮 Fonctionnalités à Tester

### Page Robot (`/robot`)
```
1. Voir chart TradingView XAUUSD
2. Changer symbol (XAUUSD → EURUSD → XAGUSD)
3. Changer timeframe (M15 → H1 → D1)
4. Modifier risk per trade (slider)
5. Modifier max trades (1-10)
6. Toggle trailing stop
7. Save configuration
8. Load preset "Balanced"
9. Run speed test
10. Start/Stop robot
```

### Page MT5 Accounts (`/mt5-accounts`)
```
1. Add MT5 Account
2. Sélectionner broker
3. Voir server auto-fill
4. Changer demo → live (server change)
5. Test connection
6. Voir account details
7. Save account
8. Sync balance
```

---

## 🔑 Variables d'Environnement

### Backend `.env` (Déjà configuré)
```bash
# Database
DATABASE_URL=postgresql://...
DATABASE_FALLBACK=sqlite+aiosqlite:///./robottraderhub_dev.db

# MetaAPI (Pour MT5 réel)
METAAPI_API_TOKEN=your_token_here

# SendGrid (Pour emails)
SENDGRID_API_KEY=SG.xxx

# Stripe (Pour paiements)
STRIPE_SECRET_KEY=sk_test_xxx
STRIPE_WEBHOOK_SECRET=whsec_xxx

# Security
SECRET_KEY=your-secret-key
ENCRYPTION_KEY=32-byte-encryption-key
```

---

## 📊 Endpoints API Disponibles

### Test API avec cURL

```bash
# Health check
curl http://localhost:3001/health

# Login (demo account)
curl -X POST http://localhost:3001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@robottraderhub.com","password":"demo123"}'

# Get robot status (besoin auth token)
curl http://localhost:3001/api/v1/my-robot \
  -H "Authorization: Bearer YOUR_TOKEN"

# Test MT5 connection (sans sauvegarder)
curl -X POST http://localhost:3001/api/v1/mt5-accounts/test-connection \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"login":"12345","password":"pass","server":"ICMarketsSC-Demo"}'
```

---

## 🐛 Troubleshooting

### Backend ne démarre pas
```bash
# Vérifier Python version
python --version  # Should be 3.10+

# Réinstaller dépendances
pip install -r requirements.txt --force-reinstall

# Vérifier PostgreSQL (optionnel)
# Si erreur, app utilise SQLite automatiquement
```

### Frontend erreurs
```bash
# Clear node modules
rm -rf node_modules package-lock.json
npm install

# Clear cache
npm cache clean --force
npm install
```

### MT5 Connection Failed
```bash
# Vérifier credentials MT5
# Vérifier server name exact
# Essayer compte demo d'abord
# Vérifier broker supporte MetaAPI
```

---

## 📱 Navigation Complète

### Pages Utilisateur
```
/dashboard          Dashboard général
/robot              Robot control center ⭐
/mt5-accounts       Gestion MT5 accounts ⭐
/signals            Trading signals
/trades             Trade history
/terminal           VPS terminal
/copy-trading       Copy trading
/wallet             Wallet management
/settings           User settings
```

### Pages Admin
```
/admin                Admin dashboard
/admin/clients        User management
/admin/robots         Robot definitions
/admin/sandbox        Test configurations
/admin/monitoring     System monitoring
```

---

## 🎯 Checklist Premier Lancement

- [ ] Backend démarre sur :3001
- [ ] Frontend démarre sur :3002
- [ ] Page robot affiche chart TradingView
- [ ] Paramètres modifiables
- [ ] Presets fonctionnent
- [ ] Start/Stop button fonctionne
- [ ] MT5 accounts page charge
- [ ] Broker sélection fonctionne
- [ ] Test connection fonctionne (si credentials)

---

## 💡 Conseils

1. **Testez d'abord SANS compte MT5**
   - Explorez l'interface
   - Modifiez paramètres
   - Testez presets
   - Voyez TradingView chart

2. **Puis avec compte MT5 DEMO**
   - Créez compte demo gratuit
   - Testez connexion
   - Vérifiez sync balance

3. **Enfin avec compte LIVE**
   - Seulement quand confiant
   - Commencez petit
   - Surveillez de près

---

## 🆘 Support

**Problèmes?**
- Check console erreurs (F12)
- Check backend logs
- Vérifier `.env` configuration
- Lire `COMPLETE_FEATURES.md`
- Lire `README.md`

**URLs Utiles**:
- API Docs: http://localhost:3001/docs
- Redoc: http://localhost:3001/redoc
- Health: http://localhost:3001/health

---

## ✨ Prochaines Étapes

Une fois familiarisé:
1. Configurer MetaAPI token (pour MT5 réel)
2. Tester avec compte demo
3. Ajuster paramètres robot
4. Sauvegarder presets personnalisés
5. Surveiller performances

**Amusez-vous bien! 🚀**
