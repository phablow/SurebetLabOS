"""Unit tests for BettingService (SVC-001)."""
import pytest
from datetime import datetime, timedelta
from app import create_app, db
from app.models import User, Bet
from app.services import BettingService
from app.services.exceptions import ValidationError, NotFoundError, DatabaseError


@pytest.fixture
def app():
    """Create app for testing."""
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Test client."""
    return app.test_client()


@pytest.fixture
def user(app):
    """Create test user."""
    with app.app_context():
        user = User(
            username='testuser',
            email='test@example.com',
            password='password123'
        )
        user.role = 'user'
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    
    class UserProxy:
        def __init__(self, id):
            self.id = id
    
    return UserProxy(user_id)


@pytest.fixture
def admin_user(app):
    """Create admin user."""
    with app.app_context():
        admin = User(
            username='admin',
            email='admin@example.com',
            password='password123'
        )
        admin.role = 'admin'
        db.session.add(admin)
        db.session.commit()
        admin_id = admin.id
    
    class AdminProxy:
        def __init__(self, id):
            self.id = id
    
    return AdminProxy(admin_id)


@pytest.fixture
def betting_service(app):
    """Betting service instance."""
    with app.app_context():
        return BettingService(db)


@pytest.fixture
def sample_bet_data():
    """Sample bet data for testing."""
    return {
        'sport': 'Football',
        'bookmakers': [
            {'name': 'Bet365', 'odds': 2.5, 'stake': 100.0}
        ],
        'potential_profit': 150.0,
        'roi': 150.0,
        'status': 'pending',
        'notes': 'Test bet',
        'model_id': 'model_v1.0',
        'confidence_score': 0.855
    }


class TestBetCreation:
    """Test bet creation functionality."""
    
    def test_create_bet_success(self, app, user, betting_service, sample_bet_data):
        """Test successful bet creation."""
        with app.app_context():
            bet = betting_service.create_bet(user.id, sample_bet_data)
            
            assert bet.id is not None
            assert bet.user_id == user.id
            assert bet.sport == 'Football'
            assert bet.status == 'pending'
            assert bet.potential_profit == 150.0
    
    def test_create_bet_nonexistent_user(self, app, betting_service, sample_bet_data):
        """Test creation with nonexistent user."""
        with app.app_context():
            with pytest.raises(NotFoundError):
                betting_service.create_bet(9999, sample_bet_data)
    
    def test_create_bet_invalid_sport(self, app, user, betting_service, sample_bet_data):
        """Test creation with invalid sport."""
        with app.app_context():
            sample_bet_data['sport'] = 'invalid_sport'
            
            with pytest.raises(ValidationError):
                betting_service.create_bet(user.id, sample_bet_data)
    
    def test_create_bet_invalid_roi(self, app, user, betting_service, sample_bet_data):
        """Test creation with invalid ROI."""
        with app.app_context():
            sample_bet_data['roi'] = 50000  # Too high
            
            with pytest.raises(ValidationError):
                betting_service.create_bet(user.id, sample_bet_data)
    
    def test_create_bet_negative_profit(self, app, user, betting_service, sample_bet_data):
        """Test creation with negative profit."""
        with app.app_context():
            sample_bet_data['potential_profit'] = -100
            
            with pytest.raises(ValidationError):
                betting_service.create_bet(user.id, sample_bet_data)
    
    def test_create_bet_empty_bookmakers(self, app, user, betting_service, sample_bet_data):
        """Test creation with empty bookmakers."""
        with app.app_context():
            sample_bet_data['bookmakers'] = []
            
            with pytest.raises(ValidationError):
                betting_service.create_bet(user.id, sample_bet_data)
    
    def test_create_bet_missing_bookmakers_fields(self, app, user, betting_service, sample_bet_data):
        """Test creation with incomplete bookmaker."""
        with app.app_context():
            sample_bet_data['bookmakers'] = [
                {'name': 'Bet365'}  # Missing odds
            ]
            
            with pytest.raises(ValidationError):
                betting_service.create_bet(user.id, sample_bet_data)
    
    def test_create_bet_invalid_odds(self, app, user, betting_service, sample_bet_data):
        """Test creation with invalid odds."""
        with app.app_context():
            sample_bet_data['bookmakers'] = [
                {'name': 'Bet365', 'odds': 0.5}  # Too low
            ]
            
            with pytest.raises(ValidationError):
                betting_service.create_bet(user.id, sample_bet_data)
    
    def test_create_bet_optional_fields(self, app, user, betting_service, sample_bet_data):
        """Test bet creation without optional fields."""
        with app.app_context():
            sample_bet_data.pop('model_id')
            sample_bet_data.pop('confidence_score')
            sample_bet_data.pop('notes')
            
            bet = betting_service.create_bet(user.id, sample_bet_data)
            
            assert bet.model_id is None
            assert bet.confidence_score is None
            assert bet.notes is None
    
    def test_create_bet_default_status(self, app, user, betting_service, sample_bet_data):
        """Test bet created with default status."""
        with app.app_context():
            sample_bet_data.pop('status')
            
            bet = betting_service.create_bet(user.id, sample_bet_data)
            assert bet.status == 'pending'


class TestBetRetrieval:
    """Test bet retrieval functionality."""
    
    def test_get_bet_success(self, app, user, betting_service, sample_bet_data):
        """Test successful bet retrieval."""
        with app.app_context():
            created_bet = betting_service.create_bet(user.id, sample_bet_data)
            retrieved_bet = betting_service.get_bet(created_bet.id)
            
            assert retrieved_bet.id == created_bet.id
            assert retrieved_bet.user_id == user.id
    
    def test_get_bet_not_found(self, app, betting_service):
        """Test retrieval of nonexistent bet."""
        with app.app_context():
            with pytest.raises(NotFoundError):
                betting_service.get_bet(9999)
    
    def test_get_bet_user_isolation(self, app, user, admin_user, betting_service, sample_bet_data):
        """Test user cannot access other user's bets."""
        with app.app_context():
            bet = betting_service.create_bet(user.id, sample_bet_data)
            
            with pytest.raises(NotFoundError):
                betting_service.get_bet(bet.id, user_id=admin_user.id)
    
    def test_get_user_bets_success(self, app, user, betting_service, sample_bet_data):
        """Test getting all user bets."""
        with app.app_context():
            # Create multiple bets
            for i in range(3):
                sample_bet_data['potential_profit'] = 100.0 + i * 10
                sample_bet_data['roi'] = (sample_bet_data['potential_profit'] / 100.0) * 100
                betting_service.create_bet(user.id, sample_bet_data)
            
            bets = betting_service.get_user_bets(user.id)
            
            assert len(bets) == 3
    
    def test_get_user_bets_pagination(self, app, user, betting_service, sample_bet_data):
        """Test bet pagination."""
        with app.app_context():
            # Create 10 bets
            for i in range(10):
                sample_bet_data['potential_profit'] = 100.0 + i
                sample_bet_data['roi'] = (sample_bet_data['potential_profit'] / 100.0) * 100
                betting_service.create_bet(user.id, sample_bet_data)
            
            bets_page1 = betting_service.get_user_bets(user.id, limit=5, offset=0)
            bets_page2 = betting_service.get_user_bets(user.id, limit=5, offset=5)
            
            assert len(bets_page1) == 5
            assert len(bets_page2) == 5
            assert bets_page1[0].id != bets_page2[0].id
    
    def test_get_user_bets_nonexistent_user(self, app, betting_service):
        """Test getting bets for nonexistent user."""
        with app.app_context():
            with pytest.raises(NotFoundError):
                betting_service.get_user_bets(9999)
    
    def test_get_active_bets(self, app, user, betting_service, sample_bet_data):
        """Test getting only pending bets."""
        with app.app_context():
            # Create pending bet
            bet1 = betting_service.create_bet(user.id, sample_bet_data)
            
            # Create won bet
            sample_bet_data['status'] = 'won'
            bet2 = betting_service.create_bet(user.id, sample_bet_data)
            
            active_bets = betting_service.get_active_bets(user.id)
            
            assert len(active_bets) == 1
            assert active_bets[0].id == bet1.id
    
    def test_get_bets_by_date_range(self, app, user, betting_service, sample_bet_data):
        """Test filtering bets by date range."""
        with app.app_context():
            now = datetime.utcnow()
            
            # Create bet
            sample_bet_data['timestamp'] = now
            bet = betting_service.create_bet(user.id, sample_bet_data)
            
            # Query with date range
            start = now - timedelta(hours=1)
            end = now + timedelta(hours=1)
            
            bets = betting_service.get_bets_by_date_range(user.id, start, end)
            
            assert len(bets) == 1
            assert bets[0].id == bet.id
    
    def test_get_bets_by_status(self, app, user, betting_service, sample_bet_data):
        """Test filtering by status."""
        with app.app_context():
            # Create bets with different statuses
            sample_bet_data['status'] = 'pending'
            bet1 = betting_service.create_bet(user.id, sample_bet_data)
            
            sample_bet_data['status'] = 'won'
            bet2 = betting_service.create_bet(user.id, sample_bet_data)
            
            pending_bets = betting_service.get_bets_by_status(user.id, 'pending')
            
            assert len(pending_bets) == 1
            assert pending_bets[0].id == bet1.id
    
    def test_get_bets_by_sport(self, app, user, betting_service, sample_bet_data):
        """Test filtering by sport."""
        with app.app_context():
            # Create football bet
            sample_bet_data['sport'] = 'Football'
            bet1 = betting_service.create_bet(user.id, sample_bet_data)
            
            # Create tennis bet
            sample_bet_data['sport'] = 'Tennis'
            bet2 = betting_service.create_bet(user.id, sample_bet_data)
            
            football_bets = betting_service.get_bets_by_sport(user.id, 'Football')
            
            assert len(football_bets) == 1
            assert football_bets[0].id == bet1.id


