# Atlas Market — EMSI DevOps

Une supérette doit éviter les ruptures et les erreurs de caisse. Atlas Market centralise les réceptions et les ventes. Docker reproduit le serveur et GitHub Actions vérifie le fonctionnement avant publication de l’image.

## Lancement dans le dossier extrait
```sh
docker build -t atlas-market .
docker run -d --name atlas -p 127.0.0.1:3000:8000 -v atlas-data:/data atlas-market
docker ps
docker logs atlas
```
Ouvrir http://localhost:3000 puis utiliser `docker stop atlas` et `docker start atlas` pour arrêter et relancer. Le volume atlas-data garde la base SQLite sur la machine. Le ZIP contient le code et les données initiales, sans les opérations réalisées en ligne.

## Démonstration
1. Au premier démarrage, 10 produits, 4 fournisseurs et 7 ventes fictives alimentent le tableau.
2. Dans Stock, chercher Savon liquide. Cliquer sur Entrée, saisir 10 et valider. Le bon indique 110 DH.
3. Dans Caisse, sélectionner le savon deux fois et encaisser. Imprimer la facture de 29,80 DH ou choisir Enregistrer au format PDF.
4. Vérifier les 8 unités restantes, les deux opérations dans Historique et la hausse de marge brute de 7,80 DH. Le graphique couvre les sept derniers jours au Maroc.
5. Dans Fournisseurs, créer un fournisseur puis ajouter un produit associé dans Stock.

## Architecture et tests
HTML et JavaScript appellent le serveur Python via GET /api et POST /supplier, /product, /receive, /sale. SQLite conserve les prix en centimes et valide chaque panier dans une transaction. La marge brute utilise le coût enregistré au moment de la vente. Cette démo pédagogique sans authentification est destinée à un environnement privé. Les factures sont des exemples, sans gestion fiscale ni paiement bancaire.

```sh
python -m unittest -v
docker run -d --name atlas-test -p 127.0.0.1:3091:8000 --rm atlas-market
pip install playwright==1.51.0
python -m playwright install chromium
python demo.py
docker stop atlas-test
```
Le test navigateur écrit dans la base temporaire du conteneur de test.

## CI/CD
Créer un dépôt Docker Hub atlas-market et un dépôt GitHub vide. Dans GitHub Settings → Secrets and variables → Actions, ajouter DOCKER_USERNAME et DOCKER_TOKEN (jeton Docker Hub avec lecture et écriture). Remplacer MON_COMPTE par le compte GitHub.
```sh
git init -b main
git add .
git commit -m "Atlas Market"
git remote add origin https://github.com/MON_COMPTE/atlas-market.git
git push -u origin main
```
Voir Actions. Le pipeline teste le code et l’image sur les push et pull requests. Après succès sur main, il publie deux tags Docker Hub, latest et le SHA du commit.
