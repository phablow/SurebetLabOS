"""Unit tests for StatisticsService (SVC-002)."""
import pytest
from datetime import datetime, timedelta
from app import create_app, db
from app.models import User, Bet
from app.services import BettingService, StatisticsService
from app.services.exceptions import NotFoundError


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
def betting_service(app):
    """BettingService instance."""
    with app.app_context():
        return BettingService(db)


@pytest.fixture
def statistics_service(app, betting_service):
    """StatisticsService instance."""
    with app.app_context():
        return StatisticsService(db, betting_service)


def create_bet_data(sport="Football", status="pending", profit=150.0, roi=150.0):
    """Create properly formatted bet data.
    
    Args:
        sport: Sport name (must be capitalized)
        status: 'pending', 'won', 'lost', or 'void'
        profit: Potential profit amount
        roi: ROI percentage (matches profit with 100.0 stake)
    """
    return {
        'sport': sport,
        'bookmakers': [
            {'name': 'Bet365', 'odds': 2.5, 'stake': 100.0},
        ],
        'potential_profit': profit,
        'roi': roi,
        'status': status,
    }


class TestBasicStatistics:
    """Test basic statistics calculations."""
    
    def test_calculate_user_stats_empty(self, app, user, statistics_service):
        """Test stats with no bets."""
        with app.app_context():
            stats = statistics_service.calculate_user_stats(user.id)
            
            assert stats['total_bets'] == 0
            assert stats['won_bets'] == 0
            assert stats['roi'] == 0.0
            assert stats['win_rate'] == 0.0
    
    def test_calculate_user_stats_single_pending(self, app, user, statistics_service,
                                                  betting_service):
        """Test stats with single pending bet."""
        with app.app_context():
            bet_data = create_bet_data(status='pending')
            betting_service.create_bet(user.id, bet_data)
            
            stats = statistics_service.calculate_user_stats(user.id)
            
            assert stats['total_bets'] == 1
            assert stats['won_bets'] == 0
            assert stats['total_profit'] == 150.0
    
    def test_calculate_user_stats_single_won(self, app, user, statistics_service,
                                             betting_service):
        """Test stats with single won bet."""
        with app.app_context():
            bet_data = create_bet_data(status='won')
            betting_service.create_bet(user.id, bet_data)
            
            stats = statistics_service.calculate_user_stats(user.id)
            
            assert stats['total_bets'] == 1
            assert stats['won_bets'] == 1
            assert stats['win_rate'] == 100.0
    
    def test_calculate_user_stats_mixed_results(self, app, user, statistics_service,
                                                 betting_service):
        """Test stats with mixed results."""
        with app.app_context():
            # 3 won, 2 lost
            for i in range(3):
                bet_data = create_bet_data(
                    status='won',
                    profit=100.0 + i * 10,
                    roi=100.0 + i * 10
                )
                betting_service.create_bet(user.id, bet_data)
            
            for i in range(2):
                # Lost bets have 0 profit (status determines the loss)
                bet_data = create_bet_data(
                    status='lost',
                    profit=0.0,
                    roi=0.0
                )
                betting_service.create_bet(user.id, bet_data)
            
            stats = statistics_service.calculate_user_stats(user.id)
            
            assert stats['total_bets'] == 5
            assert stats['won_bets'] == 3
            assert stats['lost_bets'] == 2
            assert stats['win_rate'] == 60.0  # 3/5
    
    def test_calculate_user_stats_void_bets(self, app, user, statistics_service,
                                            betting_service):
        """Test that void bets are excluded."""
        with app.app_context():
            bet_data1 = create_bet_data(status='won')
            betting_service.create_bet(user.id, bet_data1)
            
            bet_data2 = create_bet_data(status='void')
            betting_service.create_bet(user.id, bet_data2)
            
            stats = statistics_service.calculate_user_stats(user.id)
            
            assert stats['total_bets'] == 2
            assert stats['won_bets'] == 1
            assert stats['void_bets'] == 1
            assert stats['win_rate'] == 50.0  # Only won/(won+lost)
    
    def test_calculate_user_stats_roi_calculation(self, app, user, statistics_service,
                                                  betting_service):
        """Test ROI calculation."""
        with app.app_context():
            # Stake 100, profit 50 = 50% ROI
            bet_data = create_bet_data(profit=50.0, roi=50.0)
            betting_service.create_bet(user.id, bet_data)
            
            stats = statistics_service.calculate_user_stats(user.id)
            
            assert stats['roi'] == 50.0


