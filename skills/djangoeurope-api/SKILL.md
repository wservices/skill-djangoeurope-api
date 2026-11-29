---
name: djangoeurope-api
description: Manage DjangoEurope web, DNS, and mail via API.
version: 0.1.0
author: Pascal (pascal), Hermes Agent
license: MIT
platforms: [linux, macos]
prerequisites:
  commands: [curl, jq]
metadata:
  hermes:
    tags: [djangoeurope, hosting, dns, mail, web, api, devops]
    related_skills: [tool-intel]
---

DjangoEurope hosting REST API (`https://api.djangoeurope.com`). Token auth, JSON
in/out. Relations are referenced by the target object's **UUID `id`** (not name
or URL). Collections return a **bare JSON array**. Writes are live/production.

## When to Use

- Script DNS zones/records, DKIM/SPF.
- Provision websites: domains, locations (proxy/root/redirect), SSL, web users.
- Manage mail: mailboxes, forwardings, transports.
- Any DjangoEurope hosting task instead of the web panel.

## Prerequisites

- `curl`, `jq`.
- API token. First one from panel (`panel.djangoeurope.com` → API), or `POST /token/`.
- Env:

```sh
export DE=https://api.djangoeurope.com
export DE_TOKEN="$(tr -d '\r\n' < ~/.djangoeurope-api-key)"   # keep file mode 600
de(){ curl -s -H "Authorization: Token $DE_TOKEN" -H 'Content-Type: application/json' -H 'Accept-Language: en' "$@"; }
```

Token in env/file only — never commit. Errors localize to the account language;
`Accept-Language: en` forces English.

## How to Run

```sh
de "$DE/user/"                       # auth check (expects your user JSON)
de "$DE/domain/" | jq '.[].name'     # list zones
```

Pattern: `GET $DE/<res>/`, `GET $DE/<res>/<uuid>/`, `POST $DE/<res>/ -d '<json>'`,
`PATCH`/`DELETE $DE/<res>/<uuid>/`. Resolve a relation id with `jq`, e.g.
`DID=$(de "$DE/domain/" | jq -r '.[]|select(.name=="example.com").id')`.

## Quick Reference

| Area | Resource | Create needs |
|---|---|---|
| DNS | `domain/` | `name` |
| DNS | `domainrecord/` | `domain`(id) `subdomain` `type` `data` |
| DNS | `dkim/` | `domain`(id) |
| Web | `website/` | `systemuser`(id) |
| Web | `websitedomain/` | `website`(id) `domain`(id) |
| Web | `websitelocation/` | `website`(id) `directive` |
| Web | `webuser/` | `name` `password` |
| Mail | `mailuser/` | `systemuser`(id) `local` `domain`(id) `password` |
| Mail | `mailforwarding/` | `domain`(id) `destination` |
| Mail | `mailtransport/` | `domain`(id) `destination` |

- `domainrecord.type`: A AAAA CAA CNAME MX NS PTR SPF SSHFP SRV TLSA TXT
- `websitelocation.directive`: root redirect proxy uwsgi webdav ws error_page svn
- `subdomain:""` = apex; hostnames in MX/CNAME/NS `data` end with `.`
- Full fields/flags: `references/fields.md`.

## Procedure

DNS:

```sh
# zone (+ auto SPF/DKIM/DMARC/MX on)
de -X POST "$DE/domain/" -d '{"name":"example.com","dns_hosting":true,"mail_hosting":true,"dnssec":true}'
DID=$(de "$DE/domain/" | jq -r '.[]|select(.name=="example.com").id')
de -X POST "$DE/domainrecord/" -d "{\"domain\":\"$DID\",\"subdomain\":\"www\",\"type\":\"A\",\"data\":\"192.0.2.10\",\"ttl\":3600}"
de -X POST "$DE/domainrecord/" -d "{\"domain\":\"$DID\",\"subdomain\":\"\",\"type\":\"MX\",\"priority\":10,\"data\":\"mail.example.com.\"}"
de -X POST "$DE/domainrecord/" -d "{\"domain\":\"$DID\",\"subdomain\":\"\",\"type\":\"TXT\",\"data\":\"v=spf1 mx -all\"}"
de -X POST "$DE/dkim/" -d "{\"domain\":\"$DID\"}"
```

Web:

```sh
SU=$(de "$DE/systemuser/" | jq -r '.[0].id')
WID=$(de -X POST "$DE/website/" -d "{\"systemuser\":\"$SU\",\"ssl_only\":true}" | jq -r .id)
de -X POST "$DE/websitedomain/" -d "{\"website\":\"$WID\",\"domain\":\"$DID\",\"subdomain\":\"www\",\"auto_dns\":true}"
de -X POST "$DE/websitelocation/" -d "{\"website\":\"$WID\",\"directive\":\"proxy\",\"path\":\"/\",\"dst\":\"http://127.0.0.1:8000\"}"
de -X POST "$DE/websitelocation/" -d "{\"website\":\"$WID\",\"directive\":\"root\",\"path\":\"/static/\",\"dst\":\"/home/$USER/static\"}"
```

Mail:

```sh
de -X POST "$DE/mailuser/" -d "{\"systemuser\":\"$SU\",\"local\":\"info\",\"domain\":\"$DID\",\"password\":\"CHANGEME\"}"
de -X POST "$DE/mailforwarding/" -d "{\"domain\":\"$DID\",\"local\":\"sales\",\"destination\":\"info@example.com\"}"
de -X POST "$DE/mailtransport/" -d "{\"domain\":\"$DID\",\"destination\":\"smtp:relay.example.com\"}"
```

Edit/delete:

```sh
de -X PATCH  "$DE/domainrecord/$ID/" -d '{"ttl":600}'
de -X DELETE "$DE/domainrecord/$ID/"
```

## Pitfalls

- Relations take the **UUID `id`**, never the name or a URL — resolve via `jq` first.
- Responses are **bare arrays** (no `{count,results}`); filter with `jq`/query params.
- Writes hit **production** DNS/mail immediately; test on a spare domain. Serial auto-bumps.
- `domain.auto_mx/auto_spf/auto_dkim/auto_dmarc/auto_dane/auto_srv` auto-generate records; manual duplicates conflict.
- Token is a secret: env/file (mode 600), never printed or committed. Scope it via `POST /token/` (`expires_in`, `ip`, `permissions`).
- `systemuser`/`website`/`mailuser` creation is plan-limited; a 403/400 may mean quota.
- Password fields are write-only; never echoed back.

## Verification

```sh
[ "$(de -o /dev/null -w '%{http_code}' "$DE/user/")" = 200 ] && echo auth-ok
# round-trip a record
ID=$(de -X POST "$DE/domainrecord/" -d "{\"domain\":\"$DID\",\"subdomain\":\"_t\",\"type\":\"TXT\",\"data\":\"ok\"}" | jq -r .id)
de "$DE/domainrecord/$ID/" | jq -r .data      # -> ok
de -X DELETE "$DE/domainrecord/$ID/"          # cleanup
```
