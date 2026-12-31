# Démonstration Kubernetes sans compte de facturation cloud

Dans GitHub Actions, choisir Laboratoire Kubernetes → Run workflow sur main. Cette expérience utilise un runner Ubuntu standard du dépôt public. Elle ne crée aucune VM AWS. La machine et les volumes disparaissent après le job. Les preuves sont disponibles 14 jours dans le résultat du workflow.

Le script scripts/lab importe dans K3s une image existante du dépôt GHCR et une image construite à partir du commit courant. Le cluster jetable contient trois namespaces avec volumes SQLite distincts. Les secrets et les certificats sont générés sur le runner. Le script vérifie HTTPS et la disponibilité, déploie une autre version en recette puis mesure la restauration de la révision initiale. Le namespace production est une simulation isolée. La livraison vers une vraie production reste soumise au workflow de promotion manuelle.

Le contrôle Grafana interroge Prometheus pour les trois cibles et cherche des journaux de recette dans Loki. Le destinataire Slack est désactivé dans ce laboratoire. Le profil de test utilise un serveur Mailpit sans relais externe. Les messages synthétiques sont injectés dans Alertmanager et envoyés par SMTP dans le réseau de test. Le SMTP de ce laboratoire est interne, sans TLS et ne transporte que les messages factices. Ne pas utiliser cette configuration pour de vrais destinataires. Le fichier docs/notifications.txt correspond à un récepteur local de test.

Pour activer la protection de main avec les droits du propriétaire du dépôt, exécuter `bash scripts/protect-main` avec GitHub CLI authentifié. Cette règle impose une pull request et le contrôle verify, interdit la suppression et le push forcé, et autorise le travail individuel sans seconde approbation. Une branche déjà protégée reste inchangée.

## Résultats archivés
- [Premier test](https://github.com/missaadothmane-lang/atlas-market/actions/runs/53020147971) — rollback en 3 secondes.
- [Second test](https://github.com/missaadothmane-lang/atlas-market/actions/runs/53020845453) — rollback en 2 secondes. [Mesures brutes](preuves/53020845453/mesures.json).
- Le taux de succès des relevés en recette est de 83,3 % sur la courte fenêtre du second essai. La cible de 99,5 % reste à démontrer.

![Tableau Grafana mesuré pendant le test Kubernetes](preuves/53020845453/Grafana.png)

## Protéger la branche principale
Depuis Settings → Rules → Rulesets, choisir New ruleset puis Import a ruleset. Importer docs/github/main.json et confirmer l’état Active après vérification. Cette opération nécessite les droits d’administration. Pour contrôler le résultat, ouvrir le détail de main et vérifier la protection. La règle exige une PR avec le contrôle verify réussi et sans conversation ouverte.

## Lecture des indicateurs
Le graphique de disponibilité Grafana agrège le succès du scraping de chaque pod. Un pod retiré pendant un déploiement peut affecter ce résultat, même si un autre pod répond. La sonde HTTPS du runner teste séparément la route /readyz par Traefik en recette, sans relance sur erreur. Une requête est planifiée toutes les 250 ms pendant 240 tentatives. Le journal https.json conserve les codes et les temps observés. La fenêtre est courte et ne prouve pas un engagement mensuel. Les trois tests de règles Prometheus et les trois notifications synthétiques SMTP sont deux contrôles indépendants.

## Résultats du [troisième essai](https://github.com/missaadothmane-lang/atlas-market/actions/runs/53023109865)

Pendant la mise à jour et le retour arrière de recette, [240 requêtes HTTPS sur 240](preuves/53023109865/https.json) ont réussi en 59,762 s. Le p95 a atteint 8,27 ms. Le [retour arrière](preuves/53023109865/rollback.txt) a pris 7 s.
Alertmanager a transmis [trois notifications](preuves/53023109865/mailpit.json) à Mailpit en 15,07 s après injection. Aucun courriel externe n’a été envoyé.

![Boîte de réception du laboratoire](preuves/53023109865/Mailpit.png)
