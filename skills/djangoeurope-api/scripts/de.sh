#!/usr/bin/env bash
# de.sh — thin DjangoEurope API curl wrapper (no secret is ever printed).
# The token reaches curl through a config file descriptor (-K), never its command
# line, so other users on a shared server can't read it from the process list.
# Token: $DE_TOKEN, else $DE_TOKEN_FILE, else ~/.djangoeurope-api-key (mode 600).
# Base:  $DE (default https://api.djangoeurope.com; https only)
#
# Usage:
#   de.sh <path> [curl-args...]            # GET
#   de.sh -X POST <path> -d '<json>'       # any method
# Examples:
#   de.sh domain/
#   de.sh domain/<uuid>/
#   de.sh -X POST domainrecord/ -d '{"domain":"<uuid>","subdomain":"www","type":"A","data":"192.0.2.1"}'
#   de.sh -X DELETE domainrecord/<uuid>/
# Errors exit non-zero and still print the API's JSON error body.
set -euo pipefail
: "${DE:=https://api.djangoeurope.com}"
base="${DE%/}"
case "$base" in https://*) ;; *) echo "de.sh: DE must be an https:// URL" >&2; exit 1 ;; esac

if [ -z "${DE_TOKEN:-}" ]; then
  f="${DE_TOKEN_FILE:-$HOME/.djangoeurope-api-key}"
  if [ -r "$f" ]; then DE_TOKEN="$(tr -d '\r\n' < "$f")"; fi
fi
[ -n "${DE_TOKEN:-}" ] || { echo "de.sh: set DE_TOKEN or DE_TOKEN_FILE (or ~/.djangoeurope-api-key)" >&2; exit 1; }
case "$DE_TOKEN" in *[!A-Za-z0-9._-]*) echo "de.sh: the token has unexpected characters" >&2; exit 1 ;; esac

method=GET
if [ "${1:-}" = "-X" ]; then method="$2"; shift 2; fi
path="${1:?usage: de.sh [-X METHOD] <path> [curl-args...]}"; shift || true
case "$path" in
  "$base"/*) path="${path#"$base"/}" ;;     # a full API URL is fine too
  *://*) echo "de.sh: give an API path like domain/ (requests only go to $base)" >&2; exit 1 ;;
esac

exec curl -sS --fail-with-body -X "$method" \
  -K <(printf 'header = "Authorization: Token %s"\n' "$DE_TOKEN") \
  -H 'Content-Type: application/json' \
  -H 'Accept-Language: en' \
  "$base/${path#/}" "$@"
