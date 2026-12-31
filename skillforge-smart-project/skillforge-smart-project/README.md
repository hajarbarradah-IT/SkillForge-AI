# SkillForge Smart Project

Plugin Claude pour suivre un projet informatique : rapports d'avancement et analyse des risques, à partir des tâches de SkillForge Project Manager.

Version : 1.0.0

## Skills incluses

| Skill | Rôle | Exemple de demande |
|---|---|---|
| `project-report` | Calcule le taux de tâches terminées et rédige un rapport d'avancement | « Génère le rapport d'avancement de mon projet. » |
| `project-risk-analyzer` | Identifie les risques et propose des actions correctives | « Quels sont les risques actuels de mon projet ? » |

Les deux Skills se complètent : la première décrit où en est le projet, la seconde ce qui pourrait le freiner.

## Connector requis

| Connector | Outil MCP | Utilisation |
|---|---|---|
| SkillForge Project Manager | `get_tasks` | Récupérer les tâches et leurs statuts, en lecture seule |

**Le Connector n'est pas inclus dans ce plugin.** Vous devez le configurer séparément :

1. Ajoutez le Connector SkillForge Project Manager dans les paramètres de Claude, avec l'adresse de votre propre serveur MCP.
2. Activez-le dans la conversation où vous utilisez le plugin.
3. Vérifiez que l'outil `get_tasks` est disponible.

L'adresse du serveur est privée. Ne l'ajoutez pas aux fichiers de ce plugin, surtout si vous le partagez.

## Installation

1. Téléchargez `skillforge-smart-project.zip`.
2. Importez l'archive dans Claude, à l'endroit prévu pour les plugins, si votre organisation l'autorise.
3. Configurez le Connector comme indiqué plus haut.

L'installation n'est pas automatique.

## Structure

```
skillforge-smart-project/
├── .claude-plugin/
│   └── plugin.json
├── README.md
└── skills/
    ├── project-report/
    │   └── SKILL.md
    └── project-risk-analyzer/
        └── SKILL.md
```

## Limites connues

- Lors des essais, `get_tasks` renvoyait uniquement le nom et le statut des tâches. Les échéances, les responsables et les dépendances doivent être fournis par l'utilisateur.
- Sans échéances, le plugin ne peut pas dire si un projet est en retard.
- Les notes de probabilité et d'impact de `project-risk-analyzer` sont des estimations.
- Relisez les recommandations avant de prendre une décision.

## Sécurité

Ce plugin contient uniquement des instructions et de la documentation : aucun script, mot de passe, clé d'accès ni adresse de serveur.
