"""Tests for Phase 3: Alembic Migrations."""
import subprocess
import sqlite3
from pathlib import Path
import pytest
import os


class TestAlembicMigrations:
    """Test Alembic migration functionality."""

    @pytest.fixture
    def db_path(self):
        """Path to test database."""
        return Path("/home/carpejane/SurebetLabOS/surebetlab.db")

    @pytest.fixture
    def alembic_root(self):
        """Path to Alembic root directory."""
        return Path("/home/carpejane/SurebetLabOS")

    @pytest.fixture(autouse=True)
    def clean_database(self, request):
        """Clean database before and after each test."""
        db_path = Path("/home/carpejane/SurebetLabOS/surebetlab.db")
        alembic_root = Path("/home/carpejane/SurebetLabOS")
        
        # Before test - aggressively clean database and migration state
        # First delete the database file
        if db_path.exists():
            db_path.unlink()
        
        # Now force Alembic to downgrade (even if DB doesn't exist, this resets state)
        try:
            result = subprocess.run(
                ["alembic", "downgrade", "base", "--force"],
                cwd=alembic_root,
                capture_output=True,
                text=True,
                timeout=5,
            )
        except Exception as e:
            pass
        
        # Delete database again after downgrade (in case it was recreated)
        if db_path.exists():
            db_path.unlink()
        
        yield
        
        # After test - cleanup
        if db_path.exists():
            db_path.unlink()
        
        try:
            subprocess.run(
                ["alembic", "downgrade", "base", "--force"],
                cwd=alembic_root,
                capture_output=True,
                text=True,
                timeout=5,
            )
        except Exception:
            pass
        
        if db_path.exists():
            db_path.unlink()

    def run_alembic_command(self, args, cwd):
        """Run alembic command and return output."""
        cmd = ["alembic"] + args
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"Alembic command failed: {result.stderr}"
            )
        # Return combined stdout and stderr
        return result.stdout + result.stderr

    def test_migration_file_exists(self, alembic_root):
        """Test that migration file was created."""
        versions_dir = alembic_root / "migrations" / "versions"
        migration_files = list(versions_dir.glob("*.py"))
        
        # Should have at least one migration file (besides __pycache__)
        migration_files = [f for f in migration_files if f.name != "__pycache__"]
        assert len(migration_files) > 0, "No migration files found"

    def test_upgrade_creates_tables(self, db_path, alembic_root):
        """Test that upgrade creates all tables."""
        # Run upgrade
        output = self.run_alembic_command(["upgrade", "head"], alembic_root)
        assert "initial schema" in output or "Running upgrade" in output
        
        # Check database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Query table list
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT IN ('alembic_version')"
        )
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        # Updated: added token_blacklist table for JWT auth
        # Verify all tables exist
        expected_tables = {"users", "bets", "statistics", "model_metrics", "audit_logs", "token_blacklist"}
        assert set(tables) == expected_tables, f"Expected {expected_tables}, got {set(tables)}"

    def test_users_table_schema(self, db_path, alembic_root):
        """Test users table schema."""
        # Upgrade if not already done
        if not db_path.exists() or self._is_downgraded(db_path):
            self.run_alembic_command(["upgrade", "head"], alembic_root)
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get columns
        cursor.execute("PRAGMA table_info(users)")
        columns = {row[1]: row[2] for row in cursor.fetchall()}
        conn.close()
        
        # Updated: added role, last_login, is_locked for JWT auth
        # Verify key columns exist
        expected_columns = {
            "id": "INTEGER",
            "username": "VARCHAR(80)",
            "email": "VARCHAR(120)",
            "password_hash": "VARCHAR(255)",
            "is_active": "BOOLEAN",
            "role": "VARCHAR(20)",
            "last_login": "DATETIME",
            "is_locked": "BOOLEAN",
            "created_at": "DATETIME",
            "updated_at": "DATETIME",
        }
        
        for col, col_type in expected_columns.items():
            assert col in columns, f"Column {col} not found in users table"

    def test_bets_table_schema(self, db_path, alembic_root):
        """Test bets table schema."""
        if not db_path.exists() or self._is_downgraded(db_path):
            self.run_alembic_command(["upgrade", "head"], alembic_root)
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA table_info(bets)")
        columns = {row[1]: row[2] for row in cursor.fetchall()}
        conn.close()
        
        expected_columns = {
            "id": "INTEGER",
            "user_id": "INTEGER",
            "timestamp": "DATETIME",
            "sport": "VARCHAR(50)",
            "bookmakers": "JSON",
            "potential_profit": "FLOAT",
            "roi": "FLOAT",
            "status": "VARCHAR(20)",
        }
        
        for col, col_type in expected_columns.items():
            assert col in columns, f"Column {col} not found in bets table"

    def test_statistics_table_schema(self, db_path, alembic_root):
        """Test statistics table schema."""
        if not db_path.exists() or self._is_downgraded(db_path):
            self.run_alembic_command(["upgrade", "head"], alembic_root)
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA table_info(statistics)")
        columns = {row[1] for row in cursor.fetchall()}
        conn.close()
        
        expected_columns = {
            "id", "user_id", "total_bets", "won_bets", "lost_bets", 
            "void_bets", "total_profit", "roi", "win_rate"
        }
        
        for col in expected_columns:
            assert col in columns, f"Column {col} not found in statistics table"

    def test_indices_created(self, db_path, alembic_root):
        """Test that expected indices are created."""
        if not db_path.exists() or self._is_downgraded(db_path):
            self.run_alembic_command(["upgrade", "head"], alembic_root)
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all indices
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='index' "
            "AND name NOT LIKE 'sqlite_%'"
        )
        indices = {row[0] for row in cursor.fetchall()}
        conn.close()
        
        # Check for key indices
        expected_indices = {
            "ix_users_email",
            "ix_users_username",
            "idx_bets_user_timestamp",
            "idx_bets_status",
            "idx_audit_user_timestamp",
            "idx_model_metrics_user_timestamp",
        }
        
        assert expected_indices.issubset(indices), \
            f"Missing indices: {expected_indices - indices}"

    def test_foreign_keys(self, db_path, alembic_root):
        """Test that foreign keys are created."""
        if not db_path.exists() or self._is_downgraded(db_path):
            self.run_alembic_command(["upgrade", "head"], alembic_root)
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check bets table foreign key
        cursor.execute("PRAGMA foreign_key_list(bets)")
        fk_bets = cursor.fetchall()
        
        # Check audit_logs table foreign key
        cursor.execute("PRAGMA foreign_key_list(audit_logs)")
        fk_auditlogs = cursor.fetchall()
        
        conn.close()
        
        # Both should have foreign keys to users
        assert len(fk_bets) > 0, "No foreign keys in bets table"
        assert len(fk_auditlogs) > 0, "No foreign keys in audit_logs table"

    def test_downgrade(self, db_path, alembic_root):
        """Test that downgrade removes tables."""
        # First upgrade
        self.run_alembic_command(["upgrade", "head"], alembic_root)
        
        # Then downgrade
        output = self.run_alembic_command(["downgrade", "base"], alembic_root)
        assert "Running downgrade" in output or "initial schema" in output
        
        # Check database is empty
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT IN ('alembic_version')"
        )
        tables = cursor.fetchall()
        conn.close()
        
        assert len(tables) == 0, f"Tables still exist after downgrade: {tables}"

    def test_double_upgrade(self, db_path, alembic_root):
        """Test that upgrading twice is idempotent."""
        # First upgrade
        self.run_alembic_command(["upgrade", "head"], alembic_root)
        
        # Count tables (should be 6: users, bets, statistics, model_metrics, audit_logs, token_blacklist)
        conn1 = sqlite3.connect(db_path)
        cursor1 = conn1.cursor()
        cursor1.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' "
            "AND name NOT IN ('alembic_version')"
        )
        count1 = cursor1.fetchone()[0]
        conn1.close()
        
        # Updated: expecting 6 tables now (added token_blacklist for JWT)
        assert count1 == 6, f"Expected 6 tables after first upgrade, got {count1}"
        
        # Second upgrade (should be no-op)
        self.run_alembic_command(["upgrade", "head"], alembic_root)
        
        # Count tables again
        conn2 = sqlite3.connect(db_path)
        cursor2 = conn2.cursor()
        cursor2.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' "
            "AND name NOT IN ('alembic_version')"
        )
        count2 = cursor2.fetchone()[0]
        conn2.close()
        
        # Updated: expecting 6 tables (added token_blacklist for JWT)
        assert count1 == count2 == 6, f"Table count changed after second upgrade: {count1} vs {count2}"

    @staticmethod
    def _is_downgraded(db_path):
        """Check if database is downgraded (no data tables)."""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' "
            "AND name NOT IN ('alembic_version')"
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count == 0
