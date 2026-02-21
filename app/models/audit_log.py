"""Audit Log model for activity tracking."""
from datetime import datetime
from typing import Optional, Dict, Any
from app import db
from app.models.base import BaseModel
from app.models.validators import ValidationError


class AuditLog(BaseModel):
    """Audit log for tracking user activity."""

    __tablename__ = "audit_logs"

    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    
    # Activity tracking
    action = db.Column(db.String(50), nullable=False)  # create_bet, update_bet, etc.
    resource_type = db.Column(db.String(50))  # bet, user, statistics, etc.
    resource_id = db.Column(db.Integer)  # ID of the affected resource
    
    # Changes
    old_value = db.Column(db.JSON)  # JSON of previous state
    new_value = db.Column(db.JSON)  # JSON of new state
    
    # Context
    ip_address = db.Column(db.String(45))  # IPv4 or IPv6
    user_agent = db.Column(db.Text)
    
    # Metadata
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    __table_args__ = (
        db.Index("idx_audit_user_timestamp", "user_id", "timestamp"),
    )

    def __init__(
        self,
        user_id: int,
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[int] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Initialize AuditLog with validation.
        
        Args:
            user_id: User who performed the action.
            action: Action description.
            resource_type: Type of resource affected.
            resource_id: ID of resource affected.
            old_value: Previous state (JSON).
            new_value: New state (JSON).
            ip_address: Client IP address.
            user_agent: Client user agent string.
        
        Raises:
            ValidationError: If validation fails.
        """
        valid_actions = {
            "create_bet",
            "update_bet",
            "delete_bet",
            "mark_won",
            "mark_lost",
            "mark_void",
            "create_user",
            "update_user",
            "delete_user",
            "login",
            "logout",
            "password_change",
        }
        
        if action not in valid_actions:
            raise ValidationError(f"Invalid action: {action}")
        
        self.user_id = user_id
        self.action = action
        self.resource_type = resource_type
        self.resource_id = resource_id
        self.old_value = old_value
        self.new_value = new_value
        self.ip_address = ip_address
        self.user_agent = user_agent

    def __repr__(self):
        return f"<AuditLog {self.action} {self.resource_type}:{self.resource_id}>"

    @staticmethod
    def log_action(
        user_id: int,
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[int] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> "AuditLog":
        """Create and save an audit log entry.
        
        Args:
            user_id: User who performed the action.
            action: Action description.
            resource_type: Type of resource affected.
            resource_id: ID of resource affected.
            old_value: Previous state (JSON).
            new_value: New state (JSON).
            ip_address: Client IP address.
            user_agent: Client user agent string.
        
        Returns:
            Created AuditLog instance.
        """
        log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            old_value=old_value,
            new_value=new_value,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        log.save()
        return log

    def to_dict(self):
        """Convert to dictionary."""
        return super().to_dict()
