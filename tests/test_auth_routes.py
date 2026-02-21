"""Tests for authentication routes (login, logout, refresh, profile)."""

import pytest
from datetime import datetime
from flask import json
from app import create_app, db
from app.models.user import User


@pytest.fixture
def app():
    """Create test app with in-memory database."""
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()


class TestAuthLogin:
    """Test /api/auth/login endpoint."""
    
    def test_login_success(self, client, app):
        """Test successful login returns tokens."""
        # Create test user
        user = User(username="john", email="john@example.com", password="securepass123")
        db.session.add(user)
        db.session.commit()
        
        # Login
        response = client.post("/api/auth/login", json={
            "username": "john",
            "password": "securepass123"
        })
        
        assert response.status_code == 200
        data = response.get_json()
        
        # Verify response structure
        assert "access_token" in data
        assert "refresh_token" in data
        assert "expires_in" in data
        assert "user" in data
        
        # Verify user data
        assert data["user"]["username"] == "john"
        assert data["user"]["email"] == "john@example.com"
        assert data["user"]["role"] == "user"
        assert data["user"]["id"] == user.id
    
    def test_login_invalid_username(self, client):
        """Test login with non-existent username."""
        response = client.post("/api/auth/login", json={
            "username": "nonexistent",
            "password": "anypassword"
        })
        
        assert response.status_code == 401
        data = response.get_json()
        assert data["error"]["code"] == "UNAUTHORIZED"
        assert "Invalid username or password" in data["error"]["message"]
    
    def test_login_invalid_password(self, client, app):
        """Test login with wrong password."""
        # Create test user
        user = User(username="alice", email="alice@example.com", password="correctpass123")
        db.session.add(user)
        db.session.commit()
        
        # Try login with wrong password
        response = client.post("/api/auth/login", json={
            "username": "alice",
            "password": "wrongpass123"
        })
        
        assert response.status_code == 401
        data = response.get_json()
        assert "Invalid username or password" in data["error"]["message"]
    
    def test_login_missing_username(self, client):
        """Test login without username field."""
        response = client.post("/api/auth/login", json={
            "password": "somepass123"
        })
        
        assert response.status_code == 400
        data = response.get_json()
        assert data["error"]["code"] == "VALIDATION_ERROR"
        assert "Username is required" in data["error"]["message"]
    
    def test_login_missing_password(self, client, app):
        """Test login without password field."""
        user = User(username="bob", email="bob@example.com", password="pass123")
        db.session.add(user)
        db.session.commit()
        
        response = client.post("/api/auth/login", json={
            "username": "bob"
        })
        
        assert response.status_code == 400
        data = response.get_json()
        assert data["error"]["code"] == "VALIDATION_ERROR"
        assert "Password is required" in data["error"]["message"]
    
    def test_login_inactive_user(self, client, app):
        """Test login with inactive account."""
        user = User(username="inactive", email="inactive@example.com", password="pass123")
        user.is_active = False
        db.session.add(user)
        db.session.commit()
        
        response = client.post("/api/auth/login", json={
            "username": "inactive",
            "password": "pass123"
        })
        
        assert response.status_code == 401
        data = response.get_json()
        assert "Account is inactive" in data["error"]["message"]
    
    def test_login_locked_account(self, client, app):
        """Test login with locked account."""
        user = User(username="locked", email="locked@example.com", password="pass123")
        user.is_locked = True
        db.session.add(user)
        db.session.commit()
        
        response = client.post("/api/auth/login", json={
            "username": "locked",
            "password": "pass123"
        })
        
        assert response.status_code == 401
        data = response.get_json()
        assert "Account is locked" in data["error"]["message"]
    
    def test_login_updates_last_login(self, client, app):
        """Test that login updates user's last_login timestamp."""
        user = User(username="tracker", email="tracker@example.com", password="pass123")
        db.session.add(user)
        db.session.commit()
        
        # Login should update last_login
        response = client.post("/api/auth/login", json={
            "username": "tracker",
            "password": "pass123"
        })
        
        assert response.status_code == 200
        
        # Verify last_login was updated
        user_after = User.query.filter_by(username="tracker").first()
        assert user_after.last_login is not None
    
    def test_login_with_admin_role(self, client, app):
        """Test login returns correct role for admin users."""
        user = User(username="admin_user", email="admin@example.com", password="pass123")
        user.role = "admin"
        db.session.add(user)
        db.session.commit()
        
        response = client.post("/api/auth/login", json={
            "username": "admin_user",
            "password": "pass123"
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert data["user"]["role"] == "admin"


class TestAuthRefresh:
    """Test /api/auth/refresh endpoint."""
    
    def test_refresh_token_success(self, client, app):
        """Test refreshing access token with valid refresh token."""
        # Create user and login to get tokens
        user = User(username="refresher", email="refresher@example.com", password="pass123")
        db.session.add(user)
        db.session.commit()
        
        login_response = client.post("/api/auth/login", json={
            "username": "refresher",
            "password": "pass123"
        })
        
        # login_response returns tokens directly (not wrapped)
        refresh_token = login_response.get_json()["refresh_token"]
        
        # Request new access token
        response = client.post("/api/auth/refresh", json={
            "refresh_token": refresh_token
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert "access_token" in data
        assert "expires_in" in data
        assert data["expires_in"] == 3600
    
    def test_refresh_missing_token(self, client):
        """Test refresh without providing refresh_token."""
        response = client.post("/api/auth/refresh", json={})
        
        assert response.status_code == 400
        data = response.get_json()
        assert "Refresh token is required" in data["error"]["message"]
    
    def test_refresh_invalid_token(self, client):
        """Test refresh with invalid token."""
        response = client.post("/api/auth/refresh", json={
            "refresh_token": "invalid.jwt.token"
        })
        
        assert response.status_code == 401
        data = response.get_json()
        assert data["error"]["code"] == "UNAUTHORIZED"


class TestAuthLogout:
    """Test /api/auth/logout endpoint."""
    
    def test_logout_success(self, client, app):
        """Test successful logout revokes token."""
        # Create user and login
        user = User(username="logout_user", email="logout@example.com", password="pass123")
        db.session.add(user)
        db.session.commit()
        
        login_response = client.post("/api/auth/login", json={
            "username": "logout_user",
            "password": "pass123"
        })
        
        access_token = login_response.get_json()["access_token"]
        
        # Logout
        response = client.post("/api/auth/logout", headers={
            "Authorization": f"Bearer {access_token}"
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert "Logged out successfully" in data["message"]
    
    def test_logout_missing_token(self, client):
        """Test logout without Authorization header."""
        response = client.post("/api/auth/logout")
        
        assert response.status_code == 401
        data = response.get_json()
        assert data["error"]["code"] == "UNAUTHORIZED"
    
    def test_logout_invalid_header_format(self, client, app):
        """Test logout with invalid Authorization header format."""
        user = User(username="format_user", email="format@example.com", password="pass123")
        db.session.add(user)
        db.session.commit()
        
        login_response = client.post("/api/auth/login", json={
            "username": "format_user",
            "password": "pass123"
        })
        
        access_token = login_response.get_json()["access_token"]
        
        # Use invalid header format
        response = client.post("/api/auth/logout", headers={
            "Authorization": f"Token {access_token}"  # Should be "Bearer"
        })
        
        assert response.status_code == 401


class TestAuthMe:
    """Test /api/auth/me endpoint (get current user profile)."""
    
    def test_get_current_user_success(self, client, app):
        """Test getting current user profile."""
        # Create user and login
        user = User(username="profile_user", email="profile@example.com", password="pass123")
        user.role = "analyst"
        db.session.add(user)
        db.session.commit()
        
        login_response = client.post("/api/auth/login", json={
            "username": "profile_user",
            "password": "pass123"
        })
        
        access_token = login_response.get_json()["access_token"]
        
        # Get current user
        response = client.get("/api/auth/me", headers={
            "Authorization": f"Bearer {access_token}"
        })
        
        assert response.status_code == 200
        data = response.get_json()
        
        # Verify user data
        assert data["user"]["username"] == "profile_user"
        assert data["user"]["email"] == "profile@example.com"
        assert data["user"]["role"] == "analyst"
        assert data["user"]["id"] == user.id
        assert data["user"]["is_active"] is True
        assert data["user"]["is_locked"] is False
    
    def test_get_current_user_missing_token(self, client):
        """Test /me without Authorization header."""
        response = client.get("/api/auth/me")
        
        assert response.status_code == 401
        data = response.get_json()
        assert data["error"]["code"] == "UNAUTHORIZED"
    
    def test_get_current_user_invalid_token(self, client):
        """Test /me with invalid token."""
        response = client.get("/api/auth/me", headers={
            "Authorization": "Bearer invalid.token.here"
        })
        
        assert response.status_code == 401
    
    def test_get_current_user_includes_last_login(self, client, app):
        """Test that /me includes last_login timestamp."""
        user = User(username="login_tracker", email="tracker@example.com", password="pass123")
        db.session.add(user)
        db.session.commit()
        
        # Login first
        client.post("/api/auth/login", json={
            "username": "login_tracker",
            "password": "pass123"
        })
        
        # Get user immediately after login
        user_after = User.query.filter_by(username="login_tracker").first()
        access_token = client.post("/api/auth/login", json={
            "username": "login_tracker",
            "password": "pass123"
        }).get_json()["access_token"]
        
        response = client.get("/api/auth/me", headers={
            "Authorization": f"Bearer {access_token}"
        })
        
        assert response.status_code == 200
        data = response.get_json()
        assert data["user"]["last_login"] is not None


class TestAuthTokenStructure:
    """Test JWT token structure and content."""
    
    def test_access_token_has_correct_claims(self, client, app):
        """Test that access token contains expected claims."""
        import jwt
        
        user = User(username="token_user", email="token@example.com", password="pass123")
        user.role = "analyst"
        db.session.add(user)
        db.session.commit()
        
        response = client.post("/api/auth/login", json={
            "username": "token_user",
            "password": "pass123"
        })
        
        access_token = response.get_json()["access_token"]
        
        # Decode token (without verification for testing)
        decoded = jwt.decode(access_token, options={"verify_signature": False})
        
        # Verify claims exist
        assert "sub" in decoded  # user_id
        assert "username" in decoded
        assert "role" in decoded
        assert "exp" in decoded  # expiration
        assert "iat" in decoded  # issued at
        assert "type" in decoded  # token type
        assert decoded["type"] == "access"
    
    def test_refresh_token_has_correct_claims(self, client, app):
        """Test that refresh token contains expected claims."""
        import jwt
        
        user = User(username="refresh_token_user", email="refresh@example.com", password="pass123")
        db.session.add(user)
        db.session.commit()
        
        response = client.post("/api/auth/login", json={
            "username": "refresh_token_user",
            "password": "pass123"
        })
        
        refresh_token = response.get_json()["refresh_token"]
        
        # Decode token
        decoded = jwt.decode(refresh_token, options={"verify_signature": False})
        
        # Verify claims
        assert "sub" in decoded
        assert "username" in decoded
        assert "role" in decoded
        assert "type" in decoded
        assert decoded["type"] == "refresh"
    
    def test_tokens_have_different_expiry(self, client, app):
        """Test that access and refresh tokens have different expiry times."""
        import jwt
        
        user = User(username="expiry_user", email="expiry@example.com", password="pass123")
        db.session.add(user)
        db.session.commit()
        
        response = client.post("/api/auth/login", json={
            "username": "expiry_user",
            "password": "pass123"
        })
        
        data = response.get_json()
        access_token = data["access_token"]
        refresh_token = data["refresh_token"]
        
        # Decode both tokens
        access_decoded = jwt.decode(access_token, options={"verify_signature": False})
        refresh_decoded = jwt.decode(refresh_token, options={"verify_signature": False})
        
        # Access token should expire much sooner than refresh token
        access_exp = access_decoded["exp"]
        refresh_exp = refresh_decoded["exp"]
        
        # Refresh should be valid much longer (7 days vs 1 hour)
        assert refresh_exp > access_exp


class TestAuthErrorHandling:
    """Test error handling in auth endpoints."""
    
    def test_login_empty_json(self, client):
        """Test login with empty JSON body."""
        response = client.post("/api/auth/login", json={})
        
        assert response.status_code == 400
        data = response.get_json()
        assert "required" in data["error"]["message"].lower()
    
    def test_login_none_json(self, client):
        """Test login with None JSON."""
        response = client.post("/api/auth/login", data="", content_type="application/json")
        
        # Should default to empty dict and fail validation
        assert response.status_code == 400
    
    def test_logout_token_revocation(self, client, app):
        """Test that logout token cannot be used for future requests."""
        user = User(username="revoke_user", email="revoke@example.com", password="pass123")
        db.session.add(user)
        db.session.commit()
        
        login_response = client.post("/api/auth/login", json={
            "username": "revoke_user",
            "password": "pass123"
        })
        
        login_data = login_response.get_json()
        # Handle both direct access and nested access
        if "access_token" in login_data:
            access_token = login_data["access_token"]
        else:
            access_token = login_data["data"]["access_token"]
        
        # Logout (revoke token)
        logout_response = client.post("/api/auth/logout", headers={
            "Authorization": f"Bearer {access_token}"
        })
        assert logout_response.status_code == 200
        
        # Try to use revoked token
        me_response = client.get("/api/auth/me", headers={
            "Authorization": f"Bearer {access_token}"
        })
        
        # Should be 401 since token is revoked
        assert me_response.status_code == 401
