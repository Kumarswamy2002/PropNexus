from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from backend.app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_bearer = HTTPBearer(auto_error=False)

# Standard RBAC Permission Matrix for Real Estate Platform
ROLE_PERMISSIONS: Dict[str, List[str]] = {
    "SUPER_ADMIN": [
        "*", "org:manage", "users:manage", "roles:manage", "leads:all", "properties:all",
        "inventory:override", "finance:all", "commissions:all", "audit:view", "workflows:manage"
    ],
    "ORG_ADMIN": [
        "org:view", "org:update", "users:manage", "teams:manage", "leads:all", "customers:all",
        "properties:all", "inventory:manage", "matching:view", "pipeline:manage", "bookings:approve",
        "finance:manage", "commissions:manage", "partners:manage", "workflows:manage", "analytics:view", "audit:view"
    ],
    "SALES_MANAGER": [
        "leads:read", "leads:assign", "leads:update", "customers:all", "properties:read", "inventory:view",
        "matching:use", "site_visits:manage", "pipeline:manage", "bookings:create", "bookings:review",
        "finance:view", "commissions:view_team", "partners:view", "analytics:view_team"
    ],
    "SALES_AGENT": [
        "leads:read_assigned", "leads:update_assigned", "customers:assigned", "properties:read", "inventory:hold",
        "matching:use", "site_visits:create", "site_visits:update", "pipeline:update_assigned", "bookings:create",
        "commissions:view_self", "documents:upload", "tasks:manage"
    ],
    "BROKER": [
        "partner:dashboard", "leads:submit", "leads:view_referred", "inventory:view_available",
        "bookings:view_referred", "commissions:view_self", "documents:view_project"
    ],
    "CUSTOMER": [
        "customer:portal", "properties:search", "properties:save", "matching:view_self",
        "site_visits:request", "bookings:view_self", "payments:view_self", "documents:view_self"
    ]
}

import hashlib
import secrets

def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False
    if hashed_password.startswith("pbkdf2_sha256$"):
        parts = hashed_password.split("$")
        if len(parts) != 3:
            return False
        salt = parts[1]
        key = hashlib.pbkdf2_hmac('sha256', plain_password.encode('utf-8'), salt.encode('utf-8'), 100000)
        return secrets.compare_digest(key.hex(), parts[2])
    return plain_password == hashed_password

def get_password_hash(password: str) -> str:
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return f"pbkdf2_sha256${salt}${key.hex()}"

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None
