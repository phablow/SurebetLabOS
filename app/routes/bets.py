"""Bets API routes."""

from flask import Blueprint, request
from app import db
from app.models import Bet, User
from app.errors import ValidationError, NotFoundError
from app.auth.decorators import login_required
from app.api_utils import (
    api_response, error_response, validate_request_json,
    serialize_dict, paginate_query, get_pagination_meta
)

bets_bp = Blueprint('bets', __name__, url_prefix='/api/bets')


@bets_bp.route('', methods=['GET'])
@login_required
def list_bets(authenticated_user_id):
    """
    List bets with filtering and pagination.
    
    Query Parameters:
        user_id: Filter by user ID (required)
        status: Filter by status (pending, won, lost, void, misprice)
        sport: Filter by sport
        page: Page number (default 1)
        per_page: Items per page (default 20, max 100)
    
    Returns:
        200: List of bets
        400: Missing user_id parameter
    """
    user_id = request.args.get('user_id', type=int)
    
    if not user_id:
        return error_response(
            "MISSING_PARAMETER",
            "user_id query parameter is required",
            http_code=400
        )
    
    # Verify user exists
    user = db.session.get(User, user_id)
    if not user:
        return error_response(
            "NOT_FOUND",
            f"User with id {user_id} not found",
            http_code=404
        )
    
    # Build query
    query = Bet.query.filter_by(user_id=user_id)
    
    # Apply filters
    status = request.args.get('status')
    if status:
        query = query.filter_by(status=status)
    
    sport = request.args.get('sport')
    if sport:
        query = query.filter_by(sport=sport)
    
    # Order by timestamp descending
    query = query.order_by(Bet.timestamp.desc())
    
    # Paginate
    items, total, page, per_page = paginate_query(query)
    
    bets = [serialize_dict(b) for b in items]
    pagination = get_pagination_meta(total, page, per_page)
    
    return api_response(
        data={
            "bets": bets,
            "pagination": pagination
        }
    )


@bets_bp.route('/<int:bet_id>', methods=['GET'])
@login_required
def get_bet(authenticated_user_id, bet_id):
    """
    Get a single bet by ID.
    
    Path Parameters:
        bet_id: Bet ID
    
    Returns:
        200: Bet object
        404: Bet not found
    """
    bet = db.session.get(Bet, bet_id)
    
    if not bet:
        return error_response(
            "NOT_FOUND",
            f"Bet with id {bet_id} not found",
            http_code=404
        )
    
    return api_response(data=serialize_dict(bet))


@bets_bp.route('', methods=['POST'])
@login_required
@validate_request_json(required_fields=['timestamp', 'sport', 'bookmakers', 'potential_profit'])
def create_bet(authenticated_user_id):
    """
    Create a new bet.
    
    Request Body:
        user_id: User ID
        sport: Sport type (e.g., 'football', 'basketball')
        bookmakers: JSON array of bookmakers
        potential_profit: Expected profit amount
        roi: Return on investment (optional)
        confidence_score: Model confidence 0.0-1.0 (optional)
        model_id: Model identifier (optional)
    
    Returns:
        201: Bet created successfully
        400: Validation error
        404: User not found
    """
    data = request.get_json()
    
    user_id = data.get('user_id')
    user = db.session.get(User, user_id)
    
    if not user:
        return error_response(
            "NOT_FOUND",
            f"User with id {user_id} not found",
            http_code=404
        )
    
    try:
        bet = Bet(
            user_id=user_id,
            sport=data.get('sport'),
            bookmakers=data.get('bookmakers'),
            potential_profit=data.get('potential_profit'),
            roi=data.get('roi'),
            confidence_score=data.get('confidence_score'),
            model_id=data.get('model_id')
        )
        
        db.session.add(bet)
        db.session.commit()
        
        return api_response(
            data=serialize_dict(bet),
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


@bets_bp.route('/<int:bet_id>', methods=['PUT'])
@login_required
@validate_request_json()
def update_bet(authenticated_user_id, bet_id):
    """
    Update a bet.
    
    Path Parameters:
        bet_id: Bet ID
    
    Request Body (optional):
        roi: New ROI value
        potential_profit: New potential profit
        notes: Bet notes
    
    Returns:
        200: Bet updated successfully
        404: Bet not found
    """
    bet = db.session.get(Bet, bet_id)
    
    if not bet:
        return error_response(
            "NOT_FOUND",
            f"Bet with id {bet_id} not found",
            http_code=404
        )
    
    data = request.get_json()
    
    if 'roi' in data:
        bet.roi = data['roi']
    
    if 'potential_profit' in data:
        bet.potential_profit = data['potential_profit']
    
    try:
        db.session.commit()
        return api_response(data=serialize_dict(bet))
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "VALIDATION_ERROR",
            str(e),
            http_code=400
        )


