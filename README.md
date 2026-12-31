# PokéMarket Tracker — GitHub Pages

Application web statique pour consulter les champs du flux public de prix Cardmarket Pokémon. La page d’accueil présente un carrousel de cartes illustrées (défilement automatique toutes les 5 secondes) et un tableau des baisses régulières. Le catalogue complet est disponible dans `catalogue.html`. Un workflow GitHub Actions importe le catalogue et le price guide quotidiennement, conserve un fichier par date dans `public/data/history/`, puis publie `public/` avec GitHub Pages.

## Mise en ligne

1. Créez un dépôt GitHub public, par exemple `pokemarket-tracker`.
2. Décompressez ce projet et poussez son contenu à la racine de la branche `main`.
3. Dans **Settings → Pages → Build and deployment**, choisissez **GitHub Actions** comme source.
4. Dans **Actions**, autorisez les workflows si GitHub le demande, puis lancez **Update Cardmarket data and publish site** avec **Run workflow**.
5. Après réussite, l’URL Pages apparaît dans **Settings → Pages**. Les mises à jour suivantes sont planifiées chaque jour à 03:30 UTC.

Le workflow utilise `GITHUB_TOKEN` fourni par GitHub avec les permissions du fichier YAML. Aucun secret Cardmarket n'est requis pour les deux fichiers publics consommés ici.

## Fichiers de données

- `public/data/latest.json` : dernière capture importée.
- `public/data/history/YYYY-MM-DD.json` : capture quotidienne conservée dans Git.
- `public/data/history/trends.json` : historique compact des 7 derniers relevés de prix moyens, utilisé pour détecter au moins 3 baisses quotidiennes consécutives.

Les visuels de la page d’accueil sont recherchés à la demande via l’API publique TCGdex ; certaines cartes peuvent ne pas avoir d’image disponible. La détection des baisses régulières ne devient pertinente qu’après au moins 4 imports quotidiens consécutifs.

## Limites fonctionnelles et conformité

- Le flux Cardmarket fournit notamment `low`, `trend`, `avg`, `avg1`, `avg7`, `avg30`. Il ne donne pas les volumes de ventes : le bloc « tendance la plus élevée » est un tri du champ `trend`, et **pas** un Best Sellers officiel.
- Les fichiers publics catalogue/price guide ne fournissent pas les images des cartes. `imageUrl` est donc nul ; aucune photo n'est inventée.
- Cette version conserve l'historique quotidien des champs du price guide. Les champs `avg7` et `avg30` sont les moyennes publiées par Cardmarket, pas des séries historiques calculées par notre application.
- Avant d'exposer publiquement les prix, demandez à Cardmarket l'autorisation écrite requise pour la réutilisation et l'affichage externe de ses données. Ne considérez pas le caractère public du fichier source comme une autorisation de republication.
- La fréquence du workflow est quotidienne ; l'heure effective peut varier selon la file d'attente GitHub Actions.

## Développement local

```bash
pip install requests
python scripts/import_cardmarket.py
python -m http.server 8000 --directory public
```
Puis ouvrez `http://localhost:8000`.
