"""Locks that used to live only in prose.

The install floor is Python 3.10 and Node 20. Startup text must not tell a
person to install a higher minimum, and it must not grow its own version gate.
Frontend overrides stay pinned. Nothing in the tree should instruct
`npm audit fix --force`.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
START_GATE_MARKERS = (
    "MIN_PYTHON",
    "MIN_NODE",
    "version_ge",
    "MinPython",
    "MinNode",
    "Test-VersionAtLeast",
)
RAISED_FLOOR = ("3.11", "Node.js 22", "Node 22")


def _tracked_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_start_scripts_do_not_raise_or_restate_a_higher_floor():
    install_sh = _tracked_text(ROOT / "scripts" / "install.sh")
    install_ps1 = _tracked_text(ROOT / "scripts" / "install.ps1")
    start_sh = _tracked_text(ROOT / "scripts" / "start.sh")
    start_ps1 = _tracked_text(ROOT / "scripts" / "start.ps1")
    assert 'MIN_PYTHON="3.10.0"' in install_sh and 'MIN_NODE="20.0.0"' in install_sh
    assert '$MinPython = [version]"3.10.0"' in install_ps1
    assert '$MinNode = [version]"20.0.0"' in install_ps1
    for label, text in (("start.sh", start_sh), ("start.ps1", start_ps1)):
        for marker in START_GATE_MARKERS:
            assert marker not in text, f"{label} gained {marker}"
    for label, text in (
        ("install.sh", install_sh),
        ("install.ps1", install_ps1),
        ("start.sh", start_sh),
        ("start.ps1", start_ps1),
    ):
        for phrase in RAISED_FLOOR:
            assert phrase not in text, f"{label} still says {phrase}"


def test_markdown_does_not_restate_a_higher_install_floor_or_force_audit():
    offenders = []
    for path in ROOT.rglob("*.md"):
        if any(part in {".git", "node_modules", ".venv"} for part in path.parts):
            continue
        text = _tracked_text(path)
        for phrase in (*RAISED_FLOOR, "audit fix --force"):
            if phrase in text:
                offenders.append(f"{path.relative_to(ROOT)}: {phrase}")
    assert offenders == []


def test_frontend_keeps_next_15_and_the_override_pins():
    package = json.loads(_tracked_text(ROOT / "frontend" / "package.json"))
    spec = str(package["dependencies"]["next"]).lstrip("^~")
    assert spec.split(".", 1)[0] == "15"
    assert package["overrides"]["postcss"] == "8.5.33"
    assert package["overrides"]["sharp"] == "0.35.5"


def test_scripts_and_workflows_do_not_invoke_audit_fix_force():
    roots = [ROOT / "scripts", ROOT / ".github"]
    offenders = []
    for root in roots:
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if "audit fix --force" in text:
                offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []
