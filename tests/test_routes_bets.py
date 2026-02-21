"""Tests for Bets API routes."""

import pytest
from app import create_app, db
from app.models import User, Bet
from app.auth.jwt_handler import generate_tokens


@pytest.fixture
def client():
    """Create test client."""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


@pytest.fixture
def auth_headers(client):
    """Create authenticated user and return auth headers."""
    with client.application.app_context():
        user = User(username='testuser', email='test@example.com', password='password123')
        db.session.add(user)
        db.session.commit()
        
        # Generate valid JWT token
        tokens = generate_tokens(user.id, user.username)
        return {'Authorization': f'Bearer {tokens["access_token"]}'}, user.id


class TestBetsListEndpoint:
    """Test GET /api/bets endpoint."""
    
    def test_list_bets_success(self, client, auth_headers):
        """Test listing bets successfully."""
        headers, user_id = auth_headers
        
        # Create a test bet
        with client.application.app_context():
            bet = Bet(
                user_id=user_id,
                sport='Football',
                bookmakers=[{'name': 'Bet365', 'odds': 2.5, 'stake': 100.0}],
                potential_profit=150.0,
                roi=150.0,
                status='pending'
            )
            db.session.add(bet)
            db.session.commit()
        
        # List bets
        response = client.get(f'/api/bets?user_id={user_id}', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert 'bets' in data['data']
        assert len(data['data']['bets']) == 1
        assert data['data']['bets'][0]['sport'] == 'Football'
    
    def test_list_bets_missing_user_id(self, client, auth_headers):
        """Test listing bets without user_id parameter."""
        headers, _ = auth_headers
        
        response = client.get('/api/bets', headers=headers)
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'user_id' in str(data).lower()
    
    def test_list_bets_user_not_found(self, client, auth_headers):
        """Test listing bets for non-existent user."""
        headers, _ = auth_headers
        
        response = client.get('/api/bets?user_id=9999', headers=headers)
        
        assert response.status_code == 404


class TestBetsCreateEndpoint:
    """Test POST /api/bets endpoint."""
    
    def test_create_bet_success(self, client, auth_headers):
        """Test creating a bet successfully."""
        headers, user_id = auth_headers
        
        bet_data = {
            'user_id': user_id,
            'sport': 'Football',
            'bookmakers': [{'name': 'Bet365', 'odds': 2.5, 'stake': 100.0}],
            'potential_profit': 150.0,
            'roi': 150.0,
            'status': 'pending',
            'timestamp': '2026-02-18T20:00:00Z'
        }
        
        response = client.post('/api/bets', json=bet_data, headers=headers)
        
        assert response.status_code == 201
        data = response.get_json()
        assert 'data' in data
        assert data['data']['sport'] == 'Football'
        assert data['data']['status'] == 'pending'
    
    def test_create_bet_user_not_found(self, client, auth_headers):
        """Test creating bet for non-existent user."""
        headers, _ = auth_headers
        
        bet_data = {
            'user_id': 9999,
            'sport': 'Football',
            'bookmakers': [{'name': 'Bet365', 'odds': 2.5, 'stake': 100.0}],
            'potential_profit': 150.0,
            'roi': 150.0,
            'timestamp': '2026-02-18T20:00:00Z'
        }
        
        response = client.post('/api/bets', json=bet_data, headers=headers)
        
        assert response.status_code == 404


class TestBetsGetEndpoint:
    """Test GET /api/bets/<id> endpoint."""
    
    def test_get_bet_success(self, client, auth_headers):
        """Test getting a bet by ID."""
        headers, user_id = auth_headers
        
        # Create a test bet
        with client.application.app_context():
            bet = Bet(
                user_id=user_id,
                sport='Football',
                bookmakers=[{'name': 'Bet365', 'odds': 2.5, 'stake': 100.0}],
                potential_profit=150.0,
                roi=150.0,
                status='pending'
            )
            db.session.add(bet)
            db.session.commit()
            bet_id = bet.id
        
        response = client.get(f'/api/bets/{bet_id}', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert data['data']['id'] == bet_id
        assert data['data']['sport'] == 'Football'
    
    def test_get_bet_not_found(self, client, auth_headers):
        """Test getting a non-existent bet."""
        headers, _ = auth_headers
        
        response = client.get('/api/bets/9999', headers=headers)
        
        assert response.status_code == 404


class TestBetsUpdateEndpoint:
    """Test PUT /api/bets/<id> endpoint."""
    
    def test_update_bet_success(self, client, auth_headers):
        """Test updating a bet."""
        headers, user_id = auth_headers
        
        # Create test bet
        with client.application.app_context():
            bet = Bet(
                user_id=user_id,
                sport='Football',
                bookmakers=[{'name': 'Bet365', 'odds': 2.5, 'stake': 100.0}],
                potential_profit=150.0,
                roi=150.0,
                status='pending'
            )
            db.session.add(bet)
            db.session.commit()
            bet_id = bet.id
        
        update_data = {
            'roi': 200.0,
            'potential_profit': 200.0
        }
        
        response = client.put(f'/api/bets/{bet_id}', json=update_data, headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert data['data']['roi'] == 200.0


class TestBetsDeleteEndpoint:
    """Test DELETE /api/bets/<id> endpoint."""
    
    def test_delete_bet_success(self, client, auth_headers):
        """Test deleting a bet."""
        headers, user_id = auth_headers
        
        # Create a test bet
        with client.application.app_context():
            bet = Bet(
                user_id=user_id,
                sport='Football',
                bookmakers=[{'name': 'Bet365', 'odds': 2.5, 'stake': 100.0}],
                potential_profit=150.0,
                roi=150.0,
                status='pending'
            )
            db.session.add(bet)
            db.session.commit()
            bet_id = bet.id
        
        response = client.delete(f'/api/bets/{bet_id}', headers=headers)
        
        assert response.status_code == 204


class TestBetsStatusEndpoints:
    """Test bet status transition endpoints."""
    
    def test_mark_bet_won(self, client, auth_headers):
        """Test marking a bet as won."""
        headers, user_id = auth_headers
        
        # Create test bet
        with client.application.app_context():
            bet = Bet(
                user_id=user_id,
                sport='Football',
                bookmakers=[{'name': 'Bet365', 'odds': 2.5, 'stake': 100.0}],
                potential_profit=150.0,
                roi=150.0,
                status='pending'
            )
            db.session.add(bet)
            db.session.commit()
            bet_id = bet.id
        
        response = client.post(f'/api/bets/{bet_id}/won', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert data['data']['status'] == 'won'
    
    def test_mark_bet_lost(self, client, auth_headers):
        """Test marking a bet as lost."""
        headers, user_id = auth_headers
        
        # Create test bet
        with client.application.app_context():
            bet = Bet(
                user_id=user_id,
                sport='Football',
                bookmakers=[{'name': 'Bet365', 'odds': 2.5, 'stake': 100.0}],
                potential_profit=150.0,
                roi=150.0,
                status='pending'
            )
            db.session.add(bet)
            db.session.commit()
            bet_id = bet.id
        
        response = client.post(f'/api/bets/{bet_id}/lost', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert data['data']['status'] == 'lost'
