"""认证与安全工具：bcrypt 密码哈希 + JWT 双令牌（access / refresh）。"""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings
from app.core.exceptions import InvalidTokenError, TokenExpiredError, ValidationError

# bcrypt 单密码上限 72 字节，超出部分会被静默截断，此处显式拦截避免哈希碰撞。
_BCRYPT_MAX_BYTES = 72

_TOKEN_TYPE_ACCESS = "access"
_TOKEN_TYPE_REFRESH = "refresh"


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")
    if len(raw) > _BCRYPT_MAX_BYTES:
        raise ValidationError("密码过长")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def _create_token(user_id: str, token_type: str, expires_delta: timedelta) -> str:
    if not settings.jwt.secret_key:
        raise RuntimeError("JWT 密钥未配置：请通过环境变量 JWT__SECRET_KEY 注入")
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.jwt.secret_key, algorithm=settings.jwt.algorithm)


def create_access_token(user_id: str) -> str:
    """短期访问令牌（默认 30 分钟）。"""
    return _create_token(user_id, _TOKEN_TYPE_ACCESS, timedelta(minutes=settings.jwt.access_token_expire_minutes))


def create_refresh_token(user_id: str) -> str:
    """刷新令牌（默认 7 天），仅用于换发新访问令牌。"""
    return _create_token(user_id, _TOKEN_TYPE_REFRESH, timedelta(days=settings.jwt.refresh_token_expire_days))


def decode_token(token: str, expected_type: str) -> dict:
    """解码并校验 JWT（签名 + 过期 + 令牌类型），返回 payload。"""
    try:
        payload = jwt.decode(token, settings.jwt.secret_key, algorithms=[settings.jwt.algorithm])
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError()
    except jwt.InvalidTokenError:
        raise InvalidTokenError()
    if payload.get("type") != expected_type:
        raise InvalidTokenError("令牌类型错误")
    return payload
