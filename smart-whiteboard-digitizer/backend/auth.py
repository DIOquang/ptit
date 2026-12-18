"""
Authentication utilities: JWT token management and password hashing.
"""
import logging
import os
import secrets
import jwt
import bcrypt
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# JWT Configuration
_logger = logging.getLogger(__name__)
_WEAK_SECRETS = {"boardvision-secret-key-change-in-production", "changeme", "secret"}


def _load_jwt_secret() -> str:
    """
    Không có giá trị mặc định cố định: thiếu JWT_SECRET thì sinh khóa ngẫu nhiên
    cho phiên chạy (token hết hiệu lực khi khởi động lại); khóa yếu thì từ chối chạy.
    """
    value = os.getenv("JWT_SECRET", "").strip()
    if not value:
        if int(os.getenv("WEB_CONCURRENCY", "1")) > 1:
            raise RuntimeError("JWT_SECRET is required when WEB_CONCURRENCY > 1")
        _logger.warning("JWT_SECRET is not set; using a random per-process secret")
        return secrets.token_urlsafe(48)
    if value in _WEAK_SECRETS or len(value) < 32:
        raise RuntimeError("JWT_SECRET must be a random string of at least 32 characters")
    return value


JWT_SECRET = _load_jwt_secret()
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: str, role: str) -> str:
    """Create a JWT access token."""
    payload = {
        "sub": user_id,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """FastAPI dependency to get the current authenticated user from JWT."""
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = decode_token(credentials.credentials)
    return {"user_id": payload["sub"], "role": payload["role"]}


def require_role(required_role: str):
    """Factory for a FastAPI dependency that checks the user's role."""

    async def role_checker(
        current_user: dict = Depends(get_current_user),
    ) -> dict:
        if current_user["role"] != required_role:
            raise HTTPException(
                status_code=403,
                detail=f"Access denied. Required role: {required_role}",
            )
        return current_user

    return role_checker
