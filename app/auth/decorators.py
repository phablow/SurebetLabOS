"""Authentication decorators for Flask routes."""

from functools import wraps
from flask import request
from app.auth.jwt_handler import (
    validate_token,
    extract_user_id_from_token,
    get_token_role,
    InvalidTokenError,
    TokenExpiredError,
    JWTError,
)
from app.errors import UnauthorizedError, ForbiddenError


def login_required(f):
    """
    Decorator to require valid JWT token for endpoint.
    
    Protected endpoints require Authorization header with valid JWT token.
    
    Usage:
        @app.route('/api/protected')
        @login_required
        def protected_endpoint(user_id):
            return f"Hello user {user_id}"
    
    Raises:
        UnauthorizedError: If token is missing, invalid, or expired
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get token from Authorization header
        auth_header = request.headers.get("Authorization", "")
        
        if not auth_header:
            raise UnauthorizedError("Missing Authorization header")
        
        try:
            # Validate token
            payload = validate_token(auth_header)
            
            # Extract user_id - insert at beginning of args so it's first positional arg
            user_id = payload["sub"]
            new_args = (int(user_id),) + args
            
            # Call original function
            return f(*new_args, **kwargs)
        
        except TokenExpiredError:
            raise UnauthorizedError("Token has expired. Please refresh or login again")
        except InvalidTokenError as e:
            raise UnauthorizedError(f"Invalid token: {str(e)}")
        except JWTError as e:
            raise UnauthorizedError(f"Authentication failed: {str(e)}")
    
    return decorated_function


def role_required(*allowed_roles):
    """
    Decorator to require specific user roles.
    
    Must be stacked with @login_required.
    
    Usage:
        @app.route('/api/admin')
        @login_required
        @role_required('admin')
        def admin_endpoint(user_id):
            return f"Admin user {user_id}"
    
    Args:
        *allowed_roles: Variable args of allowed roles (e.g., 'admin', 'analyst')
    
    Raises:
        ForbiddenError: If user role not in allowed_roles
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get token from Authorization header
            auth_header = request.headers.get("Authorization", "")
            
            if not auth_header:
                raise UnauthorizedError("Missing Authorization header")
            
            try:
                # Validate token and get role
                payload = validate_token(auth_header)
                user_role = payload.get("role", "user")
                
                # Check if user has required role
                if user_role not in allowed_roles:
                    raise ForbiddenError(
                        f"User role '{user_role}' not authorized. "
                        f"Required: {', '.join(allowed_roles)}"
                    )
                
                # Call original function
                return f(*args, **kwargs)
            
            except (TokenExpiredError, InvalidTokenError) as e:
                raise UnauthorizedError(str(e))
            except JWTError as e:
                raise UnauthorizedError(f"Authentication failed: {str(e)}")
        
        return decorated_function
    
    return decorator


def optional_auth(f):
    """
    Decorator for endpoints that work with or without authentication.
    
    If token provided, validates it and passes user_id.
    If no token, continues with user_id=None.
    
    Usage:
        @app.route('/api/public')
        @optional_auth
        def public_endpoint(user_id=None):
            if user_id:
                return f"Logged in as {user_id}"
            else:
                return "Public access"
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        user_id = None
        
        if auth_header:
            try:
                payload = validate_token(auth_header)
                user_id = payload["sub"]
            except (InvalidTokenError, TokenExpiredError, JWTError):
                # Token invalid but endpoint accepts unauthenticated access
                pass
        
        kwargs["user_id"] = user_id
        return f(*args, **kwargs)
    
    return decorated_function
