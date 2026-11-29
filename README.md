# skill-djangoeurope-api

Hermes skill: manage **DjangoEurope** web, DNS, and mail hosting through the
REST API (`https://api.djangoeurope.com`). Terse, example-first.

## Skill

| Skill | Summary |
|---|---|
| `djangoeurope-api` | Token auth; DNS zones/records/DKIM, websites/locations/SSL, mail users/forwardings/transports. Relations by UUID id. |

- `skills/djangoeurope-api/SKILL.md` — the skill (curl examples per task).
- `skills/djangoeurope-api/references/fields.md` — full field/flag tables (from `OPTIONS`).
- `skills/djangoeurope-api/scripts/de.sh` — thin curl wrapper.

## Install into Hermes

```bash
hermes skills install "https://raw.githubusercontent.com/wservices/skill-djangoeurope-api/main/skills/djangoeurope-api/SKILL.md" --category devops
```

## Tools

`curl`, `jq`. Optional helper `de.sh` (token from `$DE_TOKEN` /
`$DE_TOKEN_FILE` / `~/.djangoeurope-api-key`).

## Security

- API token is a secret: keep it in an env var or a `600` file, never commit or
  print it. Scope/expire tokens via `POST /token/`.
- Writes hit production DNS/mail immediately — test on a spare domain.

## Tests

```bash
python3 -m pytest tests -q
```

Offline: validates SKILL.md format and the helper script (no network, no token).

## License

MIT — see `LICENSE`.
