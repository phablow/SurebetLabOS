"""Models API routes."""

from flask import Blueprint, request
from app import db
from app.models import User, ModelMetric
from app.errors import NotFoundError, ValidationError
from app.services.model_service import ModelService
from app.auth.decorators import login_required
from app.api_utils import (
    api_response, error_response, validate_request_json,
    serialize_dict, paginate_query, get_pagination_meta
)

models_bp = Blueprint('models', __name__, url_prefix='/api/models')


@models_bp.route('/register', methods=['POST'])
@login_required
@validate_request_json(required_fields=['model_id', 'model_version', 'accuracy'])
def register_model(authenticated_user_id):
    """
    Register a new model version.
    
    Request Body:
        user_id: User ID who owns the model
        model_id: Unique model identifier
        model_version: Version string (e.g., "1.0.0")
        name: Model name (optional)
        description: Model description (optional)
        accuracy: Accuracy score (0.0-1.0)
        precision: Precision score (optional)
        recall: Recall score (optional)
        f1_score: F1 score (optional)
        auc_roc: AUC-ROC score (optional)
    
    Returns:
        201: Model registered successfully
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
        service = ModelService(db)
        result = service.register_model(user_id, data)
        
        return api_response(
            data=result,
            code=201
        )
    except ValidationError as e:
        return error_response(
            "VALIDATION_ERROR",
            str(e),
            http_code=400,
            details={"field": getattr(e, 'field', None)}
        )
    except NotFoundError as e:
        return error_response(
            "NOT_FOUND",
            str(e),
            http_code=404
        )
    except Exception as e:
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@models_bp.route('/<string:model_id>', methods=['GET'])
@login_required
def get_model(authenticated_user_id, model_id):
    """
    Get model details by ID.
    
    Path Parameters:
        model_id: Model ID
    
    Returns:
        200: Model details
        404: Model not found
    """
    try:
        model = ModelMetric.query.filter_by(model_id=model_id).first()
        
        if not model:
            return error_response(
                "NOT_FOUND",
                f"Model with id {model_id} not found",
                http_code=404
            )
        
        return api_response(data=serialize_dict(model))
    
    except Exception as e:
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@models_bp.route('/user/<int:user_id>', methods=['GET'])
@login_required
def get_user_models(authenticated_user_id, user_id):
    """
    Get all models for a user with pagination.
    
    Path Parameters:
        user_id: User ID
    
    Query Parameters:
        page: Page number (default 1)
        per_page: Items per page (default 20, max 100)
    
    Returns:
        200: List of user models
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
        query = ModelMetric.query.filter_by(user_id=user_id)\
            .order_by(ModelMetric.created_at.desc())
        
        items, total, page, per_page = paginate_query(query)
        
        models = [serialize_dict(m) for m in items]
        pagination = get_pagination_meta(total, page, per_page)
        
        return api_response(
            data={
                "models": models,
                "pagination": pagination
            }
        )
    
    except Exception as e:
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@models_bp.route('/user/<int:user_id>/best', methods=['GET'])
@login_required
def get_best_model(authenticated_user_id, user_id):
    """
    Get the best performing model for a user.
    
    Path Parameters:
        user_id: User ID
    
    Returns:
        200: Best model
        404: User or models not found
    """
    user = db.session.get(User, user_id)
    if not user:
        return error_response(
            "NOT_FOUND",
            f"User with id {user_id} not found",
            http_code=404
        )
    
    try:
        service = ModelService(db)
        result = service.get_best_model(user_id)
        
        return api_response(data=result)
    
    except NotFoundError as e:
        return error_response(
            "NOT_FOUND",
            str(e),
            http_code=404
        )
    except Exception as e:
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@models_bp.route('/user/<int:user_id>/ranking', methods=['GET'])
@login_required
def get_model_ranking(authenticated_user_id, user_id):
    """
    Get models ranked by performance for a user.
    
    Path Parameters:
        user_id: User ID
    
    Returns:
        200: Ranked models list
        404: User or models not found
    """
    user = db.session.get(User, user_id)
    if not user:
        return error_response(
            "NOT_FOUND",
            f"User with id {user_id} not found",
            http_code=404
        )
    
    try:
        service = ModelService(db)
        result = service.calculate_model_ranking(user_id)
        
        return api_response(
            data={
                "ranking": result,
                "total": len(result)
            }
        )
    
    except NotFoundError as e:
        return error_response(
            "NOT_FOUND",
            str(e),
            http_code=404
        )
    except Exception as e:
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@models_bp.route('/compare', methods=['POST'])
@login_required
@validate_request_json(required_fields=['model_id1', 'model_id2'])
def compare_models(authenticated_user_id):
    """
    Compare two models' performance.
    
    Request Body:
        model_id1: First model ID
        model_id2: Second model ID
    
    Returns:
        200: Comparison data
        404: One or both models not found
    """
    data = request.get_json()
    model_id1 = data.get('model_id1')
    model_id2 = data.get('model_id2')
    
    try:
        service = ModelService(db)
        result = service.compare_models(model_id1, model_id2)
        
        return api_response(data=result)
    
    except NotFoundError as e:
        return error_response(
            "NOT_FOUND",
            str(e),
            http_code=404
        )
    except Exception as e:
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@models_bp.route('/<string:model_id>/prediction', methods=['POST'])
@login_required
@validate_request_json(required_fields=['user_id', 'result_correct'])
def record_prediction(authenticated_user_id, model_id):
    """
    Record a prediction result for a model.
    
    Path Parameters:
        model_id: Model ID
    
    Request Body:
        user_id: User ID who owns the model
        result_correct: Whether prediction was correct (boolean)
        confidence: Confidence score (optional, 0-100)
        prediction: Predicted value (optional)
        actual: Actual value (optional)
        notes: Additional notes (optional)
    
    Returns:
        200: Prediction recorded
        404: Model not found
    """
    data = request.get_json()
    user_id = data.get('user_id')
    
    try:
        service = ModelService(db)
        service.record_prediction(user_id, model_id, data)
        
        # Get updated model
        model = ModelMetric.query.filter(
            ModelMetric.user_id == user_id,
            ModelMetric.model_id == model_id
        ).first()
        
        if not model:
            return error_response(
                "NOT_FOUND",
                f"Model {model_id} not found",
                http_code=404
            )
        
        return api_response(data=serialize_dict(model))
    
    except NotFoundError as e:
        return error_response(
            "NOT_FOUND",
            str(e),
            http_code=404
        )
    except Exception as e:
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@models_bp.route('/<string:model_id>/metrics', methods=['PUT'])
@login_required
@validate_request_json()
def update_model_metrics(authenticated_user_id, model_id):
    """
    Update model performance metrics.
    
    Path Parameters:
        model_id: Model ID
    
    Request Body (optional):
        accuracy: Accuracy score (0.0-1.0)
        precision: Precision score
        recall: Recall score
        f1_score: F1 score
        auc_roc: AUC-ROC score
    
    Returns:
        200: Metrics updated
        404: Model not found
    """
    data = request.get_json()
    
    try:
        service = ModelService(db)
        result = service.update_model_metrics(model_id, data)
        
        return api_response(data=result)
    
    except NotFoundError as e:
        return error_response(
            "NOT_FOUND",
            str(e),
            http_code=404
        )
    except Exception as e:
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )


@models_bp.route('/user/<int:user_id>/history', methods=['GET'])
@login_required
def get_model_history(authenticated_user_id, user_id):
    """
    Get complete model history for a user.
    
    Path Parameters:
        user_id: User ID
    
    Returns:
        200: Model history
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
        service = ModelService(db)
        result = service.get_model_history(user_id)
        
        return api_response(
            data={
                "history": result,
                "total": len(result)
            }
        )
    
    except NotFoundError as e:
        return error_response(
            "NOT_FOUND",
            str(e),
            http_code=404
        )
    except Exception as e:
        return error_response(
            "INTERNAL_SERVER_ERROR",
            str(e),
            http_code=500
        )
