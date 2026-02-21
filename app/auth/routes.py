"""Authentication routes for JWT login, refresh, logout, and profile."""

from datetime import datetime
from flask import Blueprint, request, jsonify
from app import db
from app.models.user import User
from app.errors import ValidationError, UnauthorizedError, NotFoundError
from app.auth.jwt_handler import (
    generate_tokens,
    validate_token,
    refresh_access_token,
    revoke_token,
    extract_user_id_from_token,
)
from app.auth.decorators import login_required

# Create auth blueprint
auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Login endpoint to authenticate user and get JWT tokens.
    
    Request body:
        {
            "username": "string",
            "password": "string"
        }
    
    Response (200):
        {
            "access_token": "jwt_token",
            "refresh_token": "jwt_token",
            "expires_in": 3600,
            "user": {
                "id": 1,
                "username": "john",
                "email": "john@example.com",
                "role": "user"
            }
        }
    
    Raises:
        ValidationError: 400 - Missing or invalid credentials
        UnauthorizedError: 401 - Invalid credentials
        NotFoundError: 404 - User not found
    """
    data = request.get_json(silent=True) or {}
    
    # Validate required fields
    username = data.get("username", "").strip()
    password = data.get("password", "")
    
    if not username:
        raise ValidationError("Username is required", details={"field": "username"})
    if not password:
        raise ValidationError("Password is required", details={"field": "password"})
    
    # Find user by username
    user = User.query.filter_by(username=username).first()
    if not user:
        raise UnauthorizedError("Invalid username or password")
    
    # Check if account is locked
    if user.is_locked:
        raise UnauthorizedError("Account is locked")
    
    # Verify password
    if not user.check_password(password):
        raise UnauthorizedError("Invalid username or password")
    
    # Check if account is active
    if not user.is_active:
        raise UnauthorizedError("Account is inactive")
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    # Generate tokens
    tokens = generate_tokens(user.id, user.username, user.role)
    
    return jsonify({
        "access_token": tokens["access_token"],
        "refresh_token": tokens["refresh_token"],
        "expires_in": tokens["expires_in"],
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role
        }
    }), 200


@auth_bp.route("/refresh", methods=["POST"])
def refresh():
    """
    Refresh access token using refresh token.
    
    Request body:
        {
            "refresh_token": "jwt_token"
        }
    
    Response (200):
        {
            "access_token": "new_jwt_token",
            "expires_in": 3600
        }
    
    Raises:
        ValidationError: 400 - Missing refresh token
        UnauthorizedError: 401 - Invalid or expired refresh token
    """
    data = request.get_json() or {}
    
    refresh_token = data.get("refresh_token", "").strip()
    if not refresh_token:
        raise ValidationError("Refresh token is required", details={"field": "refresh_token"})
    
    try:
        # Validate and refresh token
        new_access_token = refresh_access_token(refresh_token)
        
        return jsonify({
            "access_token": new_access_token,
            "expires_in": 3600  # 1 hour in seconds
        }), 200
    except Exception as e:
        raise UnauthorizedError(f"Invalid or expired refresh token: {str(e)}")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout(user_id):
    """
    Logout endpoint to revoke JWT token.
    
    Requires: Authorization header with valid JWT token
    
    Response (200):
        {
            "message": "Logged out successfully"
        }
    
    Raises:
        UnauthorizedError: 401 - Invalid or missing token
    """
    # Get token from Authorization header
    auth_header = request.headers.get("Authorization", "")
    
    if not auth_header.startswith("Bearer "):
        raise UnauthorizedError("Invalid Authorization header format")
    
    token = auth_header[7:]  # Remove "Bearer " prefix
    
    try:
        # Revoke token
        revoke_token(token)
        
        return jsonify({
            "message": "Logged out successfully"
        }), 200
    except Exception as e:
        raise UnauthorizedError(f"Failed to logout: {str(e)}")


@auth_bp.route("/me", methods=["GET"])
@login_required
def get_current_user(user_id):
    """
    Get current authenticated user profile.
    
    Requires: Authorization header with valid JWT token
    
    Response (200):
        {
            "user": {
                "id": 1,
                "username": "john",
                "email": "john@example.com",
                "role": "user",
                "is_active": true,
                "is_locked": false,
                "last_login": "2026-02-18T10:30:00"
            }
        }
    
    Raises:
        UnauthorizedError: 401 - Invalid or missing token
        NotFoundError: 404 - Current user not found
    """
    user = User.query.get(user_id)
    
    if not user:
        raise NotFoundError("User", user_id)
    
    return jsonify({
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
            "is_locked": user.is_locked,
            "last_login": user.last_login.isoformat() if user.last_login else None
        }
    }), 200
