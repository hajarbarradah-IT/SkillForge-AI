import sys
import json
import re
import zipfile
from pathlib import Path

try:
    import yaml
except ImportError:
    print(json.dumps({
        "structural_status": "not_run",
        "error": "PyYAML is not installed"
    }))
    sys.exit(2)


def read_skill(path):
    # Case 1: Skill folder
    if path.is_dir():
        return (
            path.name,
            (path / "SKILL.md").read_text(
                encoding="utf-8-sig"
            )
        )

    # Case 2: ZIP archive
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            files = [
                f.filename for f in archive.infolist()
                if not f.is_dir()
            ]

            # Verify archive paths
            for name in files:
                parts = name.split("/")
                if (
                    len(parts) < 2
                    or "\\" in name
                    or ":" in name
                    or any(p in ("", ".", "..") for p in parts)
                ):
                    raise ValueError("Invalid ZIP structure")

            roots = {f.split("/")[0] for f in files}

            if len(roots) != 1:
                raise ValueError(
                    "ZIP must contain one Skill folder"
                )

            if len(files) != len(set(files)):
                raise ValueError("Duplicate ZIP entries")

            folder = roots.pop()
            filename = folder + "/SKILL.md"

            if filename not in files:
                raise ValueError("SKILL.md is missing")

            if archive.getinfo(filename).file_size > 1000000:
                raise ValueError("SKILL.md is too large")

            content = archive.read(filename).decode(
                "utf-8-sig"
            )

            return folder, content

    raise ValueError("Provide a Skill folder or ZIP file")


def validate_skill(path):

    errors = []
    warnings = []
    checks = {}
    skill_name = None

    def check(label, condition, message):
        checks[label] = bool(condition)

        if not condition:
            errors.append(message)

    try:
        folder, content = read_skill(path)

        lines = content.splitlines()

        if not lines or lines[0] != "---":
            raise ValueError("Missing YAML frontmatter")

        try:
            end = lines.index("---", 1)
        except ValueError:
            raise ValueError("YAML frontmatter is not closed")

        metadata = yaml.safe_load(
            "\n".join(lines[1:end])
        )

        if not isinstance(metadata, dict):
            raise ValueError("Invalid YAML metadata")

        skill_name = metadata.get("name")
        description = metadata.get("description")
        body = "\n".join(lines[end + 1:])

        check(
            "name_format",
            isinstance(skill_name, str)
            and len(skill_name) <= 64
            and re.fullmatch(
                r"[a-z0-9]+(?:-[a-z0-9]+)*",
                skill_name
            ) is not None,
            "Invalid Skill name"
        )

        check(
            "folder_name",
            skill_name == folder,
            "Skill name must match folder name"
        )

        check(
            "description",
            isinstance(description, str)
            and 1 <= len(description.strip()) <= 1024,
            "Missing or invalid description"
        )

        check(
            "instructions",
            bool(body.strip()),
            "Skill instructions are missing"
        )

        if len(lines) > 500:
            warnings.append(
                "Consider shortening SKILL.md"
            )

    except (
        OSError,
        ValueError,
        zipfile.BadZipFile,
        yaml.YAMLError
    ) as error:
        errors.append(str(error))

    return {
        "skill_name": skill_name,
        "structural_status": "pass" if not errors else "fail",
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
        "functional_test_status": "not_run"
    }


if __name__ == "__main__":

    if len(sys.argv) != 2:
        print("Usage: python validate_skill.py <folder_or_zip>")
        sys.exit(2)

    result = validate_skill(Path(sys.argv[1]))

    print(json.dumps(result, indent=2))

    sys.exit(
        0 if result["structural_status"] == "pass" else 1
    )