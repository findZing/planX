"""Cryptographic helpers for password hashing, JWT tokens, MCP PATs, and OAuth PKCE."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Tuple

import jwt

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedError

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32


def hash_password(password: str) -> str:
    """Hash a plaintext password using salted scrypt (OWASP-recommended KDF).

    Args:
        password: Raw user password string.

    Returns:
        Encoded password hash formatted as `scrypt$<n>$<r>$<p>$<salt_b64>$<digest_b64>`.
    """
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii")
    digest_b64 = base64.urlsafe_b64encode(derived).decode("ascii")
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt_b64}${digest_b64}"


def verify_password(password: str, stored_hash: Optional[str]) -> bool:
    """Verify a plaintext password against a stored scrypt hash in constant time.

    Args:
        password: Raw candidate password.
        stored_hash: Stored hash string from User.password_hash.

    Returns:
        True if the password matches, False otherwise.
    """
    if not stored_hash or not password:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False
    try:
        n_val = int(parts[1])
        r_val = int(parts[2])
        p_val = int(parts[3])
        salt = base64.urlsafe_b64decode(parts[4].encode("ascii"))
        expected = base64.urlsafe_b64decode(parts[5].encode("ascii"))
    except (ValueError, TypeError):
        return False

    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n_val,
        r=r_val,
        p=p_val,
        dklen=len(expected),
    )
    return hmac.compare_digest(derived, expected)


def hash_opaque_token(raw_token: str) -> str:
    """Compute a deterministic SHA-256 hex digest for storing high-entropy opaque tokens.

    Args:
        raw_token: Raw secret token string (refresh token or MCP PAT).

    Returns:
        64-character lowercase SHA-256 hex digest.
    """
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_refresh_token() -> Tuple[str, str]:
    """Generate a high-entropy refresh token and its SHA-256 digest.

    Returns:
        Tuple of (raw_token, sha256_hex_digest).
    """
    raw = secrets.token_urlsafe(48)
    return raw, hash_opaque_token(raw)


def generate_mcp_token() -> Tuple[str, str, str]:
    """Generate a new planX MCP Personal Access Token using the configured prefix.

    Returns:
        Tuple of (raw_token, display_prefix, sha256_hex_digest).
    """
    prefix_head = get_settings().mcp_token_prefix
    raw = f"{prefix_head}{secrets.token_urlsafe(32)}"
    prefix = raw[: len(prefix_head) + 8]
    return raw, prefix, hash_opaque_token(raw)


def create_access_token(user_id: uuid.UUID, username: str) -> str:
    """Mint a short-lived JWT access token for Web/REST authentication.

    Args:
        user_id: Authenticated User UUID.
        username: Authenticated username for lightweight diagnostics.

    Returns:
        Encoded JWT string.
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=settings.auth_access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "username": username,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires.timestamp()),
    }
    return jwt.encode(payload, settings.auth_secret_key, algorithm=settings.auth_jwt_algorithm)


def decode_access_token(token: str) -> uuid.UUID:
    """Validate and decode a planX JWT access token into a User UUID.

    Args:
        token: Encoded JWT string.

    Returns:
        Parsed User UUID from the `sub` claim.

    Raises:
        UnauthorizedError: If the token is invalid, expired, or has an unexpected type.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.auth_secret_key,
            algorithms=[settings.auth_jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Access token has expired.", code="TOKEN_EXPIRED") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Invalid access token.", code="INVALID_TOKEN") from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise UnauthorizedError("Invalid access token payload.", code="INVALID_TOKEN")

    try:
        return uuid.UUID(str(payload["sub"]))
    except ValueError as exc:
        raise UnauthorizedError("Invalid subject claim in access token.", code="INVALID_TOKEN") from exc


def create_signed_state_token(
    data: dict[str, Any],
    expires_seconds: Optional[int] = None,
) -> str:
    """Sign a short-lived OAuth state payload inside a JWT for HttpOnly cookie storage.

    Args:
        data: Dictionary containing state, nonce, pkce_verifier, mode, next, etc.
        expires_seconds: Optional lifetime override in seconds (defaults to Settings.auth_oauth_state_ttl_seconds).

    Returns:
        Signed JWT state string.
    """
    settings = get_settings()
    ttl = (
        expires_seconds
        if expires_seconds is not None
        else settings.auth_oauth_state_ttl_seconds
    )
    now = datetime.now(timezone.utc)
    payload = {
        **data,
        "type": "oauth_state",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl)).timestamp()),
    }
    return jwt.encode(payload, settings.auth_secret_key, algorithm=settings.auth_jwt_algorithm)


def decode_signed_state_token(token: str) -> dict[str, Any]:
    """Verify and decode a signed OAuth state cookie token.

    Args:
        token: Signed JWT state string from HttpOnly cookie.

    Returns:
        Decoded state dictionary.

    Raises:
        UnauthorizedError: If the state token is missing, expired, or tampered with.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.auth_secret_key,
            algorithms=[settings.auth_jwt_algorithm],
        )
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("OAuth state expired or invalid.", code="OAUTH_STATE_INVALID") from exc
    if payload.get("type") != "oauth_state":
        raise UnauthorizedError("OAuth state payload invalid.", code="OAUTH_STATE_INVALID")
    return payload


def generate_pkce_pair() -> Tuple[str, str]:
    """Generate an RFC 7636 PKCE code_verifier and S256 code_challenge pair.

    Returns:
        Tuple of (code_verifier, code_challenge).
    """
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge
