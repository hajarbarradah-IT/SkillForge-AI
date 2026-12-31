# SkillForge AI — Interface web v2.0

Mise à jour de l'interface Streamlit de votre projet existant. Ce n'est pas un projet autonome : elle réutilise vos fichiers `storage.py`, `bridge.py`, `server.py`, votre catalogue de Connectors et votre base SQLite.

## Installation Windows / PowerShell

1. Arrêter uniquement Streamlit (Ctrl+C dans son terminal). Garder le serveur MCP et ngrok actifs.
2. À la racine de SkillForge-AI, faire une copie de sécurité :
   `Copy-Item .\webapp\app.py .\webapp\app.v1.py`
   Si un fichier `.streamlit/config.toml` existe, le sauvegarder aussi.
3. Extraire cette archive, puis copier les trois fichiers dans votre dossier existant :
   - webapp/app.py (remplace l'ancienne interface)
   - webapp/ui_helpers.py (nouveau)
   - webapp/styles.css (nouveau)
4. Copier .streamlit/config.toml à la racine du projet (créer le dossier .streamlit si nécessaire).
5. Ne pas remplacer ni effacer webapp/skillforge.db, webapp/storage.py, webapp/bridge.py, server.py ou policy.yml. La mise à jour ne modifie pas le schéma de données.
6. Depuis la racine du projet, lancer :
   ` .\.venv\Scripts\python.exe -m streamlit run .\webapp\app.py --server.address 127.0.0.1 --server.port 8501 `
7. Ouvrir http://127.0.0.1:8501. Si nécessaire : ` .\.venv\Scripts\python.exe -m pip install --upgrade streamlit `.
8. En cas de problème, arrêter Streamlit et restaurer votre sauvegarde app.v1.py (et votre ancien thème si nécessaire).

## Les cinq pages

- Tableau de bord : statistiques calculées à partir de SQLite, état réel des demandes, activité récente.
- Studio de génération : enregistrement de la demande, reprise d'une demande en attente, génération d'un code de liaison MCP, prompt à copier dans Claude, mode manuel de secours.
- Bibliothèque : recherche, filtres, détails, consultation du rapport, téléchargement du ZIP.
- Centre de validation : contrôles consignés dans les rapports, étapes déclarées, limites des tests.
- Architecture : explication des composants et outils MCP.

## Tests après installation

- Vos générations déjà enregistrées sont visibles.
- Créer une nouvelle demande avec un nom valide et une description.
- Créer un code MCP, copier l'instruction dans Claude Pro, puis vérifier le succès de submit_generation_result.
- Actualiser la bibliothèque : le ZIP et le rapport doivent apparaître.
- Télécharger le ZIP et tester son installation et les Skills dans Claude.
- Ne pas réutiliser un code consommé ni partager les codes, URL privées ou policy.yml.

## Limites et validation

Les cinq pages, la création d'une demande SQLite, les boutons de navigation, la préparation du prompt de liaison, ainsi que les contrôles d'enveloppe ZIP ont été testés avec Streamlit 1.69.0 et des composants de test reprenant les signatures du projet. Aucun appel vers votre compte Claude ou votre tunnel ngrok n'a été réalisé. Le rendu graphique n'a pas pu être contrôlé dans un navigateur de test dans l'environnement de préparation. Vérifier visuellement les pages sur votre ordinateur.

La V2 est une mise à jour locale, pas un service public. Elle ouvre Claude mais ne le déclenche pas toute seule. La page Validation présente les contrôles consignés, sans les réexécuter. Les tests fonctionnels doivent être faits après installation. Les imports manuels vérifient l'enveloppe du ZIP uniquement, pas le comportement ou la sûreté complète de son contenu.
