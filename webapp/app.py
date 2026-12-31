"""SkillForge AI v2: uses the original storage.py and bridge.py unchanged."""
from html import escape
from pathlib import Path
import json
import time

import streamlit as st
from storage import (
    init_db, create_generation, list_generations, get_generation, save_result
)
from ui_helpers import (
    valid_name, build_prompt, build_mcp_prompt, parse_report,
    report_source, verify_upload
)

try:
    from bridge import issue_access_code
    BRIDGE_AVAILABLE = True
except ImportError:
    BRIDGE_AVAILABLE = False

st.set_page_config(
    page_title="SkillForge AI | Studio", page_icon="⚡",
    layout="wide", initial_sidebar_state="expanded"
)
css = Path(__file__).with_name("styles.css")
if css.is_file():
    st.markdown("<style>" + css.read_text(encoding="utf-8") + "</style>",
                unsafe_allow_html=True)
init_db()

PAGES = (
    "Tableau de bord", "Studio de génération", "Bibliothèque",
    "Centre de validation", "Architecture"
)
MODULES = [
    ("Requirement Analyzer", "Transformer le besoin en exigences"),
    ("Connector Recommender", "Identifier les services nécessaires"),
    ("Skill Generator", "Créer les instructions SKILL.md"),
    ("Skill Validator", "Contrôler la structure et la cohérence"),
    ("Plugin Generator", "Assembler le package installable")
]
STAGE_KEYS = [
    ("requirement_analysis", "requirements", "requirement_analyzer"),
    ("connector_recommendation", "recommendations", "connector_recommender"),
    ("skill_generation", "skills", "skill_generator"),
    ("skill_validation", "validation", "skill_validator"),
    ("plugin_generation", "packaging", "plugin_generator")
]


def safe(value):
    return escape(str(value if value is not None else ""), quote=True)


def html(value):
    st.markdown(value, unsafe_allow_html=True)


def heading(title, subtitle):
    html(f'<div class="sf-heading"><h1>{safe(title)}</h1><p>{safe(subtitle)}</p></div>')


def status_label(job):
    return "Disponible" if job["status"] == "imported" else (
        "En attente" if job["status"] == "pending" else str(job["status"])
    )


def badge(label, kind=""):
    return f'<span class="sf-badge {kind}">{safe(label)}</span>'


def go(page, generation_id=None):
    st.session_state["page"] = page
    if generation_id is not None:
        for key in ("studio_job", "library_job", "validation_job"):
            st.session_state[key] = generation_id


def pick_job(jobs, widget_key, label="Choisir une génération"):
    ids = [j["id"] for j in jobs]
    names = {j["id"]: f'#{j["id"]} · {j["name"]}' for j in jobs}
    if not ids:
        return None
    if st.session_state.get(widget_key) not in ids:
        st.session_state[widget_key] = ids[0]
    return st.selectbox(label, ids, format_func=names.get, key=widget_key)


def kpi(label, value, subtitle, kind=""):
    html(f'<div class="sf-kpi {kind}"><label>{safe(label)}</label>'
         f'<strong>{safe(value)}</strong><small>{safe(subtitle)}</small></div>')


def job_line(job):
    kind = "ok" if job["status"] == "imported" else "wait"
    html(f'<div class="sf-job"><div class="sf-jobid"><strong>{safe(job["name"])}</strong>'
         f'<small>#{safe(job["id"])} · {safe(str(job["created_at"]).replace("T", " "))}</small>'
         f'</div>{badge(status_label(job), kind)}</div>')


def show_modules(report=None):
    raw = (report or {}).get("stages", {})
    stages = raw if isinstance(raw, dict) else {}
    show_status = report is not None
    for i, (title, description) in enumerate(MODULES):
        status = next((stages[k] for k in STAGE_KEYS[i] if k in stages), None)
        if isinstance(status, dict):
            status = status.get("status")
        if show_status:
            known = str(status or "").lower()
            if known in ("completed", "success", "pass", "done", "terminé", "terminée"):
                flag = badge("Terminé (rapport)", "ok")
            elif known in ("failed", "fail", "blocked", "needs_revision"):
                flag = badge(str(status), "fail")
            else:
                flag = badge(str(status) if status else "Non renseigné")
        else:
            flag = ""
        html(f'<div class="sf-stage"><span class="mark">{i+1:02}</span>'
             f'<div class="desc"><strong>{safe(title)}</strong>'
             f'<small>{safe(description)}</small></div>{flag}</div>')