class TestBetUpdate:
    """Test bet update functionality."""
    
    def test_update_bet_status_success(self, app, user, betting_service, sample_bet_data):
        """Test successful status update."""
        with app.app_context():
            bet = betting_service.create_bet(user.id, sample_bet_data)
            
            updated_bet = betting_service.update_bet_status(bet.id, 'won')
            
            assert updated_bet.status == 'won'
    
    def test_update_bet_status_invalid(self, app, user, betting_service, sample_bet_data):
        """Test update with invalid status."""
        with app.app_context():
            bet = betting_service.create_bet(user.id, sample_bet_data)
            
            with pytest.raises(ValidationError):
                betting_service.update_bet_status(bet.id, 'invalid_status')
    
    def test_update_bet_status_not_found(self, app, betting_service):
        """Test update of nonexistent bet."""
        with app.app_context():
            with pytest.raises(NotFoundError):
                betting_service.update_bet_status(9999, 'won')
    
    def test_delete_bet_pending(self, app, user, betting_service, sample_bet_data):
        """Test deleting pending bet marks as cancelled."""
        with app.app_context():
            bet = betting_service.create_bet(user.id, sample_bet_data)
            
            result = betting_service.delete_bet(bet.id, user.id)
            
            assert result is True
            db.session.refresh(bet)
            assert bet.status == 'cancelled'
    
    def test_delete_bet_settled(self, app, user, betting_service, sample_bet_data):
        """Test deleting settled bet hard deletes."""
        with app.app_context():
            sample_bet_data['status'] = 'won'
            bet = betting_service.create_bet(user.id, sample_bet_data)
            bet_id = bet.id
            
            betting_service.delete_bet(bet_id, user.id)
            
            # Verify deleted
            deleted_bet = Bet.query.get(bet_id)
            assert deleted_bet is None


