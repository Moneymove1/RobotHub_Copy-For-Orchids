# 🔗 Guide Complet de Connexion MetaTrader 5

## Vue d'Ensemble

RobotTraderHub se connecte à votre compte MetaTrader 5 via **MetaAPI Cloud**, une solution professionnelle qui permet de contrôler votre terminal MT5 à distance sans installation complexe.

## Options de Connexion

### Option 1: MetaAPI Cloud (Recommandé) ⭐

**Avantages**:
- ✅ Pas besoin de VPS
- ✅ Configuration automatique
- ✅ Connexion instantanée
- ✅ Compatible tous brokers
- ✅ Latence minimale (<50ms)

**Comment ça marche**:
1. Vous entrez vos credentials MT5 dans notre plateforme
2. On crée automatiquement une connexion MetaAPI
3. Notre robot trade directement sur votre compte
4. Tout est synchronisé en temps réel

### Option 2: VPS Cloud avec Guacamole

**Avantages**:
- ✅ Terminal MT5 complet dans le navigateur
- ✅ Accès 24/7 de n'importe où
- ✅ Trade manuel + automatique
- ✅ Pas d'installation locale

**Comment ça marche**:
1. On vous fournit un VPS cloud avec MT5 pré-installé
2. Vous accédez via notre interface web (Guacamole)
3. Vous voyez votre terminal MT5 directement
4. Notre robot s'exécute sur le même VPS

---

## 📋 Étape par Étape: Connexion MT5

### Étape 1: Préparer Votre Compte MT5

#### 1.1 Obtenir un Compte MT5

**Si vous n'avez pas encore de compte**:
1. Choisissez un broker (recommandés: IC Markets, Pepperstone, OANDA)
2. Inscrivez-vous sur leur site
3. Téléchargez MetaTrader 5
4. Créez un compte DEMO pour tester d'abord

**Brokers Recommandés**:
- **IC Markets**: Spreads faibles, exécution rapide
- **Pepperstone**: Régulé, fiable
- **OANDA**: Excellent support, régulé USA/Canada
- **XM**: Bonus, multiple régulations
- **FXCM**: Établi, régulé

#### 1.2 Vérifier Vos Credentials

Vous aurez besoin de:
- **Login**: Numéro de compte (ex: 12345678)
- **Password**: Mot de passe de votre compte MT5
- **Server**: Nom du serveur (ex: ICMarketsSC-Demo)

---

### Étape 2: Configurer MT5 pour API (Important)

#### 2.1 Installer MetaTrader 5 Desktop

1. Télécharger MT5 depuis le site de votre broker
2. Installer sur Windows/Mac
3. Ouvrir MT5 et se connecter

#### 2.2 Activer le Trading Automatisé

Dans MT5:
1. Aller dans **Outils → Options**
2. Onglet **"Expert Advisors"**
3. **COCHER**:
   - ☑️ Permettre le trading automatisé
   - ☑️ Permettre les importations DLL
   - ☑️ Permettre WebRequest pour les URL listées

4. **Ajouter notre URL**:
   ```
   https://api.robottraderhub.com
   https://mt-client-api-v1.london.agiliumtrade.ai
   ```

5. Cliquer **OK**
6. **REDÉMARRER MT5**

#### 2.3 Vérifier les Paramètres

Dans MT5:
1. Aller dans **Outils → Options → Expert Advisors**
2. Vérifier que "Trading automatisé" est ACTIF
3. En haut à droite du chart, vous devez voir un bouton **"AutoTrading" EN VERT**

---

### Étape 3: Connecter dans RobotTraderHub

#### 3.1 Aller à la Page MT5 Accounts

URL: http://localhost:3002/mt5-accounts

#### 3.2 Cliquer "Add MT5 Account"

#### 3.3 Remplir le Formulaire

```yaml
Broker: IC Markets (ou votre broker)
Type: Demo Account (ou Live)
Login: 12345678 (votre numéro de compte)
Password: ********** (votre mot de passe MT5)
Server: ICMarketsSC-Demo (auto-rempli selon broker/type)
```

#### 3.4 Test Connection

1. Cliquer **"Test Connection"**
2. Attendre 5-10 secondes
3. ✅ **Si succès**: Vous verrez vos infos de compte (balance, equity, leverage)
4. ❌ **Si échec**: Vérifier credentials, server name, et paramètres MT5

