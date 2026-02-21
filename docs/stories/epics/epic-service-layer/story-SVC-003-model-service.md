# 🌊 Story SVC-003: Model Management Service

**Story ID:** SVC-003  
**Epic:** EPIC-SERVICE-001 (Service Layer Implementation)  
**Wave:** 3 (Model Services)  
**Story Points:** 5  
**Complexity:** Medium  
**Priority:** 3  
**Status:** Draft  

---

## 🎯 Objective

Create a service to manage ML model lifecycle, including registration, versioning, performance tracking, and API integration for model predictions.

---

## 📋 Acceptance Criteria

- [ ] **AC1:** ModelService class created for lifecycle management
- [ ] **AC2:** Model registration with metadata (name, version, type)
- [ ] **AC3:** Performance tracking (accuracy, precision, recall, F1)
- [ ] **AC4:** Model activation/deactivation for predictions
- [ ] **AC5:** Model history and versioning
- [ ] **AC6:** Prediction logging and confidence scores
- [ ] **AC7:** Model comparison and best model selection
- [ ] **AC8:** Integration with BettingService for predictions
- [ ] **AC9:** API endpoints for model metadata
- [ ] **AC10:** Unit tests (30+ test cases, 85%+ coverage)

---

## 📚 What is SVC-003?

SVC-003 creates the **Model Management Service** - ML model lifecycle management:

```
┌────────────────────────────────┐
│   Prediction Requests          │
│   ├─ Get prediction             │
│   ├─ Using best model           │
│   └─ Update model metrics       │
└────────────┬───────────────────┘
             │
             ▼
┌────────────────────────────────┐
│   ModelService (THIS STORY)    │
│   ├─ register_model()          │
│   ├─ get_active_model()        │
│   ├─ record_prediction()       │
│   ├─ update_model_metrics()    │
│   ├─ compare_models()          │
│   └─ get_model_history()       │
└────────────┬───────────────────┘
             │
             ▼
┌────────────────────────────────┐
│   ModelMetrics Model           │
│   ├─ model_id                  │
│   ├─ accuracy                  │
│   ├─ precision, recall, F1     │
│   └─ performance tracking      │
└────────────┬───────────────────┘
             │
             ▼
┌────────────────────────────────┐
│   Database (SQLAlchemy)        │
│   └─ model_metrics table       │
└────────────────────────────────┘
```

---

## 🛠️ Technical Implementation

### 1. Service Class Structure (`app/services/model_service.py`)

```python
class ModelService:
    """ML model lifecycle management."""
    
    def __init__(self, db):
        """Initialize with database session."""
        self.db = db
    
    def register_model(self, user_id: int, model_data: dict) -> dict:
        """
        Register a new model version.
        
        Args:
            user_id: User who owns the model
            model_data: {
                'model_id': str,  # Unique identifier
                'model_version': str,  # e.g., "1.0.0"
                'model_type': str,  # 'classification', 'regression'
                'description': str
            }
        
        Returns:
            dict: Model metadata with ID
        
        Raises:
            ValidationError: If model_data invalid
        """
        pass
    
    def get_active_model(self, user_id: int) -> dict:
        """Get currently active model for user."""
        pass
    
    def record_prediction(self, user_id: int, model_id: str, 
                         prediction: dict) -> None:
        """Log a prediction with result."""
        pass
    
    def update_model_metrics(self, model_id: str, metrics: dict) -> None:
        """Update model performance metrics."""
        pass
    
    def compare_models(self, model_id_1: str, model_id_2: str) -> dict:
        """Compare two models' performance."""
        pass
    
    def get_model_history(self, user_id: int) -> list:
        """Get all models for user."""
        pass
```

### 2. ModelMetrics Model

```python
class ModelMetrics(Base):
    """Track ML model performance."""
    __tablename__ = 'model_metrics'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    model_id = Column(String(100), nullable=False)
    model_version = Column(String(20), nullable=False)
    
    # Performance metrics
    accuracy = Column(Float, default=0.0)
    precision = Column(Float, default=0.0)
    recall = Column(Float, default=0.0)
    f1_score = Column(Float, default=0.0)
    auc_roc = Column(Float, default=0.0)
    
    # Prediction tracking
    predictions_made = Column(Integer, default=0)
    correct_predictions = Column(Integer, default=0)
    
    # Metadata
    timestamp = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

---

## 🧪 Test Coverage

### Unit Tests (30+ test cases)

**Test Class 1: Model Registration (8 tests)**
- [x] Register new model: success
- [x] Duplicate model ID: allowed if different version
- [x] Invalid version: rejected
- [x] Missing required fields: validation error
- [x] Model metadata persistence
- [x] Retrieve registered model
- [x] List user models
- [x] Model archival

**Test Class 2: Prediction Tracking (8 tests)**
- [x] Record prediction: success
- [x] Prediction with result: updates metrics
- [x] Batch predictions: correct aggregation
- [x] Prediction accuracy: calculated
- [x] Confidence scores: stored
- [x] Prediction history: queryable
- [x] High volume: 10K predictions
- [x] Precision maintained: 2 decimals

**Test Class 3: Metrics Management (7 tests)**
- [x] Update single metric: success
- [x] Update all metrics: atomic
- [x] Metrics calculation: accuracy = correct/total
- [x] Percentile ranking: vs other models
- [x] Metrics history: tracked over time
- [x] Anomaly detection: flag degradation
- [x] Performance alerts: on threshold breach

**Test Class 4: Model Comparison (5 tests)**
- [x] Compare models: accuracy diff calculated
- [x] Best model selection: highest accuracy
- [x] Model ranking: percentile
- [x] Performance improvement: version-to-version
- [x] Recommendation: suggest best model

**Test Class 5: Integration (2 tests)**
- [x] Works with BettingService
- [x] Prediction feedback on bet outcome

---

## 📦 Deliverables

### Code Files
- [ ] `app/services/model_service.py` - Service (200+ lines)
- [ ] `tests/test_services_model.py` - 30+ tests
- [ ] Documentation and API examples

### Quality Gates
- [ ] 30+ tests passing (30/30)
- [ ] 85%+ code coverage
- [ ] No CodeRabbit CRITICAL issues
- [ ] Integration with BettingService

---

## 📅 Timeline

| Phase | Duration | Goal |
|-------|----------|------|
| Design | 0.5 days | Service architecture |
| Implementation | 1.5 days | Core methods |
| Testing | 1 day | 30+ tests |
| Integration | 0.5 days | Works with other services |
| **Total** | **~3.5 days** | Production-ready |

---

## ✅ Definition of Done

- [x] All acceptance criteria met
- [x] 30+ tests passing, 85% coverage
- [x] Documented with examples
- [x] No CodeRabbit CRITICAL issues
- [x] Service Layer complete (SVC-001 + SVC-002 + SVC-003)

---

## 🔗 Dependencies

**Requires Completion:**
- SVC-001 (Betting Service)
- SVC-002 (Statistics Service)

**Enables:**
- API model endpoints
- Prediction workflows
- Dashboard model metrics

---

## 🔄 Change Log

**Created:** 2026-02-18  
**Status:** Ready for Development  
**Note:** Final story of Epic Service Layer (Wave 3)
