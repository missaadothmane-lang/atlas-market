# Atlas Market — EMSI DevOps

**Livrables** · [Guide cloud et soutenance](docs/EXPLOITATION.md) · [Rapport](docs/Rapport.pdf) · [Couverture](docs/coverage/index.html)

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
4. Vérifier les 8 unités restantes, les deux opérations dans Historique et la hausse de marge brute de 7,80 DH. Le graphique utilise le fuseau Africa/Casablanca.
5. Dans Fournisseurs, créer un fournisseur puis ajouter un produit associé dans Stock.

## Architecture et tests
HTML et JavaScript appellent le serveur Python via GET /api et POST /supplier, /product, /receive, /sale. SQLite conserve les prix en centimes et valide chaque panier dans une transaction. La marge brute utilise le coût enregistré au moment de la vente. Cette démo pédagogique avec authentification est destinée à un environnement privé. Les factures sont des exemples, sans gestion fiscale ni paiement bancaire.

```sh
python -m pip install --no-index --find-links vendor -r requirements.txt
python -m unittest -v
docker run -d --name atlas-test -p 127.0.0.1:3091:8000 --rm atlas-market
pip install playwright==1.51.0
python -m playwright install chromium
python demo.py
docker stop atlas-test
```
Le test navigateur écrit dans la base temporaire du conteneur de test.

## CI/CD
Créer un dépôt Docker Hub atlas-market et un dépôt GitHub vide. Dans GitHub Settings → Secrets and variables → Actions, ajouter la variable DOCKER_USERNAME et le secret DOCKER_TOKEN (jeton Docker Hub avec lecture et écriture). Remplacer MON_COMPTE par le compte GitHub.
```sh
git init -b main
git add .
git commit -m "Atlas Market"
git remote add origin https://github.com/MON_COMPTE/atlas-market.git
git push -u origin main
```
Voir Actions. Le pipeline teste le code et l’image sur les push et pull requests. Après succès sur main, il publie le tag SHA et déploie en recette. Lire docs/EXPLOITATION.md avant le premier push.

## Comptes et sécurité
Au premier accès privé, créer le mot de passe admin (8 à 128 caractères). La première personne ayant accès à une installation vierge peut configurer le compte. Ne pas exposer le service avant cette étape. Chaque installation possède ses propres comptes. Conserver le mot de passe dans un gestionnaire, sans récupération par email.

Depuis Accès, le responsable peut définir ou remplacer le mot de passe Caisse ou Administrateur. La caisse peut vendre et consulter les ventes de son compte. Les coûts, marges, fournisseurs, achats et modifications du catalogue sont réservés au responsable. Les mots de passe sont hachés avec PBKDF2-HMAC-SHA256 et un sel aléatoire. Cinq échecs par compte en une minute déclenchent une limitation temporaire. Les sessions partagées via SQLite expirent après huit heures ou à la déconnexion. Sur HTTPS ajouter -e HTTPS_ONLY=1 à docker run. Garder le serveur sur une machine privée pour cette démonstration.

## Pilotage
Choisir une date puis Jour (heures), Semaine (lundi à dimanche), Mois (jours) ou Année (mois). Les flèches changent la période. Sur mobile, faire défiler le graphique horizontalement. Le chiffre d’affaires, la marge brute, les tickets, les quantités et la liste des ventes suivent la sélection. Les alertes et la valorisation du stock restent actuelles. Les exemples initiaux sont comptabilisés.
Les barres violettes simulent les jours sans vente. Elles restent hors des totaux et du stock. Utiliser Masquer les exemples pour afficher uniquement les opérations enregistrées.

## Validation locale DevOps
Sur Linux avec Python 3.12, Docker, Terraform, Helm 3, OpenSSL et Bash, utiliser un environnement virtuel. Le script check ne lance ni apply ni destroy.
```bash
python -m pip install --no-index --find-links vendor -r requirements.txt
python -m pip install coverage ruff bandit ansible-core
bash scripts/check
```
Pour les tests mobile et bureau, suivre la section Architecture et tests sur une base vide. Pour le cloud, lire docs/EXPLOITATION.md avant toute création de ressources payantes. Le dossier docs/coverage contient les résultats de la session locale.

### Première publication
Sans secret DOCKER_TOKEN, la CI publie sur GitHub Container Registry (ghcr.io/missaadothmane-lang/atlas-market) avec le jeton temporaire de GitHub Actions. Une image privée exige un accès en lecture aux packages. Le déploiement automatique en recette attend la publication Docker Hub. Le compte par défaut est missaad. Pour un autre compte, renseigner DOCKER_USERNAME. Après ajout du secret, lancer Actions → Atlas Market → Run workflow sur main. Le tag est le SHA complet. Le déploiement en recette nécessite aussi les variables DOMAIN et ATLAS_IP, les secrets Kubernetes et le runner. Une vérification CI seule ne permet pas la promotion en production.
