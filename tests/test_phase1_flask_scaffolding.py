"""Tests for Phase 1: Flask scaffolding and database initialization."""
import pytest
from app import create_app, db
from app.models import User, Bet, Statistics, ModelMetric, AuditLog


@pytest.fixture
def app():
    """Create application for testing."""
    app = create_app("testing")
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


class TestAppFactory:
    """Test Flask application factory."""
    
    def test_app_creation(self):
        """Test app can be created."""
        app = create_app("testing")
        assert app is not None
        assert app.config["TESTING"] is True
    
    def test_app_configuration(self):
        """Test app configuration loading."""
        app = create_app("testing")
        assert "SQLALCHEMY_DATABASE_URI" in app.config
        assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite:///:memory:"


class TestDatabaseModels:
    """Test database models."""
    
    def test_user_model_creation(self, app):
        """Test User model instantiation."""
        with app.app_context():
            user = User(
                username="testuser",
                email="test@example.com",
                password="hashed_password",
            )
            db.session.add(user)
            db.session.commit()
            
            assert user.id is not None
            assert user.username == "testuser"
    
    def test_user_relationships(self, app):
        """Test User model relationships."""
        with app.app_context():
            user = User(
                username="testuser",
                email="test@example.com",
                password="hashed_password",
            )
            db.session.add(user)
            db.session.commit()
            
            # Create related objects
            bet = Bet(
                user_id=user.id,
                sport="Football",
                bookmakers=[{"name": "bet365", "odds": 2.0, "stake": 100}],
                potential_profit=100.0,
                roi=100.0,
            )
            statistics = Statistics(user_id=user.id)
            
            db.session.add_all([bet, statistics])
            db.session.commit()
            
            # Verify relationships
            assert len(user.bets) == 1
            assert user.statistics is not None
    
    def test_bet_model_creation(self, app):
        """Test Bet model instantiation."""
        with app.app_context():
            user = User(
                username="testuser",
                email="test@example.com",
                password="hashed_password",
            )
            db.session.add(user)
            db.session.commit()
            
            bet = Bet(
                user_id=user.id,
                sport="Basketball",
                bookmakers=[{"name": "1xbet", "odds": 1.8, "stake": 50}],
                potential_profit=40.0,
                roi=80.0,
                status="pending",
            )
            db.session.add(bet)
            db.session.commit()
            
            assert bet.id is not None
            assert bet.sport == "Basketball"
            assert bet.status == "pending"
    
    def test_statistics_model(self, app):
        """Test Statistics model."""
        with app.app_context():
            user = User(
                username="testuser",
                email="test@example.com",
                password="hashed_password",
            )
            db.session.add(user)
            db.session.commit()
            
            stats = Statistics(
                user_id=user.id,
                total_bets=10,
                won_bets=6,
                roi=25.5,
            )
            db.session.add(stats)
            db.session.commit()
            
            assert stats.total_bets == 10
            assert stats.roi == 25.5
    
    def test_model_metric_creation(self, app):
        """Test ModelMetric model."""
        with app.app_context():
            user = User(
                username="testuser",
                email="test@example.com",
                password="hashed_password",
            )
            db.session.add(user)
            db.session.commit()
            
            metric = ModelMetric(
                user_id=user.id,
                model_id="model_v1",
                model_version="1.0",
                accuracy=0.85,
                precision=0.82,
            )
            db.session.add(metric)
            db.session.commit()
            
            assert metric.model_id == "model_v1"
            assert metric.accuracy == 0.85
    
    def test_audit_log_creation(self, app):
        """Test AuditLog model."""
        with app.app_context():
            user = User(
                username="testuser",
                email="test@example.com",
                password="hashed_password",
            )
            db.session.add(user)
            db.session.commit()
            
            log = AuditLog(
                user_id=user.id,
                action="create_bet",
                resource_type="bet",
                resource_id=1,
                new_value={"sport": "Tennis"},
            )
            db.session.add(log)
            db.session.commit()
            
            assert log.action == "create_bet"
            assert log.new_value["sport"] == "Tennis"


class TestClientRequests:
    """Test HTTP client requests."""
    
    def test_client_can_connect(self, client):
        """Test client can make requests."""
        # Flask app should respond even without explicit routes
        # (or return 404 for undefined routes)
        response = client.get("/")
        assert response.status_code in [200, 404]
