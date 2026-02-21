"""Statistics model."""
from datetime import datetime
from app import db
from app.models.base import BaseModel
from app.models.validators import StatisticsValidator, ValidationError


class Statistics(BaseModel):
    """User statistics and performance tracking."""

    __tablename__ = "statistics"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    
    # Bet counts
    total_bets = db.Column(db.Integer, default=0)
    won_bets = db.Column(db.Integer, default=0)
    lost_bets = db.Column(db.Integer, default=0)
    void_bets = db.Column(db.Integer, default=0)
    
    # Financial metrics
    total_profit = db.Column(db.Float, default=0.0)
    roi = db.Column(db.Float, default=0.0)  # Return on investment percentage
    win_rate = db.Column(db.Float, default=0.0)  # Percentage of won bets
    average_odds = db.Column(db.Float, default=0.0)
    
    # Streaks
    current_streak = db.Column(db.Integer, default=0)  # Positive or negative
    longest_winning_streak = db.Column(db.Integer, default=0)
    longest_losing_streak = db.Column(db.Integer, default=0)
    
    # Risk metrics
    total_stake = db.Column(db.Float, default=0.0)
    max_consecutive_losses = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f"<Statistics user_id={self.user_id} roi={self.roi}%>"

    def add_bet_result(
        self,
        stake: float,
        odds: float,
        outcome: str,  # 'won', 'lost', 'void'
    ) -> None:
        """Add bet result to statistics.
        
        Args:
            stake: Bet stake amount.
            odds: Bet odds.
            outcome: Bet outcome (won, lost, void).
        
        Raises:
            ValidationError: If outcome is invalid.
        """
        if outcome not in ("won", "lost", "void"):
            raise ValidationError(f"Invalid outcome: {outcome}")

        # Ensure fields are initialized
        if self.total_bets is None:
            self.total_bets = 0
        if self.won_bets is None:
            self.won_bets = 0
        if self.lost_bets is None:
            self.lost_bets = 0
        if self.total_profit is None:
            self.total_profit = 0.0
        if self.current_streak is None:
            self.current_streak = 0
        if self.total_stake is None:
            self.total_stake = 0.0

        self.total_bets += 1
        self.total_stake += stake

        if outcome == "won":
            self.won_bets += 1
            profit = stake * (odds - 1)
            self.total_profit += profit
            self._update_streak(1)
        elif outcome == "lost":
            self.lost_bets += 1
            self.total_profit -= stake
            self._update_streak(-1)
        elif outcome == "void":
            self.void_bets += 1
            self._reset_streak()

        self._recalculate_metrics()

    def _update_streak(self, direction: int) -> None:
        """Update current winning/losing streak.
        
        Args:
            direction: 1 for win, -1 for loss.
        """
        if self.current_streak is None:
            self.current_streak = 0
        
        if direction > 0:  # Win
            if self.current_streak < 0:
                self.current_streak = 0
            self.current_streak += 1
            if self.longest_winning_streak is None:
                self.longest_winning_streak = 0
            self.longest_winning_streak = max(
                self.longest_winning_streak, self.current_streak
            )
        else:  # Loss
            if self.current_streak > 0:
                self.current_streak = 0
            self.current_streak -= 1
            if self.max_consecutive_losses is None:
                self.max_consecutive_losses = 0
            self.max_consecutive_losses = max(
                self.max_consecutive_losses, abs(self.current_streak)
            )
            if self.longest_losing_streak is None:
                self.longest_losing_streak = 0
            self.longest_losing_streak = max(
                self.longest_losing_streak, abs(self.current_streak)
            )

    def _reset_streak(self) -> None:
        """Reset current streak (void bet)."""
        self.current_streak = 0

    def _recalculate_metrics(self) -> None:
        """Recalculate derived metrics."""
        # Win rate
        if self.total_bets > 0:
            self.win_rate = (self.won_bets / self.total_bets) * 100
        else:
            self.win_rate = 0.0

        # ROI
        if self.total_stake > 0:
            self.roi = (self.total_profit / self.total_stake) * 100
        else:
            self.roi = 0.0

    def get_break_even_point(self) -> float:
        """Get break-even stake amount needed.
        
        Returns:
            Required stake to break even.
        """
        if self.total_profit >= 0:
            return 0.0  # Already profitable
        return abs(self.total_profit)

    def reset_all(self) -> None:
        """Reset all statistics (for testing or user request)."""
        self.total_bets = 0
        self.won_bets = 0
        self.lost_bets = 0
        self.void_bets = 0
        self.total_profit = 0.0
        self.roi = 0.0
        self.win_rate = 0.0
        self.average_odds = 0.0
        self.current_streak = 0
        self.longest_winning_streak = 0
        self.longest_losing_streak = 0
        self.total_stake = 0.0
        self.max_consecutive_losses = 0

    def to_dict(self):
        """Convert statistics to dictionary."""
        data = super().to_dict()
        # Keep only relevant fields
        return {
            k: v for k, v in data.items()
            if k not in ("password_hash",)
        }
