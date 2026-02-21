"""Database schema validation utilities."""
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple, Set


class SchemaValidator:
    """Validate SQLite database schema."""

    def __init__(self, db_path: str):
        """Initialize validator with database path.
        
        Args:
            db_path: Path to SQLite database file.
        """
        self.db_path = Path(db_path)
        self.conn = None

    def __enter__(self):
        """Context manager entry."""
        self.conn = sqlite3.connect(self.db_path)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if self.conn:
            self.conn.close()

    def get_tables(self) -> Set[str]:
        """Get all tables in database (excluding alembic_version).
        
        Returns:
            Set of table names.
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT IN ('alembic_version')"
        )
        return {row[0] for row in cursor.fetchall()}

    def get_table_columns(self, table_name: str) -> Dict[str, str]:
        """Get columns for a table.
        
        Args:
            table_name: Name of table.
        
        Returns:
            Dictionary mapping column names to types.
        """
        cursor = self.conn.cursor()
        cursor.execute(f"PRAGMA table_info({table_name})")
        return {row[1]: row[2] for row in cursor.fetchall()}

    def get_indices(self) -> Set[str]:
        """Get all indices in database (excluding sqlite internal).
        
        Returns:
            Set of index names.
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='index' "
            "AND name NOT LIKE 'sqlite_%'"
        )
        return {row[0] for row in cursor.fetchall()}

    def get_foreign_keys(self, table_name: str) -> List[Tuple]:
        """Get foreign keys for a table.
        
        Args:
            table_name: Name of table.
        
        Returns:
            List of foreign key tuples.
        """
        cursor = self.conn.cursor()
        cursor.execute(f"PRAGMA foreign_key_list({table_name})")
        return cursor.fetchall()

    def validate_schema(self) -> Dict[str, bool]:
        """Validate complete schema.
        
        Returns:
            Dictionary with validation results.
        """
        results = {
            "has_all_tables": self._validate_tables(),
            "column_schemas_valid": self._validate_columns(),
            "indices_created": self._validate_indices(),
            "foreign_keys_valid": self._validate_foreign_keys(),
        }
        return results

    def _validate_tables(self) -> bool:
        """Validate all required tables exist."""
        # Updated: added token_blacklist for JWT authentication
        expected_tables = {
            "users",
            "bets",
            "statistics",
            "model_metrics",
            "audit_logs",
            "token_blacklist",
        }
        actual_tables = self.get_tables()
        return expected_tables == actual_tables

    def _validate_columns(self) -> bool:
        """Validate column schemas."""
        schemas = {
            "users": {
                "id": "INTEGER",
                "username": "VARCHAR(80)",
                "email": "VARCHAR(120)",
                "password_hash": "VARCHAR(255)",
                "is_active": "BOOLEAN",
                "role": "VARCHAR(20)",  # Updated: added for JWT auth
                "last_login": "DATETIME",  # Updated: added for JWT auth
                "is_locked": "BOOLEAN",  # Updated: added for JWT auth
                "created_at": "DATETIME",
                "updated_at": "DATETIME",
            },
            "bets": {
                "id": "INTEGER",
                "user_id": "INTEGER",
                "timestamp": "DATETIME",
                "sport": "VARCHAR(50)",
                "bookmakers": "JSON",
                "potential_profit": "FLOAT",
                "roi": "FLOAT",
                "status": "VARCHAR(20)",
                "notes": "TEXT",
                "model_id": "VARCHAR(100)",
                "confidence_score": "FLOAT",
                "created_at": "DATETIME",
                "updated_at": "DATETIME",
            },
            "statistics": {
                "id": "INTEGER",
                "user_id": "INTEGER",
                "total_bets": "INTEGER",
                "won_bets": "INTEGER",
                "lost_bets": "INTEGER",
                "void_bets": "INTEGER",
                "total_profit": "FLOAT",
                "roi": "FLOAT",
                "win_rate": "FLOAT",
                "average_odds": "FLOAT",
                "current_streak": "INTEGER",
                "longest_winning_streak": "INTEGER",
                "longest_losing_streak": "INTEGER",
                "total_stake": "FLOAT",
                "max_consecutive_losses": "INTEGER",
                "created_at": "DATETIME",
                "updated_at": "DATETIME",
            },
        }

        for table, expected_cols in schemas.items():
            actual_cols = self.get_table_columns(table)
            for col, col_type in expected_cols.items():
                if col not in actual_cols:
                    return False

        return True

    def _validate_indices(self) -> bool:
        """Validate required indices exist."""
        expected_indices = {
            "ix_users_email",
            "ix_users_username",
            "idx_bets_user_timestamp",
            "idx_bets_status",
            "idx_audit_user_timestamp",
            "idx_model_metrics_user_timestamp",
        }
        actual_indices = self.get_indices()
        return expected_indices.issubset(actual_indices)

    def _validate_foreign_keys(self) -> bool:
        """Validate foreign keys."""
        # Check bets has FK to users
        bets_fks = self.get_foreign_keys("bets")
        if not bets_fks:
            return False

        # Check audit_logs has FK to users
        audit_fks = self.get_foreign_keys("audit_logs")
        if not audit_fks:
            return False

        return True

    def print_summary(self) -> None:
        """Print validation summary."""
        print("\n=== Database Schema Summary ===")
        print(f"Location: {self.db_path}")
        
        print("\nTables:")
        for table in sorted(self.get_tables()):
            cols = self.get_table_columns(table)
            print(f"  - {table} ({len(cols)} columns)")

        print("\nIndices:")
        for idx in sorted(self.get_indices()):
            print(f"  - {idx}")

        print("\nValidation Results:")
        results = self.validate_schema()
        for check, result in results.items():
            status = "✓" if result else "✗"
            print(f"  {status} {check}")

        all_valid = all(results.values())
        print(f"\nOverall Status: {'✓ VALID' if all_valid else '✗ INVALID'}")


if __name__ == "__main__":
    import sys
    
    db_path = sys.argv[1] if len(sys.argv) > 1 else "surebetlab.db"
    
    with SchemaValidator(db_path) as validator:
        validator.print_summary()
