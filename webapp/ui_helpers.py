"""Pure helpers for the SkillForge Streamlit UI. No network calls."""
from io import BytesIO
import json
import re
import stat
import zipfile


def valid_name(name):
    return (
        isinstance(name, str)
        and 1 <= len(name) <= 64
        and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) is not None
    )


def build_prompt(name, requirement):
    return f"""Utilise /skillforge-orchestrator.
Nom du Plugin : {name}
Besoin utilisateur :
{requirement}

Execute les etapes Requirement Analyzer, Connector Recommender,
Skill Generator, Skill Validator et Plugin Generator.
Verifie les dependances, corrige les erreurs si necessaire,
sans inventer de donnees ou d'outils.
Fournis le ZIP et generation-report.json avec project_name = "{name}".
Ne declare pas de test non execute comme reussi.
"""


def build_mcp_prompt(job, code):
    return f"""Utilise le Connector SkillForge Project Manager.
Appelle get_generation_request avec :
- generation_id : {job["id"]}
- access_code : {code}

Utilise ensuite /skillforge-orchestrator pour traiter la demande recuperee.
Ne change pas le nom du Plugin. Genere des Skills autonomes composees
uniquement de SKILL.md, sans scripts ni ressources supplementaires.
Valide les Skills et corrige les erreurs.

Si elles passent la validation sans blocage, appelle submit_generation_result :
- generation_id et access_code : les valeurs ci-dessus
- description : description du Plugin (500 caracteres maximum)
- skills_json : chaine JSON representant un tableau d'objets
  avec name et content (le SKILL.md complet)
- report_json : chaine JSON du rapport intermediaire avec
  project_name = "{job["name"]}" et final_status = "ready_for_packaging"
- required_connectors : noms exacts des Connectors necessaires
  au Plugin genere, ou [] si aucun.

Le Connector SkillForge Project Manager sert aussi de transport vers
l'application web. Appelle les DEUX outils MCP meme si le Plugin cree
n'a besoin d'aucun Connector externe.
Delegue la fabrication du ZIP au serveur MCP. N'annonce pas la reussite
avant la reponse de submit_generation_result. N'inclus aucun code d'acces,
secret ou identifiant prive dans les Skills ou le rapport.
Si une etape est bloquee, explique la cause sans fabriquer de rapport positif.
"""


def parse_report(raw):
    try:
        value = json.loads(raw or "{}")
        return value if isinstance(value, dict) else {}
    except (TypeError, ValueError):
        return {}


def report_source(report):
    if report.get("ui_import_check"):
        return "Import manuel"
    if report.get("transport") == "MCP":
        return "MCP (rapport)"
    return "Non renseigné"


def verify_upload(plugin, report_bytes, expected_name):
    """Check the envelope only. Do not execute or extract incoming scripts."""
    if not valid_name(expected_name):
        raise ValueError("Identifiant de Plugin invalide.")
    if not plugin or len(plugin) > 10_000_000:
        raise ValueError("ZIP vide ou supérieur à 10 Mo.")
    if not report_bytes or len(report_bytes) > 1_000_000:
        raise ValueError("Rapport vide ou supérieur à 1 Mo.")
    report = json.loads(report_bytes)
    if not isinstance(report, dict):
        raise ValueError("Le rapport doit être un objet JSON.")
    if report.get("project_name") != expected_name:
        raise ValueError("Le rapport ne correspond pas à cette demande.")
    if report.get("final_status") != "ready_for_functional_test":
        raise ValueError("Le rapport n'indique pas un package prêt pour les tests.")
    with zipfile.ZipFile(BytesIO(plugin)) as archive:
        entries = archive.infolist()
        if len(entries) > 1000 or sum(i.file_size for i in entries) > 30_000_000:
            raise ValueError("Taille décompressée ou nombre de fichiers excessif.")
        paths = []
        files = []
        for item in entries:
            name = item.filename.rstrip("/") if item.is_dir() else item.filename
            if ("\\" in name or ":" in name
                or any(p in ("", ".", "..") for p in name.split("/"))):
                raise ValueError("Chemin ZIP non conforme.")
            if stat.S_ISLNK(item.external_attr >> 16):
                raise ValueError("Lien symbolique interdit dans le ZIP.")
            paths.append(name.casefold())
            if not item.is_dir():
                files.append(name)
        if len(paths) != len(set(paths)):
            raise ValueError("Entrées ZIP dupliquées.")
        options = [".claude-plugin/plugin.json",
                   expected_name + "/.claude-plugin/plugin.json"]
        manifests = [p for p in options if p in files]
        if len(manifests) != 1:
            raise ValueError("Manifeste absent ou ambigu.")
        manifest_path = manifests[0]
        prefix = manifest_path.removesuffix(".claude-plugin/plugin.json")
        if prefix and not all(path.startswith(prefix) for path in files):
            raise ValueError("Le ZIP doit contenir un seul dossier de Plugin.")
        manifest = json.loads(archive.read(manifest_path))
        if not isinstance(manifest, dict) or manifest.get("name") != expected_name:
            raise ValueError("Le manifeste ne correspond pas au nom du Plugin.")
        pattern = re.compile(re.escape(prefix) + r"skills/([a-z0-9]+(?:-[a-z0-9]+)*)/SKILL\.md")
        skills = []
        for path in files:
            match = pattern.fullmatch(path)
            if match:
                if not archive.read(path).decode("utf-8-sig").strip():
                    raise ValueError("Un fichier SKILL.md est vide.")
                skills.append(match.group(1))
        if not skills:
            raise ValueError("Aucune Skill trouvée à l'emplacement attendu.")
        if archive.testzip() is not None:
            raise ValueError("Archive ZIP endommagée.")
    # Do not turn the provided report into evidence of a new semantic test.
    report["ui_import_check"] = {
        "archive_integrity": "pass", "manifest_name": "pass",
        "skills_found": skills,
        "scope": "Contrôle de l'enveloppe ZIP uniquement"
    }
    return report
