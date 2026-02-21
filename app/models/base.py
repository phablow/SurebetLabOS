"""Base model class with common functionality."""
from datetime import datetime
from app import db


class BaseModel(db.Model):
    """Base model class with common columns and methods."""

    __abstract__ = True

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def to_dict(self, include_relationships=False):
        """Convert model to dictionary.
        
        Args:
            include_relationships: Whether to include related objects.
        
        Returns:
            Dictionary representation of the model.
        """
        data = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                data[column.name] = value.isoformat()
            else:
                data[column.name] = value
        return data

    def update_from_dict(self, data: dict):
        """Update model from dictionary.
        
        Args:
            data: Dictionary with column names as keys.
        
        Raises:
            ValueError: If trying to update invalid columns.
        """
        allowed_columns = {c.name for c in self.__table__.columns}
        protected_columns = {"id", "created_at"}

        for key, value in data.items():
            if key not in allowed_columns:
                raise ValueError(f"Invalid column: {key}")
            if key in protected_columns:
                raise ValueError(f"Cannot update protected column: {key}")
            setattr(self, key, value)

        self.updated_at = datetime.utcnow()

    def save(self):
        """Save model to database."""
        db.session.add(self)
        db.session.commit()
        return self

    def delete(self):
        """Delete model from database."""
        db.session.delete(self)
        db.session.commit()

    def refresh(self):
        """Refresh model from database."""
        db.session.refresh(self)
        return self
