"""Data migration utilities for JSON to SQLite conversion."""

import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass, field
import hashlib
from sqlalchemy import text

logger = logging.getLogger(__name__)


@dataclass
class MigrationResult:
    """Result of a migration operation."""

    success: bool
    records_migrated: int = 0
    records_failed: int = 0
    migration_start: Optional[datetime] = None
    migration_end: Optional[datetime] = None
    checksum_before: str = ""
    checksum_after: str = ""
    integrity_verified: bool = False
    errors: List[str] = field(default_factory=list)
    notes: str = ""

    @property
    def duration_seconds(self) -> float:
        """Calculate migration duration in seconds."""
        if self.migration_start and self.migration_end:
            return (self.migration_end - self.migration_start).total_seconds()
        return 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "records_migrated": self.records_migrated,
            "records_failed": self.records_failed,
            "migration_start": self.migration_start.isoformat()
            if self.migration_start
            else None,
            "migration_end": self.migration_end.isoformat()
            if self.migration_end
            else None,
            "duration_seconds": self.duration_seconds,
            "checksum_before": self.checksum_before,
            "checksum_after": self.checksum_after,
            "integrity_verified": self.integrity_verified,
            "errors": self.errors,
            "notes": self.notes,
        }


@dataclass
class MigrationVerification:
    """Result of migration verification."""

    is_verified: bool
    checksum_match: bool
    record_count_match: bool
    integrity_errors: List[str] = field(default_factory=list)
    json_checksum: str = ""
    db_checksum: str = ""
    json_record_count: int = 0
    db_record_count: int = 0


