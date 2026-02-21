"""Tests for Phase 4: Database Schema Validation."""
import pytest
import subprocess
from pathlib import Path
import sqlite3


class TestSchemaValidation:
    """Test database schema validation."""

    @pytest.fixture
    def db_path(self):
        """Path to test database."""
        return Path("/home/carpejane/SurebetLabOS/surebetlab.db")

    @pytest.fixture
    def validator(self, db_path):
        """Get schema validator."""
        from app.database import SchemaValidator
        
        # Ensure database is upgraded
        subprocess.run(
            ["alembic", "upgrade", "head"],
            cwd="/home/carpejane/SurebetLabOS",
            capture_output=True,
        )
        
        return SchemaValidator(str(db_path))

    def test_all_tables_exist(self, validator):
        """Test all required tables exist."""
        with validator as v:
            tables = v.get_tables()
            # Updated: added token_blacklist table for JWT auth
            expected = {"users", "bets", "statistics", "model_metrics", "audit_logs", "token_blacklist"}
            assert tables == expected

    def test_users_table_schema(self, validator):
        """Test users table has correct schema."""
        with validator as v:
            columns = v.get_table_columns("users")
            
            # Updated: added role, last_login, is_locked for JWT authentication
            expected_columns = {
                "id", "username", "email", "password_hash",
                "is_active", "role", "last_login", "is_locked",
                "created_at", "updated_at"
            }
            assert set(columns.keys()) == expected_columns

    def test_bets_table_schema(self, validator):
        """Test bets table has correct schema."""
        with validator as v:
            columns = v.get_table_columns("bets")
            
            expected_columns = {
                "id", "user_id", "timestamp", "sport", "bookmakers",
                "potential_profit", "roi", "status", "notes",
                "model_id", "confidence_score", "created_at", "updated_at"
            }
            assert set(columns.keys()) == expected_columns

    def test_statistics_table_schema(self, validator):
        """Test statistics table has correct schema."""
        with validator as v:
            columns = v.get_table_columns("statistics")
            
            expected_columns = {
                "id", "user_id", "total_bets", "won_bets", "lost_bets",
                "void_bets", "total_profit", "roi", "win_rate",
                "average_odds", "current_streak", "longest_winning_streak",
                "longest_losing_streak", "total_stake", "max_consecutive_losses",
                "created_at", "updated_at"
            }
            assert set(columns.keys()) == expected_columns

    def test_model_metrics_table_schema(self, validator):
        """Test model_metrics table has correct schema."""
        with validator as v:
            columns = v.get_table_columns("model_metrics")
            
            expected_columns = {
                "id", "user_id", "model_id", "model_version",
                "accuracy", "precision", "recall", "f1_score", "auc_roc",
                "predictions_made", "correct_predictions",
                "timestamp", "notes", "created_at", "updated_at"
            }
            assert set(columns.keys()) == expected_columns

    def test_audit_logs_table_schema(self, validator):
        """Test audit_logs table has correct schema."""
        with validator as v:
            columns = v.get_table_columns("audit_logs")
            
            expected_columns = {
                "id", "user_id", "action", "resource_type", "resource_id",
                "old_value", "new_value", "ip_address", "user_agent",
                "timestamp", "created_at", "updated_at"
            }
            assert set(columns.keys()) == expected_columns

    def test_indices_exist(self, validator):
        """Test all expected indices are created."""
        with validator as v:
            indices = v.get_indices()
            
            expected_indices = {
                "ix_users_email",
                "ix_users_username",
                "idx_bets_user_timestamp",
                "idx_bets_status",
                "idx_audit_user_timestamp",
                "idx_model_metrics_user_timestamp",
            }
            
            # All expected indices should exist
            assert expected_indices.issubset(indices)

    def test_foreign_keys_bets_table(self, validator):
        """Test bets table has foreign key to users."""
        with validator as v:
            fks = v.get_foreign_keys("bets")
            
            # Should have at least one foreign key
            assert len(fks) > 0
            
            # First FK should reference users table
            # PRAGMA foreign_key_list returns:
            # (id, seq, table, from, to, on_delete, on_update, match)
            table_ref = fks[0][2]
            assert table_ref == "users"

    def test_foreign_keys_statistics_table(self, validator):
        """Test statistics table has foreign key to users."""
        with validator as v:
            fks = v.get_foreign_keys("statistics")
            
            assert len(fks) > 0
            table_ref = fks[0][2]
            assert table_ref == "users"

    def test_foreign_keys_model_metrics_table(self, validator):
        """Test model_metrics table has foreign key to users."""
        with validator as v:
            fks = v.get_foreign_keys("model_metrics")
            
            assert len(fks) > 0
            table_ref = fks[0][2]
            assert table_ref == "users"

    def test_foreign_keys_audit_logs_table(self, validator):
        """Test audit_logs table has foreign key to users."""
        with validator as v:
            fks = v.get_foreign_keys("audit_logs")
            
            assert len(fks) > 0
            table_ref = fks[0][2]
            assert table_ref == "users"

    def test_complete_schema_validation(self, validator):
        """Test complete schema validation passes."""
        with validator as v:
            results = v.validate_schema()
            
            # All checks should pass
            assert results["has_all_tables"]
            assert results["column_schemas_valid"]
            assert results["indices_created"]
            assert results["foreign_keys_valid"]

    def test_json_columns_exist(self, validator):
        """Test JSON columns are created correctly."""
        with validator as v:
            bets_cols = v.get_table_columns("bets")
            audit_cols = v.get_table_columns("audit_logs")
            
            # JSON columns should exist
            assert "bookmakers" in bets_cols
            assert "old_value" in audit_cols
            assert "new_value" in audit_cols

    def test_unique_constraints(self, db_path, validator):
        """Test unique constraints are enforced."""
        import uuid
        import time
        
        with validator as v:
            # Test username uniqueness
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Use unique name to avoid conflicts with previous tests
            unique_user = f"testuser_{int(time.time() * 1000)}"
            
            # Try to create two users with same username (should fail)
            # Updated: added role, is_locked for JWT auth
            cursor.execute(
                "INSERT INTO users (username, email, password_hash, is_active, role, is_locked, created_at) "
                f"VALUES (?, ?, 'hash1', 1, 'user', 0, datetime('now'))",
                (unique_user, f"{unique_user}_1@example.com")
            )
            conn.commit()
            
            # Second insert with same username should fail
            with pytest.raises(sqlite3.IntegrityError):
                cursor.execute(
                    "INSERT INTO users (username, email, password_hash, is_active, role, is_locked, created_at) "
                    f"VALUES (?, ?, 'hash2', 1, 'user', 0, datetime('now'))",
                    (unique_user, f"{unique_user}_2@example.com")
                )
                conn.commit()
            
            conn.close()

    def test_nullable_columns(self, db_path):
        """Test nullable columns are properly set."""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Users.updated_at should be nullable
        cursor.execute("PRAGMA table_info(users)")
        columns_info = {row[1]: row[3] for row in cursor.fetchall()}
        
        # Column: (cid, name, type, notnull, dflt_value, pk)
        # notnull=0 means nullable
        cursor.execute("PRAGMA table_info(users)")
        for row in cursor.fetchall():
            if row[1] == "updated_at":
                # updated_at should be nullable (notnull=0)
                assert row[3] == 0
        
        conn.close()

    def test_database_file_exists(self, db_path):
        """Test database file is created."""
        assert db_path.exists(), "Database file not found"
        assert db_path.stat().st_size > 0, "Database file is empty"

    def test_schema_validator_print_summary(self, validator, capsys):
        """Test schema validator can print summary."""
        with validator as v:
            v.print_summary()
            
            captured = capsys.readouterr()
            assert "Database Schema Summary" in captured.out
            assert "✓ VALID" in captured.out or "VALID" in captured.out
