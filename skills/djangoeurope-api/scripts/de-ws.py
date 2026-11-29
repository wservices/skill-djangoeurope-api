#!/usr/bin/env python3
"""de-ws.py - DjangoEurope websocket listener; prints what the panel streams.

DjangoEurope runs database (and other) operations as async actions: a REST call to
`db/` (POST create / DELETE drop) enqueues the action, and the result - plus the
live list of existing databases - streams over a websocket. This tool connects to
that websocket and prints each message (pretty JSON when parseable), so you can
"list on the websocket".

Auth mirrors the panel exactly:
  - Origin: https://panel.djangoeurope.com
  - Sec-WebSocket-Protocol: token.<token>
The channel id in the URL is panel-session-bound (it expires); capture a fresh
`wss://api.djangoeurope.com/ws/<channel-id>` from the live panel session.

Usage:
  python3 de-ws.py <wss-url> [--timeout SECONDS]      # url also via $DE_WS_URL
Token (never printed): $DE_TOKEN, else $DE_TOKEN_FILE, else ~/.djangoeurope-api-key.
Requires: pip install websockets   (>= 10)
"""
import argparse
import asyncio
import json
import os
import re
import sys

ORIGIN = "https://panel.djangoeurope.com"
WS_PREFIX = "wss://api.djangoeurope.com/ws/"


def resolve_token():
    tok = os.environ.get("DE_TOKEN")
    if not tok:
        path = os.environ.get("DE_TOKEN_FILE") or os.path.expanduser("~/.djangoeurope-api-key")
        try:
            with open(path, encoding="utf-8") as fh:
                tok = fh.read().strip()
        except OSError:
            tok = ""
    return tok


def _connect(websockets, url, headers, subproto):
    kw = dict(subprotocols=[subproto], open_timeout=10)
    try:  # websockets >= 13
        return websockets.connect(url, additional_headers=headers, **kw)
    except TypeError:  # websockets < 13
        return websockets.connect(url, extra_headers=headers, **kw)


def main():
    ap = argparse.ArgumentParser(description="DjangoEurope websocket listener")
    ap.add_argument("url", nargs="?", default=os.environ.get("DE_WS_URL"),
                    help="wss://api.djangoeurope.com/ws/<channel-id> (or $DE_WS_URL)")
    ap.add_argument("--timeout", type=float, default=0.0,
                    help="exit after N seconds of silence (0 = run until Ctrl-C)")
    args = ap.parse_args()

    if not args.url:
        sys.exit("de-ws.py: give the wss:// channel URL (argument or $DE_WS_URL)")
    if not args.url.startswith(WS_PREFIX):
        sys.exit(f"de-ws.py: URL must start with {WS_PREFIX}<channel-id>")

    token = resolve_token()
    if not token:
        sys.exit("de-ws.py: set DE_TOKEN or DE_TOKEN_FILE (or ~/.djangoeurope-api-key)")
    if not re.fullmatch(r"[A-Za-z0-9._-]+", token):
        sys.exit("de-ws.py: the token has unexpected characters")

    try:
        import websockets
    except ImportError:
        sys.exit("de-ws.py: needs the 'websockets' package (pip install websockets)")

    subproto = "token." + token  # the token stays inside the subprotocol; never printed

    async def run():
        async with _connect(websockets, args.url, {"Origin": ORIGIN}, subproto) as ws:
            print("# connected; listening (Ctrl-C to stop)", file=sys.stderr)
            while True:
                if args.timeout > 0:
                    try:
                        msg = await asyncio.wait_for(ws.recv(), timeout=args.timeout)
                    except asyncio.TimeoutError:
                        print("# idle timeout", file=sys.stderr)
                        return
                else:
                    msg = await ws.recv()
                text = msg if isinstance(msg, str) else msg.decode("utf-8", "replace")
                try:
                    print(json.dumps(json.loads(text), indent=2, ensure_ascii=False))
                except ValueError:
                    print(text)
                sys.stdout.flush()

    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass
    except Exception as exc:  # connection/handshake errors (no token in these messages)
        sys.exit(f"de-ws.py: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
