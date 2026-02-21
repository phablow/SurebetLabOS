"""Tests for Phase 2: Advanced SQLAlchemy Models with validators."""
import pytest
from datetime import datetime
from app import create_app, db
from app.models import User, Bet, Statistics, ModelMetric, AuditLog
from app.models.validators import (
    EmailValidator,
    UsernameValidator,
    BetValidator,
    ValidationError,
)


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


class TestValidators:
    """Test validation functions."""

    def test_email_validator_valid(self):
        """Test email validator with valid emails."""
        valid_emails = [
            "user@example.com",
            "test.user@example.co.uk",
            "user+tag@example.com",
        ]
        for email in valid_emails:
            assert EmailValidator.validate(email)

    def test_email_validator_invalid(self):
        """Test email validator with invalid emails."""
        invalid_emails = [
            "invalid",
            "@example.com",
            "user@",
            "user @example.com",
        ]
        for email in invalid_emails:
            assert not EmailValidator.validate(email)

    def test_username_validator_valid(self):
        """Test username validator with valid usernames."""
        valid_usernames = ["john_doe", "user-123", "test"]
        for username in valid_usernames:
            assert UsernameValidator.validate(username)

    def test_username_validator_invalid(self):
        """Test username validator with invalid usernames."""
        invalid_usernames = [
            "ab",  # Too short
            "user@name",  # Invalid character
            "user name",  # Space
        ]
        for username in invalid_usernames:
            assert not UsernameValidator.validate(username)

    def test_bet_validator_sport(self):
        """Test sport validation."""
        assert BetValidator.validate_sport("Football")
        assert BetValidator.validate_sport("Tennis")
        assert not BetValidator.validate_sport("InvalidSport")

    def test_bet_validator_status(self):
        """Test status validation."""
        assert BetValidator.validate_status("pending")
        assert BetValidator.validate_status("won")
        assert not BetValidator.validate_status("invalid_status")

    def test_bet_validator_bookmakers(self):
        """Test bookmakers validation."""
        valid_bookmakers = [
            [{"name": "bet365", "odds": 2.0, "stake": 100}],
            [
                {"name": "bet365", "odds": 1.5, "stake": 50},
                {"name": "1xbet", "odds": 2.5, "stake": 50},
            ],
        ]
        for bm in valid_bookmakers:
            assert BetValidator.validate_bookmakers(bm)

        invalid_bookmakers = [
            [],  # Empty
            [{"name": "bet365"}],  # Missing odds and stake
            [{"name": "bet365", "odds": -1.0, "stake": 100}],  # Invalid odds
        ]
        for bm in invalid_bookmakers:
            assert not BetValidator.validate_bookmakers(bm)


class TestUserModel:
    """Test User model with validators."""

    def test_user_creation_valid(self, app):
        """Test creating user with valid data."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="secure_password123",
            )
            db.session.add(user)
            db.session.commit()

            assert user.id is not None
            assert user.username == "johndoe"
            assert user.password_hash is not None
            assert user.password_hash != "secure_password123"

    def test_user_creation_invalid_email(self, app):
        """Test creating user with invalid email."""
        with app.app_context():
            with pytest.raises(ValidationError):
                User(
                    username="johndoe",
                    email="invalid_email",
                    password="password123",
                )

    def test_user_creation_invalid_username(self, app):
        """Test creating user with invalid username."""
        with app.app_context():
            with pytest.raises(ValidationError):
                User(
                    username="ab",  # Too short
                    email="john@example.com",
                    password="password123",
                )

    def test_user_password_operations(self, app):
        """Test password hashing and verification."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="test_password",
            )

            assert user.check_password("test_password")
            assert not user.check_password("wrong_password")

    def test_user_activation_deactivation(self, app):
        """Test user activation/deactivation."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="password123",
            )
            assert user.is_active

            user.deactivate()
            assert not user.is_active

            user.activate()
            assert user.is_active

    def test_user_get_statistics(self, app):
        """Test getting or creating statistics."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="password123",
            )
            db.session.add(user)
            db.session.commit()

            stats = user.get_statistics()
            assert stats is not None
            assert stats.user_id == user.id