class TestBetCalculations:
    """Test ROI and profit calculations."""
    
    def test_calculate_roi_success(self, app, betting_service):
        """Test ROI calculation."""
        with app.app_context():
            roi = betting_service.calculate_roi(stake=100.0, potential_profit=150.0)
            
            assert roi == 150.0
    
    def test_calculate_roi_zero_profit(self, app, betting_service):
        """Test ROI with zero profit."""
        with app.app_context():
            roi = betting_service.calculate_roi(stake=100.0, potential_profit=0.0)
            
            assert roi == 0.0
    
    def test_calculate_roi_negative_roi(self, app, betting_service):
        """Test ROI calculation with loss."""
        with app.app_context():
            roi = betting_service.calculate_roi(stake=100.0, potential_profit=-50.0)
            
            assert roi == -50.0
    
    def test_calculate_roi_zero_stake(self, app, betting_service):
        """Test ROI calculation with zero stake."""
        with app.app_context():
            with pytest.raises(ValidationError):
                betting_service.calculate_roi(stake=0.0, potential_profit=100.0)
    
    def test_validate_roi_profit_match_success(self, app, betting_service):
        """Test ROI/profit matching."""
        with app.app_context():
            result = betting_service.validate_roi_profit_match(
                roi=50.0,
                profit=50.0,
                stake=100.0
            )
            
            assert result is True
    
    def test_validate_roi_profit_match_mismatch(self, app, betting_service):
        """Test ROI/profit mismatch detection."""
        with app.app_context():
            with pytest.raises(ValidationError):
                betting_service.validate_roi_profit_match(
                    roi=100.0,  # Should be 50.0
                    profit=50.0,
                    stake=100.0
                )