def skill_names(report):
    values = report.get("generated_skills", [])
    if not isinstance(values, list):
        return []
    return [str(v.get("name", v.get("skill_name", ""))) if isinstance(v, dict)
            else str(v) for v in values]


def show_downloads(job):
    if job.get("plugin"):
        st.download_button(
            "Télécharger le Plugin ZIP", job["plugin"],
            file_name=job["name"] + ".zip", mime="application/zip",
            type="primary", use_container_width=True, key=f'zip-{job["id"]}'
        )
    if job.get("report"):
        st.download_button(
            "Télécharger le rapport JSON", job["report"],
            file_name=f'generation-report-{job["id"]}.json',
            mime="application/json", use_container_width=True,
            key=f'json-{job["id"]}'
        )


def show_manual(job):
    with st.expander("Mode manuel de secours"):
        st.caption("Si la liaison MCP ne peut pas être utilisée, copiez le prompt dans Claude et importez ses deux fichiers.")
        st.code(job["prompt"], language="text")
        plugin = st.file_uploader("Plugin ZIP", type=["zip"], key=f'manual-zip-{job["id"]}')
        report = st.file_uploader("Rapport JSON", type=["json"], key=f'manual-json-{job["id"]}')
        if st.button("Vérifier et enregistrer les fichiers", key=f'manual-save-{job["id"]}'):
            if not plugin or not report:
                st.error("Joignez les deux fichiers.")
            else:
                try:
                    data = plugin.getvalue()
                    checked_report = verify_upload(data, report.getvalue(), job["name"])
                    save_result(job["id"], data, json.dumps(checked_report, ensure_ascii=False))
                    st.session_state.pop(f'access-{job["id"]}', None)
                    st.rerun()
                except Exception as error:
                    st.error(f"Import refusé : {error}")


def show_pending(job):
    st.subheader("Lier la demande à Claude")
    st.caption(f'Demande #{job["id"]} · {job["name"]}')
    if not BRIDGE_AVAILABLE:
        st.warning("bridge.py ou issue_access_code est introuvable. Le mode manuel reste disponible.")
    else:
        token_key = f'access-{job["id"]}'
        if st.button("Créer un code de liaison MCP", type="primary", key=f'issue-{job["id"]}'):
            try:
                code = issue_access_code(job["id"])
                st.session_state[token_key] = (code, time.time() + 1800)
            except ValueError as error:
                st.error(str(error))
            except Exception as error:
                st.error(f"Erreur de liaison : {type(error).__name__}")
        issued = st.session_state.get(token_key)
        if issued and time.time() < issued[1]:
            st.success("Code de liaison généré. Copiez l'instruction dans Claude.")
            st.code(build_mcp_prompt(job, issued[0]), language="text")
            st.caption("Valable environ 30 minutes (le serveur reste la référence). Ne partagez pas le code ou l'URL privée.")
        elif issued:
            st.warning("Code expiré : générez-en un nouveau.")
    cols = st.columns(2)
    cols[0].link_button("Ouvrir Claude", "https://claude.ai", use_container_width=True)
    cols[1].button("Actualiser le résultat", key=f'refresh-{job["id"]}',
                   use_container_width=True)
    html('<div class="sf-note">Claude lit la demande via MCP, puis transmet les Skills au serveur. Le ZIP est construit et enregistré dans SQLite. L’ouverture de Claude reste manuelle.</div>')
    show_manual(job)


