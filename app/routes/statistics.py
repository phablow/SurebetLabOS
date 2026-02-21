"""Statistics API routes."""

from flask import Blueprint, request
from app import db
from app.models import User, Statistics
from app.errors import NotFoundError, ValidationError
from app.auth.decorators import login_required
from app.api_utils import (
    api_response, error_response, validate_request_json,
    serialize_dict
)

statistics_bp = Blueprint('statistics', __name__, url_prefix='/api')


@statistics_bp.route('/users/<int:user_id>/statistics', methods=['GET'])
@login_required
def get_user_statistics(authenticated_user_id, user_id):
    """
    Get user's statistics.
    
    Path Parameters:
        user_id: User ID
    
    Returns:
        200: User statistics
        404: User or statistics not found
    """
    user = db.session.get(User, user_id)
    
    if not user:
        return error_response(
            "NOT_FOUND",
            f"User with id {user_id} not found",
            http_code=404
        )
    
    stats = Statistics.query.filter_by(user_id=user_id).first()
    
    if not stats:
        return error_response(
            "NOT_FOUND",
            f"Statistics for user {user_id} not found",
            http_code=404
        )
    
    return api_response(data=serialize_dict(stats))


@statistics_bp.route('/users/<int:user_id>/statistics', methods=['POST'])
@login_required
@validate_request_json(required_fields=['stake', 'odds', 'outcome'])
def record_bet_result(authenticated_user_id, user_id):
    """
    Record a bet result and update statistics.
    
    Path Parameters:
        user_id: User ID
    
    Request Body:
        stake: Bet stake amount
        odds: Bet odds
        outcome: Outcome ('won', 'lost', 'void')
    
    Returns:
        200: Statistics updated
        404: User or statistics not found
        400: Validation error
    """
    user = db.session.get(User, user_id)
    
    if not user:
        return error_response(
            "NOT_FOUND",
            f"User with id {user_id} not found",
            http_code=404
        )
    
    stats = Statistics.query.filter_by(user_id=user_id).first()
    
    if not stats:
        return error_response(
            "NOT_FOUND",
            f"Statistics for user {user_id} not found",
            http_code=404
        )
    
    data = request.get_json()
    
    try:
        stake = float(data.get('stake', 0))
        odds = float(data.get('odds', 0))
        outcome = data.get('outcome', '').lower()
        
        # Validate outcome
        if outcome not in ['won', 'lost', 'void']:
            return error_response(
                "VALIDATION_ERROR",
                f"Invalid outcome. Must be 'won', 'lost', or 'void'",
                http_code=400,
                details={"valid_outcomes": ['won', 'lost', 'void']}
            )
        
        # Record bet result
        stats.add_bet_result(stake=stake, odds=odds, outcome=outcome)
        db.session.commit()
        
        return api_response(data=serialize_dict(stats))
    
    except ValueError as e:
        return error_response(
            "VALIDATION_ERROR",
            f"Invalid numeric value: {str(e)}",
            http_code=400
        )
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )
