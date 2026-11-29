---
name: djangoeurope-api
description: Manage DjangoEurope web, DNS, mail, SSH via API.
version: 0.2.1
author: Pascal (pascal), Hermes Agent
license: MIT
platforms: [linux, macos]
prerequisites:
  commands: [curl, jq]
metadata:
  hermes:
    tags: [djangoeurope, hosting, dns, mail, web, ssh, api, devops]
    related_skills: [tool-intel]
---

DjangoEurope hosting REST API (`https://api.djangoeurope.com`). Token auth, JSON
in/out. Relations are referenced by the target object's **UUID `id`** (not name
or URL). Collections return a **bare JSON array**. Writes are live/production.

## When to Use

- Script DNS zones/records, DKIM/SPF.
- Provision websites: domains, locations (proxy/root/redirect), SSL, web users.
- Manage mail: mailboxes, forwardings, transports.
- Manage SSH access: shell groups, users, authorized keys.
- Any DjangoEurope hosting task instead of the web panel.

## Prerequisites

- `curl`, `jq`.
- API token. First one from panel (`panel.djangoeurope.com` → API), or `POST /token/`.
- Calls go through the skill's helper `scripts/de.sh`. It reads the token from
  `$DE_TOKEN`, else `$DE_TOKEN_FILE`, else `~/.djangoeurope-api-key` (mode 600), and
  hands it to curl through a config file descriptor, never on curl's command line
  (which other users of a shared server can read from the process list).

```sh
export DE=https://api.djangoeurope.com            # optional; this is the default
de(){ bash "${HERMES_SKILL_DIR}/scripts/de.sh" "$@"; }   # via bash: installs may drop +x
```

Token from a password manager's CLI, for one call — here AI Swarm Hive's `secret`
(the token is never shown):

```sh
DE_TOKEN="$(secret get "DjangoEurope API" password)" de user/
```

Token in env/file only — never commit, never print. The helper only talks to `$DE`
(https). Errors exit non-zero and print the API's JSON error. Errors localize to the
account language; the helper sends `Accept-Language: en`.

## How to Run

```sh
de user/                         # auth check (expects your user JSON)
de domain/ | jq '.[].name'       # list zones
```

Pattern: `de <res>/` (list), `de <res>/<uuid>/`, `de -X POST <res>/ -d '<json>'`,
`de -X PATCH <res>/<uuid>/ -d '<json>'`, `de -X DELETE <res>/<uuid>/`. Extra curl
options go after the path. Resolve a relation id with `jq`:

```sh
DID=$(de domain/ | jq -r '.[]|select(.name=="example.com").id')
```

## Quick Reference

| Area | Resource | Create needs |
|---|---|---|
| DNS | `domain/` | `name` |
| DNS | `domainrecord/` | `domain`(id) `subdomain` `type` `data` |
| DNS | `dkim/` | `domain`(id) |
| Web | `port/` | `systemuser`(id) |
| Web | `website/` | `systemuser`(id) |
| Web | `websitedomain/` | `website`(id) `domain`(id) |
| Web | `websitelocation/` | `website`(id) `directive` |
| Web | `webuser/` | `name` `password` |
| Mail | `mailuser/` | `systemuser`(id) `local` `domain`(id) `password` |
| Mail | `mailforwarding/` | `domain`(id) `destination` |
| Mail | `mailtransport/` | `domain`(id) `destination` |
| SSH | `systemgroup/` | `name` `server`(id) |
| SSH | `systemuser/` | `group`(id) `groups`(id[]) |
| SSH | `sshkey/` | `user`(id) `description` `pub` |

- `domainrecord.type`: A AAAA CAA CNAME MX NS PTR SPF SSHFP SRV TLSA TXT
- `websitelocation.directive`: root redirect proxy uwsgi webdav ws error_page svn
- `websitelocation.proxy_headers`: JSON **object** `{"Name":"value"}` of **extra** headers to the backend (proxy/uwsgi); forwarding headers are auto-set/reserved (see Pitfalls).
- `subdomain:""` = apex; hostnames in MX/CNAME/NS `data` end with `.`
- `systemuser.shell_id`: 1 /bin/false · 5 nologin · 20 sftp · 100 sh · 110 bash · 120 zsh · 130 tcsh · 140 fish
- `server/` is read-only; pick with `jq '.[]|select(.is_default)'`.
- Full fields/flags: `references/fields.md`.

## Procedure

DNS:

```sh
# zone (+ auto SPF/DKIM/DMARC/MX on)
de -X POST domain/ -d '{"name":"example.com","dns_hosting":true,"mail_hosting":true,"dnssec":true}'
DID=$(de domain/ | jq -r '.[]|select(.name=="example.com").id')
de -X POST domainrecord/ -d "{\"domain\":\"$DID\",\"subdomain\":\"www\",\"type\":\"A\",\"data\":\"192.0.2.10\",\"ttl\":3600}"
de -X POST domainrecord/ -d "{\"domain\":\"$DID\",\"subdomain\":\"\",\"type\":\"MX\",\"priority\":10,\"data\":\"mail.example.com.\"}"
de -X POST domainrecord/ -d "{\"domain\":\"$DID\",\"subdomain\":\"\",\"type\":\"TXT\",\"data\":\"v=spf1 mx -all\"}"
de -X POST dkim/ -d "{\"domain\":\"$DID\"}"
```

Web:

