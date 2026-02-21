"""Tests for Models API routes."""

import pytest
from app import create_app, db
from app.models import User, ModelMetric
from app.auth.jwt_handler import generate_tokens


@pytest.fixture
def client():
    """Create test client."""
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


@pytest.fixture
def auth_headers(client):
    """Create authenticated user and return auth headers."""
    with client.application.app_context():
        user = User(username='testuser', email='test@example.com', password='password123')
        db.session.add(user)
        db.session.commit()
        
        # Generate valid JWT token
        tokens = generate_tokens(user.id, user.username)
        return {'Authorization': f'Bearer {tokens["access_token"]}'}, user.id


class TestModelsRegisterEndpoint:
    """Test POST /api/models/register endpoint."""
    
    def test_register_model_success(self, client, auth_headers):
        """Test registering a model successfully."""
        headers, user_id = auth_headers
        
        model_data = {
            'user_id': user_id,
            'model_id': 'xgb_v1',
            'model_version': '1.0.0',
            'name': 'XGBoost v1',
            'description': 'First XGBoost model',
            'accuracy': 0.85,
            'precision': 0.82,
            'recall': 0.88,
            'f1_score': 0.85,
            'auc_roc': 0.89
        }
        
        response = client.post('/api/models/register', json=model_data, headers=headers)
        
        assert response.status_code == 201
        data = response.get_json()
        assert 'data' in data
        assert data['data']['model_id'] == 'xgb_v1'
        assert data['data']['accuracy'] == 0.85
    
    def test_register_model_missing_user(self, client, auth_headers):
        """Test registering model with non-existent user."""
        headers, _ = auth_headers
        
        model_data = {
            'user_id': 9999,
            'model_id': 'xgb_v1',
            'model_version': '1.0.0',
            'accuracy': 0.85
        }
        
        response = client.post('/api/models/register', json=model_data, headers=headers)
        
        assert response.status_code == 404


