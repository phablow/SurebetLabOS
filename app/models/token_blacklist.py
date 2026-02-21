"""Token blacklist model for tracking revoked tokens."""

from datetime import datetime
from app import db
from app.models.base import BaseModel


class TokenBlacklist(BaseModel):
    """Blacklisted JWT tokens (logout tracking)."""
    
    __tablename__ = "token_blacklist"
    
    token = db.Column(db.Text, unique=True, nullable=False, index=True)
    token_type = db.Column(db.String(20), nullable=False)  # access, refresh
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    revoked_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)  # When token naturally expires
    reason = db.Column(db.String(100))  # logout, password_change, etc.
    
    __table_args__ = (
        db.Index("idx_token_blacklist_user_revoked", "user_id", "revoked_at"),
        db.Index("idx_token_blacklist_expires", "expires_at"),
    )
    
    def __init__(
        self,
        token: str,
        token_type: str,
        expires_at: datetime,
        user_id: int = None,
        reason: str = None,
    ):
        """Initialize TokenBlacklist.
        
        Args:
            token: The jwt token string
            token_type: 'access' or 'refresh'
            expires_at: When token naturally expires
            user_id: Associated user ID (optional)
            reason: Revocation reason (logout, password_change, etc)
        """
        self.token = token
        self.token_type = token_type
        self.expires_at = expires_at
        self.user_id = user_id
        self.reason = reason
    
    def __repr__(self):
        return f"<TokenBlacklist {self.token_type} (user={self.user_id})>"
    
    @staticmethod
    def is_blacklisted(token: str) -> bool:
        """Check if token is blacklisted.
        
        Args:
            token: JWT token to check
        
        Returns:
            True if blacklisted, False otherwise
        """
        return TokenBlacklist.query.filter_by(token=token).first() is not None
    
    @staticmethod
    def revoke(
        token: str,
        token_type: str,
        expires_at: datetime,
        user_id: int = None,
        reason: str = None
    ) -> "TokenBlacklist":
        """Add token to blacklist.
        
        Args:
            token: JWT token to revoke
            token_type: 'access' or 'refresh'
            expires_at: Token expiration time
            user_id: Associated user ID
            reason: Revocation reason
        
        Returns:
            TokenBlacklist instance
        """
        blacklist_entry = TokenBlacklist(
            token=token,
            token_type=token_type,
            expires_at=expires_at,
            user_id=user_id,
            reason=reason,
        )
        db.session.add(blacklist_entry)
        db.session.commit()
        return blacklist_entry
    
    @staticmethod
    def cleanup_expired():
        """Remove expired tokens from blacklist.
        
        Should be run periodically (e.g., daily via cron).
        """
        now = datetime.utcnow()
        TokenBlacklist.query.filter(TokenBlacklist.expires_at < now).delete()
        db.session.commit()
