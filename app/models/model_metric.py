"""Model Metric model for ML model performance tracking."""
from datetime import datetime
from app import db
from app.models.base import BaseModel
from app.models.validators import ModelMetricValidator, ValidationError


class ModelMetric(BaseModel):
    """ML Model performance metrics."""

    __tablename__ = "model_metrics"

    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    
    # Model identification
    model_id = db.Column(db.String(100), nullable=False)
    model_version = db.Column(db.String(20), nullable=False)
    
    # Metrics
    accuracy = db.Column(db.Float)  # 0.0 to 1.0
    precision = db.Column(db.Float)
    recall = db.Column(db.Float)
    f1_score = db.Column(db.Float)
    auc_roc = db.Column(db.Float)
    
    # Performance tracking
    predictions_made = db.Column(db.Integer, default=0)
    correct_predictions = db.Column(db.Integer, default=0)
    
    # Metadata
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    notes = db.Column(db.Text)
    
    __table_args__ = (
        db.Index("idx_model_metrics_user_timestamp", "user_id", "timestamp"),
    )

    def __init__(
        self,
        user_id: int,
        model_id: str,
        model_version: str,
        accuracy: float = None,
        precision: float = None,
        recall: float = None,
        f1_score: float = None,
        auc_roc: float = None,
        predictions_made: int = 0,
        correct_predictions: int = 0,
        notes: str = None,
    ):
        """Initialize ModelMetric with validation.
        
        Args:
            user_id: User ID.
            model_id: Model identifier.
            model_version: Model version string (e.g., "1.0").
            accuracy: Accuracy score (0.0-1.0).
            precision: Precision score (0.0-1.0).
            recall: Recall score (0.0-1.0).
            f1_score: F1 score (0.0-1.0).
            auc_roc: AUC-ROC score (0.0-1.0).
            predictions_made: Number of predictions.
            correct_predictions: Number of correct predictions.
            notes: Additional notes.
        
        Raises:
            ValidationError: If validation fails.
        """
        if not ModelMetricValidator.validate_model_version(model_version):
            raise ValidationError(f"Invalid model version format: {model_version}")
        
        if not ModelMetricValidator.validate_metric_score(accuracy):
            raise ValidationError("Invalid accuracy score")
        if not ModelMetricValidator.validate_metric_score(precision):
            raise ValidationError("Invalid precision score")
        if not ModelMetricValidator.validate_metric_score(recall):
            raise ValidationError("Invalid recall score")
        if not ModelMetricValidator.validate_metric_score(f1_score):
            raise ValidationError("Invalid f1_score")
        if not ModelMetricValidator.validate_metric_score(auc_roc):
            raise ValidationError("Invalid auc_roc")
        
        self.user_id = user_id
        self.model_id = model_id
        self.model_version = model_version
        self.accuracy = accuracy
        self.precision = precision
        self.recall = recall
        self.f1_score = f1_score
        self.auc_roc = auc_roc
        self.predictions_made = predictions_made
        self.correct_predictions = correct_predictions
        self.notes = notes

    def __repr__(self):
        return f"<ModelMetric {self.model_id}:{self.model_version} accuracy={self.accuracy}>"

    def update_predictions(self, total: int, correct: int) -> None:
        """Update prediction counts.
        
        Args:
            total: Total predictions made.
            correct: Correct predictions.
        """
        self.predictions_made = total
        self.correct_predictions = correct

    def get_accuracy_from_predictions(self) -> float:
        """Calculate accuracy from predictions.
        
        Returns:
            Calculated accuracy (0.0-1.0).
        """
        if self.predictions_made == 0:
            return 0.0
        return self.correct_predictions / self.predictions_made

    def to_dict(self):
        """Convert to dictionary."""
        return super().to_dict()