class TestTimeSeriesAnalytics:
    """Test time-based statistics."""
    
    def test_get_time_series_stats_empty(self, app, user, statistics_service):
        """Test time series with no data."""
        with app.app_context():
            stats = statistics_service.get_time_series_stats(user.id, days=30)
            
            assert len(stats) == 0
    
    def test_get_time_series_stats_single_day(self, app, user, statistics_service,
                                               betting_service):
        """Test time series with single day."""
        with app.app_context():
            bet_data = create_bet_data()
            betting_service.create_bet(user.id, bet_data)
            
            stats = statistics_service.get_time_series_stats(user.id, days=30)
            
            assert len(stats) >= 1
            assert stats[0]['bets_count'] == 1
    
    def test_get_time_series_stats_aggregation(self, app, user, statistics_service,
                                                betting_service):
        """Test day-level aggregation."""
        with app.app_context():
            # Create 2 bets on same day
            bet_data1 = create_bet_data(status='won')
            betting_service.create_bet(user.id, bet_data1)
            
            # Lost bets use 0 profit (status determines the loss)
            bet_data2 = create_bet_data(status='lost', profit=0.0, roi=0.0)
            betting_service.create_bet(user.id, bet_data2)
            
            stats = statistics_service.get_time_series_stats(user.id, days=30)
            
            assert len(stats) >= 1
            assert stats[0]['bets_count'] == 2
            assert stats[0]['won'] == 1
            assert stats[0]['lost'] == 1


class TestStreakCalculation:
    """Test streak tracking."""
    
    def test_calculate_streaks_empty(self, app, user, statistics_service):
        """Test streaks with no bets."""
        with app.app_context():
            streaks = statistics_service.calculate_streaks(user.id)
            
            assert streaks['current_streak'] == 0
            assert streaks['longest_winning_streak'] == 0
            assert streaks['longest_losing_streak'] == 0
    
    def test_calculate_streaks_all_won(self, app, user, statistics_service,
                                       betting_service):
        """Test with all winning bets."""
        with app.app_context():
            for i in range(5):
                bet_data = create_bet_data(status='won')
                betting_service.create_bet(user.id, bet_data)
            
            streaks = statistics_service.calculate_streaks(user.id)
            
            assert streaks['current_streak'] == 5
            assert streaks['longest_winning_streak'] == 5
    
    def test_calculate_streaks_all_lost(self, app, user, statistics_service,
                                        betting_service):
        """Test with all losing bets."""
        with app.app_context():
            for i in range(3):
                # Lost bets use 0 profit
                bet_data = create_bet_data(status='lost', profit=0.0, roi=0.0)
                betting_service.create_bet(user.id, bet_data)
            
            streaks = statistics_service.calculate_streaks(user.id)
            
            assert streaks['current_streak'] == 3
            assert streaks['longest_losing_streak'] == 3
    
    def test_calculate_streaks_alternating(self, app, user, statistics_service,
                                           betting_service):
        """Test with alternating wins/losses."""
        with app.app_context():
            statuses_and_data = [
                ('won', 150.0, 150.0),
                ('lost', 0.0, 0.0),
                ('won', 150.0, 150.0),
                ('lost', 0.0, 0.0),
                ('won', 150.0, 150.0),
            ]
            
            for status, profit, roi in statuses_and_data:
                bet_data = create_bet_data(status=status, profit=profit, roi=roi)
                betting_service.create_bet(user.id, bet_data)
            
            streaks = statistics_service.calculate_streaks(user.id)
            
            assert streaks['current_streak'] == 1
            assert streaks['longest_winning_streak'] == 1
            assert streaks['longest_losing_streak'] == 1
    
    def test_calculate_streaks_with_voids(self, app, user, statistics_service,
                                          betting_service):
        """Test that void bets don't break streaks."""
        with app.app_context():
            statuses = ['won', 'won', 'void', 'won', 'won']
            
            for status in statuses:
                bet_data = create_bet_data(status=status)
                betting_service.create_bet(user.id, bet_data)
            
            streaks = statistics_service.calculate_streaks(user.id)
            
            # Should count 4 'real' bets (void doesn't break streak)
            assert streaks['longest_winning_streak'] == 4


