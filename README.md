# Atlas Market — EMSI DevOps

[Laboratoire Kubernetes](docs/LAB.md) · [Exécution vérifiée](https://github.com/missaadothmane-lang/atlas-market/actions/runs/53020147971)

**Livrables** · [Guide cloud et soutenance](docs/EXPLOITATION.md) · [Rapport](docs/Rapport.pdf) · [Couverture](docs/coverage/index.html)

Une supérette doit éviter les ruptures et les erreurs de caisse. Atlas Market centralise les réceptions et les ventes. Docker reproduit le serveur et GitHub Actions vérifie le fonctionnement avant publication de l’image.

## Démarrage gratuit sur Windows
Extraire le ZIP, démarrer Docker Desktop en mode conteneurs Linux et ouvrir **Demarrer.cmd**. Trois instances disposent chacune de leur base. Utiliser les noms distincts ci-dessous pour séparer les cookies dans Chrome ou Edge.

| Environnement | Adresse locale |
|---|---|
| Développement | http://dev.localhost:3201 |
| Recette | http://recette.localhost:3202 |
| Production simulée | http://production.localhost:3203 |

Chaque instance demande son mot de passe admin au premier démarrage. Les services redémarrent avec Docker sauf arrêt volontaire. Pour les arrêter, lancer `docker compose stop`. Relancer le fichier CMD les réactive. Préserver les volumes. Ces adresses restent locales au PC. La démonstration K3s est distincte, voir docs/LAB.md.

Sous Linux ou WSL, lancer les deux mêmes commandes depuis la racine.

```bash
docker compose build dev
docker compose up -d --no-build --pull never --wait
```

## Variante Docker à une seule instance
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
La validation de main publie une image sur GHCR avec le SHA complet du commit. Le laboratoire K3s se lance aussi à la demande dans Actions. Le déploiement permanent en recette exige un runner de confiance et la configuration cluster du guide. Le workflow Promotion manuelle contrôle que la recette du même commit a réussi.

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
GHCR est le registre principal. Docker Hub reste un miroir facultatif activé par le secret DOCKER_TOKEN et la variable DOCKER_USERNAME. Le déploiement en recette utilise GHCR et nécessite les variables DOMAIN et ATLAS_IP, les secrets Kubernetes et le runner. Une vérification CI seule ne permet pas la promotion en production.
