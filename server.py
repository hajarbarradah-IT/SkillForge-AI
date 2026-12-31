import os
import re
from pathlib import Path

from mcp.server import MCPServer
from webapp.bridge import read_request, submit_result


# Initialisation du serveur MCP

mcp = MCPServer("SkillForge-Project")


# Outil 1 : recuperer les taches du projet

@mcp.tool()
def get_tasks() -> list[dict]:
    """Retrieve project tasks and their status."""

    return [
        {
            "task": "Backend",
            "status": "Done"
        },
        {
            "task": "Frontend",
            "status": "In Progress"
        },
        {
            "task": "Testing",
            "status": "Pending"
        }
    ]


# Outil 2 : recuperer une demande depuis Streamlit

@mcp.tool()
def get_generation_request(
    generation_id: int,
    access_code: str
) -> dict:
    """Retrieve one authorized SkillForge generation request."""

    try:
        return read_request(
            generation_id,
            access_code
        )

    except ValueError as error:
        return {
            "status": "error",
            "message": str(error)
        }

    except Exception as error:
        print("Erreur interne :", type(error).__name__)

        return {
            "status": "error",
            "message": "Erreur interne du serveur"
        }


# Outil 3 : enregistrer un Plugin genere par Claude

@mcp.tool()
def submit_generation_result(
    generation_id: int,
    access_code: str,
    description: str,
    skills_json: str,
    report_json: str,
    required_connectors: list[str]
) -> dict:
    """Validate generated Skills, build a plugin ZIP and save it."""

    try:
        return submit_result(
            generation_id,
            access_code,
            description,
            skills_json,
            report_json,
            required_connectors
        )

    except ValueError as error:
        return {
            "status": "error",
            "message": str(error)
        }

    except Exception as error:
        print("Erreur interne :", type(error).__name__)

        return {
            "status": "error",
            "message": "Erreur interne du serveur"
        }


# Demarrage du serveur MCP

if __name__ == "__main__":

    policy_file = Path(__file__).parent / "policy.yml"

    if not policy_file.exists():
        raise SystemExit("Erreur : policy.yml introuvable")

    policy = policy_file.read_text(encoding="utf-8-sig")

    paths = set(re.findall(
        r"/s/[A-Za-z0-9_-]+/mcp",
        policy
    ))

    if len(paths) != 1:
        raise SystemExit(
            "Erreur : chemin MCP absent ou ambigu dans policy.yml"
        )

    mcp_path = paths.pop()

    print("Chemin MCP detecte automatiquement")
    print("Demarrage de SkillForge MCP Server...")

    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8000,
        streamable_http_path=mcp_path
    )