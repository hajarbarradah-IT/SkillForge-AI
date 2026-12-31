---
name: project-priorities
description: Identifier les priorités et les prochaines actions d'un projet informatique. Utiliser cette skill lorsque l'utilisateur demande quoi faire ensuite ou quelles tâches prioriser.
---

# Project Priorities Skill

## Objectif

Identifier les prochaines actions du projet.

## Workflow

1. Utiliser le Connector SkillForge Project Manager.
2. Appeler l'outil MCP get_tasks.
3. Identifier les tâches terminées.
4. Identifier les tâches restantes.
5. Proposer un ordre logique de réalisation.
6. Justifier chaque recommandation.

## Format de réponse

# SkillForge - Project Priorities

- État actuel du projet
- Actions recommandées
- Ordre de réalisation
- Justification des priorités

## Règles

- Ne jamais inventer de tâches.
- Ne pas inventer d'échéances.
- Ne pas modifier les données du projet.
- Signaler toute erreur du Connector.
- Répondre en français.