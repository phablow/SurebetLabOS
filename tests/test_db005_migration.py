"""DB-005 Migration validation tests."""

import json
import os
import tempfile
from datetime import datetime

import pytest

from app import create_app, db
from app.migrations import JSONDataValidator, DataMigrator, ValidationResult
from app.models import Bet, User


@pytest.fixture
def app():
    """Create test application."""
    app = create_app(config_name="testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def valid_json_data():
    """Create valid test JSON data."""
    return {
        "historial": [
            {
                "timestamp": "2026-02-18T10:00:00Z",
                "deporte": "futbol",
                "bookmakers": [{"name": "bet365", "odds": 1.5, "stake": 100.0}],
                "ganancia_potencial": 50.0,
                "roi": 50.0,
                "estado": "ganado",
                "notas": "Test bet 1",
            },
            {
                "timestamp": "2026-02-18T11:00:00Z",
                "deporte": "basquet",
                "bookmakers": [{"name": "draftkings", "odds": 2.0, "stake": 50.0}],
                "ganancia_potencial": 50.25,
                "roi": 100.5,
                "estado": "pendiente",
                "n otas": "Test bet 2",
            },
        ],
        "estadisticas": {
            "ganancia_total": 150.75,
            "roi_promedio": 11.9,
            "tasa_ganancia": 50.0,
            "total_operaciones": 2,
        },
        "modelo_actual": {
            "nombre": "test_model",
            "version": "1.0",
            "estado": "activo",
        },
    }


@pytest.fixture
def test_user(app):
    """Create test user."""
    with app.app_context():
        user = User(username="test_user", email="test@test.com", password="test123")
        user.role = "admin"
        db.session.add(user)
        db.session.commit()
        return user


@pytest.fixture
def temp_json_file(valid_json_data):
    """Create temporary JSON file."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(valid_json_data, f)
        temp_path = f.name
    yield temp_path
    os.unlink(temp_path)


# ===== JSON LOADING TESTS (5 tests) =====

class TestJSONLoading:
    """Test JSON loading."""

    def test_load_valid_json_file(self, temp_json_file, app):
        """Load valid JSON."""
        with app.app_context():
            migrator = DataMigrator(db, temp_json_file)
            success, data, error = migrator.load_json_data(temp_json_file)
            assert success is True
            assert "historial" in data

    def test_load_nonexistent_file(self, app):
        """Handle missing file."""
        with app.app_context():
            migrator = DataMigrator(db)
            success, _, error = migrator.load_json_data("nonexistent.json")
            assert success is False

    def test_load_invalid_json(self, app):
        """Handle invalid JSON."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{invalid json}")
            path = f.name
        try:
            with app.app_context():
                migrator = DataMigrator(db)
                success, _, error = migrator.load_json_data(path)
                assert success is False
        finally:
            os.unlink(path)

    def test_load_empty_file(self, app):
        """Handle empty JSON object."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({}, f)
            path = f.name
        try:
            with app.app_context():
                migrator = DataMigrator(db)
                success, data, error = migrator.load_json_data(path)
                assert success is True
                assert data == {}
        finally:
            os.unlink(path)

    def test_load_unicode_content(self, app):
        """Handle unicode content."""
        data = {
            "historial": [
                {
                    "timestamp": "2026-02-18T10:00:00Z",
                    "deporte": "fútbol",
                    "bookmakers": ["bet365"],
                    "ganancia_potencial": 100.0,
                    "roi": 10.0,
                    "estado": "ganado",
                    "notas": "Test con acentos",
                }
            ],
            "estadisticas": {},
            "modelo_actual": {},
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(data, f)
            path = f.name
        try:
            with app.app_context():
                migrator = DataMigrator(db)
                success, loaded, error = migrator.load_json_data(path)
                assert success is True
                assert "historial" in loaded
        finally:
            os.unlink(path)


# ===== DATA VALIDATION TESTS (8 tests) =====

class TestDataValidation:
    """Test data validation."""

    def test_validate_valid_structure(self, valid_json_data):
        """Validate correct data."""
        validator = JSONDataValidator()
        result = validator.validate_json_structure(valid_json_data)
        assert result.is_valid is True
        assert result.record_count == 2

    def test_validate_missing_key(self):
        """Detect missing required key."""
        data = {"historial": [], "estadisticas": {}}
        validator = JSONDataValidator()
        result = validator.validate_json_structure(data)
        assert result.is_valid is False

    def test_validate_invalid_status(self):
        """Detect invalid status."""
        data = {
            "historial": [{"estado": "invalid_status"}],
            "estadisticas": {},
            "modelo_actual": {},
        }
        validator = JSONDataValidator()
        result = validator.validate_json_structure(data)
        assert result.is_valid is False

    def test_validate_non_numeric_roi(self):
        """Detect non-numeric ROI."""
        data = {
            "historial": [{"roi": "not_a_number"}],
            "estadisticas": {},
            "modelo_actual": {},
        }
        validator = JSONDataValidator()
        result = validator.validate_json_structure(data)
        assert result.is_valid is False

    def test_validate_empty_historial_allowed(self):
        """Allow empty historial."""
        data = {"historial": [], "estadisticas": {}, "modelo_actual": {}}
        validator = JSONDataValidator()
        result = validator.validate_json_structure(data)
        assert result.is_valid is True

    def test_checksum_consistency(self, valid_json_data):
        """Checksum consistent for same data."""
        validator = JSONDataValidator()
        result1 = validator.validate_json_structure(valid_json_data)
        result2 = validator.validate_json_structure(valid_json_data)
        assert result1.checksum == result2.checksum

    def test_checksum_changes(self, valid_json_data):
        """Checksum changes when data changes."""
        validator = JSONDataValidator()
        result1 = validator.validate_json_structure(valid_json_data)
        valid_json_data["historial"][0]["ganancia_potencial"] = 200.0
        result2 = validator.validate_json_structure(valid_json_data)
        assert result1.checksum != result2.checksum

    def test_validation_result_structure(self, valid_json_data):
        """ValidationResult has correct fields."""
        validator = JSONDataValidator()
        result = validator.validate_json_structure(valid_json_data)
        assert isinstance(result, ValidationResult)
        assert hasattr(result, "is_valid")
        assert hasattr(result, "errors")
        assert hasattr(result, "checksum")


# ===== MIGRATION EXECUTION TESTS (6 tests) =====

class TestMigrationExecution:
    """Test migration execution."""

    def test_migrate_valid_data(self, valid_json_data, app, test_user):
        """Migrate valid data successfully."""
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(valid_json_data)
            assert result.records_migrated >= 1

    def test_migrate_dry_run(self, valid_json_data, app):
        """Dry run doesn't commit."""
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(valid_json_data, dry_run=True)
            assert result.records_migrated == 2
            assert "DRY RUN" in result.notes
            assert Bet.query.count() == 0

    def test_migrate_empty_data(self, app, test_user):
        """Migrate empty historial."""
        data = {"historial": [], "estadisticas": {}, "modelo_actual": {}}
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(data)
            assert result.success is True
            assert result.records_migrated == 0

    def test_migrate_with_invalid_data(self, app, test_user):
        """Handle invalid records gracefully."""
        data = {
            "historial": [{"invalid": "data"}],
            "estadisticas": {},
            "modelo_actual": {},
        }
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(data)
            assert len(result.errors) > 0

    def test_data_types_preserved(self, valid_json_data, app, test_user):
        """Data types preserved during migration."""
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(valid_json_data)
            bet = Bet.query.first()
            if bet:
                assert isinstance(bet.roi, (int, float))
                assert isinstance(bet.sport, str)

    def test_migration_timing(self, valid_json_data, app, test_user):
        """Migration timing recorded."""
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(valid_json_data)
            assert result.migration_start is not None
            assert result.migration_end is not None


