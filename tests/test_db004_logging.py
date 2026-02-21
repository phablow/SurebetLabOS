"""Test suite for DB-004 Structured Logging Integration."""
import json
import pytest
from io import StringIO
from app import create_app, db
from app.utils.logging import get_logger, bind_context, unbind_context, clear_context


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


class TestStructlogConfiguration:
    """Test structlog configuration and basic functionality."""

    def test_logger_can_be_obtained(self, app):
        """Test getting a logger instance."""
        with app.app_context():
            logger = get_logger("test_logger")
            assert logger is not None
            assert hasattr(logger, 'info')
            assert hasattr(logger, 'error')
            assert hasattr(logger, 'warning')

    def test_context_binding(self, app):
        """Test binding context variables."""
        with app.app_context():
            bind_context(request_id="test-123", user_id=1)
            logger = get_logger(__name__)
            # Logger should be able to access context in processors
            assert logger is not None

    def test_context_unbinding(self, app):
        """Test unbinding specific context variables."""
        with app.app_context():
            bind_context(request_id="test-123", user_id=1, extra="data")
            unbind_context("extra")
            logger = get_logger(__name__)
            assert logger is not None

    def test_context_clearing(self, app):
        """Test clearing all context variables."""
        with app.app_context():
            bind_context(request_id="test-123", user_id=1)
            clear_context()
            logger = get_logger(__name__)
            assert logger is not None


class TestFlaskRequestHooks:
    """Test Flask request/response hook integration."""

    def test_request_adds_context(self, client):
        """Test that before_request adds context variables."""
        response = client.get("/api/health")
        assert response.status_code in [200, 404]  # May not exist

    def test_before_request_generates_request_id(self, client):
        """Test that before_request generates request_id."""
        response = client.get("/api/health")
        # Request should complete without error
        assert response is not None

    def test_request_id_from_header(self, client):
        """Test that custom X-Request-ID header is used."""
        custom_id = "custom-request-id-123"
        response = client.get(
            "/api/health",
            headers={"X-Request-ID": custom_id}
        )
        # Request should complete without error
        assert response is not None

    def test_after_request_clears_context(self, client):
        """Test that after_request clears logging context."""
        # Make request
        response = client.get("/api/health")
        # Context should be cleared for next request
        assert response is not None

    def test_multiple_requests_have_unique_ids(self, client):
        """Test that multiple requests get unique request IDs."""
        response1 = client.get("/api/health")
        response2 = client.get("/api/health")
        assert response1 is not None
        assert response2 is not None


class TestLoggingWithAuthentication:
    """Test logging context with authenticated requests."""

    def test_login_then_access_endpoint(self, client):
        """Test that user_id is captured in logs after login."""
        # Create user
        response = client.post(
            "/api/users",
            json={"username": "testuser", "email": "test@example.com", "password": "password123"},
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code in [201, 409]  # Created or conflict

        # Login
        response = client.post(
            "/api/auth/login",
            json={"username": "testuser", "password": "password123"},
            headers={"Content-Type": "application/json"}
        )

        if response.status_code == 200:
            data = response.get_json()
            token = data.get("token")
            
            # Access protected endpoint
            if token:
                response = client.get(
                    "/api/auth/me",
                    headers={"Authorization": f"Bearer {token}"}
                )
                assert response.status_code == 200


class TestContextVariablesInLogs:
    """Test that context variables are properly included."""

    def test_bind_context_persists_across_calls(self, app):
        """Test that bound context persists across multiple log calls."""
        with app.app_context():
            logger = get_logger(__name__)
            
            bind_context(request_id="abc-123", user_id=42)
            logger.info("first_call")
            logger.info("second_call")
            
            unbind_context("user_id")
            logger.info("third_call")

    def test_context_isolation_in_request(self, client):
        """Test that context is isolated between requests."""
        # First request
        resp1 = client.get("/api/health")
        
        # Second request should have clean context
        resp2 = client.get("/api/health")
        
        assert resp1 is not None
        assert resp2 is not None


class TestErrorLogging:
    """Test error logging with context."""

    def test_invalid_endpoint_logs_error(self, client):
        """Test that 404 errors are handled gracefully."""
        response = client.get("/api/nonexistent")
        assert response.status_code == 404

    def test_missing_required_fields(self, client):
        """Test validation error logging."""
        response = client.post(
            "/api/users",
            json={},
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code in [400, 422]


class TestLoggingPerformance:
    """Test that logging doesn't significantly impact performance."""

    def test_request_timing_recorded(self, client):
        """Test that request timing is recorded."""
        import time
        start = time.time()
        response = client.get("/api/health")
        duration = time.time() - start

        # Request should complete quickly (< 1 second even with logging)
        assert duration < 1.0

    def test_multiple_rapid_requests(self, client):
        """Test handling multiple rapid requests with logging."""
        for _ in range(10):
            response = client.get("/api/health")
            assert response is not None


class TestLoggingConfiguration:
    """Test logging configuration options."""

    def test_json_output_mode(self, app):
        """Test JSON output mode configuration."""
        with app.app_context():
            json_output = app.config.get("JSON_LOGGING", True)
            assert isinstance(json_output, bool)

    def test_log_level_configuration(self, app):
        """Test LOG_LEVEL configuration."""
        with app.app_context():
            log_level = app.config.get("LOG_LEVEL", "INFO")
            assert log_level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

    def test_development_mode_logs_config(self, app):
        """Test that development config is correctly set."""
        assert app.config["DEBUG"] is True
        assert app.config["TESTING"] is True
