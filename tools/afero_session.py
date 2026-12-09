#!/usr/bin/env python3
"""afero_session.py: keep a Hubspace login on this computer so the tools stop asking for the password.

    python afero_session.py login    # YOU type email + password once
    python afero_session.py forget   # delete the saved session

`login` saves a session token (never the password) to ~/.config/afero/session.json, readable only by you
(chmod 600). The scripts read it by path and never print it. `forget` removes it; changing your Hubspace
password also kills it.

Other scripts: `from afero_session import open_bridge` -> (bridge, session) using the saved token.
"""
import asyncio, getpass, json, os, sys

PATH = os.path.expanduser("~/.config/afero/session.json")


def _save(username, tok):
    os.makedirs(os.path.dirname(PATH), mode=0o700, exist_ok=True)
    fd = os.open(PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(tok.to_session_dict(username), f)


async def open_bridge(session, **kw):
    """Open an AferoBridgeV1 from the saved session; re-save the token if it was refreshed."""
    from aioafero.v1 import AferoBridgeV1
    from aioafero.v1.auth import TokenData
    if not os.path.exists(PATH):
        sys.exit("no saved Hubspace session: run `afero_session.py login` once")
    username, tok = TokenData.from_session_dict(json.load(open(PATH)))
    bridge = await AferoBridgeV1.open(username, tok.refresh_token, session, token=tok.token,
                                      token_expiration=tok.expiration, hide_secrets=True, **kw)
    try:
        if bridge.token_data and bridge.token_data.refresh_token:
            _save(username, bridge.token_data)
    except Exception:
        pass
    return bridge


async def _login():
    import aiohttp
    from aioafero.errors import OTPRequired
    from aioafero.v1.auth import AferoAuth
    async with aiohttp.ClientSession() as session:
        user = input("Hubspace email: ").strip()
        pw = getpass.getpass("Hubspace password (not shown, not saved): ")
        auth = AferoAuth.for_login(session, user, pw)
        del pw
        try:
            tok = await auth.login()
        except OTPRequired:
            tok = await auth.perform_otp_login(input("Hubspace sent you a code; type it: ").strip())
        _save(user, tok)
        print(f"saved a session token to {PATH} (only you can read it). The password was not saved.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "login":
        asyncio.run(_login())
    elif cmd == "forget":
        if os.path.exists(PATH):
            os.remove(PATH)
        print("saved session removed")
    else:
        sys.exit(__doc__)