class TestBreakdownBySport:
    """Test breakdown analytics by sport."""
    
    def test_get_breakdown_by_sport_none(self, app, user, statistics_service):
        """Test breakdown with no bets."""
        with app.app_context():
            breakdown = statistics_service.get_breakdown_by_sport(user.id)
            
            assert len(breakdown) == 0
    
    def test_get_breakdown_by_sport_single(self, app, user, statistics_service,
                                           betting_service):
        """Test breakdown with single sport."""
        with app.app_context():
            bet_data = create_bet_data(sport='Football', status='won')
            betting_service.create_bet(user.id, bet_data)
            
            breakdown = statistics_service.get_breakdown_by_sport(user.id)
            
            assert 'Football' in breakdown
            assert breakdown['Football']['total'] == 1
            assert breakdown['Football']['won'] == 1
    
    def test_get_breakdown_by_sport_multiple(self, app, user, statistics_service,
                                             betting_service):
        """Test breakdown with multiple sports."""
        with app.app_context():
            # 2 football bets
            bet_data1 = create_bet_data(sport='Football', status='won')
            betting_service.create_bet(user.id, bet_data1)
            
            bet_data2 = create_bet_data(sport='Football', status='lost', profit=0.0, roi=0.0)
            betting_service.create_bet(user.id, bet_data2)
            
            # 1 tennis bet
            bet_data3 = create_bet_data(sport='Tennis', status='won')
            betting_service.create_bet(user.id, bet_data3)
            
            breakdown = statistics_service.get_breakdown_by_sport(user.id)
            
            assert len(breakdown) == 2
            assert breakdown['Football']['total'] == 2
            assert breakdown['Football']['won'] == 1
            assert breakdown['Tennis']['total'] == 1


class TestPeriodComparison:
    """Test period-to-period comparison."""
    
    def test_compare_periods_empty(self, app, user, statistics_service):
        """Test comparison with no data."""
        with app.app_context():
            now = datetime.utcnow()
            start1 = now - timedelta(days=30)
            end1 = now - timedelta(days=15)
            start2 = now - timedelta(days=14)
            end2 = now
            
            comparison = statistics_service.compare_periods(
                user.id, start1, end1, start2, end2
            )
            
            assert comparison['period1']['total_bets'] == 0
            assert comparison['period2']['total_bets'] == 0
    
    def test_compare_periods_both_populated(self, app, user, statistics_service,
                                            betting_service):
        """Test comparison with data in both periods."""
        with app.app_context():
            # Create bets in period 2 (today)
            bet_data1 = create_bet_data(status='won')
            betting_service.create_bet(user.id, bet_data1)
            
            bet_data2 = create_bet_data(status='won')
            betting_service.create_bet(user.id, bet_data2)
            
            now = datetime.utcnow()
            start1 = now - timedelta(days=30)
            end1 = now - timedelta(days=15)
            start2 = now - timedelta(days=14)
            end2 = now
            
            comparison = statistics_service.compare_periods(
                user.id, start1, end1, start2, end2
            )
            
            assert comparison['period2']['total_bets'] == 2


