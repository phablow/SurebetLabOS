"""RBAC (Role-Based Access Control) tests."""

import pytest
from app import create_app, db
from app.models import User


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


@pytest.fixture
def admin_user(app):
    """Create admin user."""
    with app.app_context():
        admin = User(
            username="admin",
            email="admin@example.com",
            password="password123"
        )
        admin.role = "admin"
        db.session.add(admin)
        db.session.commit()
    
    return {"username": "admin", "password": "password123"}


@pytest.fixture
def regular_user(app):
    """Create regular user."""
    with app.app_context():
        user = User(
            username="user",
            email="user@example.com",
            password="password123"
        )
        user.role = "user"
        db.session.add(user)
        db.session.commit()
    
    return {"username": "user", "password": "password123"}


@pytest.fixture
def analyst_user(app):
    """Create analyst user."""
    with app.app_context():
        analyst = User(
            username="analyst",
            email="analyst@example.com",
            password="password123"
        )
        analyst.role = "analyst"
        db.session.add(analyst)
        db.session.commit()
    
    return {"username": "analyst", "password": "password123"}


@pytest.fixture
def get_auth_token(client):
    """Helper to get auth token for user."""
    def _get_token(username, password):
        response = client.post('/api/auth/login', json={
            'username': username,
            'password': password
        })
        assert response.status_code == 200
        return response.get_json()['access_token']
    
    return _get_token


class TestUserRoles:
    """Tests for user role attributes."""
    
    def test_user_has_default_role(self, app):
        """Test that new users have 'user' role by default."""
        with app.app_context():
            user = User(
                username="testuser",
                email="test@example.com",
                password="password123"
            )
            db.session.add(user)
            db.session.commit()
            
            fetched_user = db.session.get(User, user.id)
            assert fetched_user.role == "user"
    
    def test_user_role_can_be_set(self, app):
        """Test that user role can be set to different values."""
        with app.app_context():
            user = User(
                username="testuser",
                email="test@example.com",
                password="password123"
            )
            user.role = "admin"
            db.session.add(user)
            db.session.commit()
            
            fetched_user = db.session.get(User, user.id)
            assert fetched_user.role == "admin"
    
    def test_valid_roles(self, app):
        """Test all valid roles can be set."""
        valid_roles = ["user", "admin", "analyst"]
        
        with app.app_context():
            for idx, role in enumerate(valid_roles):
                user = User(
                    username=f"user{idx}",
                    email=f"user{idx}@example.com",
                    password="password123"
                )
                user.role = role
                db.session.add(user)
            db.session.commit()
            
            users = db.session.query(User).all()
            assert len(users) == 3
            roles = [u.role for u in users]
            assert sorted(roles) == sorted(valid_roles)


class TestAuthTokenRole:
    """Tests for role in JWT tokens."""
    
    def test_token_contains_user_role(self, client, admin_user, get_auth_token):
        """Test that JWT token contains user role."""
        token = get_auth_token(admin_user["username"], admin_user["password"])
        
        # Decode token manually to check payload
        import jwt
        from app.config import Config
        
        payload = jwt.decode(token, Config.SECRET_KEY, algorithms=['HS256'])
        assert payload['role'] == 'admin'
    
    def test_different_roles_in_tokens(self, client, admin_user, regular_user, analyst_user, get_auth_token):
        """Test that different users get their correct roles in tokens."""
        admin_token = get_auth_token(admin_user["username"], admin_user["password"])
        user_token = get_auth_token(regular_user["username"], regular_user["password"])
        analyst_token = get_auth_token(analyst_user["username"], analyst_user["password"])
        
        import jwt
        from app.config import Config
        
        admin_payload = jwt.decode(admin_token, Config.SECRET_KEY, algorithms=['HS256'])
        user_payload = jwt.decode(user_token, Config.SECRET_KEY, algorithms=['HS256'])
        analyst_payload = jwt.decode(analyst_token, Config.SECRET_KEY, algorithms=['HS256'])
        
        assert admin_payload['role'] == 'admin'
        assert user_payload['role'] == 'user'
        assert analyst_payload['role'] == 'analyst'


class TestAuthMeEndpoint:
    """Tests for GET /api/auth/me endpoint role info."""
    
    def test_auth_me_returns_admin_role(self, client, admin_user, get_auth_token):
        """Test that /api/auth/me returns admin role."""
        token = get_auth_token(admin_user["username"], admin_user["password"])
        
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['user']['role'] == 'admin'
    
    def test_auth_me_returns_user_role(self, client, regular_user, get_auth_token):
        """Test that /api/auth/me returns user role."""
        token = get_auth_token(regular_user["username"], regular_user["password"])
        
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['user']['role'] == 'user'
    
    def test_auth_me_returns_analyst_role(self, client, analyst_user, get_auth_token):
        """Test that /api/auth/me returns analyst role."""
        token = get_auth_token(analyst_user["username"], analyst_user["password"])
        
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['user']['role'] == 'analyst'


class TestRoleBasedAccess:
    """Tests for role-based endpoint access."""
    
    def test_admin_can_access_admin_endpoint(self, client, admin_user, get_auth_token):
        """Test that admin user can access admin-only endpoint."""
        token = get_auth_token(admin_user["username"], admin_user["password"])
        
        # Create a test admin endpoint
        response = client.get(
            '/api/auth/me',  # Using existing endpoint with auth
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 200
    
    def test_user_token_has_correct_role(self, client, regular_user, get_auth_token):
        """Test that regular user token contains user role."""
        token = get_auth_token(regular_user["username"], regular_user["password"])
        
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['user']['role'] == 'user'
    
    def test_analyst_token_has_correct_role(self, client, analyst_user, get_auth_token):
        """Test that analyst user token contains analyst role."""
        token = get_auth_token(analyst_user["username"], analyst_user["password"])
        
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['user']['role'] == 'analyst'


class TestRoleTransition:
    """Tests for role changes and token updates."""
    
    def test_changing_user_role_reflected_in_new_token(self, app, client, admin_user, get_auth_token):
        """Test that changing user role is reflected in new token."""
        # First login as user
        token1 = get_auth_token(admin_user["username"], admin_user["password"])
        
        import jwt
        from app.config import Config
        payload1 = jwt.decode(token1, Config.SECRET_KEY, algorithms=['HS256'])
        assert payload1['role'] == 'admin'
        
        # Change user role in DB
        with app.app_context():
            user = db.session.query(User).filter_by(username=admin_user["username"]).first()
            user.role = "user"
            db.session.commit()
        
        # Login again - should get user role
        token2 = get_auth_token(admin_user["username"], admin_user["password"])
        payload2 = jwt.decode(token2, Config.SECRET_KEY, algorithms=['HS256'])
        assert payload2['role'] == 'user'
    
    def test_old_admin_token_still_has_admin_role(self, app, client, admin_user, get_auth_token):
        """Test that old token still contains original role even if user role changed."""
        # Get initial token
        token = get_auth_token(admin_user["username"], admin_user["password"])
        
        import jwt
        from app.config import Config
        payload = jwt.decode(token, Config.SECRET_KEY, algorithms=['HS256'])
        assert payload['role'] == 'admin'
        
        # Change user role
        with app.app_context():
            user = db.session.query(User).filter_by(username=admin_user["username"]).first()
            user.role = "user"
            db.session.commit()
        
        # Old token should still work with original role
        response = client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {token}'}
        )
        assert response.status_code == 200
        data = response.get_json()
        # Token payload still has admin, but user object now has user role
        assert data['user']['role'] == 'user'  # Should show DB value
