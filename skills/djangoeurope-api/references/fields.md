# DjangoEurope API — field reference

Discovered via `OPTIONS <endpoint>/` (DRF). `id` = UUID (read-only). Relations
(type *id*) take the target object's UUID. `ro` = read-only/server-set.

## Auth / token

`Authorization: Token <key>`. Create scoped tokens: `POST /token/`
fields: `description`, `expires_in` (s), `expires_after` (s), `expires_at`,
`ip`, `netmask`, `country`, `can_su`, `su`, `permissions`, `can_manage_tokens`.
Response `key` is the token (shown once).

## DNS

### domain/  — DNS zone
| field | req | type | note |
|---|---|---|---|
| name | ✔ | str≤253 | FQDN |
| dns_hosting / mail_hosting | | bool | enable services |
| email | | email | SOA contact |
| ttl, refresh, retry, expire, minimum, serial | | int | SOA; auto if unset |
| dnssec | | bool | |
| auto_mx, auto_spf, auto_dkim, auto_dane, auto_srv, auto_dmarc | | bool | auto-generate records |
| id, utf8, system, mail_system, records, created_at | ro | | |

### domainrecord/
| field | req | type | note |
|---|---|---|---|
| domain | ✔ | id | zone UUID |
| subdomain | ✔ | str≤200 | `""` = apex |
| type | ✔ | choice | A AAAA CAA CNAME MX NS PTR SPF SSHFP SRV TLSA TXT |
| data | ✔ | str≤511 | value; hostnames end `.` |
| ttl | | int | |
| priority | | int | MX/SRV |
| weight, port | | int | SRV |
| comment | | str | |
| auto, website | ro | | auto-managed records are read-only |

### dkim/
| field | req | note |
|---|---|---|
| domain | ✔ | zone UUID; server generates key |
| selector, created_at, rotated_at, rotated_to, is_active | ro | |

## Web

### systemuser/  — shell/owner account (owns websites, mail, db)
| field | req | type | note |
|---|---|---|---|
| group | ✔ | id | primary group |
| groups | ✔ | id[] | |
| shell_id | | choice | 1=/bin/false 5=nologin 10=sync 20=sftp 100=sh 110=bash 120=zsh 130=tcsh 140=fish |
| password | | str | write-only |
| limit_ram, limit_data, limit_nproc | | | quotas |
| id, name, uid, gid, home, server, has_password, status, created_at, updated_at | ro | | |

### port/  — a local port reserved for one account (proxy target)
| field | req | type | note |
|---|---|---|---|
| systemuser | ✔ | id | the account that runs the app |
| ptype | | int | port type; `0` for an app's HTTP port |
| description | | str | label, e.g. the app name |
| port | | int | read-only: the number to listen on (127.0.0.1) |

### website/
| field | req | type | note |
|---|---|---|---|
| systemuser | ✔ | id | owner |
| ip | | id | bind IP |
| ssl | | id | SSL cert |
| ssl_only | | bool | force HTTPS |
| id, websitedomains, hostnames, locations, status | ro | | |

### websitedomain/  — attach a domain/host to a website
| field | req | type | note |
|---|---|---|---|
| website | ✔ | id | |
| domain | ✔ | id | |
| subdomain | | str≤255 | host label |
| auto_dns | | bool | create A/AAAA automatically |

### websitelocation/  — a path handler (nginx location)
| field | req | type | note |
|---|---|---|---|
| website | ✔ | id | |
| directive | ✔ | choice | root redirect proxy uwsgi webdav ws error_page svn |
| path | | str≤255 | URL path, e.g. `/` |
| dst | | str≤255 | target: dir (root), URL (proxy/redirect) |
| port | | id | backend port object |
| usock | | id | unix socket object |
| users | | id[] | webuser basic-auth set |
| is_protected | | bool | require auth |
| ssl_only | | bool | |
| websocket_enabled | | bool | |
| proxy_headers | | object | extra headers to backend: `{"Name":"value"}` (proxy/uwsgi) |

**proxy_headers** — a JSON object mapping header **name → value**, added to the request
nginx forwards upstream (only meaningful on `proxy`/`uwsgi` directives). Not a list; PATCH
replaces the whole object, `{}` clears it. Values are **literal** (no nginx `$vars`); allowed
value chars: `A-Z a-z 0-9 - _ . ~ / : @ = + , %` (no spaces). These are **reserved** (set by
the server, rejected if you include them): `Host`, `Connection`, `Upgrade`, `X-Real-IP`,
`X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Host`, `X-Forwarded-Port`. The
validation messages for this field are returned in German even with `Accept-Language: en`.

### webuser/  — HTTP basic-auth user
| field | req | type | note |
|---|---|---|---|
| name | ✔ | str≤16 | |
| password | ✔ | str | write-only |
| location | | id | bind to a location |

## SSH / shell access