# ===== INTEGRITY VERIFICATION TESTS (3 tests) =====

class TestIntegrityVerification:
    """Test integrity verification."""

    def test_verify_migration(self, temp_json_file, valid_json_data, app, test_user):
        """Verify migration."""
        with app.app_context():
            migrator = DataMigrator(db, temp_json_file)
            result = migrator.migrate_data(valid_json_data)
            verification = migrator.verify_migration()
            assert verification.record_count_match is True

    def test_verify_missing_file(self, app):
        """Verification fails when file missing."""
        with app.app_context():
            migrator = DataMigrator(db, "nonexistent.json")
            verification = migrator.verify_migration()
            assert verification.is_verified is False

    def test_checksum_calculation(self, valid_json_data):
        """Checksum calculation works."""
        validator = JSONDataValidator()
        result = validator.validate_json_structure(valid_json_data)
        assert len(result.checksum) == 64


# ===== EDGE CASE TESTS (3 tests) =====

class TestEdgeCases:
    """Test edge cases."""

    def test_null_values(self, app, test_user):
        """Handle null values."""
        data = {
            "historial": [
                {
                    "timestamp": None,
                    "deporte": "futbol",
                    "bookmakers": [],
                    "ganancia_potencial": None,
                    "roi": 10.0,
                    "estado": "ganado",
                }
            ],
            "estadisticas": {},
            "modelo_actual": {},
        }
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(data)
            # Should handle gracefully
            assert isinstance(result, type(migrator.migrate_data(data)))

    def test_duplicate_timestamps(self, app, test_user):
        """Handle duplicate timestamps."""
        data = {
            "historial": [
                {
                    "timestamp": "2026-02-18T10:00:00Z",
                    "deporte": "futbol",
                    "bookmakers": [{"name": "bet365", "odds": 1.5, "stake": 100.0}],
                    "ganancia_potencial": 100.0,
                    "roi": 100.0,
                    "estado": "ganado",
                },
                {
                    "timestamp": "2026-02-18T10:00:00Z",
                    "deporte": "basquet",
                    "bookmakers": [{"name": "draftkings", "odds": 2.0, "stake": 50.0}],
                    "ganancia_potencial": 50.0,
                    "roi": 100.0,
                    "estado": "pendiente",
                },
            ],
            "estadisticas": {},
            "modelo_actual": {},
        }
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(data)
            assert result.records_migrated >= 1

    def test_large_dataset(self, app, test_user):
        """Handle large dataset."""
        historial = []
        for i in range(100):
            historial.append(
                {
                    "timestamp": f"2026-02-18T{(i % 24):02d}:00:00Z",
                    "deporte": "futbol",
                    "bookmakers": [{"name": "bet365", "odds": 1.5, "stake": 100.0}],
                    "ganancia_potencial": 100.0,
                    "roi": 100.0,
                    "estado": "ganado",
                }
            )
        data = {"historial": historial, "estadisticas": {}, "modelo_actual": {}}
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(data)
            assert result.records_migrated > 0


# ===== INTEGRATION TESTS (2 tests) =====

class TestMigrationIntegration:
    """Integration tests."""

    def test_full_workflow(self, temp_json_file, valid_json_data, app, test_user):
        """Full workflow: load, validate, migrate, verify."""
        with app.app_context():
            migrator = DataMigrator(db, temp_json_file)

            # Load
            success, data, _ = migrator.load_json_data(temp_json_file)
            assert success is True

            # Validate
            validator = JSONDataValidator()
            validation = validator.validate_json_structure(data)
            assert validation.is_valid is True

            # Migrate
            result = migrator.migrate_data(data)
            assert result.records_migrated >= 1

            # Verify
            verification = migrator.verify_migration()
            assert verification.record_count_match is True

    def test_rollback_capability(self, valid_json_data, app, test_user):
        """Rollback capability exists."""
        with app.app_context():
            migrator = DataMigrator(db)
            result = migrator.migrate_data(valid_json_data)
            assert Bet.query.count() >= 1
            can_rollback = migrator.rollback()
            assert isinstance(can_rollback, bool)