class DataMigrator:
    """Handles migration from JSON to SQLite with validation and rollback."""

    def __init__(self, db, json_filepath: str = "surebetlab_data.json"):
        """Initialize migrator.

        Args:
            db: SQLAlchemy database instance
            json_filepath: Path to JSON file to migrate
        """
        self.db = db
        self.json_filepath = json_filepath
        self.migration_result: Optional[MigrationResult] = None
        self.savepoint_created = False

    def load_json_data(self, filepath: str) -> Tuple[bool, Dict[str, Any], str]:
        """Load JSON data from file.

        Args:
            filepath: Path to JSON file

        Returns:
            Tuple of (success, data, error_message)
        """
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            logger.info(f"✓ Loaded JSON from {filepath}")
            return True, data, ""

        except FileNotFoundError:
            error = f"File not found: {filepath}"
            logger.error(f"✗ {error}")
            return False, {}, error

        except json.JSONDecodeError as e:
            error = f"Invalid JSON: {e}"
            logger.error(f"✗ {error}")
            return False, {}, error

        except Exception as e:
            error = f"Error loading JSON: {e}"
            logger.error(f"✗ {error}")
            return False, {}, error

    def migrate_data(
        self, json_data: Dict[str, Any], dry_run: bool = False
    ) -> MigrationResult:
        """Execute data migration from JSON to SQLite.

        Args:
            json_data: Parsed JSON data
            dry_run: If True, don't commit changes

        Returns:
            MigrationResult with status and statistics
        """
        from app.migrations.validators import JSONDataValidator

        result = MigrationResult(success=False)
        result.migration_start = datetime.now()

        try:
            # Validate data first
            validator = JSONDataValidator()
            validation = validator.validate_json_structure(json_data)

            if not validation.is_valid:
                result.errors = validation.errors
                result.notes = f"Validation failed: {len(validation.errors)} errors"
                logger.error(f"✗ Validation failed: {validation.errors}")
                return result

            result.checksum_before = validation.checksum
            result.record_count = validation.record_count

            # Load bets
            bets_data = json_data.get("historial", [])

            if dry_run:
                result.records_migrated = len(bets_data)
                result.success = True
                result.notes = "DRY RUN: No data committed"
                logger.info(f"✓ Dry run: Would migrate {len(bets_data)} records")
                return result

            # Start transaction
            self._create_savepoint()

            # Migrate bets
            from app.models import Bet, User
            from datetime import datetime as dt

            # Get or create default user for migration
            default_user = User.query.filter_by(username="migration_user").first()
            if not default_user:
                default_user = User(
                    username="migration_user",
                    email="migration@system.local",
                    password="disabled",
                )
                default_user.role = "admin"
                self.db.session.add(default_user)
                self.db.session.commit()

            for idx, bet_data in enumerate(bets_data):
                try:
                    profit = float(bet_data.get("ganancia_potencial") or 0)
                    roi = float(bet_data.get("roi") or 0)
                    
                    bet = Bet(
                        user_id=default_user.id,
                        sport=self._map_sport(bet_data.get("deporte", "unknown")),
                        bookmakers=self._convert_bookmakers(
                            bet_data.get("bookmakers", []),
                            potential_profit=profit,
                            roi=roi
                        ),
                        potential_profit=profit,
                        roi=roi,
                        status=self._map_status(bet_data.get("estado", "pendiente")),
                        notes=bet_data.get("notas") or "",
                    )
                    # Set timestamp after creation if provided and not null
                    timestamp_str = bet_data.get("timestamp")
                    if timestamp_str:
                        bet.timestamp = self._parse_timestamp(timestamp_str)

                    self.db.session.add(bet)
                    result.records_migrated += 1

                except Exception as e:
                    result.records_failed += 1
                    result.errors.append(f"Record {idx}: {str(e)}")
                    logger.warning(f"⚠️  Failed to migrate record {idx}: {e}")

            # Commit transaction
            self.db.session.commit()
            self.savepoint_created = False

            # Calculate post-migration checksum
            result.checksum_after = self._calculate_db_checksum()
            result.integrity_verified = result.checksum_before == result.checksum_after

            result.success = result.records_failed == 0
            result.notes = f"Migrated {result.records_migrated} records"

            logger.info(f"✓ Migration complete: {result.records_migrated} records")

        except Exception as e:
            logger.error(f"✗ Migration failed: {e}")
            if self.savepoint_created:
                self._rollback()
            result.errors.append(str(e))
            result.success = False
            result.notes = f"Migration failed: {str(e)}"

        finally:
            result.migration_end = datetime.now()

        return result

    def verify_migration(self) -> MigrationVerification:
        """Verify migration integrity by comparing checksums and counts.

        Returns:
            MigrationVerification with verification results
        """
        try:
            from app.models import Bet
            from app.migrations.validators import JSONDataValidator

            # Load original JSON
            success, json_data, _ = self.load_json_data(self.json_filepath)
            if not success:
                return MigrationVerification(
                    is_verified=False,
                    checksum_match=False,
                    record_count_match=False,
                    integrity_errors=["Failed to load JSON for verification"],
                )

            # Get checksums
            validator = JSONDataValidator()
            json_validation = validator.validate_json_structure(json_data)
            json_checksum = json_validation.checksum

            db_checksum = self._calculate_db_checksum()

            # Get record counts
            json_count = len(json_data.get("historial", []))
            db_count = Bet.query.count()

            checksum_match = json_checksum == db_checksum
            record_count_match = json_count == db_count

            verification = MigrationVerification(
                is_verified=checksum_match and record_count_match,
                checksum_match=checksum_match,
                record_count_match=record_count_match,
                json_checksum=json_checksum,
                db_checksum=db_checksum,
                json_record_count=json_count,
                db_record_count=db_count,
            )

            if not verification.is_verified:
                if not checksum_match:
                    verification.integrity_errors.append(
                        f"Checksum mismatch: "
                        f"JSON={json_checksum[:12]}... "
                        f"DB={db_checksum[:12]}..."
                    )
                if not record_count_match:
                    verification.integrity_errors.append(
                        f"Record count mismatch: "
                        f"JSON={json_count} DB={db_count}"
                    )

            logger.info(
                f"Verification: checksums_match={checksum_match}, "
                f"counts_match={record_count_match}"
            )

            return verification

        except Exception as e:
            logger.error(f"Verification failed: {e}")
            return MigrationVerification(
                is_verified=False,
                checksum_match=False,
                record_count_match=False,
                integrity_errors=[str(e)],
            )

    def rollback(self) -> bool:
        """Rollback migration by reverting to savepoint.

        Returns:
            True if rollback successful, False otherwise
        """
        try:
            if self.savepoint_created:
                self._rollback()
                logger.info("✓ Migration rolled back")
                return True
            else:
                logger.warning("No savepoint to rollback")
                return False
        except Exception as e:
            logger.error(f"Rollback failed: {e}")
            return False

    # Private helper methods

    def _create_savepoint(self) -> None:
        """Create a database savepoint for rollback."""
        try:
            self.db.session.execute(text("SAVEPOINT migration_savepoint"))
            self.db.session.commit()
            self.savepoint_created = True
            logger.info("✓ Savepoint created")
        except Exception as e:
            logger.warning(f"Could not create savepoint: {e}")
            self.savepoint_created = False

    def _rollback(self) -> None:
        """Rollback to savepoint."""
        try:
            self.db.session.execute(text("ROLLBACK TO SAVEPOINT migration_savepoint"))
            self.db.session.commit()
            logger.info("✓ Rolled back to savepoint")
        except Exception as e:
            logger.warning(f"Rollback failed: {e}")
            self.db.session.rollback()

    def _parse_timestamp(self, timestamp_str: Optional[str]) -> datetime:
        """Parse timestamp string to datetime.

        Args:
            timestamp_str: Timestamp string (ISO format or unix)

        Returns:
            Parsed datetime object
        """
        if not timestamp_str:
            return datetime.now()

        try:
            # Try ISO format first
            if "T" in str(timestamp_str):
                return datetime.fromisoformat(
                    str(timestamp_str).replace("Z", "+00:00")
                )
            # Try unix timestamp
            return datetime.fromtimestamp(float(timestamp_str))
        except Exception as e:
            logger.warning(f"Could not parse timestamp {timestamp_str}: {e}")
            return datetime.now()

    def _convert_bookmakers(self, bookmakers_data: Any, potential_profit: float = 0, roi: float = 0) -> List[dict]:
        """Convert bookmakers from JSON format to model format.

        Args:
            bookmakers_data: Bookmakers data (string, list, or dict)
            potential_profit: Potential profit (used to calculate stake)
            roi: ROI percentage (used to validate stake)

        Returns:
            List of bookmaker dicts with name, odds, and stake
        """
        if not bookmakers_data:
            # Generate default with calculated stake if possible
            if potential_profit > 0 and roi > 0:
                # Calculate stake from: roi = (profit / stake) * 100
                stake = (potential_profit * 100) / roi
                return [{"name": "unknown", "odds": 1.0, "stake": stake}]
            return [{"name": "unknown", "odds": 1.0, "stake": 1.0}]

        # First pass: count non-dict items or calculate count
        if isinstance(bookmakers_data, list):
            count = len(bookmakers_data)
        else:
            count = 1

        # Calculate base stake if needed
        base_stake = 1.0
        if potential_profit > 0 and roi > 0:
            # Calculate total stake needed, then divide by number of bookmakers
            total_stake = (potential_profit * 100) / roi
            base_stake = total_stake / count if count > 0 else total_stake

        if isinstance(bookmakers_data, list):
            result = []
            for item in bookmakers_data:
                if isinstance(item, dict):
                    # Already in dict format
                    if "name" in item and "odds" in item and "stake" in item:
                        result.append(item)
                    else:
                        # Missing fields - use calculated stake
                        result.append({
                            "name": item.get("name", "unknown"),
                            "odds": float(item.get("odds", 1.0)),
                            "stake": float(item.get("stake", base_stake)),
                        })
                else:
                    # String or other - treat as bookmaker name
                    result.append({
                        "name": str(item),
                        "odds": 1.5,
                        "stake": base_stake,
                    })
            return result if result else [{"name": "unknown", "odds": 1.0, "stake": 1.0}]

        # String or dict - wrap in list
        if isinstance(bookmakers_data, str):
            return [{"name": bookmakers_data, "odds": 1.5, "stake": base_stake}]

        return [{"name": "unknown", "odds": 1.0, "stake": 1.0}]

    def _map_sport(self, sport_str: str) -> str:
        """Map sport from JSON format to database format.

        Args:
            sport_str: Sport name from JSON

        Returns:
            Mapped sport name for database
        """
        # Spanish to English sport mapping
        sport_map = {
            "futbol": "Soccer",
            "fútbol": "Soccer",
            "basquet": "Basketball",
            "baloncesto": "Basketball",
            "tenis": "Tennis",
            "hockey": "Ice Hockey",
            "baseball": "Baseball",
            "americano": "American Football",
            "voleibol": "Volleyball",
            "rugby": "Rugby",
            "cricket": "Cricket",
            # English variants
            "football": "Football",
            "soccer": "Soccer",
            "basketball": "Basketball",
            "tennis": "Tennis",
            "ice hockey": "Ice Hockey",
            "american football": "American Football",
            "volleyball": "Volleyball",
        }
        
        normalized = sport_str.lower().strip()
        mapped = sport_map.get(normalized)
        
        if mapped:
            return mapped
        
        # If not found, try to match case-insensitively with valid sports
        valid_sports = {
            "Football",
            "Basketball",
            "Tennis",
            "Ice Hockey",
            "Baseball",
            "American Football",
            "Soccer",
            "Volleyball",
            "Rugby",
            "Cricket",
        }
        
        for valid_sport in valid_sports:
            if valid_sport.lower() == normalized:
                return valid_sport
        
        # Default to Soccer if not recognized
        logger.warning(f"Unknown sport: {sport_str}, defaulting to Soccer")
        return "Soccer"

    def _map_status(self, status_str: str) -> str:
        """Map JSON status to database status.

        Args:
            status_str: Status from JSON

        Returns:
            Mapped status for database
        """
        status_map = {
            "pendiente": "pending",
            "ganado": "won",
            "perdido": "lost",
            "cancelado": "cancelled",
        }
        return status_map.get(status_str, "pending")

    def _calculate_db_checksum(self) -> str:
        """Calculate checksum of database records.

        Returns:
            SHA256 checksum hex string
        """
        try:
            from app.models import Bet

            bets = Bet.query.all()

            # Convert bets to dict for consistent hashing
            bets_data = []
            for bet in bets:
                bets_data.append(
                    {
                        "timestamp": bet.timestamp.isoformat()
                        if bet.timestamp
                        else None,
                        "sport": bet.sport,
                        "potential_profit": bet.potential_profit,
                        "roi": bet.roi,
                        "status": bet.status,
                    }
                )

            json_str = json.dumps(
                sorted(bets_data, key=lambda x: (x.get("timestamp", ""), x.get("sport", ""))),
                sort_keys=True,
                default=str,
            )
            return hashlib.sha256(json_str.encode()).hexdigest()

        except Exception as e:
            logger.warning(f"Could not calculate DB checksum: {e}")
            return ""
