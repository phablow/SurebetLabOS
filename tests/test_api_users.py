"""API tests for Users endpoints."""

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
def sample_user(app):
    """Create sample user for tests."""
    with app.app_context():
        user = User(
            username="testuser",
            email="test@example.com",
            password="password123"
        )
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    
    # Return a simple object with the ID for use in tests
    class SimpleUser:
        def __init__(self, id):
            self.id = id
    
    return SimpleUser(user_id)


@pytest.fixture
def auth_token(client, app):
    """Create a user, login, and return authentication token."""
    with app.app_context():
        user = User(
            username="auth_user",
            email="auth@example.com",
            password="password123"
        )
        db.session.add(user)
        db.session.commit()
    
    # Login to get token
    login_response = client.post('/api/auth/login', json={
        'username': 'auth_user',
        'password': 'password123'
    })
    
    assert login_response.status_code == 200
    return login_response.get_json()['access_token']


@pytest.fixture
def auth_headers(auth_token):
    """Return Authorization headers with bearer token."""
    return {'Authorization': f'Bearer {auth_token}'}


class TestUsersAPI:
    """Tests for Users API endpoints."""
    
    def test_list_users_empty(self, client, auth_headers):
        """Test listing users - at least auth_user exists."""
        response = client.get('/api/users', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'success'
        # At least the auth_user from fixture exists
        assert len(data['data']['users']) >= 1
        assert data['data']['pagination']['total'] >= 1
    
    def test_list_users_with_pagination(self, client, app, auth_headers):
        """Test listing users with pagination."""
        # Create 3 more users (in addition to auth_user from fixture)
        with app.app_context():
            for i in range(3):
                user = User(
                    username=f"user{i}",
                    email=f"user{i}@example.com",
                    password="password123"
                )
                db.session.add(user)
            db.session.commit()
        
        response = client.get('/api/users?page=1&per_page=2', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        # Now we have auth_user + 3 created = 4 total
        assert len(data['data']['users']) == 2
        assert data['data']['pagination']['total'] == 4
        assert data['data']['pagination']['page'] == 1
        assert data['data']['pagination']['has_next'] == True
    
    def test_get_user(self, client, sample_user, auth_headers):
        """Test getting a single user."""
        response = client.get(f'/api/users/{sample_user.id}', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'success'
        assert data['data']['username'] == 'testuser'
        assert data['data']['email'] == 'test@example.com'
        assert 'password_hash' not in data['data']
    
    def test_get_user_not_found(self, client, auth_headers):
        """Test getting non-existent user."""
        response = client.get('/api/users/999', headers=auth_headers)
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'NOT_FOUND'
    
    def test_create_user_success(self, client):
        """Test creating a user successfully."""
        response = client.post(
            '/api/users',
            json={
                'username': 'newuser',
                'email': 'new@example.com',
                'password': 'password123'
            }
        )
        
        assert response.status_code == 201
        data = response.get_json()
        assert data['status'] == 'success'
        assert data['data']['username'] == 'newuser'
        assert data['data']['email'] == 'new@example.com'
        assert 'password_hash' not in data['data']
    
    def test_create_user_duplicate_username(self, client, sample_user):
        """Test creating user with duplicate username."""
        response = client.post(
            '/api/users',
            json={
                'username': 'testuser',
                'email': 'another@example.com',
                'password': 'password123'
            }
        )
        
        assert response.status_code == 409
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'CONFLICT'
    
    def test_create_user_missing_fields(self, client):
        """Test creating user with missing required fields."""
        response = client.post(
            '/api/users',
            json={'username': 'newuser'}
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'MISSING_FIELDS'
    
    def test_update_user_email(self, client, sample_user, auth_headers):
        """Test updating user email."""
        response = client.put(
            f'/api/users/{sample_user.id}',
            json={'email': 'newemail@example.com'},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['email'] == 'newemail@example.com'
    
    def test_update_user_activation(self, client, sample_user, auth_headers):
        """Test updating user activation status."""
        response = client.put(
            f'/api/users/{sample_user.id}',
            json={'is_active': False},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['is_active'] == False
    
    def test_delete_user(self, client, sample_user, auth_headers):
        """Test deleting a user."""
        user_id = sample_user.id
        
        response = client.delete(f'/api/users/{user_id}', headers=auth_headers)
        
        assert response.status_code == 204
        
        # Verify user deleted
        response = client.get(f'/api/users/{user_id}', headers=auth_headers)
        assert response.status_code == 404
    
    def test_delete_user_not_found(self, client, auth_headers):
        """Test deleting non-existent user."""
        response = client.delete('/api/users/999', headers=auth_headers)
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['error']['code'] == 'NOT_FOUND'
