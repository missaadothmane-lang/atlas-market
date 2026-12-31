# Démonstration Kubernetes sans compte de facturation cloud

Dans GitHub Actions, choisir Laboratoire Kubernetes → Run workflow sur main. Cette expérience utilise un runner Ubuntu standard du dépôt public. Elle ne crée aucune VM AWS. La machine et les volumes disparaissent après le job. Les preuves sont disponibles 14 jours dans le résultat du workflow.

Le script scripts/lab importe dans K3s une image existante du dépôt GHCR et une image construite à partir du commit courant. Le cluster jetable contient trois namespaces avec volumes SQLite distincts. Les secrets et les certificats sont générés sur le runner. Le script vérifie HTTPS et la disponibilité, déploie une autre version en recette puis mesure la restauration de la révision initiale. Le namespace production est une simulation isolée. La livraison vers une vraie production reste soumise au workflow de promotion manuelle.

Le contrôle Grafana interroge Prometheus pour les trois cibles et cherche des journaux de recette dans Loki. Le destinataire Slack est désactivé dans ce laboratoire. Le fichier docs/notifications.txt correspond à un récepteur local de test.

Pour activer la protection de main avec les droits du propriétaire du dépôt, exécuter `bash scripts/protect-main` avec GitHub CLI authentifié. Cette règle impose une pull request et le contrôle verify, interdit la suppression et le push forcé, et autorise le travail individuel sans seconde approbation. Une branche déjà protégée reste inchangée.

## Résultats archivés
- [Premier test](https://github.com/missaadothmane-lang/atlas-market/actions/runs/53020147971) — rollback en 3 secondes.
- [Second test](https://github.com/missaadothmane-lang/atlas-market/actions/runs/53020845453) — rollback en 2 secondes. [Mesures brutes](preuves/53020845453/mesures.json).
- Le taux de succès des relevés en recette est de 83,3 % sur la courte fenêtre du second essai. La cible de 99,5 % reste à démontrer.

![Tableau Grafana mesuré pendant le test Kubernetes](preuves/53020845453/Grafana.png)