class TestEdgeCases:
    """Test edge cases and error conditions."""
    
    def test_calculate_user_stats_nonexistent_user(self, app, statistics_service):
        """Test stats for nonexistent user."""
        with app.app_context():
            with pytest.raises(NotFoundError):
                statistics_service.calculate_user_stats(9999)
    
    def test_get_time_series_nonexistent_user(self, app, statistics_service):
        """Test time series for nonexistent user."""
        with app.app_context():
            with pytest.raises(NotFoundError):
                statistics_service.get_time_series_stats(9999)
    
    def test_calculate_streaks_nonexistent_user(self, app, statistics_service):
        """Test streaks for nonexistent user."""
        with app.app_context():
            with pytest.raises(NotFoundError):
                statistics_service.calculate_streaks(9999)
    
    def test_get_breakdown_nonexistent_user(self, app, statistics_service):
        """Test breakdown for nonexistent user."""
        with app.app_context():
            with pytest.raises(NotFoundError):
                statistics_service.get_breakdown_by_sport(9999)
    
    def test_high_volume_stats(self, app, user, statistics_service,
                               betting_service):
        """Test with many bets."""
        with app.app_context():
            # Create 100 bets
            for i in range(100):
                if i % 2 == 0:
                    bet_data = create_bet_data(status='won')
                else:
                    # Lost bets use 0 profit
                    bet_data = create_bet_data(status='lost', profit=0.0, roi=0.0)
                betting_service.create_bet(user.id, bet_data)
            
            stats = statistics_service.calculate_user_stats(user.id)
            
            assert stats['total_bets'] == 100
            assert stats['won_bets'] == 50
            assert stats['lost_bets'] == 50


class TestStatisticsIntegration:
    """Integration tests."""
    
    def test_full_statistics_workflow(self, app, user, statistics_service,
                                       betting_service):
        """Test complete workflow."""
        with app.app_context():
            # Create mixed bets
            for i in range(10):
                if i < 7:
                    bet_data = create_bet_data(
                        sport='Football' if i < 5 else 'Tennis',
                        status='won'
                    )
                else:
                    # Lost bets use 0 profit
                    bet_data = create_bet_data(
                        sport='Football' if i < 5 else 'Tennis',
                        status='lost',
                        profit=0.0,
                        roi=0.0
                    )
                betting_service.create_bet(user.id, bet_data)
            
            # Calculate comprehensive stats
            stats = statistics_service.calculate_user_stats(user.id)
            streaks = statistics_service.calculate_streaks(user.id)
            breakdown = statistics_service.get_breakdown_by_sport(user.id)
            time_series = statistics_service.get_time_series_stats(user.id, days=30)
            
            # Verify all calculations
            assert stats['total_bets'] == 10
            assert stats['won_bets'] == 7
            assert stats['lost_bets'] == 3
            assert stats['win_rate'] == 70.0
            assert len(breakdown) == 2
            assert len(time_series) >= 1
    
    def test_multiple_users_isolation(self, app, user, statistics_service,
                                       betting_service):
        """Test user data isolation."""
        with app.app_context():
            # Create user 2
            user2 = User(
                username='testuser2',
                email='test2@example.com',
                password='password123'
            )
            db.session.add(user2)
            db.session.commit()
            user2_id = user2.id
            
            # Create bets for user1
            bet_data1 = create_bet_data(status='won')
            betting_service.create_bet(user.id, bet_data1)
            
            # Create bets for user2
            bet_data2 = create_bet_data(status='lost', profit=0.0, roi=0.0)
            betting_service.create_bet(user2_id, bet_data2)
            
            # Check isolation
            stats1 = statistics_service.calculate_user_stats(user.id)
            stats2 = statistics_service.calculate_user_stats(user2_id)
            
            assert stats1['won_bets'] == 1
            assert stats1['lost_bets'] == 0
            
            assert stats2['won_bets'] == 0
            assert stats2['lost_bets'] == 1
    
    def test_statistics_accuracy_with_losses(self, app, user, statistics_service,
                                             betting_service):
        """Test calculation accuracy with mixed results."""
        with app.app_context():
            # Create specific bets for calculation verification
            bet_data1 = create_bet_data(profit=125.50, roi=125.50, status='won')
            betting_service.create_bet(user.id, bet_data1)
            
            # Lost bets use 0 profit
            bet_data2 = create_bet_data(profit=0.0, roi=0.0, status='lost')
            betting_service.create_bet(user.id, bet_data2)
            
            stats = statistics_service.calculate_user_stats(user.id)
            
            # With won bet profit of 125.50 and lost bet with 0, total profit = 125.50
            assert stats['total_profit'] == pytest.approx(125.50, abs=0.01)
            assert stats['win_rate'] == 50.0
