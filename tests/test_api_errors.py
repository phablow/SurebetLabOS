"""API error handling tests."""

import pytest
from app import create_app, db
from app.models import User, Bet, Statistics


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
        
        # Create statistics record for user
        stats = Statistics(user_id=user_id)
        db.session.add(stats)
        db.session.commit()
    
    class SimpleUser:
        def __init__(self, id):
            self.id = id
    
    return SimpleUser(user_id)


@pytest.fixture
def auth_headers(client, app):
    """Return Authorization headers with bearer token."""
    with app.app_context():
        auth_user = User(
            username="auth_user",
            email="auth@example.com",
            password="password123"
        )
        db.session.add(auth_user)
        db.session.commit()
    
    # Login to get token
    login_response = client.post('/api/auth/login', json={
        'username': 'auth_user',
        'password': 'password123'
    })
    
    assert login_response.status_code == 200
    token = login_response.get_json()['access_token']
    return {'Authorization': f'Bearer {token}'}


class TestAPIErrorHandling:
    """Tests for API error handling across all endpoints."""
    
    def test_users_400_missing_required_field(self, client):
        """Test POST /api/users returns 400 for missing required field."""
        response = client.post(
            '/api/users',
            json={
                'username': 'newuser',
                'email': 'new@example.com'
                # Missing 'password'
            }
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'MISSING_FIELDS'
        assert 'password' in data['error']['message'].lower() or 'required' in data['error']['message'].lower()
    
    def test_users_400_invalid_email(self, client):
        """Test POST /api/users returns 400 for invalid email."""
        response = client.post(
            '/api/users',
            json={
                'username': 'newuser',
                'email': 'invalid-email-format',
                'password': 'password123'
            }
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'VALIDATION_ERROR'
    
    def test_users_409_duplicate_username(self, client, sample_user):
        """Test POST /api/users returns 409 for duplicate username."""
        response = client.post(
            '/api/users',
            json={
                'username': 'testuser',  # Already exists
                'email': 'different@example.com',
                'password': 'password123'
            }
        )
        
        assert response.status_code == 409
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'CONFLICT'
    
    def test_users_404_get_nonexistent(self, client, auth_headers):
        """Test GET /api/users/:id returns 404 for non-existent user."""
        response = client.get('/api/users/999', headers=auth_headers)
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'NOT_FOUND'
        assert 'not found' in data['error']['message'].lower()
    
    def test_users_404_update_nonexistent(self, client, auth_headers):
        """Test PUT /api/users/:id returns 404 for non-existent user."""
        response = client.put(
            '/api/users/999',
            json={'email': 'new@example.com'},
            headers=auth_headers
        )
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'NOT_FOUND'
    
    def test_bets_400_missing_user_id(self, client, auth_headers):
        """Test GET /api/bets returns 400 for missing user_id parameter."""
        response = client.get('/api/bets', headers=auth_headers)
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'MISSING_PARAMETER'
        assert 'user_id' in data['error']['message'].lower()
    
    def test_bets_400_invalid_sport(self, client, sample_user, auth_headers):
        """Test POST /api/bets returns 400 for invalid sport."""
        response = client.post(
            '/api/bets',
            json={
                'user_id': sample_user.id,
                'sport': 'InvalidSport',  # Not in valid sports list
                'bookmakers': [{'name': 'bet365', 'odds': 2.0, 'stake': 100.0}],
                'potential_profit': 50.0,
                'roi': 50.0,
                'timestamp': '2026-02-18T10:00:00Z'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'VALIDATION_ERROR'
    
    def test_bets_400_invalid_bookmakers(self, client, sample_user, auth_headers):
        """Test POST /api/bets returns 400 for invalid bookmakers format."""
        response = client.post(
            '/api/bets',
            json={
                'user_id': sample_user.id,
                'sport': 'Football',
                'bookmakers': [{'name': 'bet365'}],  # Missing 'odds' and 'stake'
                'potential_profit': 50.0,
                'roi': 50.0,
                'timestamp': '2026-02-18T10:00:00Z'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'VALIDATION_ERROR'
    
    def test_bets_404_user_not_found(self, client, auth_headers):
        """Test POST /api/bets returns 404 for non-existent user."""
        response = client.post(
            '/api/bets',
            json={
                'user_id': 999,
                'sport': 'Football',
                'bookmakers': [{'name': 'bet365', 'odds': 2.0, 'stake': 100.0}],
                'potential_profit': 50.0,
                'roi': 50.0,
                'timestamp': '2026-02-18T10:00:00Z'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'NOT_FOUND'
        assert 'user' in data['error']['message'].lower()
    
    def test_bets_404_get_nonexistent(self, client, sample_user, auth_headers):
        """Test GET /api/bets/:id returns 404 for non-existent bet."""
        response = client.get('/api/bets/999', headers=auth_headers)
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'NOT_FOUND'
    
    def test_statistics_404_user_not_found(self, client, auth_headers):
        """Test GET /api/users/:id/statistics returns 404 for non-existent user."""
        response = client.get('/api/users/999/statistics', headers=auth_headers)
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'NOT_FOUND'
    
    def test_statistics_400_invalid_outcome(self, client, sample_user, app, auth_headers):
        """Test POST /api/users/:id/statistics returns 400 for invalid outcome."""
        # First verify user exists in the statistics route context
        with app.app_context():
            # User already exists from fixture
            pass
        
        response = client.post(
            f'/api/users/{sample_user.id}/statistics',
            json={
                'stake': 100.0,
                'odds': 2.0,
                'outcome': 'invalid_outcome'  # Should be 'won', 'lost', or 'void'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['status'] == 'error'
        assert data['error']['code'] == 'VALIDATION_ERROR'
    
    def test_response_has_timestamp(self, client, auth_headers):
        """Test all error responses include timestamp."""
        response = client.get('/api/bets', headers=auth_headers)  # Missing user_id
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'timestamp' in data
        assert data['timestamp'] is not None
    
    def test_response_has_status_field(self, client, sample_user, auth_headers):
        """Test all error responses include status field."""
        response = client.post(
            '/api/bets',
            json={
                'user_id': sample_user.id,
                'sport': 'InvalidSport',
                'bookmakers': [],
                'potential_profit': 0,
                'timestamp': '2026-02-18T10:00:00Z'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'status' in data
        assert data['status'] == 'error'