A shell account = one **systemgroup** (owns the quota, lives on a server) with one or
more **systemuser** logins (see *systemuser/* under Web); each login authorizes **sshkey**s.
Flow: pick a `server` id → create `systemgroup` → create `systemuser` in it → add `sshkey`.

### systemgroup/  — resource group on a server (holds the plan/quota)
| field | req | type | note |
|---|---|---|---|
| name | ✔ | str≤32 | group name; the first user in it also takes this login name |
| server | ✔ | id | from `server/` (read-only; `is_default`) |
| limit_data, limit_ram, limit_nproc | | | quotas |
| id, gid, limit_users, systemusers, users, pinfo, status, created_at, updated_at | ro | | members in `systemusers` |

### sshkey/  — an authorized public key, bound to one systemuser
| field | req | type | note |
|---|---|---|---|
| user | ✔ | id | **the systemuser this key logs in as** |
| description | ✔ | str≤64 | label, e.g. the device |
| pub | ✔ | str | the **public** key line (`ssh-ed25519 AAAA… c@h`) |
| id | ro | | |

### server/  — read-only list of hosts (no POST)
Pick with `jq '.[]|select(.is_default)'` or `select(.name=="…")`. Fields incl.
`id name description location is_default status`, and host-key fingerprints
`ssh_host_{ed25519,rsa,ecdsa,dsa}_fingerprint` (for `known_hosts`).

Note on **systemuser/** (table under Web): the login itself. `name`/`uid`/`home`/`gid`
are server-assigned; you set `group`(id) `groups`(id[]) `shell_id` `password`.
`shell_id`: 1 /bin/false · 5 nologin · 10 sync · 20 sftp · 100 sh · 110 bash · 120 zsh · 130 tcsh · 140 fish.

## Mail

### mailuser/  — mailbox
| field | req | type | note |
|---|---|---|---|
| systemuser | ✔ | id | owner |
| local | ✔ | str≤64 | local part |
| domain | ✔ | id | |
| password | ✔ | str | write-only |
| check_spam, check_virus, junk_report, delete_junk | | | filtering |
| required_spam_score | | dec | |
| spam_dir, virus_dir | | str | |
| check_brbl, check_sorbs, check_multirbl, check_spamhaus, check_greylist | | bool | RBLs |
| id, used_space | ro | | |

### mailforwarding/
| field | req | note |
|---|---|---|
| domain | ✔ | zone UUID |
| destination | ✔ | target address |
| local | | local part; `""` = catch-all |

### mailtransport/  — route a domain's mail elsewhere
| field | req | note |
|---|---|---|
| domain | ✔ | zone UUID |
| destination | ✔ | e.g. `smtp:relay.example.com` |

## Databases

Databases run as **async actions**: `db/` enqueues create/drop; the result and the
live database list arrive over the **websocket** (`scripts/de-ws.py`), not via a REST GET.

### dbuser/  — a database login
| field | req | type | note |
|---|---|---|---|
| systemuser | ✔ | id | owner shell account |
| dbms | ✔ | choice | `mysql` or `psql` |
| name | ✔ | str≤80 | `<systemuser>_<name>` convention |
| password | | str≤32 | write; **GET returns it in cleartext** |
| id, perms, created_at, updated_at | ro | | |

Collection methods: `GET POST`. Item `dbuser/<id>/`: `GET PUT PATCH DELETE`.

### db/  — a database (create/drop as async actions)
| field | req | type | note |
|---|---|---|---|
| systemuser | ✔ | id | owner |
| dbms | ✔ | choice | `mysql` or `psql` (`postgres` is rejected) |
| name | ✔ | str | **must be `<systemuser>_<dbname>`**, e.g. `alice_blog` |
| extensions | | str[] | **psql only**; validated set incl. `hstore postgis fuzzystrmatch unaccent pg_trgm vector` |
| locale | | choice | **psql only**; only `C` = LC_COLLATE + LC_CTYPE `C`, encoding `UTF8` (what Matrix Synapse needs). Omit for the server default (`en_US.UTF-8`). Fixed at creation |

There is **no `encoding` field**: the panel ignores it silently (the DB is then made in the
default locale). Ask for `"locale": "C"` instead; the panel sets the matching encoding.

Collection methods: `GET POST DELETE` — **no `db/<id>/` detail route**. **Create** =
`POST db/` with the body above; **drop** = `DELETE db/?systemuser=<id>&dbms=<dbms>&name=<name>`
(the **query string** — a JSON body is ignored and the call fails with 400). The response is an action record (`action`, `status`
`w`=working, `logs`, `data`); watch completion / list databases on the websocket.

### websocket  — live action results + database list
`wss://api.djangoeurope.com/ws/<channel-id>`. Handshake: header `Origin:
https://panel.djangoeurope.com` and `Sec-WebSocket-Protocol: token.<token>` (the API
token). The channel id is issued by the panel session and **expires**.
`scripts/de-ws.py` connects this way and prints each streamed message.

## Other root endpoints

`user profile email language country timezone contact imprint otpdevice
cryptokey backup ca ssluser ssl ip usock message recovery rabbitmq*
ticket* stripe/* transaction invoice plan productinfo expense
finance/transaction doc* faq*` — browse with
`GET $DE/<name>/` and `OPTIONS` for fields.
