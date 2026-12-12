# Pokémon Stock Radar — GitHub Actions starter

## Ce que fait cette version
- Recherche périodiquement des fiches Pokémon sur les pages de recherche publiques Fnac.
- Classe les produits repérés avec priorité UPC, puis ETB, displays, coffrets et boosters.
- Envoie une alerte Discord lorsqu'un nouveau lien produit est découvert.
- Mémorise les liens déjà signalés pour limiter les doublons.
- S'exécute environ une fois par heure via GitHub Actions.

## Limite essentielle
Cette version est un **détecteur de nouveaux produits**, pas encore un détecteur fiable de stock par magasin. Elle ne prétend pas connaître le stock de Marseille, Aix, Vitrolles ou de chaque Fnac parisienne. Les disponibilités magasin doivent être confirmées sur la fiche Fnac. La structure HTML de Fnac peut changer ou bloquer les requêtes ; dans ce cas le script peut ne rien détecter. Il ne contourne pas les CAPTCHA, protections ou restrictions d'accès.

## Installation depuis un iPhone
1. Crée un dépôt GitHub.
2. Téléverse tous les fichiers de cette archive en conservant le dossier `.github/workflows/`.
3. Sur GitHub : Settings → Secrets and variables → Actions → New repository secret.
4. Nom du secret : `DISCORD_WEBHOOK_URL`. Valeur : URL du webhook du salon Discord.
5. Dans le dépôt, ouvre Actions et active les workflows si GitHub le demande.
6. Ouvre `Pokémon Stock Radar` puis `Run workflow` pour un premier test manuel.

## Configuration
Copie `config.example.json` en `config.json` (ou renomme le fichier) et adapte les termes de recherche si besoin.

## Fréquence et coûts
Le workflow est planifié une fois par heure. Les horaires GitHub Actions peuvent être retardés, notamment lorsque GitHub est chargé. Les quotas gratuits dépendent du type de dépôt et du compte ; surveille l'onglet Billing / Usage. Un dépôt public et privé n'ont pas les mêmes règles d'utilisation.

## Prochaine évolution
Pour une surveillance magasin par magasin, il faut d'abord valider une source Fnac autorisée qui expose explicitement le stock de chaque magasin. Tant que ce point n'est pas établi, l'outil doit afficher « à vérifier » et ne pas envoyer de fausse alerte de stock.
