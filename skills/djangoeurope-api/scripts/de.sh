#!/usr/bin/env bash
# de.sh — thin DjangoEurope API curl wrapper (no secret is ever printed).
# Token: $DE_TOKEN, else $DE_TOKEN_FILE, else ~/.djangoeurope-api-key (mode 600).
# Base:  $DE (default https://api.djangoeurope.com)
#
# Usage:
#   de.sh <path> [curl-args...]            # GET
#   de.sh -X POST <path> -d '<json>'       # any method
# Examples:
#   de.sh domain/
#   de.sh domain/<uuid>/
#   de.sh -X POST domainrecord/ -d '{"domain":"<uuid>","subdomain":"www","type":"A","data":"192.0.2.1"}'
#   de.sh -X DELETE domainrecord/<uuid>/
set -euo pipefail
: "${DE:=https://api.djangoeurope.com}"

if [ -z "${DE_TOKEN:-}" ]; then
  f="${DE_TOKEN_FILE:-$HOME/.djangoeurope-api-key}"
  if [ -r "$f" ]; then DE_TOKEN="$(tr -d '\r\n' < "$f")"; fi
fi
[ -n "${DE_TOKEN:-}" ] || { echo "de.sh: set DE_TOKEN or DE_TOKEN_FILE (or ~/.djangoeurope-api-key)" >&2; exit 1; }

method=GET
if [ "${1:-}" = "-X" ]; then method="$2"; shift 2; fi
path="${1:?usage: de.sh [-X METHOD] <path> [curl-args...]}"; shift || true

exec curl -fsS -X "$method" \
  -H "Authorization: Token $DE_TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Accept-Language: en' \
  "$DE/${path#/}" "$@"
