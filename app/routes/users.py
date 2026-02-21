"""Users API routes."""

from flask import Blueprint, request
from app import db
from app.models import User
from app.errors import ValidationError, NotFoundError, ConflictError
from app.auth.decorators import login_required
from app.api_utils import (
    api_response, error_response, validate_request_json,
    serialize_dict, paginate_query, get_pagination_meta
)

users_bp = Blueprint('users', __name__, url_prefix='/api/users')


@users_bp.route('', methods=['GET'])
@login_required
def list_users(authenticated_user_id):
    """
    List all users with pagination.
    
    Query Parameters:
        page: Page number (default 1)
        per_page: Items per page (default 20, max 100)
    
    Returns:
        200: List of users with pagination metadata
        400: Invalid pagination parameters
    """
    query = User.query
    items, total, page, per_page = paginate_query(query, page=None, per_page=None)
    
    users = [serialize_dict(u, exclude=['password_hash']) for u in items]
    pagination = get_pagination_meta(total, page, per_page)
    
    return api_response(
        data={
            "users": users,
            "pagination": pagination
        }
    )


@users_bp.route('/<int:user_id>', methods=['GET'])
@login_required
def get_user(authenticated_user_id, user_id):
    """
    Get a single user by ID.
    
    Path Parameters:
        user_id: User ID
    
    Returns:
        200: User object
        404: User not found
    """
    user = db.session.get(User, user_id)
    
    if not user:
        return error_response(
            "NOT_FOUND",
            f"User with id {user_id} not found",
            http_code=404
        )
    
    return api_response(
        data=serialize_dict(user, exclude=['password_hash'])
    )


@users_bp.route('', methods=['POST'])
@validate_request_json(required_fields=['username', 'email', 'password'])
def create_user():
    """
    Create a new user.
    
    Request Body:
        username: Username (3-80 chars, alphanumeric + -_)
        email: Email address (RFC validated)
        password: Password (6+ chars)
    
    Returns:
        201: User created successfully
        400: Validation error
        409: Username or email already exists
    """
    data = request.get_json()
    
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    
    # Check for existing username
    if User.query.filter_by(username=username).first():
        return error_response(
            "CONFLICT",
            f"Username '{username}' already exists",
            http_code=409
        )
    
    # Check for existing email
    if User.query.filter_by(email=email).first():
        return error_response(
            "CONFLICT",
            f"Email '{email}' already exists",
            http_code=409
        )
    
    try:
        user = User(username=username, email=email, password=password)
        db.session.add(user)
        db.session.commit()
        
        return api_response(
            data=serialize_dict(user, exclude=['password_hash']),
            code=201
        )
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "VALIDATION_ERROR",
            str(e),
            http_code=400,
            details={"error": str(e)}
        )


@users_bp.route('/<int:user_id>', methods=['PUT'])
@login_required
@validate_request_json()
def update_user(authenticated_user_id, user_id):
    """
    Update a user.
    
    Path Parameters:
        user_id: User ID
    
    Request Body (optional):
        email: New email address
        is_active: Account status (true/false)
    
    Returns:
        200: User updated successfully
        404: User not found
        400: Validation error
        409: Email already exists
    """
    user = db.session.get(User, user_id)
    
    if not user:
        return error_response(
            "NOT_FOUND",
            f"User with id {user_id} not found",
            http_code=404
        )
    
    data = request.get_json()
    
    # Update email if provided
    if 'email' in data:
        new_email = data['email'].strip()
        
        # Check for duplicate
        if new_email != user.email and User.query.filter_by(email=new_email).first():
            return error_response(
                "CONFLICT",
                f"Email '{new_email}' already exists",
                http_code=409
            )
        
        user.email = new_email
    
    # Update is_active if provided
    if 'is_active' in data:
        user.is_active = bool(data['is_active'])
    
    try:
        db.session.commit()
        
        return api_response(
            data=serialize_dict(user, exclude=['password_hash'])
        )
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "VALIDATION_ERROR",
            str(e),
            http_code=400
        )


@users_bp.route('/<int:user_id>', methods=['DELETE'])
@login_required
def delete_user(authenticated_user_id, user_id):
    """
    Delete a user and cascade delete related data.
    
    Path Parameters:
        user_id: User ID
    
    Returns:
        204: User deleted successfully
        404: User not found
    """
    user = db.session.get(User, user_id)
    
    if not user:
        return error_response(
            "NOT_FOUND",
            f"User with id {user_id} not found",
            http_code=404
        )
    
    try:
        db.session.delete(user)
        db.session.commit()
        
        return '', 204  # No content response
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "INTERNAL_SERVER_ERROR",
            f"Failed to delete user: {str(e)}",
            http_code=500
        )