class TestModelsGetEndpoint:
    """Test GET /api/models/<model_id> endpoint."""
    
    def test_get_model_success(self, client, auth_headers):
        """Test getting a model by ID."""
        headers, user_id = auth_headers
        
        # Create a test model
        with client.application.app_context():
            model = ModelMetric(
                user_id=user_id,
                model_id='xgb_v1',
                model_version='1.0.0',
                accuracy=0.85,
                precision=0.82,
                recall=0.88,
                f1_score=0.85,
                auc_roc=0.89
            )
            db.session.add(model)
            db.session.commit()
        
        response = client.get('/api/models/xgb_v1', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert data['data']['model_id'] == 'xgb_v1'
    
    def test_get_model_not_found(self, client, auth_headers):
        """Test getting a non-existent model."""
        headers, _ = auth_headers
        
        response = client.get('/api/models/nonexistent', headers=headers)
        
        assert response.status_code == 404


class TestModelsUserEndpoint:
    """Test GET /api/models/user/<user_id> endpoint."""
    
    def test_get_user_models_success(self, client, auth_headers):
        """Test getting all models for a user."""
        headers, user_id = auth_headers
        
        # Create test models
        with client.application.app_context():
            for i in range(3):
                model = ModelMetric(
                    user_id=user_id,
                    model_id=f'xgb_v{i}',
                    model_version=f'{i}.0.0',
                    accuracy=0.80 + (i * 0.05),
                    precision=0.78,
                    recall=0.82,
                    f1_score=0.80,
                    auc_roc=0.85
                )
                db.session.add(model)
            db.session.commit()
        
        response = client.get(f'/api/models/user/{user_id}', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert len(data['data']['models']) == 3
        assert data['data']['pagination']['total'] == 3
    
    def test_get_user_models_user_not_found(self, client, auth_headers):
        """Test getting models for non-existent user."""
        headers, _ = auth_headers
        
        response = client.get('/api/models/user/9999', headers=headers)
        
        assert response.status_code == 404


class TestModelsBestandRankingEndpoints:
    """Test model ranking and best endpoints."""
    
    def test_get_best_model_success(self, client, auth_headers):
        """Test getting the best performing model."""
        headers, user_id = auth_headers
        
        # Create test models
        with client.application.app_context():
            models_data = [
                {'model_id': 'weak', 'accuracy': 0.70},
                {'model_id': 'good', 'accuracy': 0.85},
                {'model_id': 'best', 'accuracy': 0.92},
            ]
            
            for m in models_data:
                model = ModelMetric(
                    user_id=user_id,
                    model_id=m['model_id'],
                    model_version='1.0.0',
                    accuracy=m['accuracy'],
                    precision=0.80,
                    recall=0.82,
                    f1_score=0.81,
                    auc_roc=0.85
                )
                db.session.add(model)
            db.session.commit()
        
        response = client.get(f'/api/models/user/{user_id}/best', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert data['data']['model_id'] == 'best'
        assert data['data']['accuracy'] == 0.92
    
    def test_get_model_ranking_success(self, client, auth_headers):
        """Test getting ranked models."""
        headers, user_id = auth_headers
        
        # Create test models
        with client.application.app_context():
            models_data = [
                {'model_id': 'weak', 'accuracy': 0.70},
                {'model_id': 'good', 'accuracy': 0.85},
                {'model_id': 'best', 'accuracy': 0.92},
            ]
            
            for m in models_data:
                model = ModelMetric(
                    user_id=user_id,
                    model_id=m['model_id'],
                    model_version='1.0.0',
                    accuracy=m['accuracy'],
                    precision=0.80,
                    recall=0.82,
                    f1_score=0.81,
                    auc_roc=0.85
                )
                db.session.add(model)
            db.session.commit()
        
        response = client.get(f'/api/models/user/{user_id}/ranking', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert len(data['data']['ranking']) == 3
        # First should be best (0.92)
        assert data['data']['ranking'][0]['model_id'] == 'best'
        assert data['data']['ranking'][0]['rank'] == 1


class TestModelsCompareEndpoint:
    """Test POST /api/models/compare endpoint."""
    
    def test_compare_models_success(self, client, auth_headers):
        """Test comparing two models."""
        headers, user_id = auth_headers
        
        # Create test models
        with client.application.app_context():
            model1 = ModelMetric(
                user_id=user_id,
                model_id='model_a',
                model_version='1.0.0',
                accuracy=0.80,
                precision=0.78,
                recall=0.82,
                f1_score=0.80,
                auc_roc=0.85
            )
            model2 = ModelMetric(
                user_id=user_id,
                model_id='model_b',
                model_version='1.0.0',
                accuracy=0.88,
                precision=0.86,
                recall=0.90,
                f1_score=0.88,
                auc_roc=0.92
            )
            db.session.add(model1)
            db.session.add(model2)
            db.session.commit()
        
        compare_data = {
            'model_id1': 'model_a',
            'model_id2': 'model_b'
        }
        
        response = client.post('/api/models/compare', json=compare_data, headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert 'model_a' in data['data']
        assert 'model_b' in data['data']
        assert 'comparison' in data['data']
        assert data['data']['comparison']['better_model'] == 'model_b'


class TestModelsHistoryEndpoint:
    """Test GET /api/models/user/<user_id>/history endpoint."""
    
    def test_get_model_history_success(self, client, auth_headers):
        """Test getting model history for a user."""
        headers, user_id = auth_headers
        
        # Create test models
        with client.application.app_context():
            for i in range(3):
                model = ModelMetric(
                    user_id=user_id,
                    model_id=f'xgb_v{i}',
                    model_version=f'{i}.0.0',
                    accuracy=0.80 + (i * 0.05),
                    precision=0.78,
                    recall=0.82,
                    f1_score=0.80,
                    auc_roc=0.85
                )
                db.session.add(model)
            db.session.commit()
        
        response = client.get(f'/api/models/user/{user_id}/history', headers=headers)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'data' in data
        assert len(data['data']['history']) == 3
