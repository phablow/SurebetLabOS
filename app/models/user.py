"""User model."""
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.models.base import BaseModel
from app.models.validators import EmailValidator, UsernameValidator, ValidationError


class User(BaseModel):
    """User account model."""

    __tablename__ = "users"

    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    role = db.Column(db.String(20), default="user", nullable=False, index=True)  # user, admin, analyst
    last_login = db.Column(db.DateTime, nullable=True)
    is_locked = db.Column(db.Boolean, default=False, nullable=False)

    # Relationships
    bets = db.relationship("Bet", cascade="all, delete-orphan", backref="user")
    statistics = db.relationship(
        "Statistics", uselist=False, cascade="all, delete-orphan", backref="user"
    )
    model_metrics = db.relationship(
        "ModelMetric", cascade="all, delete-orphan", backref="user"
    )
    audit_logs = db.relationship(
        "AuditLog", cascade="all, delete-orphan", backref="user"
    )

    def __init__(self, username: str, email: str, password: str):
        """Initialize User with validation.
        
        Args:
            username: Unique username.
            email: User email address.
            password: Plain text password (will be hashed).
        
        Raises:
            ValidationError: If validation fails.
        """
        UsernameValidator.validate_or_raise(username)
        EmailValidator.validate_or_raise(email)
        
        self.username = username
        self.email = email
        self.is_active = True
        self.set_password(password)

    def __repr__(self):
        return f"<User {self.username}>"

    def set_password(self, password: str) -> None:
        """Hash and set password.
        
        Args:
            password: Plain text password.
        """
        if not password or len(password) < 6:
            raise ValidationError("Password must be at least 6 characters")
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify password.
        
        Args:
            password: Plain text password to verify.
        
        Returns:
            True if password matches, False otherwise.
        """
        return check_password_hash(self.password_hash, password)

    def activate(self) -> None:
        """Activate user account."""
        self.is_active = True

    def deactivate(self) -> None:
        """Deactivate user account."""
        self.is_active = False

    def get_statistics(self):
        """Get or create user statistics.
        
        Returns:
            Statistics object for this user.
        """
        if self.statistics is None:
            from app.models.statistics import Statistics
            self.statistics = Statistics(user_id=self.id)
            db.session.add(self.statistics)
            
        return self.statistics

    def get_total_profit(self) -> float:
        """Calculate total profit from all bets.
        
        Returns:
            Total profit amount.
        """
        if not self.statistics:
            return 0.0
        return self.statistics.total_profit

    def get_win_rate(self) -> float:
        """Get win rate percentage.
        
        Returns:
            Win rate as percentage (0-100).
        """
        if not self.statistics or self.statistics.total_bets == 0:
            return 0.0
        return (
            self.statistics.won_bets / self.statistics.total_bets
        ) * 100

    def to_dict(self, include_relationships=False):
        """Convert user to dictionary."""
        data = super().to_dict()
        
        # Remove sensitive data
        del data["password_hash"]

        if include_relationships:
            data.update(
                {
                    "bets_count": len(self.bets),
                    "statistics": (
                        self.statistics.to_dict() if self.statistics else None
                    ),
                }
            )

        return data