# Navigation and common refresh
with st.sidebar:
    html('<div class="sf-brand"><div class="sf-logo">⬡</div>'
         '<div><strong>SkillForge AI</strong><small>Studio de création</small></div></div>')
    if "page" not in st.session_state:
        st.session_state["page"] = PAGES[0]
    page = st.radio("Navigation", PAGES, key="page", label_visibility="collapsed")
    st.divider()
    st.caption("ENVIRONNEMENT")
    html(badge("Local · SQLite", "ok"))
    st.caption("Claude Web / MCP")
    st.caption("Le Connector doit rester actif dans Claude. Son état réseau n’est pas mesuré ici.")
    st.button("↻ Actualiser", use_container_width=True)
    st.divider()
    st.caption("SkillForge AI · Version 2.0")

jobs = list_generations()
ready = [j for j in jobs if j["status"] == "imported"]
pending = [j for j in jobs if j["status"] == "pending"]

if page == PAGES[0]:
    heading("Tableau de bord", "Gérez vos assistants, de l’idée au Plugin installable.")
    html('<div class="sf-hero"><div class="sf-eyebrow">Studio de génération</div>'
         '<h2>Concevez vos propres compétences IA.</h2>'
         '<p>Décrivez un besoin, faites intervenir l’orchestrateur Claude via MCP, '
         'puis retrouvez le package et son rapport dans votre espace de travail.</p></div>')
    st.button("＋ Nouvelle génération", type="primary",
              on_click=go, args=(PAGES[1],))
    a, b, c = st.columns(3)
    with a:
        kpi("Demandes enregistrées", len(jobs), "Historique SQLite")
    with b:
        kpi("Packages disponibles", len(ready), "Archivés et téléchargeables", "ready")
    with c:
        kpi("Demandes en attente", len(pending), "Résultat pas encore reçu", "pending")
    left, right = st.columns([1.08, 1])
    with left:
        with st.container(border=True):
            st.subheader("État des générations")
            total = len(jobs)
            if total:
                p = 100 * len(ready) / total
                q = 100 * len(pending) / total
                html(f'<div class="sf-bar"><div class="ok" style="width:{p:.4f}%"></div>'
                     f'<div class="wait" style="width:{q:.4f}%"></div></div>'
                     f'<div class="sf-barlegend"><span>● Disponibles : {len(ready)}</span>'
                     f'<span>● En attente : {len(pending)}</span></div>')
            else:
                st.caption("Enregistrez une première demande pour afficher les statistiques.")
            st.divider()
            st.subheader("Activité récente")
            if jobs:
                for job in jobs[:5]:
                    job_line(job)
                st.button("Voir la bibliothèque", on_click=go, args=(PAGES[2],))
            else:
                st.caption("Aucune génération pour le moment.")
    with right:
        with st.container(border=True):
            st.subheader("Pipeline SkillForge")
            show_modules()
            st.caption("Orchestration dans Claude · Packaging sur le serveur Python")

elif page == PAGES[1]:
    heading("Studio de génération", "Créez une demande et transmettez-la à votre orchestrateur.")
    left, right = st.columns([1.65, 1])
    with left:
        with st.container(border=True):
            st.subheader("Nouvelle demande")
            with st.form("new_job", clear_on_submit=False):
                name = st.text_input("Identifiant du Plugin",
                                     placeholder="skillforge-project-monitor",
                                     max_chars=64)
                requirement = st.text_area(
                    "Besoin utilisateur", height=170, max_chars=12000,
                    placeholder="Je veux un assistant qui récupère les tâches de mon projet, calcule l’avancement et identifie les risques…"
                )
                st.caption("Précisez le résultat attendu, les entrées, les contraintes et les services nécessaires. N’incluez aucun secret.")
                submitted = st.form_submit_button("Préparer la génération", type="primary",
                                                  use_container_width=True)
            if submitted:
                name = name.strip()
                requirement = requirement.strip()
                if not valid_name(name):
                    st.error("Utilisez 1 à 64 caractères : minuscules, chiffres et tirets simples.")
                elif not requirement:
                    st.error("Décrivez votre besoin.")
                else:
                    new_id = create_generation(name, requirement,
                                               build_prompt(name, requirement))
                    st.session_state["studio_job"] = new_id
                    st.rerun()
    with right:
        with st.container(border=True):
            st.subheader("Workflow")
            show_modules()
        st.caption("La progression réelle est consultable après réception du rapport.")
    st.divider()
    pending = [j for j in list_generations() if j["status"] == "pending"]
    if pending:
        with st.container(border=True):
            generation_id = pick_job(pending, "studio_job", "Demandes en attente")
            job = get_generation(generation_id)
            st.text(job["requirement"])
            show_pending(job)
    else:
        st.info("Aucune demande en attente. Consultez la bibliothèque pour récupérer vos résultats.")
        st.button("Ouvrir la bibliothèque", on_click=go, args=(PAGES[2],))

