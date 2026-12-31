import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time
import zipfile

from io import BytesIO
from pathlib import Path

WEBAPP = Path(__file__).resolve().parent
ROOT = WEBAPP.parent
DB_PATH = WEBAPP / "skillforge.db"

VALIDATOR = (
    ROOT / "skill-validator"
    / "scripts" / "validate_skill.py"
)


def init_access_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS generation_access (
            generation_id INTEGER PRIMARY KEY,
            code_hash TEXT NOT NULL,
            expires_at INTEGER NOT NULL
        )
    """)


def hash_code(code):
    return hashlib.sha256(code.encode()).hexdigest()


def issue_access_code(generation_id):

    code = secrets.token_urlsafe(24)

    with sqlite3.connect(DB_PATH) as conn:
        init_access_table(conn)

        row = conn.execute("""
            SELECT status FROM generations WHERE id = ?
        """, (generation_id,)).fetchone()

        if not row or row[0] != "pending":
            raise ValueError("Generation indisponible")

        conn.execute("""
            INSERT OR REPLACE INTO generation_access
            VALUES (?, ?, ?)
        """, (
            generation_id,
            hash_code(code),
            int(time.time()) + 1800
        ))

    return code


def authorized_request(conn, generation_id, code):

    conn.row_factory = sqlite3.Row

    row = conn.execute("""
        SELECT g.id, g.name, g.requirement, g.status,
               a.code_hash, a.expires_at
        FROM generations g
        JOIN generation_access a
        ON g.id = a.generation_id
        WHERE g.id = ?
    """, (generation_id,)).fetchone()

    if (
        not row
        or row["status"] != "pending"
        or row["expires_at"] < time.time()
        or not hmac.compare_digest(
            row["code_hash"], hash_code(code)
        )
    ):
        raise ValueError("Demande inaccessible ou code expire")

    return dict(row)


def read_request(generation_id, code):

    with sqlite3.connect(DB_PATH) as conn:
        init_access_table(conn)

        generation = authorized_request(
            conn, generation_id, code
        )

    return {
        "generation_id": generation["id"],
        "plugin_name": generation["name"],
        "requirement": generation["requirement"],
        "status": "pending"
    }


def build_plugin(name, description, skills, connectors):

    results = {}
    contents = {}

    if not isinstance(skills, list) or not 1 <= len(skills) <= 5:
        raise ValueError("Entre 1 et 5 Skills sont requises")

    with tempfile.TemporaryDirectory() as temp:

        for skill in skills:

            skill_name = skill["name"]
            content = skill["content"]

            if not re.fullmatch(
                r"[a-z0-9]+(?:-[a-z0-9]+)*",
                skill_name
            ) or len(skill_name) > 64:
                raise ValueError("Nom de Skill invalide")

            if skill_name in contents:
                raise ValueError("Skill dupliquee")

            if not isinstance(content, str) or len(content) > 80000:
                raise ValueError("Contenu de Skill invalide")

            folder = Path(temp) / skill_name
            folder.mkdir()

            (folder / "SKILL.md").write_text(
                content, encoding="utf-8"
            )

            execution = subprocess.run(
                [
                    sys.executable,
                    str(VALIDATOR),
                    str(folder)
                ],
                capture_output=True,
                text=True,
                timeout=15
            )

            result = json.loads(execution.stdout)

            if (
                execution.returncode != 0
                or result.get("structural_status") != "pass"
            ):
                raise ValueError(
                    f"Validation echouee pour {skill_name}"
                )

            results[skill_name] = result
            contents[skill_name] = content

    manifest = {
        "name": name,
        "displayName": name.replace("-", " ").title(),
        "version": "1.0.0",
        "description": description,
        "author": {"name": "SkillForge AI"}
    }

    readme = (
        f"# {name}\n\n"
        f"{description}\n\n"
        "## Skills\n"
        + "\n".join(f"- {s}" for s in contents)
        + "\n\n## Connectors requis\n"
        + (
            "\n".join(f"- {c}" for c in connectors)
            if connectors else "Aucun"
        )
        + "\n\nConfigurez les Connectors dans Claude."
        + "\nImportez le plugin et effectuez les tests."
    )

    buffer = BytesIO()

    with zipfile.ZipFile(
        buffer, "w", zipfile.ZIP_DEFLATED
    ) as archive:

        archive.writestr(
            f"{name}/.claude-plugin/plugin.json",
            json.dumps(
                manifest,
                indent=2,
                ensure_ascii=False
            )
        )

        archive.writestr(
            f"{name}/README.md", readme
        )

        for skill_name, content in contents.items():
            archive.writestr(
                f"{name}/skills/{skill_name}/SKILL.md",
                content
            )

    plugin_bytes = buffer.getvalue()

    with zipfile.ZipFile(BytesIO(plugin_bytes)) as archive:
        if archive.testzip() is not None:
            raise ValueError("Archive ZIP invalide")

    return plugin_bytes, results


def submit_result(
    generation_id,
    code,
    description,
    skills_json,
    report_json,
    required_connectors
):

    with sqlite3.connect(DB_PATH) as conn:
        generation = authorized_request(
            conn, generation_id, code
        )

    if len(skills_json) > 500000 or len(report_json) > 100000:
        raise ValueError("Resultat trop volumineux")

    if not description.strip() or len(description) > 500:
        raise ValueError("Description invalide")

    if any(
        code in value
        for value in [
            description,
            skills_json,
            report_json,
            json.dumps(required_connectors)
        ]
    ):
        raise ValueError("Code prive detecte dans le resultat")

    skills = json.loads(skills_json)
    report = json.loads(report_json)

    name = generation["name"]

    if report.get("project_name") != name:
        raise ValueError("Projet incorrect")

    if report.get("final_status") != "ready_for_packaging":
        raise ValueError("Validation Claude insuffisante")

    catalog_path = (
        ROOT / "connector-recommender" / "connectors.json"
    )

    catalog = json.loads(
        catalog_path.read_text(encoding="utf-8-sig")
    )

    known_connectors = {
        item["name"] for item in catalog["connectors"]
    }

    if any(
        connector not in known_connectors
        for connector in required_connectors
    ):
        raise ValueError("Connector absent du catalogue")

    plugin_bytes, results = build_plugin(
        name,
        description,
        skills,
        required_connectors
    )

    report["local_validation"] = results
    report["generated_skills"] = list(results)
    report["plugin_filename"] = name + ".zip"
    report["transport"] = "MCP"
    report["functional_test_status"] = "not_run"
    report["final_status"] = "ready_for_functional_test"

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("BEGIN IMMEDIATE")

        authorized_request(
            conn, generation_id, code
        )

        conn.execute("""
            UPDATE generations
            SET plugin = ?, report = ?, status = ?
            WHERE id = ?
        """, (
            plugin_bytes,
            json.dumps(report, ensure_ascii=False),
            "imported",
            generation_id
        ))

        conn.execute("""
            DELETE FROM generation_access
            WHERE generation_id = ?
        """, (generation_id,))

    return {
        "status": "success",
        "generation_id": generation_id,
        "plugin_filename": name + ".zip",
        "skills": list(results),
        "message": "Plugin disponible dans SkillForge AI"
    }