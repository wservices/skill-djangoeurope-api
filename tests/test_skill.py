"""Offline format + helper checks for the djangoeurope-api skill."""
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "djangoeurope-api" / "SKILL.md"
DE_SH = ROOT / "skills" / "djangoeurope-api" / "scripts" / "de.sh"
FIELDS = ROOT / "skills" / "djangoeurope-api" / "references" / "fields.md"

SECTIONS = [
    "## When to Use",
    "## Prerequisites",
    "## How to Run",
    "## Quick Reference",
    "## Procedure",
    "## Pitfalls",
    "## Verification",
]


def _frontmatter():
    text = SKILL.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    assert m, "missing YAML frontmatter"
    return yaml.safe_load(m.group(1)), text


def test_files_exist():
    assert SKILL.is_file()
    assert DE_SH.is_file()
    assert FIELDS.is_file()


def test_frontmatter_valid():
    fm, _ = _frontmatter()
    assert fm["name"] == "djangoeurope-api"
    desc = fm["description"]
    assert desc.endswith("."), "description must end with a period"
    assert len(desc) <= 60, f"description {len(desc)} > 60 chars"
    assert re.fullmatch(r"\d+\.\d+\.\d+", str(fm["version"]))
    assert set(fm["platforms"]) <= {"linux", "macos", "windows"}
    assert "curl" in fm["prerequisites"]["commands"]
    assert "jq" in fm["prerequisites"]["commands"]


def test_sections_in_order():
    _, text = _frontmatter()
    idx = [text.find(h) for h in SECTIONS]
    assert all(i != -1 for i in idx), f"missing section(s): {[h for h,i in zip(SECTIONS,idx) if i==-1]}"
    assert idx == sorted(idx), "sections out of order"


def test_mentions_core_endpoints():
    text = SKILL.read_text(encoding="utf-8")
    for res in ("domain/", "domainrecord/", "website/", "websitelocation/",
                "mailuser/", "mailforwarding/"):
        assert res in text, f"missing endpoint {res}"


def test_de_sh_is_valid_bash():
    r = subprocess.run(["bash", "-n", str(DE_SH)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_de_sh_requires_token(tmp_path):
    # with no token available it must exit non-zero and print guidance (no network).
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "DE_TOKEN": "", "DE_TOKEN_FILE": str(tmp_path / "nope")}
    r = subprocess.run(["bash", str(DE_SH), "domain/"], capture_output=True, text=True, env=env)
    assert r.returncode != 0
    assert "DE_TOKEN" in r.stderr
