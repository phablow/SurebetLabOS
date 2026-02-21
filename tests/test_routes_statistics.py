"""Tests for Statistics API routes."""

import pytest
from app import create_app, db
from app.models import User, Statistics, Bet
from app.auth.jwt_handler import generate_tokens
from datetime import datetime, timedelta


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
        db.session.flush()
        # Now that user has an ID, create statistics
        stats = Statistics(user_id=user.id)
        db.session.add(stats)
        db.session.commit()
        
        # Generate valid JWT token
        tokens = generate_tokens(user.id, user.username)
        return {'Authorization': f'Bearer {tokens["access_token"]}'}, user.id


class TestStatisticsGetEndpoint:
    """Test GET /api/users/<user_id>/statistics endpoint."""
    
    def test_get_statistics_success(self, client, auth_headers):
        """Test getting user statistics."""
        headers, user_id = auth_headers
        
        response = client.get(f'/api/users/{user_id}/statistics', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert 'total_bets' in data['data']
        assert 'win_rate' in data['data']
        assert 'roi' in data['data']
    
    def test_get_statistics_user_not_found(self, client, auth_headers):
        """Test getting statistics for non-existent user."""
        headers, _ = auth_headers
        
        response = client.get('/api/users/9999/statistics', headers=headers)
        
        assert response.status_code == 404


class TestStatisticsRecordBetResultEndpoint:
    """Test POST /api/users/<user_id>/statistics endpoint."""
    
    def test_record_bet_result_won(self, client, auth_headers):
        """Test recording a won bet result."""
        headers, user_id = auth_headers
        
        result_data = {
            'stake': 100.0,
            'odds': 2.5,
            'outcome': 'won'
        }
        
        response = client.post(
            f'/api/users/{user_id}/statistics',
            json=result_data,
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert data['data']['total_bets'] == 1
    
    def test_record_bet_result_lost(self, client, auth_headers):
        """Test recording a lost bet result."""
        headers, user_id = auth_headers
        
        result_data = {
            'stake': 100.0,
            'odds': 2.5,
            'outcome': 'lost'
        }
        
        response = client.post(
            f'/api/users/{user_id}/statistics',
            json=result_data,
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert data['data']['total_bets'] == 1
    
    def test_record_bet_result_void(self, client, auth_headers):
        """Test recording a void bet result."""
        headers, user_id = auth_headers
        
        result_data = {
            'stake': 100.0,
            'odds': 2.5,
            'outcome': 'void'
        }
        
        response = client.post(
            f'/api/users/{user_id}/statistics',
            json=result_data,
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert data['data']['total_bets'] == 1
    
    def test_record_bet_result_invalid_outcome(self, client, auth_headers):
        """Test recording bet result with invalid outcome."""
        headers, user_id = auth_headers
        
        result_data = {
            'stake': 100.0,
            'odds': 2.5,
            'outcome': 'invalid'
        }
        
        response = client.post(
            f'/api/users/{user_id}/statistics',
            json=result_data,
            headers=headers
        )
        
        assert response.status_code == 400
    
    def test_record_bet_result_user_not_found(self, client, auth_headers):
        """Test recording bet result for non-existent user."""
        headers, _ = auth_headers
        
        result_data = {
            'stake': 100.0,
            'odds': 2.5,
            'outcome': 'won'
        }
        
        response = client.post(
            '/api/users/9999/statistics',
            json=result_data,
            headers=headers
        )
        
        assert response.status_code == 404


class TestStatisticsDataConsistency:
    """Test statistics data consistency across multiple operations."""
    
    def test_win_rate_calculation(self, client, auth_headers):
        """Test that win rate is calculated correctly."""
        headers, user_id = auth_headers
        
        # Record 3 won bets and 1 lost bet
        outcomes = [
            {'stake': 100.0, 'odds': 2.0, 'outcome': 'won'},
            {'stake': 100.0, 'odds': 2.0, 'outcome': 'won'},
            {'stake': 100.0, 'odds': 2.0, 'outcome': 'won'},
            {'stake': 100.0, 'odds': 2.0, 'outcome': 'lost'},
        ]
        
        for result in outcomes:
            response = client.post(
                f'/api/users/{user_id}/statistics',
                json=result,
                headers=headers
            )
            assert response.status_code == 200
        
        # Get final statistics
        response = client.get(f'/api/users/{user_id}/statistics', headers=headers)
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['data']['total_bets'] == 4
        # Win rate should be 3/4 = 75%
        assert data['data']['win_rate'] == pytest.approx(75.0, abs=1.0)
    
    def test_roi_calculation(self, client, auth_headers):
        """Test that ROI is calculated correctly."""
        headers, user_id = auth_headers
        
        # Place bets with different outcomes
        # Won: stake=100, odds=2.0 → profit = 100
        # Lost: stake=50, odds=2.0 → profit = -50
        outcomes = [
            {'stake': 100.0, 'odds': 2.0, 'outcome': 'won'},
            {'stake': 50.0, 'odds': 2.0, 'outcome': 'lost'},
        ]
        
        for result in outcomes:
            response = client.post(
                f'/api/users/{user_id}/statistics',
                json=result,
                headers=headers
            )
            assert response.status_code == 200
        
        # Get final statistics
        response = client.get(f'/api/users/{user_id}/statistics', headers=headers)
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['data']['total_bets'] == 2
        # Total profit: 100 - 50 = 50
        # Total stake: 100 + 50 = 150
        # ROI: (50 / 150) * 100 = 33.33%
        assert data['data']['roi'] == pytest.approx(33.33, abs=1.0)
