"""API tests for Statistics endpoints."""

import pytest
from app import create_app, db
from app.models import User, Statistics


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
    """Create sample user with statistics."""
    with app.app_context():
        user = User(
            username="testuser",
            email="test@example.com",
            password="password123"
        )
        db.session.add(user)
        db.session.commit()
        
        stats = Statistics(user_id=user.id)
        db.session.add(stats)
        db.session.commit()
        
        user_id = user.id
    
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


class TestStatisticsAPI:
    """Tests for Statistics API endpoints."""
    
    def test_get_user_statistics(self, client, sample_user, auth_headers):
        """Test getting user statistics."""
        response = client.get(f'/api/users/{sample_user.id}/statistics', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'success'
        assert data['data']['user_id'] == sample_user.id
        assert data['data']['total_bets'] == 0
        assert data['data']['win_rate'] == 0.0
    
    def test_get_statistics_user_not_found(self, client, auth_headers):
        """Test getting statistics for non-existent user."""
        response = client.get('/api/users/999/statistics', headers=auth_headers)
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['error']['code'] == 'NOT_FOUND'
    
    def test_record_bet_result_won(self, client, sample_user, auth_headers):
        """Test recording a winning bet result."""
        response = client.post(
            f'/api/users/{sample_user.id}/statistics',
            json={
                'stake': 100.0,
                'odds': 2.5,
                'outcome': 'won'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['total_bets'] == 1
        assert data['data']['won_bets'] == 1
        assert data['data']['total_profit'] == 150.0
    
    def test_record_bet_result_lost(self, client, sample_user, auth_headers):
        """Test recording a losing bet result."""
        response = client.post(
            f'/api/users/{sample_user.id}/statistics',
            json={
                'stake': 100.0,
                'odds': 2.5,
                'outcome': 'lost'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['total_bets'] == 1
        assert data['data']['lost_bets'] == 1
        assert data['data']['total_profit'] == -100.0
    
    def test_record_bet_result_void(self, client, sample_user, auth_headers):
        """Test recording a void bet result."""
        response = client.post(
            f'/api/users/{sample_user.id}/statistics',
            json={
                'stake': 100.0,
                'odds': 2.5,
                'outcome': 'void'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['void_bets'] == 1
        assert data['data']['total_profit'] == 0.0
    
    def test_record_bet_result_invalid_outcome(self, client, sample_user, auth_headers):
        """Test recording bet with invalid outcome."""
        response = client.post(
            f'/api/users/{sample_user.id}/statistics',
            json={
                'stake': 100.0,
                'odds': 2.5,
                'outcome': 'invalid'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['error']['code'] == 'VALIDATION_ERROR'
    
    def test_record_multiple_results(self, client, sample_user, auth_headers):
        """Test recording multiple bet results."""
        # Record 2 wins and 1 loss
        client.post(
            f'/api/users/{sample_user.id}/statistics',
            json={'stake': 100.0, 'odds': 2.5, 'outcome': 'won'},
            headers=auth_headers
        )
        
        client.post(
            f'/api/users/{sample_user.id}/statistics',
            json={'stake': 100.0, 'odds': 2.0, 'outcome': 'won'},
            headers=auth_headers
        )
        
        response = client.post(
            f'/api/users/{sample_user.id}/statistics',
            json={'stake': 100.0, 'odds': 1.5, 'outcome': 'lost'},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['total_bets'] == 3
        assert data['data']['won_bets'] == 2
        assert data['data']['lost_bets'] == 1
        
        # Check win rate: 2/3 = 66.67%
        assert data['data']['win_rate'] == pytest.approx(66.67, 0.01)
