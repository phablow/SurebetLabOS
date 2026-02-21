"""Bet model."""
from datetime import datetime
from typing import List, Optional
from app import db
from app.models.base import BaseModel
from app.models.validators import BetValidator, ValidationError


class Bet(BaseModel):
    """Betting opportunity model."""

    __tablename__ = "bets"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    sport = db.Column(db.String(50), nullable=False)
    
    # JSON column for bookmakers data: [{"name": "bet365", "odds": 1.5, "stake": 100}, ...]
    bookmakers = db.Column(db.JSON, nullable=False)
    
    # Financial metrics
    potential_profit = db.Column(db.Float, nullable=False)
    roi = db.Column(db.Float, nullable=False)  # Return on Investment percentage
    
    # Status tracking
    status = db.Column(
        db.String(20),
        default="pending",
        nullable=False,
        index=True
    )  # pending, won, lost, void, misprice
    
    # Metadata
    notes = db.Column(db.Text)
    
    # AI & Analysis
    model_id = db.Column(db.String(100))  # Reference to ML model that found it
    confidence_score = db.Column(db.Float)  # 0.0 to 1.0
    
    __table_args__ = (
        db.Index("idx_bets_user_timestamp", "user_id", "timestamp"),
        db.Index("idx_bets_status", "status"),
    )

    def __init__(
        self,
        user_id: int,
        sport: str,
        bookmakers: List[dict],
        potential_profit: float,
        roi: float,
        status: str = "pending",
        confidence_score: Optional[float] = None,
        model_id: Optional[str] = None,
        notes: Optional[str] = None,
    ):
        """Initialize Bet with validation.
        
        Args:
            user_id: User ID.
            sport: Sport name.
            bookmakers: List of bookmaker data.
            potential_profit: Expected profit.
            roi: Return on investment percentage.
            status: Bet status (pending, won, lost, void, misprice).
            confidence_score: ML confidence score (0.0-1.0).
            model_id: Reference to ML model.
            notes: Additional notes.
        
        Raises:
            ValidationError: If validation fails.
        """
        # Validate inputs
        if not BetValidator.validate_sport(sport):
            raise ValidationError(f"Invalid sport: {sport}")
        
        if not BetValidator.validate_bookmakers(bookmakers):
            raise ValidationError("Invalid bookmakers data")
        
        if not BetValidator.validate_status(status):
            raise ValidationError(f"Invalid status: {status}")
        
        total_stake = sum(bm["stake"] for bm in bookmakers)
        if not BetValidator.validate_profit_and_roi(
            potential_profit, roi, total_stake
        ):
            raise ValidationError("Profit/ROI calculation mismatch")
        
        if not BetValidator.validate_confidence_score(confidence_score):
            raise ValidationError("Invalid confidence score")
        
        self.user_id = user_id
        self.sport = sport
        self.bookmakers = bookmakers
        self.potential_profit = potential_profit
        self.roi = roi
        self.status = status
        self.confidence_score = confidence_score
        self.model_id = model_id
        self.notes = notes

    def __repr__(self):
        return f"<Bet {self.id} - {self.sport} [{self.status}]>"

    def mark_as_won(self) -> None:
        """Mark bet as won."""
        if self.status not in ("pending", "misprice"):
            raise ValidationError(f"Cannot mark {self.status} bet as won")
        self.status = "won"

    def mark_as_lost(self) -> None:
        """Mark bet as lost."""
        if self.status not in ("pending", "misprice"):
            raise ValidationError(f"Cannot mark {self.status} bet as lost")
        self.status = "lost"

    def mark_as_void(self) -> None:
        """Mark bet as void (cancelled/refunded)."""
        self.status = "void"

    def mark_as_misprice(self) -> None:
        """Mark bet as misprice (incorrect odds)."""
        self.status = "misprice"

    def get_total_stake(self) -> float:
        """Get total stake across all bookmakers.
        
        Returns:
            Total stake amount.
        """
        return sum(bm["stake"] for bm in self.bookmakers)

    def get_bookmaker_count(self) -> int:
        """Get number of bookmakers in bet.
        
        Returns:
            Number of bookmakers.
        """
        return len(self.bookmakers) if self.bookmakers else 0

    def to_dict(self):
        """Convert bet to dictionary."""
        data = super().to_dict()
        # Ensure timestamp is ISO formatted
        if isinstance(data.get("timestamp"), str):
            pass  # Already ISO formatted
        elif self.timestamp:
            data["timestamp"] = self.timestamp.isoformat()
        return data
