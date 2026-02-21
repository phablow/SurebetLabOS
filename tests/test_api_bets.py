"""API tests for Bets endpoints."""

import pytest
from app import create_app, db
from app.models import User, Bet
import json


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
    
    class SimpleUser:
        def __init__(self, id):
            self.id = id
    
    return SimpleUser(user_id)


@pytest.fixture
def sample_bet(app, sample_user):
    """Create sample bet for tests."""
    with app.app_context():
        bet = Bet(
            user_id=sample_user.id,
            sport="Football",
            bookmakers=[{"name": "bet365", "odds": 2.5, "stake": 200.0}],
            potential_profit=100.0,
            roi=50.0,
            confidence_score=0.85,
            status="pending"
        )
        db.session.add(bet)
        db.session.commit()
        bet_id = bet.id
    
    class SimpleBet:
        def __init__(self, id):
            self.id = id
    
    return SimpleBet(bet_id)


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


class TestBetsAPI:
    """Tests for Bets API endpoints."""
    
    def test_list_bets_missing_user_id(self, client, auth_headers):
        """Test listing bets without user_id parameter."""
        response = client.get('/api/bets', headers=auth_headers)
        
        assert response.status_code == 400
        data = response.get_json()
        assert data['error']['code'] == 'MISSING_PARAMETER'
    
    def test_list_bets_by_user(self, client, sample_user, sample_bet, auth_headers):
        """Test listing bets for a user."""
        response = client.get(f'/api/bets?user_id={sample_user.id}', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'success'
        assert len(data['data']['bets']) == 1
        assert data['data']['bets'][0]['sport'] == 'Football'
    
    def test_list_bets_filter_by_status(self, client, sample_user, sample_bet, app, auth_headers):
        """Test filtering bets by status."""
        # Create another bet with different status
        with app.app_context():
            bet = Bet(
                user_id=sample_user.id,
                sport="Basketball",
                bookmakers=[{"name": "betfair", "odds": 1.8, "stake": 100.0}],
                potential_profit=50.0,
                roi=50.0,
                status="won"
            )
            db.session.add(bet)
            db.session.commit()
        
        response = client.get(f'/api/bets?user_id={sample_user.id}&status=won', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['data']['bets']) == 1
        assert data['data']['bets'][0]['sport'] == 'Basketball'
    
    def test_list_bets_filter_by_sport(self, client, sample_user, sample_bet, auth_headers):
        """Test filtering bets by sport."""
        response = client.get(f'/api/bets?user_id={sample_user.id}&sport=Football', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert len(data['data']['bets']) == 1
    
    def test_get_bet(self, client, sample_bet, auth_headers):
        """Test getting a single bet."""
        response = client.get(f'/api/bets/{sample_bet.id}', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['id'] == sample_bet.id
        assert data['data']['sport'] == 'Football'
    
    def test_get_bet_not_found(self, client, auth_headers):
        """Test getting non-existent bet."""
        response = client.get('/api/bets/999', headers=auth_headers)
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['error']['code'] == 'NOT_FOUND'
    
    def test_create_bet_success(self, client, sample_user, auth_headers):
        """Test creating a bet successfully."""
        response = client.post(
            '/api/bets',
            json={
                'user_id': sample_user.id,
                'sport': 'Tennis',
                'bookmakers': [{"name": "bet365", "odds": 2.0, "stake": 200.0}],
                'potential_profit': 100.0,
                'roi': 50.0,
                'confidence_score': 0.90,
                'timestamp': '2026-02-18T10:00:00Z'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 201
        data = response.get_json()
        assert data['status'] == 'success'
        assert data['data']['sport'] == 'Tennis'
    
    def test_create_bet_user_not_found(self, client, auth_headers):
        """Test creating bet for non-existent user."""
        response = client.post(
            '/api/bets',
            json={
                'user_id': 999,
                'sport': 'Football',
                'bookmakers': [{"name": "bet365", "odds": 2.5}],
                'potential_profit': 100.0,
                'timestamp': '2026-02-18T10:00:00Z'
            },
            headers=auth_headers
        )
        
        assert response.status_code == 404
        data = response.get_json()
        assert data['error']['code'] == 'NOT_FOUND'
    
    def test_update_bet_roi(self, client, sample_bet, auth_headers):
        """Test updating bet ROI."""
        response = client.put(
            f'/api/bets/{sample_bet.id}',
            json={'roi': 75.0},
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['roi'] == 75.0
    
    def test_delete_bet(self, client, sample_bet, auth_headers):
        """Test deleting a bet."""
        bet_id = sample_bet.id
        
        response = client.delete(f'/api/bets/{bet_id}', headers=auth_headers)
        
        assert response.status_code == 204
        
        # Verify bet deleted
        response = client.get(f'/api/bets/{bet_id}', headers=auth_headers)
        assert response.status_code == 404
    
    def test_mark_bet_won(self, client, sample_bet, auth_headers):
        """Test marking bet as won."""
        response = client.post(f'/api/bets/{sample_bet.id}/won', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['status'] == 'won'
    
    def test_mark_bet_lost(self, client, sample_bet, auth_headers):
        """Test marking bet as lost."""
        response = client.post(f'/api/bets/{sample_bet.id}/lost', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['status'] == 'lost'
    
    def test_mark_bet_void(self, client, sample_bet, auth_headers):
        """Test marking bet as void."""
        response = client.post(f'/api/bets/{sample_bet.id}/void', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['status'] == 'void'
    
    def test_mark_bet_misprice(self, client, sample_bet, auth_headers):
        """Test marking bet as misprice."""
        response = client.post(f'/api/bets/{sample_bet.id}/misprice', headers=auth_headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['data']['status'] == 'misprice'