class TestBetModel:
    """Test Bet model with validators."""

    def test_bet_creation_valid(self, app):
        """Test creating valid bet."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="password123",
            )
            db.session.add(user)
            db.session.commit()

            bet = Bet(
                user_id=user.id,
                sport="Football",
                bookmakers=[
                    {"name": "bet365", "odds": 2.0, "stake": 100},
                    {"name": "1xbet", "odds": 2.5, "stake": 100},
                ],
                potential_profit=200.0,
                roi=100.0,
            )
            db.session.add(bet)
            db.session.commit()

            assert bet.id is not None
            assert bet.sport == "Football"
            assert bet.status == "pending"

    def test_bet_creation_invalid_sport(self, app):
        """Test creating bet with invalid sport."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="password123",
            )
            db.session.add(user)
            db.session.commit()

            with pytest.raises(ValidationError):
                Bet(
                    user_id=user.id,
                    sport="InvalidSport",
                    bookmakers=[{"name": "bet365", "odds": 2.0, "stake": 100}],
                    potential_profit=100.0,
                    roi=100.0,
                )

    def test_bet_status_transitions(self, app):
        """Test bet status transitions."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="password123",
            )
            db.session.add(user)
            db.session.commit()

            bet = Bet(
                user_id=user.id,
                sport="Football",
                bookmakers=[{"name": "bet365", "odds": 2.0, "stake": 100}],
                potential_profit=100.0,
                roi=100.0,
            )
            db.session.add(bet)
            db.session.commit()

            assert bet.status == "pending"

            bet.mark_as_won()
            assert bet.status == "won"

            # Reset to pending to test other transitions
            bet.status = "pending"
            bet.mark_as_lost()
            assert bet.status == "lost"

            bet.status = "pending"
            bet.mark_as_void()
            assert bet.status == "void"

    def test_bet_stake_calculation(self, app):
        """Test total stake calculation."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="password123",
            )
            db.session.add(user)
            db.session.commit()

            bet = Bet(
                user_id=user.id,
                sport="Football",
                bookmakers=[
                    {"name": "bet365", "odds": 2.0, "stake": 100},
                    {"name": "1xbet", "odds": 2.5, "stake": 50},
                ],
                potential_profit=175.0,
                roi=116.67,
            )

            assert bet.get_total_stake() == 150
            assert bet.get_bookmaker_count() == 2


class TestStatisticsModel:
    """Test Statistics model."""

    def test_statistics_add_bet_result(self, app):
        """Test adding bet results to statistics."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="password123",
            )
            stats = Statistics(user_id=1)  # Dummy user_id

            # Add a won bet
            stats.add_bet_result(stake=100, odds=2.0, outcome="won")

            assert stats.total_bets == 1
            assert stats.won_bets == 1
            assert stats.total_profit == 100.0
            assert stats.current_streak == 1

            # Add another won bet
            stats.add_bet_result(stake=100, odds=2.0, outcome="won")

            assert stats.total_bets == 2
            assert stats.won_bets == 2
            assert stats.current_streak == 2
            assert stats.longest_winning_streak == 2

            # Add a lost bet
            stats.add_bet_result(stake=100, odds=2.0, outcome="lost")

            assert stats.total_bets == 3
            assert stats.lost_bets == 1
            assert stats.current_streak == -1

    def test_statistics_win_rate_calculation(self, app):
        """Test win rate calculation."""
        with app.app_context():
            stats = Statistics(user_id=1)

            stats.add_bet_result(stake=100, odds=2.0, outcome="won")
            stats.add_bet_result(stake=100, odds=2.0, outcome="won")
            stats.add_bet_result(stake=100, odds=2.0, outcome="lost")

            assert stats.win_rate == pytest.approx(66.67, rel=0.01)


class TestAuditLogModel:
    """Test AuditLog model."""

    def test_audit_log_creation(self, app):
        """Test creating audit log entry."""
        with app.app_context():
            log = AuditLog(
                user_id=1,
                action="create_bet",
                resource_type="bet",
                resource_id=1,
                new_value={"sport": "Football"},
            )
            db.session.add(log)
            db.session.commit()

            assert log.id is not None
            assert log.action == "create_bet"

    def test_audit_log_static_method(self, app):
        """Test AuditLog.log_action() static method."""
        with app.app_context():
            log = AuditLog.log_action(
                user_id=1,
                action="mark_won",
                resource_type="bet",
                resource_id=1,
            )

            assert log.id is not None
            assert log.action == "mark_won"


class TestModelRelationships:
    """Test relationships between models."""

    def test_user_bet_relationship(self, app):
        """Test User-Bet relationship."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="password123",
            )
            db.session.add(user)
            db.session.commit()

            bet = Bet(
                user_id=user.id,
                sport="Football",
                bookmakers=[{"name": "bet365", "odds": 2.0, "stake": 100}],
                potential_profit=100.0,
                roi=100.0,
            )
            db.session.add(bet)
            db.session.commit()

            # Refresh to load relationships
            db.session.refresh(user)

            assert len(user.bets) == 1
            assert user.bets[0].sport == "Football"

    def test_cascade_delete(self, app):
        """Test cascade delete on user deletion."""
        with app.app_context():
            user = User(
                username="johndoe",
                email="john@example.com",
                password="password123",
            )
            db.session.add(user)
            db.session.commit()
            user_id = user.id

            bet = Bet(
                user_id=user.id,
                sport="Football",
                bookmakers=[{"name": "bet365", "odds": 2.0, "stake": 100}],
                potential_profit=100.0,
                roi=100.0,
            )
            db.session.add(bet)
            db.session.commit()

            # Delete user
            db.session.delete(user)
            db.session.commit()

            # Verify bet was deleted
            bet_count = db.session.query(Bet).filter_by(user_id=user_id).count()
            assert bet_count == 0