class TestBetConversion:
    """Test  bet to dict conversion."""
    
    def test_bet_to_dict(self, app, user, betting_service, sample_bet_data):
        """Test dict conversion."""
        with app.app_context():
            bet = betting_service.create_bet(user.id, sample_bet_data)
            bet_dict = betting_service.bet_to_dict(bet)
            
            assert bet_dict['user_id'] == user.id
            assert bet_dict['sport'] == 'Football'
            assert bet_dict['status'] == 'pending'
            assert 'timestamp' in bet_dict
            assert 'created_at' in bet_dict


class TestBetIntegration:
    """Integration tests for BettingService."""
    
    def test_full_betting_cycle(self, app, user, betting_service, sample_bet_data):
        """Test complete betting workflow."""
        with app.app_context():
            # Create bet
            bet = betting_service.create_bet(user.id, sample_bet_data)
            assert bet.status == 'pending'
            
            # Retrieve bet
            retrieved = betting_service.get_bet(bet.id)
            assert retrieved.id == bet.id
            
            # Update to won
            updated = betting_service.update_bet_status(bet.id, 'won')
            assert updated.status == 'won'
            
            # Convert to dict
            bet_dict = betting_service.bet_to_dict(updated)
            assert bet_dict['status'] == 'won'
    
    def test_multiple_users_isolation(self, app, user, admin_user, betting_service, sample_bet_data):
        """Test user data isolation."""
        with app.app_context():
            # Create bets for user1
            bet1 = betting_service.create_bet(user.id, sample_bet_data)
            
            # Create bets for user2  
            bet2 = betting_service.create_bet(admin_user.id, sample_bet_data)
            
            # User1 should only see their bets
            user1_bets = betting_service.get_user_bets(user.id)
            assert len(user1_bets) == 1
            assert user1_bets[0].id == bet1.id
            
            # User2 should only see their bets
            user2_bets = betting_service.get_user_bets(admin_user.id)
            assert len(user2_bets) == 1
            assert user2_bets[0].id == bet2.id
    
    def test_high_volume_bets(self, app, user, betting_service, sample_bet_data):
        """Test handling many bets."""
        with app.app_context():
            # Create 100 bets
            for i in range(100):
                sample_bet_data['potential_profit'] = 100.0 + i
                sample_bet_data['roi'] = (sample_bet_data['potential_profit'] / 100.0) * 100
                betting_service.create_bet(user.id, sample_bet_data)
            
            # Query all bets
            bets = betting_service.get_user_bets(user.id, limit=1000)
            
            assert len(bets) == 100