elif page == PAGES[2]:
    heading("Bibliothèque de Plugins", "Recherchez vos générations et téléchargez leurs résultats.")
    left, right = st.columns([2, 1])
    search = left.text_input("Rechercher", placeholder="Nom ou numéro de génération")
    filters = right.selectbox("Statut", ["Tous", "Disponibles", "En attente"])
    matched = [
        g for g in jobs
        if (search.strip().lower() in str(g["name"]).lower()
            or search.strip() in str(g["id"]))
        and (filters == "Tous"
             or (filters == "Disponibles" and g["status"] == "imported")
             or (filters == "En attente" and g["status"] == "pending"))
    ]
    st.caption(f"{len(matched)} résultat(s)")
    if not matched:
        st.info("Aucune génération ne correspond à cette recherche.")
    else:
        selected = pick_job(matched, "library_job")
        tiles = st.columns(3)
        for i, obj in enumerate(matched[:6]):
            with tiles[i % 3]:
                with st.container(border=True):
                    html(f'<div class="sf-cardtop"><div class="symbol">⬡</div>'
                         f'<div><h3>{safe(obj["name"])}</h3><small>Génération #{safe(obj["id"])}</small></div></div>')
                    html(badge(status_label(obj), "ok" if obj["status"] == "imported" else "wait"))
                    st.caption(str(obj["created_at"]).replace("T", " "))
                    # Update the selectbox in a callback, before the next render.
                    st.button("Consulter", key=f'open-{obj["id"]}', on_click=go,
                              args=(PAGES[2], obj["id"]), use_container_width=True)
        if len(matched) > 6:
            st.caption("Les six derniers résultats sont affichés en cartes. Le sélecteur donne accès à tous.")
        st.divider()
        job = get_generation(selected)
        with st.container(border=True):
            st.subheader(job["name"])
            st.caption(f'Génération #{job["id"]} · {status_label(job)}')
            st.text(job["requirement"])
            if job["status"] == "imported":
                report = parse_report(job.get("report"))
                st.caption(f"Transport : {report_source(report)}")
                names = skill_names(report)
                if not names:
                    check = report.get("ui_import_check", {})
                    names = check.get("skills_found", []) if isinstance(check, dict) else []
                if names:
                    st.write("Skills incluses :", ", ".join(map(str, names)))
                a, b = st.columns([1, 1])
                with a:
                    show_downloads(job)
                with b:
                    st.button("Consulter la validation", on_click=go, args=(PAGES[3], job["id"]),
                              use_container_width=True)
                    st.link_button("Installer dans Claude", "https://claude.ai/plugins",
                                   use_container_width=True)
                st.caption("L’installation et les tests fonctionnels ne sont pas automatiques.")
                with st.expander("Rapport de génération"):
                    if report:
                        st.json(report)
                    else:
                        st.warning("Rapport absent ou illisible.")
            else:
                st.warning("Aucun package enregistré pour cette demande.")
                st.button("Reprendre dans le Studio", type="primary", on_click=go,
                          args=(PAGES[1], job["id"]))

