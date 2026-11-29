"""Offline format + helper checks for the djangoeurope-api skill."""
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "djangoeurope-api" / "SKILL.md"
DE_SH = ROOT / "skills" / "djangoeurope-api" / "scripts" / "de.sh"
DE_WS = ROOT / "skills" / "djangoeurope-api" / "scripts" / "de-ws.py"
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
                "mailuser/", "mailforwarding/",
                "systemgroup/", "systemuser/", "sshkey/",
                "dbuser/", "db/"):
        assert res in text, f"missing endpoint {res}"


def test_documents_proxy_headers():
    skill = SKILL.read_text(encoding="utf-8")
    fields = FIELDS.read_text(encoding="utf-8")
    assert "proxy_headers" in skill and "proxy_headers" in fields
    # the reserved-header constraint must be documented somewhere
    assert "reserved" in (skill + fields).lower()
    assert "X-Forwarded-For" in fields


def test_documents_databases():
    skill = SKILL.read_text(encoding="utf-8")
    fields = FIELDS.read_text(encoding="utf-8")
    both = skill + fields
    # the required database naming schema <systemuser>_<dbname>
    assert "<systemuser>_<dbname>" in both
    # dbms values, the psql-only locale (C; no "encoding" field), and the websocket listing
    assert "mysql" in both and "psql" in both
    assert '\\"locale\\":\\"C\\"' in skill and "| locale |" in fields
    assert '\\"encoding\\"' not in skill and "| encoding |" not in fields
    assert "de-ws.py" in skill and "wss://api.djangoeurope.com/ws/" in both
    # create via POST, drop via DELETE on the db/ collection
    assert "DELETE db/" in skill
    # the drop names the database in the query string (the panel ignores a body)
    assert '-X DELETE "db/?systemuser=' in skill and "-X DELETE db/ -d" not in skill
    # cleartext-password security note
    assert "cleartext" in both.lower()


def test_de_ws_compiles_and_guards_input(tmp_path):
    # must byte-compile (no websockets import needed to compile)
    c = subprocess.run(["python3", "-m", "py_compile", str(DE_WS)], capture_output=True, text=True)
    assert c.returncode == 0, c.stderr
    base = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)}
    # no URL -> exits before importing websockets, asks for the wss URL
    r = subprocess.run(["python3", str(DE_WS)], capture_output=True, text=True, env=base)
    assert r.returncode != 0 and "wss" in (r.stdout + r.stderr).lower()
    # wrong scheme/host -> rejected before any token/network use
    r2 = subprocess.run(["python3", str(DE_WS), "ws://evil.example/ws/x"],
                        capture_output=True, text=True, env=base)
    assert r2.returncode != 0 and "wss://api.djangoeurope.com/ws/" in (r2.stdout + r2.stderr)


def test_de_ws_keeps_token_out_of_output():
    # offline guard: the token flows only into the subprotocol, never interpolated into output.
    src = DE_WS.read_text(encoding="utf-8")
    assert 'subproto = "token." + token' in src
    for line in src.splitlines():
        if "print(" in line or "sys.exit(" in line:
            assert "+ token" not in line and "{token}" not in line and "token}" not in line, line


def test_de_sh_is_valid_bash():
    r = subprocess.run(["bash", "-n", str(DE_SH)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_de_sh_requires_token(tmp_path):
    # with no token available it must exit non-zero and print guidance (no network).
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "DE_TOKEN": "", "DE_TOKEN_FILE": str(tmp_path / "nope")}
    r = subprocess.run(["bash", str(DE_SH), "domain/"], capture_output=True, text=True, env=env)
    assert r.returncode != 0
    assert "DE_TOKEN" in r.stderr


def _fake_curl(tmp_path):
    """A curl stand-in that records its arguments and the -K config it was handed."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "curl"
    fake.write_text(
        "#!/usr/bin/env bash\n"
        f'printf "%s\\n" "$@" > {tmp_path}/argv\n'
        'while [ $# -gt 0 ]; do\n'
        f'  if [ "$1" = "-K" ]; then cat "$2" > {tmp_path}/config; shift; fi\n'
        "  shift\n"
        "done\n")
    fake.chmod(0o755)
    return {"PATH": f"{bin_dir}:/usr/bin:/bin", "HOME": str(tmp_path)}


def test_de_sh_keeps_the_token_off_curl_s_command_line(tmp_path):
    env = {**_fake_curl(tmp_path), "DE_TOKEN": "abc123token"}
    r = subprocess.run(["bash", str(DE_SH), "-X", "POST", "domainrecord/", "-d", "{}"],
                       capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    argv = (tmp_path / "argv").read_text().split("\n")
    assert not any("abc123token" in a for a in argv)
    assert (tmp_path / "config").read_text() == 'header = "Authorization: Token abc123token"\n'
    assert "https://api.djangoeurope.com/domainrecord/" in argv and "POST" in argv


def test_de_sh_only_talks_to_the_api(tmp_path):
    env = {**_fake_curl(tmp_path), "DE_TOKEN": "abc123token"}
    full = subprocess.run(["bash", str(DE_SH), "https://api.djangoeurope.com/domain/"],
                          capture_output=True, text=True, env=env)
    assert full.returncode == 0 and "https://api.djangoeurope.com/domain/" in (tmp_path / "argv").read_text()
    other = subprocess.run(["bash", str(DE_SH), "https://example.com/x"],
                           capture_output=True, text=True, env=env)
    assert other.returncode != 0 and "only go to" in other.stderr
    plain = subprocess.run(["bash", str(DE_SH), "domain/"], capture_output=True, text=True,
                           env={**env, "DE": "http://api.djangoeurope.com"})
    assert plain.returncode != 0 and "https" in plain.stderr


def test_de_sh_rejects_a_token_that_would_break_the_config(tmp_path):
    env = {**_fake_curl(tmp_path), "DE_TOKEN": 'abc"\nurl = "https://example.com'}
    r = subprocess.run(["bash", str(DE_SH), "domain/"], capture_output=True, text=True, env=env)
    assert r.returncode != 0 and not (tmp_path / "argv").exists()


def test_skill_runs_the_helper_through_bash():
    # Hub installs don't keep the executable bit, so the helper must not need it.
    text = SKILL.read_text(encoding="utf-8")
    assert 'bash "${HERMES_SKILL_DIR}/scripts/de.sh"' in text