#### 3.5 Sauvegarder

1. Cliquer **"Save Account"**
2. Votre compte MT5 est maintenant connecté!

---

### Étape 4: Lier au Robot

#### 4.1 Aller à la Page Robot

URL: http://localhost:3002/robot

#### 4.2 Vérifier la Connexion

- Vous devez voir vos petites cartes info en haut
- Si compte MT5 connecté: statut "Connected"

#### 4.3 Configurer le Robot

1. Cliquer **"Configuration"**
2. Ajuster les paramètres:
   - Risk per trade: 0.5% - 2%
   - Timeframe: M15 recommandé
   - Max trades: 5 par jour
   - Symbol: XAUUSD

3. Cliquer **"Save Configuration"**

#### 4.4 Démarrer le Robot

1. Retourner à `/robot`
2. Cliquer **"Start Robot"** (bouton vert)
3. Status devient "RUNNING"
4. Overlay "ROBOT ACTIVE" apparaît sur le chart

---

## 🔒 Sécurité

### Encryption

Vos credentials MT5 sont:
- ✅ Cryptés avec AES-256 (Fernet)
- ✅ Jamais stockés en clair
- ✅ Transmission HTTPS uniquement
- ✅ Accès restreint par utilisateur

### API Keys

MetaAPI génère automatiquement un token sécurisé pour chaque connexion.

---

## 📊 Voir Vos Trades

### Dans Robot Page

1. Onglet **"Live Orders"**: Trades actuellement ouverts
2. Onglet **"History"**: Trades fermés

### Dans Terminal (Option VPS)

1. Aller à `/terminal`
2. Cliquer **"Launch Terminal"**
3. Voir votre MT5 complet dans le navigateur

---

## ❓ Troubleshooting

### Erreur: "Connection Failed"

**Solutions**:
1. Vérifier login/password sont corrects
2. Vérifier server name exact (copier depuis MT5)
3. S'assurer compte MT5 est actif (pas expiré)
4. Vérifier broker supporte MetaAPI
5. Essayer compte DEMO d'abord

### Erreur: "Invalid Credentials"

- Password incorrect
- Login incorrect
- Server name incorrect

→ **Solution**: Copier exactement depuis votre MT5 desktop

### Erreur: "Server Not Found"

- Server name mal orthographié
- Format doit être: `BrokerName-Type` (ex: `ICMarketsSC-Demo`)

→ **Solution**: Dans MT5, aller à File → Open Account → voir liste serveurs exacts

### Robot ne trade pas

**Vérifications**:
1. ✅ Compte MT5 connecté et actif
2. ✅ Robot status = "RUNNING"
3. ✅ Balance suffisante (>$100 recommandé)
4. ✅ Trading automatisé activé dans MT5
5. ✅ Pas de restrictions broker sur EA/Robots

---

## 🎓 Best Practices

### Pour Débutants

1. **Commencer avec DEMO**: Ne jamais tester en LIVE
2. **Small amounts**: Si LIVE, commencer avec $100-500
3. **Monitor**: Observer 1 semaine avant augmenter capital
4. **Conservative preset**: Utiliser preset "Conservative" au début

### Pour Avancés

1. **Multiple accounts**: Tester plusieurs configs en parallèle (demo)
2. **Backtesting**: Utiliser sandbox admin pour tester
3. **Optimize**: Ajuster paramètres selon marchés
4. **Scaling**: Augmenter capital graduellement si profitable

---

## 📞 Support

### Documentation

- [README.md](../README.md)
- [COMPLETE_FEATURES.md](../COMPLETE_FEATURES.md)
- [API Documentation](http://localhost:3001/docs)

### Aide

Si problème de connexion:
1. Lire cette documentation complète
2. Vérifier toutes les étapes ci-dessus
3. Essayer compte DEMO d'abord
4. Contacter support avec:
   - Broker name
   - Account type (demo/live)
   - Error message exact
   - Screenshots

---

## 🚀 Prochaines Étapes

Une fois connecté:
1. ✅ Configuration robot
2. ✅ Test en mode DEMO
3. ✅ Observer 1+ semaine
4. ✅ Analyser résultats
5. ✅ Passer en LIVE si satisfait

**Bonne chance avec votre trading automatisé!** 🤖💰