elif page == PAGES[3]:
    heading("Centre de validation", "Consultez les contrôles reçus et les limites de la validation.")
    if not ready:
        st.info("Aucune génération enregistrée. Les contrôles apparaîtront après réception d’un package.")
    else:
        selected = pick_job(ready, "validation_job")
        job = get_generation(selected)
        report = parse_report(job.get("report"))
        if not report:
            st.warning("Rapport absent ou illisible pour cette génération.")
        else:
            local = report.get("local_validation", {})
            local = local if isinstance(local, dict) else {}
            passed = sum(isinstance(v, dict) and v.get("structural_status") == "pass"
                         for v in local.values())
            cols = st.columns(3)
            with cols[0]:
                kpi("Contrôles Python déclarés", len(local), "Dans le rapport serveur")
            with cols[1]:
                kpi("Structures conformes", passed, "Selon local_validation", "ready")
            with cols[2]:
                kpi("Échecs / autres états", len(local) - passed, "Contrôles déclarés", "pending")
            st.caption("Ces valeurs proviennent du rapport enregistré. Cette page ne réexécute pas le validateur.")
            l, r = st.columns(2)
            with l:
                with st.container(border=True):
                    st.subheader("Étapes de génération")
                    show_modules(report)
            with r:
                with st.container(border=True):
                    st.subheader("Validation des Skills")
                    if local:
                        for name, detail in local.items():
                            status = detail.get("structural_status", "non renseigné") if isinstance(detail, dict) else "non renseigné"
                            html(f'<div class="sf-job"><strong>{safe(name)}</strong>'
                                 f'{badge(status, "ok" if status == "pass" else "fail")}</div>')
                            if isinstance(detail, dict):
                                for error in (detail.get("errors") or []):
                                    st.error(str(error))
                                for warning in (detail.get("warnings") or []):
                                    st.warning(str(warning))
                    elif report.get("ui_import_check"):
                        st.info("Import manuel : contrôle de l’enveloppe ZIP uniquement.")
                    else:
                        st.info("Aucun contrôle Python local renseigné.")
                    st.write("Statut final déclaré :", report.get("final_status", "Non renseigné"))
                    st.write("Test fonctionnel déclaré :", report.get("functional_test_status", "Non renseigné"))
                    st.caption("Un ZIP structurellement conforme ne prouve pas que la Skill fonctionne en conditions réelles.")
            with st.expander("Rapport JSON complet", expanded=False):
                st.json(report)
            show_downloads(job)

elif page == PAGES[4]:
    heading("Architecture", "Le rôle de chaque composant dans la chaîne de génération.")
    with st.container(border=True):
        html('''<div class="sf-arch">
          <div class="sf-node accent"><b>Interface Streamlit</b><small>Saisie du besoin et historique · 8501</small></div>
          <div class="sf-node"><b>SQLite</b><small>Demandes, rapports et packages</small></div>
          <div class="sf-node"><b>Serveur Python MCP</b><small>Transport et validation · 8000</small></div>
          </div><div class="sf-flow">↑ &nbsp; Demande et résultat via ngrok HTTPS &nbsp; ↓</div>
          <div class="sf-node accent"><b>Claude Web · SkillForge Orchestrator</b><small>Le raisonnement, avec les modules embarqués</small></div>''')
        show_modules()
        html('<div class="sf-flow">↓ &nbsp; Résultat via submit_generation_result</div>'
             '<div class="sf-arch"><div class="sf-node"><b>Validateur Python</b><small>Vérification de SKILL.md</small></div>'
             '<div class="sf-node"><b>Plugin ZIP</b><small>Manifeste et Skills</small></div>'
             '<div class="sf-node accent"><b>Bibliothèque</b><small>Rapport et téléchargement</small></div></div>')
    st.subheader("Outils du Connector")
    st.table([
        {"Outil": "get_tasks", "Rôle": "Lire les tâches de démonstration"},
        {"Outil": "get_generation_request", "Rôle": "Récupérer une demande autorisée"},
        {"Outil": "submit_generation_result", "Rôle": "Valider, assembler et stocker le résultat"}
    ])
    st.info("Application locale. Lancez Claude manuellement et ne publiez pas Streamlit, les codes d’accès, policy.yml ou la base de données sur Internet.")
