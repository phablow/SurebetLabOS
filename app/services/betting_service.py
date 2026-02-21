"""Betting service - core business logic for betting operations."""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.exc import IntegrityError

from app.models import Bet, User
from app.services.exceptions import ValidationError, NotFoundError, DatabaseError
from app.services.validators import BettingDataValidator, BetValidator


class BettingService:
    """Service for betting operations and business logic."""
    
    def __init__(self, db):
        """Initialize betting service.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self.validator = BettingDataValidator()
    
    def create_bet(self, user_id: int, bet_data: dict) -> Bet:
        """Create a new bet with validation.
        
        Args:
            user_id: ID of user creating the bet
            bet_data: Dictionary containing bet information
            
        Returns:
            Bet: Created bet object
            
        Raises:
            ValidationError: If data invalid
            NotFoundError: If user not found
            DatabaseError: If database operation fails
        """
        # Validate user exists
        user = self._get_user_or_raise(user_id)
        
        # Validate bet data
        is_valid, errors = self.validator.validate_bet_data(bet_data)
        if not is_valid:
            raise ValidationError(f"Invalid bet data: {', '.join(errors)}")
        
        try:
            # Create bet object (timestamp is auto-generated)
            bet = Bet(
                user_id=user_id,
                sport=bet_data['sport'],
                bookmakers=bet_data['bookmakers'],
                potential_profit=bet_data['potential_profit'],
                roi=bet_data['roi'],
                status=bet_data.get('status', 'pending'),
                notes=bet_data.get('notes'),
                model_id=bet_data.get('model_id'),
                confidence_score=bet_data.get('confidence_score')
            )
            
            # Add and flush to get ID
            self.db.session.add(bet)
            self.db.session.flush()
            self.db.session.commit()
            
            return bet
        
        except IntegrityError as e:
            self.db.session.rollback()
            raise DatabaseError(f"Failed to create bet: {str(e)}", original_error=e)
        except Exception as e:
            self.db.session.rollback()
            raise DatabaseError(f"Unexpected error creating bet: {str(e)}", original_error=e)
    
    def get_bet(self, bet_id: int, user_id: Optional[int] = None) -> Bet:
        """Retrieve a bet by ID.
        
        Args:
            bet_id: ID of bet to retrieve
            user_id: Optional user ID for permission check
            
        Returns:
            Bet: The bet object
            
        Raises:
            NotFoundError: If bet not found
        """
        bet = Bet.query.filter_by(id=bet_id).first()
        
        if not bet:
            raise NotFoundError("Bet", str(bet_id))
        
        if user_id and bet.user_id != user_id:
            raise NotFoundError("Bet", str(bet_id))
        
        return bet
    
    def update_bet_status(self, bet_id: int, new_status: str, 
                         user_id: Optional[int] = None) -> Bet:
        """Update bet status.
        
        Args:
            bet_id: ID of bet to update
            new_status: New status value
            user_id: Optional user ID for permission check
            
        Returns:
            Bet: Updated bet object
            
        Raises:
            ValidationError: If status invalid
            NotFoundError: If bet not found
            DatabaseError: If database operation fails
        """
        # Validate new status
        try:
            BetValidator.validate_status(new_status)
        except ValidationError:
            raise
        
        # Get bet
        bet = self.get_bet(bet_id, user_id)
        
        try:
            bet.status = new_status
            bet.updated_at = datetime.utcnow()
            self.db.session.commit()
            return bet
        except Exception as e:
            self.db.session.rollback()
            raise DatabaseError(f"Failed to update bet status: {str(e)}", original_error=e)
    
    def delete_bet(self, bet_id: int, user_id: int) -> bool:
        """Delete a bet (soft or hard delete based on status).
        
        Args:
            bet_id: ID of bet to delete
            user_id: User ID for permission check
            
        Returns:
            bool: True if deleted
            
        Raises:
            NotFoundError: If bet not found
            DatabaseError: If operation fails
        """
        bet = self.get_bet(bet_id, user_id)
        
        try:
            # Mark as cancelled if pending, otherwise hard delete
            if bet.status == 'pending':
                bet.status = 'cancelled'
                bet.updated_at = datetime.utcnow()
            else:
                self.db.session.delete(bet)
            
            self.db.session.commit()
            return True
        except Exception as e:
            self.db.session.rollback()
            raise DatabaseError(f"Failed to delete bet: {str(e)}", original_error=e)
    
    def get_user_bets(self, user_id: int, limit: int = 100, 
                     offset: int = 0) -> List[Bet]:
        """Get all bets for a user.
        
        Args:
            user_id: User ID
            limit: Maximum number of bets to return
            offset: Number of bets to skip
            
        Returns:
            list: Bet objects
            
        Raises:
            NotFoundError: If user not found
        """
        self._get_user_or_raise(user_id)
        
        return Bet.query.filter_by(user_id=user_id)\
            .order_by(Bet.timestamp.desc())\
            .limit(limit)\
            .offset(offset)\
            .all()
    
    def get_active_bets(self, user_id: int) -> List[Bet]:
        """Get active (pending) bets for a user.
        
        Args:
            user_id: User ID
            
        Returns:
            list: Pending bets
            
        Raises:
            NotFoundError: If user not found
        """
        self._get_user_or_raise(user_id)
        
        return Bet.query.filter(
            Bet.user_id == user_id,
            Bet.status == 'pending'
        ).order_by(Bet.timestamp.desc()).all()
    
    def get_bets_by_date_range(self, user_id: int, start_date: datetime, 
                              end_date: datetime) -> List[Bet]:
        """Get bets within a date range.
        
        Args:
            user_id: User ID
            start_date: Start of range
            end_date: End of range
            
        Returns:
            list: Bets in date range
            
        Raises:
            ValidationError: If dates invalid
            NotFoundError: If user not found
        """
        if start_date >= end_date:
            raise ValidationError("Start date must be before end date")
        
        self._get_user_or_raise(user_id)
        
        return Bet.query.filter(
            Bet.user_id == user_id,
            Bet.timestamp.between(start_date, end_date)
        ).order_by(Bet.timestamp.desc()).all()
    
    def get_bets_by_status(self, user_id: int, status: str) -> List[Bet]:
        """Get bets with specific status.
        
        Args:
            user_id: User ID
            status: Status to filter by
            
        Returns:
            list: Bets with status
            
        Raises:
            ValidationError: If status invalid
            NotFoundError: If user not found
        """
        try:
            BetValidator.validate_status(status)
        except ValidationError:
            raise
        
        self._get_user_or_raise(user_id)
        
        return Bet.query.filter(
            Bet.user_id == user_id,
            Bet.status == status
        ).order_by(Bet.timestamp.desc()).all()
    
    def get_bets_by_sport(self, user_id: int, sport: str) -> List[Bet]:
        """Get bets for specific sport.
        
        Args:
            user_id: User ID
            sport: Sport name
            
        Returns:
            list: Bets for sport
            
        Raises:
            ValidationError: If sport invalid
            NotFoundError: If user not found
        """
        try:
            BetValidator.validate_sport(sport)
        except ValidationError:
            raise
        
        self._get_user_or_raise(user_id)
        
        return Bet.query.filter(
            Bet.user_id == user_id,
            Bet.sport == sport
        ).order_by(Bet.timestamp.desc()).all()
    
    def bet_to_dict(self, bet: Bet) -> Dict[str, Any]:
        """Convert bet to dictionary for API response.
        
        Args:
            bet: Bet object
            
        Returns:
            dict: Serialized bet data
        """
        return {
            'id': bet.id,
            'user_id': bet.user_id,
            'timestamp': bet.timestamp.isoformat() if bet.timestamp else None,
            'sport': bet.sport,
            'bookmakers': bet.bookmakers,
            'potential_profit': bet.potential_profit,
            'roi': bet.roi,
            'status': bet.status,
            'notes': bet.notes,
            'model_id': bet.model_id,
            'confidence_score': bet.confidence_score,
            'created_at': bet.created_at.isoformat() if bet.created_at else None,
            'updated_at': bet.updated_at.isoformat() if bet.updated_at else None,
        }
    
    @staticmethod
    def calculate_roi(stake: float, potential_profit: float) -> float:
        """Calculate ROI percentage from stake and profit.
        
        Formula: ROI = (profit / stake) * 100
        
        Args:
            stake: Stake amount
            potential_profit: Potential profit
            
        Returns:
            float: ROI percentage
            
        Raises:
            ValidationError: If values invalid
        """
        try:
            stake_val = float(stake)
            profit_val = float(potential_profit)
        except (TypeError, ValueError):
            raise ValidationError("Stake and profit must be numeric")
        
        if stake_val == 0:
            raise ValidationError("Stake cannot be zero")
        
        if stake_val < 0:
            raise ValidationError("Stake cannot be negative")
        
        roi = (profit_val / stake_val) * 100
        return round(roi, 2)
    
    @staticmethod
    def validate_roi_profit_match(roi: float, profit: float, 
                                 stake: float = 100.0) -> bool:
        """Verify ROI matches profit/stake ratio.
        
        Args:
            roi: ROI percentage
            profit: Potential profit
            stake: Stake amount
            
        Returns:
            bool: True if match
            
        Raises:
            ValidationError: If mismatch
        """
        return BetValidator.validate_roi_profit_match(roi, profit, stake)
    
    def _get_user_or_raise(self, user_id: int) -> User:
        """Get user or raise NotFoundError.
        
        Args:
            user_id: User ID
            
        Returns:
            User: User object
            
        Raises:
            NotFoundError: If user not found
        """
        user = User.query.get(user_id)
        if not user:
            raise NotFoundError("User", str(user_id))
        return user
