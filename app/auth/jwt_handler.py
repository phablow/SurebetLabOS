"""JWT token generation, validation, and management."""

import jwt
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from functools import lru_cache

# Get secret key from environment or use default
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

# Token expiry times
ACCESS_TOKEN_EXPIRY = timedelta(hours=1)  # 1 hour
REFRESH_TOKEN_EXPIRY = timedelta(days=7)  # 7 days


class JWTError(Exception):
    """Base JWT error."""
    pass


class TokenExpiredError(JWTError):
    """Token has expired."""
    pass


class InvalidTokenError(JWTError):
    """Token is invalid or malformed."""
    pass


# Simple in-memory token blacklist (replace with Redis in production)
TOKEN_BLACKLIST = set()


def generate_tokens(user_id: int, username: str, role: str = "user") -> Dict[str, str]:
    """
    Generate access and refresh tokens for a user.
    
    Args:
        user_id: User ID
        username: Username
        role: User role (user, admin, analyst)
    
    Returns:
        Dictionary with 'access_token' and 'refresh_token'
    
    Raises:
        JWTError: If token generation fails
    """
    try:
        now = datetime.utcnow()
        
        # Access token payload
        access_payload = {
            "sub": str(user_id),  # JWT spec requires sub to be a string
            "username": username,
            "role": role,
            "iat": now,
            "exp": now + ACCESS_TOKEN_EXPIRY,
            "type": "access",
        }
        
        # Refresh token payload
        refresh_payload = {
            "sub": str(user_id),  # JWT spec requires sub to be a string
            "username": username,
            "role": role,
            "iat": now,
            "exp": now + REFRESH_TOKEN_EXPIRY,
            "type": "refresh",
        }
        
        # Generate tokens
        access_token = jwt.encode(
            access_payload,
            SECRET_KEY,
            algorithm="HS256"
        )
        
        refresh_token = jwt.encode(
            refresh_payload,
            SECRET_KEY,
            algorithm="HS256"
        )
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": int(ACCESS_TOKEN_EXPIRY.total_seconds()),
        }
    
    except Exception as e:
        raise JWTError(f"Token generation failed: {str(e)}")


def validate_token(token: str) -> Dict:
    """
    Validate and decode a JWT token.
    
    Args:
        token: JWT token string
    
    Returns:
        Token payload dictionary
    
    Raises:
        InvalidTokenError: If token is invalid or malformed
        TokenExpiredError: If token has expired
        JWTError: If validation fails
    """
    if not token:
        raise InvalidTokenError("Token is required")
    
    # Remove "Bearer " prefix if present
    if token.startswith("Bearer "):
        token = token[7:]
    
    # Check if token is blacklisted
    if is_token_revoked(token):
        raise InvalidTokenError("Token has been revoked")
    
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=["HS256"]
        )
        return payload
    
    except jwt.ExpiredSignatureError:
        raise TokenExpiredError("Token has expired")
    
    except jwt.InvalidTokenError as e:
        raise InvalidTokenError(f"Invalid token: {str(e)}")
    
    except Exception as e:
        raise JWTError(f"Token validation failed: {str(e)}")


def refresh_access_token(refresh_token: str) -> str:
    """
    Generate a new access token from a valid refresh token.
    
    Args:
        refresh_token: Valid refresh token
    
    Returns:
        New access token string
    
    Raises:
        InvalidTokenError: If refresh token is invalid
        TokenExpiredError: If refresh token has expired
        JWTError: If refresh fails
    """
    try:
        # Validate refresh token
        payload = validate_token(refresh_token)
        
        # Ensure it's a refresh token
        if payload.get("type") != "refresh":
            raise InvalidTokenError("Token is not a refresh token")
        
        # Generate new access token
        tokens = generate_tokens(
            user_id=int(payload["sub"]),  # Convert from string back to int
            username=payload["username"],
            role=payload.get("role", "user")
        )
        
        return tokens["access_token"]
    
    except TokenExpiredError:
        raise TokenExpiredError("Refresh token has expired. Please login again")
    except InvalidTokenError:
        raise InvalidTokenError("Invalid refresh token")


def revoke_token(token: str) -> None:
    """
    Revoke a token by adding it to blacklist.
    
    Args:
        token: Token to revoke
    """
    if token.startswith("Bearer "):
        token = token[7:]
    
    TOKEN_BLACKLIST.add(token)


def is_token_revoked(token: str) -> bool:
    """
    Check if a token has been revoked.
    
    Args:
        token: Token to check
    
    Returns:
        True if token is revoked, False otherwise
    """
    if token.startswith("Bearer "):
        token = token[7:]
    
    return token in TOKEN_BLACKLIST


def extract_user_id_from_token(token: str) -> int:
    """
    Extract user_id from a valid token.
    
    Args:
        token: Valid JWT token
    
    Returns:
        User ID
    
    Raises:
        InvalidTokenError: If token is invalid
    """
    payload = validate_token(token)
    return int(payload["sub"])  # Convert from string back to int


def get_token_role(token: str) -> str:
    """
    Extract role from a valid token.
    
    Args:
        token: Valid JWT token
    
    Returns:
        User role (user, admin, analyst)
    
    Raises:
        InvalidTokenError: If token is invalid
    """
    payload = validate_token(token)
    return payload.get("role", "user")
