"""Statistics service - real-time betting performance analytics."""
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy import func

from app.models import Bet, User
from app.services.exceptions import NotFoundError, DatabaseError
from app.services.betting_service import BettingService


class StatisticsService:
    """Service for betting statistics and analytics."""
    
    def __init__(self, db, betting_service: BettingService):
        """Initialize statistics service.
        
        Args:
            db: SQLAlchemy database session
            betting_service: BettingService instance
        """
        self.db = db
        self.betting_service = betting_service
    
    def calculate_user_stats(self, user_id: int) -> Dict[str, Any]:
        """Calculate aggregated statistics for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            dict: Statistics including win rate, ROI, streaks, etc.
            
        Raises:
            NotFoundError: If user not found
            DatabaseError: If calculation fails
        """
        # Verify user exists
        self.betting_service._get_user_or_raise(user_id)
        
        try:
            # Get all bets for user
            bets = Bet.query.filter_by(user_id=user_id).all()
            
            if not bets:
                return self._empty_stats(user_id)
            
            # Calculate metrics
            stats = {
                'user_id': user_id,
                'total_bets': len(bets),
                'won_bets': sum(1 for b in bets if b.status == 'won'),
                'lost_bets': sum(1 for b in bets if b.status == 'lost'),
                'void_bets': sum(1 for b in bets if b.status == 'void'),
                'total_profit': sum(b.potential_profit for b in bets),
                'total_stake': sum(self._get_stake(b) for b in bets),
            }
            
            # Calculate derived metrics
            stats['win_rate'] = (stats['won_bets'] / stats['total_bets'] * 100) if stats['total_bets'] > 0 else 0
            
            if stats['total_stake'] > 0:
                stats['roi'] = (stats['total_profit'] / stats['total_stake']) * 100
            else:
                stats['roi'] = 0.0
            
            stats['average_odds'] = self._calculate_average_odds(bets)
            
            # Calculate streaks
            streaks = self._calculate_streaks(bets)
            stats.update(streaks)
            
            stats['last_updated'] = datetime.utcnow()
            
            return stats
        
        except Exception as e:
            raise DatabaseError(f"Failed to calculate user stats: {str(e)}", original_error=e)
    
    def get_time_series_stats(self, user_id: int, days: int = 30) -> List[Dict[str, Any]]:
        """Get daily statistics for last N days.
        
        Args:
            user_id: User ID
            days: Number of days to retrieve
            
        Returns:
            list: Daily statistics
            
        Raises:
            NotFoundError: If user not found
        """
        self.betting_service._get_user_or_raise(user_id)
        
        start_date = datetime.utcnow() - timedelta(days=days)
        bets = Bet.query.filter(
            Bet.user_id == user_id,
            Bet.timestamp >= start_date
        ).order_by(Bet.timestamp).all()
        
        if not bets:
            return []
        
        # Group by day
        daily_bets = {}
        for bet in bets:
            day = bet.timestamp.date()
            if day not in daily_bets:
                daily_bets[day] = []
            daily_bets[day].append(bet)
        
        # Calculate daily stats
        daily_stats = []
        for day in sorted(daily_bets.keys()):
            day_bets = daily_bets[day]
            daily_stats.append({
                'date': day.isoformat(),
                'bets_count': len(day_bets),
                'won': sum(1 for b in day_bets if b.status == 'won'),
                'lost': sum(1 for b in day_bets if b.status == 'lost'),
                'profit': sum(b.potential_profit for b in day_bets),
                'roi': (sum(b.roi for b in day_bets) / len(day_bets)) if day_bets else 0,
            })
        
        return daily_stats
    
    def calculate_streaks(self, user_id: int) -> Dict[str, Any]:
        """Calculate current and longest streaks.
        
        Args:
            user_id: User ID
            
        Returns:
            dict: Streak information
            
        Raises:
            NotFoundError: If user not found
        """
        self.betting_service._get_user_or_raise(user_id)
        
        bets = Bet.query.filter_by(user_id=user_id)\
            .order_by(Bet.timestamp).all()
        
        return self._calculate_streaks(bets)
    
    def get_breakdown_by_sport(self, user_id: int) -> Dict[str, Dict[str, Any]]:
        """Get performance breakdown by sport.
        
        Args:
            user_id: User ID
            
        Returns:
            dict: Statistics per sport
            
        Raises:
            NotFoundError: If user not found
        """
        self.betting_service._get_user_or_raise(user_id)
        
        bets = Bet.query.filter_by(user_id=user_id).all()
        
        breakdown = {}
        for sport in set(b.sport for b in bets):
            sport_bets = [b for b in bets if b.sport == sport]
            
            breakdown[sport] = {
                'total': len(sport_bets),
                'won': sum(1 for b in sport_bets if b.status == 'won'),
                'lost': sum(1 for b in sport_bets if b.status == 'lost'),
                'profit': sum(b.potential_profit for b in sport_bets),
                'roi': (sum(b.roi for b in sport_bets) / len(sport_bets)) if sport_bets else 0,
            }
        
        return breakdown
    
    def compare_periods(self, user_id: int, start1: datetime, end1: datetime,
                       start2: datetime, end2: datetime) -> Dict[str, Any]:
        """Compare performance between two periods.
        
        Args:
            user_id: User ID
            start1, end1: First period
            start2, end2: Second period
            
        Returns:
            dict: Comparison data
            
        Raises:
            NotFoundError: If user not found
        """
        self.betting_service._get_user_or_raise(user_id)
        
        # Get bets for each period
        bets1 = Bet.query.filter(
            Bet.user_id == user_id,
            Bet.timestamp.between(start1, end1)
        ).all()
        
        bets2 = Bet.query.filter(
            Bet.user_id == user_id,
            Bet.timestamp.between(start2, end2)
        ).all()
        
        stats1 = self._calculate_bets_stats(bets1)
        stats2 = self._calculate_bets_stats(bets2)
        
        return {
            'period1': stats1,
            'period2': stats2,
            'comparison': {
                'profit_delta': stats2['total_profit'] - stats1['total_profit'],
                'roi_delta': stats2.get('roi', 0) - stats1.get('roi', 0),
                'win_rate_improvement': stats2.get('win_rate', 0) - stats1.get('win_rate', 0),
            }
        }
    
    # Private helper methods
    
    @staticmethod
    def _empty_stats(user_id: int) -> Dict[str, Any]:
        """Return empty statistics structure."""
        return {
            'user_id': user_id,
            'total_bets': 0,
            'won_bets': 0,
            'lost_bets': 0,
            'void_bets': 0,
            'total_profit': 0.0,
            'total_stake': 0.0,
            'roi': 0.0,
            'win_rate': 0.0,
            'average_odds': 0.0,
            'current_streak': 0,
            'longest_winning_streak': 0,
            'longest_losing_streak': 0,
            'max_consecutive_losses': 0,
            'last_updated': datetime.utcnow(),
        }
    
    @staticmethod
    def _get_stake(bet: Bet) -> float:
        """Extract stake from bookmakers list."""
        if not bet.bookmakers or not isinstance(bet.bookmakers, list):
            return 100.0
        
        if bet.bookmakers and isinstance(bet.bookmakers[0], dict):
            return float(bet.bookmakers[0].get('stake', 100.0))
        
        return 100.0
    
    @staticmethod
    def _calculate_average_odds(bets: List[Bet]) -> float:
        """Calculate average odds from bets."""
        if not bets:
            return 0.0
        
        total_odds = 0
        count = 0
        
        for bet in bets:
            if bet.bookmakers and isinstance(bet.bookmakers, list):
                for bm in bet.bookmakers:
                    if isinstance(bm, dict) and 'odds' in bm:
                        total_odds += float(bm['odds'])
                        count += 1
        
        return (total_odds / count) if count > 0 else 0.0
    
    @staticmethod
    def _calculate_streaks(bets: List[Bet]) -> Dict[str, Any]:
        """Calculate current and longest streaks."""
        if not bets:
            return {
                'current_streak': 0,
                'longest_winning_streak': 0,
                'longest_losing_streak': 0,
                'max_consecutive_losses': 0,
            }
        
        # Sort by timestamp
        sorted_bets = sorted(bets, key=lambda b: b.timestamp)
        
        current_streak = 0
        current_streak_type = None
        longest_win = 0
        longest_loss = 0
        max_losses = 0
        consecutive_losses = 0
        
        for bet in sorted_bets:
            # Only count won/lost (not void/pending)
            if bet.status == 'won':
                if current_streak_type == 'win':
                    current_streak += 1
                else:
                    current_streak = 1
                    current_streak_type = 'win'
                
                consecutive_losses = 0
                longest_win = max(longest_win, current_streak)
            
            elif bet.status == 'lost':
                if current_streak_type == 'loss':
                    current_streak += 1
                else:
                    current_streak = 1
                    current_streak_type = 'loss'
                
                consecutive_losses += 1
                max_losses = max(max_losses, consecutive_losses)
                longest_loss = max(longest_loss, current_streak)
            
            else:  # void or cancelled
                consecutive_losses = 0
        
        return {
            'current_streak': current_streak,
            'longest_winning_streak': longest_win,
            'longest_losing_streak': longest_loss,
            'max_consecutive_losses': max_losses,
        }
    
    @staticmethod
    def _calculate_bets_stats(bets: List[Bet]) -> Dict[str, Any]:
        """Calculate statistics for a list of bets."""
        if not bets:
            return {
                'total_bets': 0,
                'won_bets': 0,
                'lost_bets': 0,
                'total_profit': 0.0,
                'roi': 0.0,
                'win_rate': 0.0,
            }
        
        total = len(bets)
        won = sum(1 for b in bets if b.status == 'won')
        lost = sum(1 for b in bets if b.status == 'lost')
        profit = sum(b.potential_profit for b in bets)
        avg_roi = sum(b.roi for b in bets) / total if total > 0 else 0
        
        return {
            'total_bets': total,
            'won_bets': won,
            'lost_bets': lost,
            'total_profit': profit,
            'roi': avg_roi,
            'win_rate': (won / total * 100) if total > 0 else 0,
        }
