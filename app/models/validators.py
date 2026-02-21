"""Custom validators for models."""
import re
from datetime import datetime
from typing import Optional, List


class ValidationError(Exception):
    """Custom validation error."""
    pass


class EmailValidator:
    """Email validation."""

    EMAIL_PATTERN = re.compile(
        r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    )

    @staticmethod
    def validate(email: str) -> bool:
        """Validate email format.
        
        Args:
            email: Email address to validate.
        
        Returns:
            True if valid, False otherwise.
        """
        if not email or not isinstance(email, str):
            return False
        return bool(EmailValidator.EMAIL_PATTERN.match(email))

    @staticmethod
    def validate_or_raise(email: str) -> None:
        """Validate email or raise ValidationError."""
        if not EmailValidator.validate(email):
            raise ValidationError(f"Invalid email format: {email}")


class UsernameValidator:
    """Username validation."""

    MIN_LENGTH = 3
    MAX_LENGTH = 80
    PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")

    @staticmethod
    def validate(username: str) -> bool:
        """Validate username.
        
        Args:
            username: Username to validate.
        
        Returns:
            True if valid, False otherwise.
        """
        if not username or not isinstance(username, str):
            return False
        
        if not (UsernameValidator.MIN_LENGTH <= len(username) <= UsernameValidator.MAX_LENGTH):
            return False
        
        return bool(UsernameValidator.PATTERN.match(username))

    @staticmethod
    def validate_or_raise(username: str) -> None:
        """Validate username or raise ValidationError."""
        if not UsernameValidator.validate(username):
            raise ValidationError(
                f"Invalid username: must be 3-80 characters, alphanumeric with - and _"
            )


class BetValidator:
    """Bet validation."""

    @staticmethod
    def validate_sport(sport: str) -> bool:
        """Validate sport name."""
        valid_sports = {
            "Football",
            "Basketball",
            "Tennis",
            "Ice Hockey",
            "Baseball",
            "American Football",
            "Soccer",
            "Volleyball",
            "Rugby",
            "Cricket",
        }
        return sport in valid_sports

    @staticmethod
    def validate_status(status: str) -> bool:
        """Validate bet status."""
        valid_statuses = {"pending", "won", "lost", "void", "misprice"}
        return status in valid_statuses

    @staticmethod
    def validate_bookmakers(bookmakers: List[dict]) -> bool:
        """Validate bookmakers list.
        
        Args:
            bookmakers: List of bookmaker data.
        
        Returns:
            True if valid, False otherwise.
        """
        if not isinstance(bookmakers, list) or not bookmakers:
            return False

        for bm in bookmakers:
            if not isinstance(bm, dict):
                return False
            if "name" not in bm or "odds" not in bm or "stake" not in bm:
                return False
            if not isinstance(bm["odds"], (int, float)) or bm["odds"] <= 0:
                return False
            if not isinstance(bm["stake"], (int, float)) or bm["stake"] <= 0:
                return False

        return True

    @staticmethod
    def validate_profit_and_roi(
        potential_profit: float,
        roi: float,
        total_stake: float
    ) -> bool:
        """Validate profit and ROI calculations.
        
        Args:
            potential_profit: Potential profit amount.
            roi: Return on investment percentage.
            total_stake: Total stake amount.
        
        Returns:
            True if valid, False otherwise.
        """
        if total_stake <= 0:
            return False

        # Calculate expected ROI from profit and stake
        calculated_roi = (potential_profit / total_stake) * 100

        # Allow 0.01% tolerance for floating point errors
        tolerance = 0.01
        return abs(calculated_roi - roi) <= tolerance

    @staticmethod
    def validate_confidence_score(score: Optional[float]) -> bool:
        """Validate ML confidence score (0.0 to 1.0)."""
        if score is None:
            return True  # Optional field
        return isinstance(score, (int, float)) and 0.0 <= score <= 1.0


class StatisticsValidator:
    """Statistics validation."""

    @staticmethod
    def validate_win_rate(won_bets: int, total_bets: int) -> bool:
        """Validate win rate calculation.
        
        Args:
            won_bets: Number of won bets.
            total_bets: Total number of bets.
        
        Returns:
            True if valid, False otherwise.
        """
        if total_bets == 0:
            return won_bets == 0  # Can't have wins without bets
        return 0 <= won_bets <= total_bets

    @staticmethod
    def validate_roi(roi: float) -> bool:
        """Validate ROI is a reasonable number."""
        # ROI can be negative (losses) but shouldn't be extreme
        return isinstance(roi, (int, float)) and -10000 <= roi <= 10000

    @staticmethod
    def validate_odds(average_odds: float) -> bool:
        """Validate average odds are reasonable (1.01 to 100.0)."""
        return isinstance(average_odds, (int, float)) and 1.01 <= average_odds <= 100.0


class ModelMetricValidator:
    """Model metrics validation."""

    @staticmethod
    def validate_metric_score(score: Optional[float]) -> bool:
        """Validate metric score (0.0 to 1.0).
        
        Args:
            score: Metric score (accuracy, precision, recall, etc).
        
        Returns:
            True if valid, False otherwise.
        """
        if score is None:
            return True  # Optional field
        return isinstance(score, (int, float)) and 0.0 <= score <= 1.0

    @staticmethod
    def validate_model_version(version: str) -> bool:
        """Validate model version format (e.g., '1.0', '2.1.3')."""
        pattern = re.compile(r"^\d+(\.\d+)*$")
        return bool(pattern.match(version))


def validate_timestamp_not_future(timestamp: datetime) -> bool:
    """Validate timestamp is not in the future."""
    return timestamp <= datetime.utcnow()
