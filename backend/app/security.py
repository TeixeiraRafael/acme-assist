"""OIDC / Keycloak JWT validation.

The API trusts a token only when its RS256 signature verifies against Keycloak's
JWKS and its issuer and audience match the configuration.
"""
from dataclasses import dataclass, field
from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.concurrency import run_in_threadpool

from app.config import settings

ADMIN_ROLE = "admin"

# Fetches and caches Keycloak's signing keys. A short timeout keeps a slow
# Keycloak from tying up a worker thread per request.
_jwks_client = jwt.PyJWKClient(settings.oidc_jwks_url, timeout=3, cache_keys=True)
_bearer = HTTPBearer(auto_error=True)


@dataclass(frozen=True)
class CurrentUser:
    subject: str
    username: str
    email: str | None = None
    given_name: str | None = None
    family_name: str | None = None
    roles: tuple[str, ...] = field(default_factory=tuple)

    @property
    def is_admin(self) -> bool:
        return ADMIN_ROLE in self.roles


def _decode(token: str) -> dict[str, Any]:
    try:
        signing_key = _jwks_client.get_signing_key_from_jwt(token)
        claims: dict[str, Any] = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.oidc_audience,
            issuer=settings.oidc_issuer,
            options={"require": ["exp", "iat", "sub"]},
        )
        return claims
    except jwt.PyJWKClientConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Identity provider unreachable; could not verify the token.",
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def user_from_claims(claims: dict[str, Any]) -> CurrentUser:
    roles = claims.get("realm_access", {}).get("roles", [])
    return CurrentUser(
        subject=str(claims["sub"]),
        username=str(claims.get("preferred_username", claims["sub"])),
        email=claims.get("email"),
        given_name=claims.get("given_name"),
        family_name=claims.get("family_name"),
        roles=tuple(str(r) for r in roles),
    )


async def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)],
) -> CurrentUser:
    # PyJWKClient does blocking network I/O; keep it off the event loop.
    claims = await run_in_threadpool(_decode, creds.credentials)
    return user_from_claims(claims)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


async def require_admin(user: CurrentUserDep) -> CurrentUser:
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Requires the admin role")
    return user


AdminUserDep = Annotated[CurrentUser, Depends(require_admin)]
