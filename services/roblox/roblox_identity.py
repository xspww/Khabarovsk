"""Offline cookie identity + dead-cookie disambiguation (no launching)."""
from __future__ import annotations

import base64
import re
import time
from typing import Any

from domain.block_reasons import LOCKED_BLOCK_REASON
from services.account.account_hybrid import ACCOUNT_STORE
from services.roblox.roblox_http import USERS_BASE, RobloxHTTP
from services.roblox.roblox_moderation import fetch_ban_status_by_username


def _cookie_candidates(token: str) -> list[str]:
    payload = token.rsplit("|_", 1)[-1].strip() if "|_" in token else token
    # Tolerate a separator variant that leaves a stray leading "_".
    base = payload[1:] if payload.startswith("_") else payload
    # Real tokens append extra segments after a dot; the protobuf identity
    # lives in the first segment only.
    head = base.split(".", 1)[0]
    return list(dict.fromkeys((payload, base, head)))


def _decode_cookie_payload(candidate: str) -> bytes | None:
    if len(candidate) < 32 or not re.fullmatch(r"[A-Za-z0-9+/=_-]+", candidate):
        return None
    try:
        return base64.urlsafe_b64decode(candidate + "=" * (-len(candidate) % 4))
    except Exception:
        return None


def _decode_cookie_name(raw: bytes) -> str:
    try:
        # `..` must span arbitrary tag/length bytes (0x0A is common), so
        # [\s\S] is used instead of `.` which skips newlines.
        name_match = re.search(rb"uname[\s\S]{2}([A-Za-z0-9_]{3,20})", raw)
        username = name_match.group(1).decode("ascii") if name_match else ""
    except Exception:
        username = ""
    if username and not re.fullmatch(r"[A-Za-z0-9_]{3,20}", username):
        username = ""
    return username


def _decode_cookie_uid(raw: bytes) -> str:
    try:
        # `duid` (device id) also contains "uid", require a non-letter
        # before it so the device id is never mistaken for the user id.
        uid_match = re.search(rb"(?<![A-Za-z])uid[\s\S]{2}(\d{4,15})", raw)
        user_id = uid_match.group(1).decode("ascii") if uid_match else ""
    except Exception:
        user_id = ""
    if user_id and not user_id.isdigit():
        user_id = ""
    return user_id


def cookie_embedded_identity(cookie: str) -> tuple[str, str]:
    """Read the (username, user_id) Roblox embeds inside the cookie token.

    `.ROBLOSECURITY` payloads carry protobuf fields `uname` and `uid`, so a
    cookie-only paste (no ``username:`` prefix) can still resolve its owner
    without network. Returns ("", "") when absent or unparseable.

    The identity is self-asserted by the token, so it is only ever used to
    *name* an account for display and public-API checks, never to prove a
    cookie is valid.
    """
    token = str(cookie or "").strip()
    if not token:
        return "", ""
    for candidate in _cookie_candidates(token):
        raw = _decode_cookie_payload(candidate)
        if raw is None:
            continue
        username = _decode_cookie_name(raw)
        user_id = _decode_cookie_uid(raw)
        if username or user_id:
            return username, user_id
    return "", ""


def _record_cookie(record: Any) -> str:
    return str((record or {}).get("cookie") or "").strip()


def _record_username(record: Any) -> str:
    return str((record or {}).get("username") or "").strip()


def username_for_cookie_in_store(cookie: str) -> str:
    """Find the stored username that owns this cookie.

    Lets a cookie-only paste resolve an identity even when the line carries
    no "username:" prefix, so the ban check by name can still run.
    """
    token = str(cookie or "").strip()
    if not token:
        return ""
    try:
        for record in ACCOUNT_STORE.read_records(include_cookies=True):
            if _record_cookie(record) != token:
                continue
            name = _record_username(record)
            if name:
                return name
    except Exception:
        "intentional: ignore exception"
    return ""


def _resolve_cookie_name(cookie: str, username_hint: str) -> str:
    return (
        str(username_hint or "").strip()
        or username_for_cookie_in_store(cookie)
        or cookie_embedded_identity(cookie)[0]
    )


def resolve_ban_for_dead_cookie(cookie: str, username_hint: str = "", timeout: float = 8.0) -> tuple[bool | None, str, str]:
    """Check ban for a cookie that can no longer authenticate.

    The dead cookie cannot prove anything, so fall back to the public API by
    username. Returns (is_banned_or_None, username, user_id). None = unknown.
    """
    name = _resolve_cookie_name(cookie, username_hint)
    if not name:
        return None, "", ""
    banned, uid, _detail = fetch_ban_status_by_username(name, timeout=timeout)
    return banned, name, uid


def moderated_only_detail(detail: str) -> bool:
    """True when a failure detail claims moderation but names no explicit ban.

    A 403 "User is moderated" response is ambiguous on its own: it fits a
    banned account just as well as a verification-locked one. Callers must
    resolve it via resolve_moderated_dead_cookie instead of treating it as
    a ban outright.
    """
    t = str(detail or "").lower()
    if "moderat" not in t:
        return False
    if "suspend" in t:
        return False
    if "account banned" in t or "roblox ban" in t or "user is banned" in t:
        return False
    compact = t.replace(" ", "").replace("_", "").replace("-", "")
    if "isbanned" in compact or "terminat" in t:
        return False
    return True


def _uid_text(uid: Any) -> str:
    return str(uid or "")


def resolve_moderated_dead_cookie(
    cookie: str, username_hint: str = "", timeout: float = 8.0
) -> tuple[str | None, str, str, str]:
    """Disambiguate a dead cookie answered 403 "User is moderated".

    Returns (verdict, detail, username, user_id) with verdict in
    {"banned", "locked", None}. "locked" means the public profile proves
    the account is alive and not banned, so the moderation response comes
    from a non-ban hold (verification lock or similar). None = unknown.
    """
    name = _resolve_cookie_name(cookie, username_hint)
    if not name:
        return None, "", "", ""
    try:
        banned, uid, ban_detail = fetch_ban_status_by_username(name, timeout=timeout)
    except Exception:
        return None, "", name, ""
    if banned is True:
        return "banned", (ban_detail or "Account banned (Roblox isBanned=true)"), name, _uid_text(uid)
    if banned is False:
        return "locked", LOCKED_BLOCK_REASON, name, _uid_text(uid)
    return None, "", name, _uid_text(uid)


def moderated_verdict(
    cookie: str, username_hint: str, detail: str
) -> tuple[str, str, str, str]:
    """Classify a bare 403 "User is moderated" answer.

    Returns (verdict, detail, username, user_id). verdict is "locked" when
    the public profile proves the account is alive, "banned" when it proves
    a ban, "unknown" when that cannot be checked right now, or "" when the
    detail names an explicit ban and needs no probe.
    """
    if not moderated_only_detail(detail):
        return "", "", "", ""
    try:
        verdict, md, name, uid = resolve_moderated_dead_cookie(cookie, username_hint)
    except Exception:
        return "unknown", "", "", ""
    if verdict in ("locked", "banned"):
        return verdict, md, name, uid
    return "unknown", "", name, uid


def _sleep_delay(delay: Any) -> None:
    try:
        time.sleep(max(0.0, float(delay or 0.0)))
    except Exception:
        "intentional: ignore exception"


def _is_moderation_probe(status: Any, body: Any) -> bool:
    text = str(body or "").lower()
    return int(status or 0) == 403 and "moderat" in text and "suspend" not in text


def _moderation_probe(client: RobloxHTTP, timeout: float = 12.0) -> tuple[int, str]:
    try:
        status, body, _headers = client.request(
            USERS_BASE + "v1/users/authenticated",
            method="GET",
            timeout=timeout,
            retry_csrf=False,
        )
    except Exception:
        return 0, ""
    if _is_moderation_probe(status, body):
        return int(status or 0), str(body or "")
    return 0, ""


def reprobe_moderation_response(cookie: str, attempts: int = 3, delay: float = 1.5, timeout: float = 12.0) -> tuple[int, str]:
    """Re-ask the authenticated endpoint a few times for a dead cookie.

    Roblox sometimes answers the same dead token with plain 401 and
    sometimes with 403 "User is moderated". Returns the first moderation
    indicating (status, body), else (0, ""). Only used when another signal
    (e.g. a gated password login) already suggests an account hold, so
    healthy expired cookies never pay the extra calls.

    ``timeout`` is the per-request timeout in seconds; it defaults to the
    same 12s the HTTP layer uses.
    """
    token = str(cookie or "").strip()
    if not token:
        return 0, ""
    tries = max(1, min(5, int(attempts or 3)))
    try:
        client = RobloxHTTP(token)
    except Exception:
        return 0, ""
    for _ in range(tries):
        status, body = _moderation_probe(client, timeout=timeout)
        if status:
            return status, body
        _sleep_delay(delay)
    return 0, ""
