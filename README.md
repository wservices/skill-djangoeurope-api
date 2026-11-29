# skill-djangoeurope-api

Hermes skill: manage **DjangoEurope** web, DNS, and mail hosting through the
REST API (`https://api.djangoeurope.com`). Terse, example-first.

## Skill

| Skill | Summary |
|---|---|
| `djangoeurope-api` | Token auth; DNS zones/records/DKIM, websites/locations/SSL/proxy-headers, mail users/forwardings/transports, SSH groups/users/keys, MySQL/PostgreSQL databases (`<user>_<db>`, listed over a websocket). Relations by UUID id. |

- `skills/djangoeurope-api/SKILL.md` — the skill (curl examples per task).
- `skills/djangoeurope-api/references/fields.md` — full field/flag tables (from `OPTIONS`).
- `skills/djangoeurope-api/scripts/de.sh` — thin curl wrapper (keeps the token off the command line).
- `skills/djangoeurope-api/scripts/de-ws.py` — websocket listener for live database listing / async action results (`pip install websockets`).

## Install into Hermes

```bash
hermes skills install wservices/skill-djangoeurope-api/skills/djangoeurope-api
```

(The whole skill directory, so `scripts/de.sh` comes along.)

## Tools

`curl`, `jq`. Every call goes through `de.sh` (token from `$DE_TOKEN` /
`$DE_TOKEN_FILE` / `~/.djangoeurope-api-key`), which passes the token to curl
through a config file descriptor — never on its command line — and only to `$DE`.

## Security

- API token is a secret: keep it in an env var or a `600` file, never commit or
  print it. Scope/expire tokens via `POST /token/`.
- Writes hit production DNS/mail immediately — test on a spare domain.
- `GET dbuser/` returns the DB password in cleartext; keep that output off logs.
  The websocket `/ws/<channel-id>` URL is session-bound — treat it as a secret too.

## Tests

```bash
python3 -m pytest tests -q
```

Offline: validates SKILL.md format and the helper script (no network, no token).

## License

MIT — see `LICENSE`.
