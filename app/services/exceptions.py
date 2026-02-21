"""Custom exceptions for service layer."""


class BettingServiceError(Exception):
    """Base exception for betting service operations."""
    
    def __init__(self, message: str, code: str = "SERVICE_ERROR"):
        """Initialize exception.
        
        Args:
            message: Human-readable error message
            code: Machine-readable error code
        """
        self.message = message
        self.code = code
        super().__init__(self.message)


class ValidationError(BettingServiceError):
    """Raised when data validation fails."""
    
    def __init__(self, message: str, field: str = None):
        """Initialize validation error.
        
        Args:
            message: Error description
            field: Field that failed validation
        """
        self.field = field
        super().__init__(message, "VALIDATION_ERROR")


class NotFoundError(BettingServiceError):
    """Raised when requested resource not found."""
    
    def __init__(self, resource: str, identifier: str = None):
        """Initialize not found error.
        
        Args:
            resource: Type of resource (e.g., 'Bet', 'User')
            identifier: ID or key of missing resource
        """
        self.resource = resource
        self.identifier = identifier
        message = f"{resource} not found"
        if identifier:
            message += f": {identifier}"
        super().__init__(message, "NOT_FOUND")


class DuplicateError(BettingServiceError):
    """Raised when attempting to create duplicate resource."""
    
    def __init__(self, resource: str, identifier: str = None):
        """Initialize duplicate error.
        
        Args:
            resource: Type of resource
            identifier: Duplicate key or ID
        """
        self.resource = resource
        self.identifier = identifier
        message = f"{resource} already exists"
        if identifier:
            message += f": {identifier}"
        super().__init__(message, "DUPLICATE_ERROR")


class ConflictError(BettingServiceError):
    """Raised when operation conflicts with current state."""
    
    def __init__(self, message: str):
        """Initialize conflict error."""
        super().__init__(message, "CONFLICT")


class DatabaseError(BettingServiceError):
    """Raised when database operation fails."""
    
    def __init__(self, message: str, original_error: Exception = None):
        """Initialize database error.
        
        Args:
            message: Error description
            original_error: Original exception from DB
        """
        self.original_error = original_error
        super().__init__(message, "DATABASE_ERROR")
