---
name: project-report
description: Analyse les tâches d'un projet et génère un rapport d'avancement. Utiliser cette skill pour les bilans, les rapports de projet et le suivi des tâches.
---

# Project Report Skill

## Objectif

Produire un rapport professionnel sur
l'avancement d'un projet informatique.

## Connector

Utiliser le Connector SkillForge Project Manager
et son outil MCP get_tasks.

## Workflow

1. Récupérer les tâches avec get_tasks.
2. Compter le nombre total de tâches.
3. Identifier les tâches terminées (Done).
4. Identifier les tâches en cours (In Progress).
5. Identifier les tâches en attente (Pending).
6. Calculer le taux de tâches terminées.
7. Proposer des recommandations.

## Calcul

Taux = (tâches terminées / total des tâches) * 100

Si le total est égal à zéro, indiquer que
le taux n'est pas calculable.

## Format du rapport

# SkillForge - Project Status Report

1. Résumé exécutif
2. Tableau des tâches
3. Indicateurs de performance
4. Tâches restantes
5. Recommandations
6. Conclusion

## Règles

- Toujours récupérer les données via le Connector.
- Ne jamais inventer de tâches.
- Ne jamais modifier les données sources.
- Signaler toute erreur du Connector.
- Rédiger le rapport en français.
- Utiliser un style professionnel.