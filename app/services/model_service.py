"""Model management service - ML model lifecycle management."""
from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.exc import IntegrityError

from app.models import ModelMetric, User
from app.services.exceptions import ValidationError, NotFoundError, DatabaseError


class ModelService:
    """Service for ML model management and lifecycle."""
    
    def __init__(self, db):
        """Initialize model service.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def register_model(self, user_id: int, model_data: dict) -> Dict[str, Any]:
        """Register a new model version.
        
        Args:
            user_id: User who owns the model
            model_data: {
                'model_id': str,
                'model_version': str,
                'description': str (optional)
            }
            
        Returns:
            dict: Model metadata
            
        Raises:
            ValidationError: If data invalid
            NotFoundError: If user not found
            DatabaseError: If operation fails
        """
        # Validate user
        self._get_user_or_raise(user_id)
        
        # Validate model data
        if not model_data.get('model_id'):
            raise ValidationError("model_id required", field="model_id")
        
        if not model_data.get('model_version'):
            raise ValidationError("model_version required", field="model_version")
        
        try:
            # Create model metrics entry with all provided metrics
            metrics = ModelMetric(
                user_id=user_id,
                model_id=model_data['model_id'],
                model_version=model_data['model_version'],
                accuracy=model_data.get('accuracy'),
                precision=model_data.get('precision'),
                recall=model_data.get('recall'),
                f1_score=model_data.get('f1_score'),
                auc_roc=model_data.get('auc_roc'),
                notes=model_data.get('description')
            )
            
            self.db.session.add(metrics)
            self.db.session.flush()
            self.db.session.commit()
            
            return self._metrics_to_dict(metrics)
        
        except IntegrityError as e:
            self.db.session.rollback()
            raise DatabaseError(f"Failed to register model: {str(e)}", original_error=e)
        except Exception as e:
            self.db.session.rollback()
            raise DatabaseError(f"Failed to register model: {str(e)}", original_error=e)
    
    def get_active_model(self, user_id: int) -> Dict[str, Any]:
        """Get currently active model for user (highest score).
        
        Args:
            user_id: User ID
            
        Returns:
            dict: Model metadata
            
        Raises:
            NotFoundError: If no models found
        """
        self._get_user_or_raise(user_id)
        
        # Get model with highest accuracy
        metrics = ModelMetric.query.filter_by(user_id=user_id)\
            .order_by(ModelMetric.accuracy.desc())\
            .first()
        
        if not metrics:
            raise NotFoundError("ModelMetrics", f"user_id={user_id}")
        
        return self._metrics_to_dict(metrics)
    
    def record_prediction(self, user_id: int, model_id: str,
                         prediction_data: dict) -> None:
        """Log a prediction with result.
        
        Args:
            user_id: User who made prediction
            model_id: Model that made prediction
            prediction_data: {
                'result_correct': bool,
                'confidence': float (0-100),
                'prediction': any,
                'actual': any,
                'notes': str (optional)
            }
            
        Raises:
            ValidationError: If data invalid
            NotFoundError: If model not found
            DatabaseError: If operation fails
        """
        # Get model
        metrics = ModelMetric.query.filter(
            ModelMetric.user_id == user_id,
            ModelMetric.model_id == model_id
        ).first()
        
        if not metrics:
            raise NotFoundError("ModelMetric", model_id)
        
        try:
            # Update prediction count
            metrics.predictions_made = (metrics.predictions_made or 0) + 1
            
            # Update correct count if applicable
            if prediction_data.get('result_correct'):
                metrics.correct_predictions = (metrics.correct_predictions or 0) + 1
            
            # Recalculate accuracy as a percentage (0-100)
            if metrics.predictions_made > 0:
                metrics.accuracy = (metrics.correct_predictions / metrics.predictions_made) * 100
            
            metrics.updated_at = datetime.utcnow()
            self.db.session.commit()
        
        except Exception as e:
            self.db.session.rollback()
            raise DatabaseError(f"Failed to record prediction: {str(e)}", original_error=e)
    
    def update_model_metrics(self, model_id: str, metrics_data: dict) -> Dict[str, Any]:
        """Update model performance metrics.
        
        Args:
            model_id: Model ID
            metrics_data: {
                'accuracy': float,
                'precision': float,
                'recall': float,
                'f1_score': float,
                'auc_roc': float (optional)
            }
            
        Returns:
            dict: Updated metrics
            
        Raises:
            NotFoundError: If model not found
            DatabaseError: If operation fails
        """
        metrics = ModelMetric.query.filter_by(model_id=model_id).first()
        
        if not metrics:
            raise NotFoundError("ModelMetric", model_id)
        
        try:
            # Update metrics
            if 'accuracy' in metrics_data:
                metrics.accuracy = float(metrics_data['accuracy'])
            if 'precision' in metrics_data:
                metrics.precision = float(metrics_data['precision'])
            if 'recall' in metrics_data:
                metrics.recall = float(metrics_data['recall'])
            if 'f1_score' in metrics_data:
                metrics.f1_score = float(metrics_data['f1_score'])
            if 'auc_roc' in metrics_data:
                metrics.auc_roc = float(metrics_data['auc_roc'])
            
            metrics.updated_at = datetime.utcnow()
            self.db.session.commit()
            
            return self._metrics_to_dict(metrics)
        
        except ValueError as e:
            raise ValidationError(f"Invalid metric value: {str(e)}")
        except Exception as e:
            self.db.session.rollback()
            raise DatabaseError(f"Failed to update metrics: {str(e)}", original_error=e)
    
    def compare_models(self, model_id1: str, model_id2: str) -> Dict[str, Any]:
        """Compare two models' performance.
        
        Args:
            model_id1: First model ID
            model_id2: Second model ID
            
        Returns:
            dict: Comparison data
            
        Raises:
            NotFoundError: If model not found
        """
        m1 = ModelMetric.query.filter_by(model_id=model_id1).first()
        m2 = ModelMetric.query.filter_by(model_id=model_id2).first()
        
        if not m1:
            raise NotFoundError("ModelMetric", model_id1)
        if not m2:
            raise NotFoundError("ModelMetric", model_id2)
        
        return {
            model_id1: self._metrics_to_dict(m1),
            model_id2: self._metrics_to_dict(m2),
            'comparison': {
                'accuracy_diff': (m2.accuracy or 0) - (m1.accuracy or 0),
                'precision_diff': (m2.precision or 0) - (m1.precision or 0),
                'recall_diff': (m2.recall or 0) - (m1.recall or 0),
                'f1_diff': (m2.f1_score or 0) - (m1.f1_score or 0),
                'better_model': model_id2 if (m2.accuracy or 0) > (m1.accuracy or 0) else model_id1,
            }
        }
    
    def get_model_history(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all models for user.
        
        Args:
            user_id: User ID
            
        Returns:
            list: Model history
            
        Raises:
            NotFoundError: If user not found
        """
        self._get_user_or_raise(user_id)
        
        metrics_list = ModelMetric.query.filter_by(user_id=user_id)\
            .order_by(ModelMetric.created_at.desc())\
            .all()
        
        return [self._metrics_to_dict(m) for m in metrics_list]
    
    def get_best_model(self, user_id: int) -> Dict[str, Any]:
        """Get best performing model for user.
        
        Args:
            user_id: User ID
            
        Returns:
            dict: Best model metrics
            
        Raises:
            NotFoundError: If no models found
        """
        self._get_user_or_raise(user_id)
        
        # Get model with highest accuracy (or F1 if accuracy is null)
        # Handle NULL values by coalescing to -1
        metrics = ModelMetric.query.filter_by(user_id=user_id)\
            .order_by(ModelMetric.accuracy.desc(), ModelMetric.f1_score.desc())\
            .first()
        
        if not metrics:
            raise NotFoundError("ModelMetric", f"user_id={user_id}")
        
        return self._metrics_to_dict(metrics)
    
    def calculate_model_ranking(self, user_id: int) -> List[Dict[str, Any]]:
        """Get models ranked by performance.
        
        Args:
            user_id: User ID
            
        Returns:
            list: Ranked models
            
        Raises:
            NotFoundError: If user not found
        """
        self._get_user_or_raise(user_id)
        
        metrics_list = ModelMetric.query.filter_by(user_id=user_id)\
            .order_by(ModelMetric.accuracy.desc(), ModelMetric.f1_score.desc())\
            .all()
        
        ranked = []
        for rank, metrics in enumerate(metrics_list, 1):
            data = self._metrics_to_dict(metrics)
            data['rank'] = rank
            ranked.append(data)
        
        return ranked
    
    # Private helpers
    
    @staticmethod
    def _metrics_to_dict(metrics: ModelMetric) -> Dict[str, Any]:
        """Convert ModelMetrics to dictionary."""
        return {
            'id': metrics.id,
            'user_id': metrics.user_id,
            'model_id': metrics.model_id,
            'model_version': metrics.model_version,
            'accuracy': metrics.accuracy or 0.0,
            'precision': metrics.precision or 0.0,
            'recall': metrics.recall or 0.0,
            'f1_score': metrics.f1_score or 0.0,
            'auc_roc': metrics.auc_roc or 0.0,
            'predictions_made': metrics.predictions_made or 0,
            'correct_predictions': metrics.correct_predictions or 0,
            'timestamp': metrics.timestamp.isoformat() if metrics.timestamp else None,
            'notes': metrics.notes,
            'created_at': metrics.created_at.isoformat() if metrics.created_at else None,
            'updated_at': metrics.updated_at.isoformat() if metrics.updated_at else None,
        }
    
    @staticmethod
    def _get_user_or_raise(user_id: int) -> User:
        """Get user or raise NotFoundError."""
        user = User.query.get(user_id)
        if not user:
            raise NotFoundError("User", str(user_id))
        return user
