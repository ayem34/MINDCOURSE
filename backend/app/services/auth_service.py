from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AuthenticationError, ConflictError
from app.core.security import (
    create_access_token,
    hash_password,
    hash_token,
    new_refresh_token,
    verify_password,
)
from app.models.user import User
from app.repositories import user_repository
from app.schemas.auth import RegisterRequest, TokenPair

INVALID_CREDENTIALS = "Email ou mot de passe incorrect."
INVALID_REFRESH = "Session expirée. Reconnecte-toi."


def _issue_tokens(db: Session, user: User) -> TokenPair:
    refresh = new_refresh_token()
    expires_at = datetime.now(timezone.utc) + timedelta(days=get_settings().refresh_token_days)
    user_repository.add_refresh_token(db, user.id, hash_token(refresh), expires_at)
    return TokenPair(access_token=create_access_token(user.id), refresh_token=refresh)


def register(db: Session, data: RegisterRequest) -> TokenPair:
    if user_repository.get_by_email(db, data.email):
        raise ConflictError("Un compte existe déjà avec cet email.")
    user = user_repository.create(db, data.email, data.full_name, hash_password(data.password))
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


def login(db: Session, email: str, password: str) -> TokenPair:
    user = user_repository.get_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        raise AuthenticationError(INVALID_CREDENTIALS)
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


def refresh(db: Session, refresh_token: str) -> TokenPair:
    """Échange un jeton de rafraîchissement contre une nouvelle paire.
    L'ancien jeton est révoqué (rotation) : il ne peut servir qu'une fois."""
    now = datetime.now(timezone.utc)
    token_hash = hash_token(refresh_token)
    stored = user_repository.get_refresh_token(db, token_hash)
    if stored is None or stored.revoked_at is not None or stored.expires_at <= now:
        raise AuthenticationError(INVALID_REFRESH)
    user = user_repository.get_by_id(db, stored.user_id)
    if user is None:
        raise AuthenticationError(INVALID_REFRESH)
    user_repository.revoke_refresh_token(db, token_hash, now)
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


def logout(db: Session, refresh_token: str) -> None:
    user_repository.revoke_refresh_token(db, hash_token(refresh_token), datetime.now(timezone.utc))
    db.commit()