```sh
SU=$(de systemuser/ | jq -r '.[0].id')
WID=$(de -X POST website/ -d "{\"systemuser\":\"$SU\",\"ssl_only\":true}" | jq -r .id)
de -X POST websitedomain/ -d "{\"website\":\"$WID\",\"domain\":\"$DID\",\"subdomain\":\"www\",\"auto_dns\":true}"
# app behind a proxy: reserve a port, run the app on 127.0.0.1:<that port>
PORT=$(de -X POST port/ -d "{\"systemuser\":\"$SU\",\"ptype\":0,\"description\":\"myapp\"}")
PORT_ID=$(echo "$PORT" | jq -r .id); echo "$PORT" | jq .port
de -X POST websitelocation/ -d "{\"website\":\"$WID\",\"directive\":\"proxy\",\"path\":\"/\",\"port\":\"$PORT_ID\",\"websocket_enabled\":true}"
de -X POST websitelocation/ -d "{\"website\":\"$WID\",\"directive\":\"root\",\"path\":\"/static/\",\"dst\":\"/home/$USER/static\"}"
# proxy with EXTRA request headers to the backend (object, name->value; see Pitfalls):
de -X POST websitelocation/ -d "{\"website\":\"$WID\",\"directive\":\"proxy\",\"path\":\"/api/\",\"port\":\"$PORT_ID\",\"proxy_headers\":{\"X-Request-Source\":\"edge\",\"X-Robots-Tag\":\"noindex\"}}"
# change/clear headers on an existing location (PATCH replaces the whole object; {} clears):
LOC=$(de websitelocation/ | jq -r '.[]|select(.path=="/api/").id')
de -X PATCH websitelocation/$LOC/ -d '{"proxy_headers":{"X-Request-Source":"edge"}}'
```

Mail:

```sh
de -X POST mailuser/ -d "{\"systemuser\":\"$SU\",\"local\":\"info\",\"domain\":\"$DID\",\"password\":\"CHANGEME\"}"
de -X POST mailforwarding/ -d "{\"domain\":\"$DID\",\"local\":\"sales\",\"destination\":\"info@example.com\"}"
de -X POST mailtransport/ -d "{\"domain\":\"$DID\",\"destination\":\"smtp:relay.example.com\"}"
```

SSH access (group → user → authorized key):

```sh
SRV=$(de server/ | jq -r '.[]|select(.is_default).id')          # host; or select(.name=="…")
GID=$(de -X POST systemgroup/ -d "{\"name\":\"team1\",\"server\":\"$SRV\"}" | jq -r .id)
SU=$(de -X POST systemuser/ -d "{\"group\":\"$GID\",\"groups\":[\"$GID\"],\"shell_id\":110}" | jq -r .id)
# attach an authorized key — public key only; jq --rawfile keeps it intact:
jq -n --arg u "$SU" --arg d laptop --rawfile pub ~/.ssh/id_ed25519.pub \
  '{user:$u,description:$d,pub:($pub|rtrimstr("\n"))}' | de -X POST sshkey/ -d @-
de systemuser/$SU/ | jq '{name,home,uid}'       # server-assigned login + home
```

Edit/delete:

```sh
de -X PATCH domainrecord/$ID/ -d '{"ttl":600}'
de -X DELETE domainrecord/$ID/
```

## Pitfalls

- Relations take the **UUID `id`**, never the name or a URL — resolve via `jq` first.
- A proxy location points at a **port object** (`port`, from `port/`), which also
  reserves that port for your account; the app listens on 127.0.0.1 and that port.
- `proxy_headers` is a JSON **object** `{"X-Foo":"bar"}` (not a list), only on `proxy`/`uwsgi`
  locations; PATCH replaces the whole map, `{}` clears it. Values are **literal** — allowed
  chars `A-Za-z0-9 - _ . ~ / : @ = + , %` (no spaces, no nginx `$vars`). The forwarding
  headers are **reserved** (auto-set, rejected if you send them): `Host`, `Connection`,
  `Upgrade`, `X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Host`,
  `X-Forwarded-Port`. Error text for these stays German even with `Accept-Language: en`.
- Responses are **bare arrays** (no `{count,results}`); filter with `jq`/query params.
- Writes hit **production** DNS/mail immediately; test on a spare domain. Serial auto-bumps.
- `domain.auto_mx/auto_spf/auto_dkim/auto_dmarc/auto_dane/auto_srv` auto-generate records; manual duplicates conflict.
- Token is a secret: env/file (mode 600), never printed or committed. Scope it via `POST /token/` (`expires_in`, `ip`, `permissions`).
- `systemuser`/`website`/`mailuser` creation is plan-limited; a 403/400 may mean quota.
- SSH account = `systemgroup` (owns quota, on a `server`) → `systemuser` logins → `sshkey`s.
- `systemuser.name`/`uid`/`home` are server-assigned (first user takes the group name); you set `group`/`groups`/`shell_id`/`password`, not the login.
- `sshkey.pub` is the **public** key; `sshkey.user` is the systemuser UUID it logs in as. Build the body with `jq --rawfile` so the key isn't mangled.
- Password fields are write-only; never echoed back.

## Verification

```sh
[ "$(de user/ -o /dev/null -w '%{http_code}')" = 200 ] && echo auth-ok
# round-trip a record
ID=$(de -X POST domainrecord/ -d "{\"domain\":\"$DID\",\"subdomain\":\"_t\",\"type\":\"TXT\",\"data\":\"ok\"}" | jq -r .id)
de domainrecord/$ID/ | jq -r .data      # -> ok
de -X DELETE domainrecord/$ID/          # cleanup
de sshkey/ | jq -r '.[].description'                 # keys currently authorized
de server/ | jq -r '.[]|select(.is_default).ssh_host_ed25519_fingerprint'   # known_hosts
```
