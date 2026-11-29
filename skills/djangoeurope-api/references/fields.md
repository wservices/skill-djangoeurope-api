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

### webuser/  — HTTP basic-auth user
| field | req | type | note |
|---|---|---|---|
| name | ✔ | str≤16 | |
| password | ✔ | str | write-only |
| location | | id | bind to a location |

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

## Other root endpoints

`user profile email language country timezone contact imprint otpdevice
cryptokey server systemgroup sshkey backup ca ssluser ssl ip port usock
webuser dbuser message recovery rabbitmq* ticket* stripe/* transaction invoice
plan productinfo expense finance/transaction doc* faq*` — browse with
`GET $DE/<name>/` and `OPTIONS` for fields.