@bets_bp.route('/<int:bet_id>', methods=['DELETE'])
@login_required
def delete_bet(authenticated_user_id, bet_id):
    """
    Delete a bet.
    
    Path Parameters:
        bet_id: Bet ID
    
    Returns:
        204: Bet deleted successfully
        404: Bet not found
    """
    bet = db.session.get(Bet, bet_id)
    
    if not bet:
        return error_response(
            "NOT_FOUND",
            f"Bet with id {bet_id} not found",
            http_code=404
        )
    
    try:
        db.session.delete(bet)
        db.session.commit()
        return '', 204
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "INTERNAL_SERVER_ERROR",
            f"Failed to delete bet: {str(e)}",
            http_code=500
        )


# Status transition endpoints

@bets_bp.route('/<int:bet_id>/won', methods=['POST'])
@login_required
def mark_bet_won(authenticated_user_id, bet_id):
    """
    Mark a bet as won.
    
    Path Parameters:
        bet_id: Bet ID
    
    Returns:
        200: Bet status updated
        404: Bet not found
    """
    bet = db.session.get(Bet, bet_id)
    
    if not bet:
        return error_response(
            "NOT_FOUND",
            f"Bet with id {bet_id} not found",
            http_code=404
        )
    
    try:
        bet.mark_as_won()
        db.session.commit()
        return api_response(data=serialize_dict(bet))
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@bets_bp.route('/<int:bet_id>/lost', methods=['POST'])
@login_required
def mark_bet_lost(authenticated_user_id, bet_id):
    """
    Mark a bet as lost.
    
    Path Parameters:
        bet_id: Bet ID
    
    Returns:
        200: Bet status updated
        404: Bet not found
    """
    bet = db.session.get(Bet, bet_id)
    
    if not bet:
        return error_response(
            "NOT_FOUND",
            f"Bet with id {bet_id} not found",
            http_code=404
        )
    
    try:
        bet.mark_as_lost()
        db.session.commit()
        return api_response(data=serialize_dict(bet))
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@bets_bp.route('/<int:bet_id>/void', methods=['POST'])
@login_required
def mark_bet_void(authenticated_user_id, bet_id):
    """
    Mark a bet as void.
    
    Path Parameters:
        bet_id: Bet ID
    
    Returns:
        200: Bet status updated
        404: Bet not found
    """
    bet = db.session.get(Bet, bet_id)
    
    if not bet:
        return error_response(
            "NOT_FOUND",
            f"Bet with id {bet_id} not found",
            http_code=404
        )
    
    try:
        bet.mark_as_void()
        db.session.commit()
        return api_response(data=serialize_dict(bet))
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@bets_bp.route('/<int:bet_id>/misprice', methods=['POST'])
@login_required
def mark_bet_misprice(authenticated_user_id, bet_id):
    """
    Mark a bet as misprice.
    
    Path Parameters:
        bet_id: Bet ID
    
    Returns:
        200: Bet status updated
        404: Bet not found
    """
    bet = db.session.get(Bet, bet_id)
    
    if not bet:
        return error_response(
            "NOT_FOUND",
            f"Bet with id {bet_id} not found",
            http_code=404
        )
    
    try:
        bet.mark_as_misprice()
        db.session.commit()
        return api_response(data=serialize_dict(bet))
    
    except Exception as e:
        db.session.rollback()
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )
