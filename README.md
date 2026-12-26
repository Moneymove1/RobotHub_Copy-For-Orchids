# TraderPro

Plateforme de trading automatisé sur l'or (XAUUSD) pour MetaTrader 5 : analyse du marché, exécution, gestion du risque, calendrier économique, journal de trades et laboratoire de recherche de stratégies.

## Démarrer

Sur un ordinateur Windows avec MetaTrader 5 ouvert et connecté au compte :

```
pip install numpy pandas MetaTrader5
python -m tpbot serve
```

Ouvrir http://127.0.0.1:8765. Dans « Connexion MT5 » : numéro de compte, mot de passe, serveur, symbole (`XAUUSD.s`). Activer « Algo Trading » dans MT5. Le système démarre en observation ; le mode automatique se choisit dans le bandeau du haut.

Sans MT5 (Mac, Linux) : « Lancer la simulation » rejoue l'historique réel de l'or sur un compte fictif. Le module `MetaTrader5` n'existe que pour Windows.

## Les sections

| Section | Contenu |
|---|---|
| Cockpit | Indicateurs clés, courbe des fonds, décision en cours, calendrier des résultats, garde-fous, annonces |
| Terminal | Graphique en chandeliers (M1 à J1), moyennes mobiles, volume, RSI, entrées et sorties, niveaux de l'opération |
| Positions | Positions ouvertes, exposition, fermeture manuelle |
| Journal de trades | Chaque trade avec séance, risque, résultat en R, durée, motif de sortie ; clic = vue sur le graphique |
| Performance | Résultat cumulé et recul, séries, résultats par séance, sens, heure, jour |
| Stratégies | Stratégie active, classement des variantes, portefeuille, activation en un clic |
| Laboratoire | Protocole, résultats du balayage, effet des annonces, critères de passage au réel |
| Marché | Lecture sur 4 unités de temps, confirmations, séances, régime de volatilité |
| Annonces | Calendrier économique USD, état du blocage |
| Garde-fous | Limites et leur utilisation, règles, signaux refusés, coupe-circuit |
| Connexion MT5 | Compte, simulation, fiche du symbole |
| Événements | Journal du système |
| Réglages | Thème sombre ou clair, paramètres de risque, verrou du compte réel |

## Recherche (vrai XAUUSD à la minute, 2017 à 2026, frais inclus)

1 310 variantes de 26 familles testées, sur trois périodes séparées (apprentissage 2017-2021, validation 2022-2024, test 2025-2026).

| Unité de temps | Variantes | Gain médian par trade | Variantes positives |
|---|---|---|---|
| 1 minute | 18 | -0,69 R | 0 % |
| 5 minutes | 86 | -0,29 R | 0 % |
| 15 minutes | 218 | -0,12 R | 9 % |
| 1 heure | 256 | -0,05 R | 24 % |
| 4 heures | 129 | +0,10 R | 84 % |

- Le scalping en 1 et 5 minutes perd dans tous les cas testés : l'écart de 0,30 $ pèse trop par rapport au stop.
- Le suivi de tendance en 1 h et 4 h est positif sur les trois périodes, sans atteindre le seuil statistique fixé (t >= 2,5 en apprentissage).
- Stratégie active : Supertrend 1 h, achat seul, filtrée par la tendance journalière. Facteur de profit 1,72 / 1,56 / 2,34 sur les trois périodes. Statut : en observation.
- Une partie du résultat vient de la hausse de l'or sur la période : des achats au hasard avec les mêmes sorties gagnent +0,02 / +0,18 / +0,19 R par trade.

Reproduire : `python research_sweep.py`, puis `python research_round2.py`.

## Règles de risque appliquées par le programme

- Chaque ordre part avec son stop et sa cible enregistrés chez le courtier.
- Risque de 1 % du solde par opération ; si le lot minimal dépasse ce risque, l'ordre n'est pas passé.
- Une seule opération à la fois, jamais de renfort sur une perte.
- Pas d'entrée 30 minutes avant et après une annonce USD majeure, ni si l'écart dépasse 0,60 $, ni le vendredi soir.
- Perte journalière maximale de 3 %, 6 opérations par jour au plus, pause après une perte.
- Coupe-circuit à 15 % de recul : tout est fermé, arrêt jusqu'au réarmement manuel.
- Compte réel verrouillé tant que `live_unlocked = false` dans `reglages.toml`.

## Vérifications

- Tests automatiques : `python -m pytest -q tests` (moteur, boucle de trading, connexion MT5, 26 stratégies sans fuite du futur, calendrier).
- La connexion MT5 est testée contre une imitation du module officiel. Premier essai réel : sur un compte démo.
- La simulation utilise un écart fixe de 0,30 $, sans glissement ni swap.

## Structure

```
tpbot/broker.py       connexion MetaTrader 5 et courtier simulé
tpbot/trader.py       boucle de trading, règles de risque, stratégie active
tpbot/strategies.py   bibliothèque de 26 stratégies
tpbot/econ.py         calendrier économique et fenêtres de blocage
tpbot/stats.py        statistiques du journal de trades
tpbot/server.py       serveur local et API
tpbot/web/            interface (HTML, CSS, JS, bibliothèque de graphiques)
tpbot/engine.py       moteur de backtest
research_sweep.py     balayage à grande échelle
research_round2.py    tour ciblé sur la tendance, portefeuille
strategie.json        stratégie active
reglages.toml         symbole, écart maximal, annonces, verrou du compte réel
```

Données : `npx dukascopy-node -i xauusd -from 2017-01-01 -to 2026-12-20 -t m1 -f csv` pour l'historique, calendrier téléchargé automatiquement au démarrage.
