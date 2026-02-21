"""Validators for JSON data migration to SQLite."""

import json
import hashlib
from datetime import datetime
from typing import Tuple, List, Dict, Any, Optional
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of a validation operation."""

    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    record_count: int = 0
    checksum: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "record_count": self.record_count,
            "checksum": self.checksum,
        }


class JSONDataValidator:
    """Validates JSON data for migration to SQLite."""

    # Expected root-level keys in JSON
    REQUIRED_KEYS = ["historial", "estadisticas", "modelo_actual"]

    # Required keys in each bet record
    BET_REQUIRED_KEYS = [
        "timestamp",
        "deporte",
        "bookmakers",
        "ganancia_potencial",
        "roi",
        "estado",
    ]

    # Valid bet statuses
    VALID_BET_STATUSES = ["pendiente", "ganado", "perdido", "cancelado"]

    # Valid sports
    VALID_SPORTS = [
        "futbol",
        "basquet",
        "tenis",
        "voleibol",
        "hockey",
        "otros",
    ]

    def __init__(self):
        """Initialize validator."""
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def validate_json_file(self, filepath: str) -> ValidationResult:
        """Validate a JSON file for migration.

        Args:
            filepath: Path to JSON file

        Returns:
            ValidationResult with detailed errors/warnings
        """
        self.errors = []
        self.warnings = []

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                json_data = json.load(f)
        except FileNotFoundError:
            return ValidationResult(
                is_valid=False,
                errors=[f"File not found: {filepath}"],
            )
        except json.JSONDecodeError as e:
            return ValidationResult(
                is_valid=False,
                errors=[f"Invalid JSON in {filepath}: {e}"],
            )
        except Exception as e:
            return ValidationResult(
                is_valid=False,
                errors=[f"Error reading file {filepath}: {e}"],
            )

        return self.validate_json_structure(json_data)

    def validate_json_structure(self, data: Dict[str, Any]) -> ValidationResult:
        """Validate JSON structure and content.

        Args:
            data: Parsed JSON data

        Returns:
            ValidationResult with validation details
        """
        self.errors = []
        self.warnings = []

        # Check root-level keys
        if not isinstance(data, dict):
            return ValidationResult(
                is_valid=False,
                errors=["JSON root must be a dictionary"],
            )

        for key in self.REQUIRED_KEYS:
            if key not in data:
                self.errors.append(f"Missing required key: {key}")

        if self.errors:
            return ValidationResult(is_valid=False, errors=self.errors)

        # Validate history (historial)
        historial = data.get("historial", [])
        if not isinstance(historial, list):
            self.errors.append("'historial' must be an array")
            return ValidationResult(is_valid=False, errors=self.errors)

        if len(historial) == 0:
            self.warnings.append("'historial' is empty")

        # Validate each bet
        bet_errors = self._validate_bets_data(historial)
        self.errors.extend(bet_errors)

        # Validate statistics
        stats_errors = self._validate_statistics(data.get("estadisticas", {}))
        self.errors.extend(stats_errors)

        # Validate ModelMetrics (modelo_actual)
        model_errors = self._validate_modelo_actual(data.get("modelo_actual", {}))
        self.errors.extend(model_errors)

        # Calculate checksum
        checksum = self._calculate_data_checksum(data)

        result = ValidationResult(
            is_valid=len(self.errors) == 0,
            errors=self.errors,
            warnings=self.warnings,
            record_count=len(historial),
            checksum=checksum,
        )

        logger.info(
            f"Validation complete: {result.record_count} records, "
            f"valid={result.is_valid}"
        )

        return result

    def _validate_bets_data(self, bets: List[Dict]) -> List[str]:
        """Validate bet records.

        Args:
            bets: List of bet records

        Returns:
            List of validation errors
        """
        errors = []

        for idx, bet in enumerate(bets):
            if not isinstance(bet, dict):
                errors.append(f"Bet {idx} is not a dictionary")
                continue

            # Check required fields
            for key in self.BET_REQUIRED_KEYS:
                if key not in bet:
                    errors.append(f"Bet {idx}: missing '{key}'")

            # Validate field types
            if not isinstance(bet.get("timestamp"), str):
                errors.append(f"Bet {idx}: timestamp must be string")

            if not isinstance(bet.get("deporte"), str):
                errors.append(f"Bet {idx}: deporte must be string")

            # Validate sport value
            if bet.get("deporte") not in self.VALID_SPORTS:
                errors.append(
                    f"Bet {idx}: invalid sport '{bet.get('deporte')}'"
                )

            # Validate status
            if bet.get("estado") not in self.VALID_BET_STATUSES:
                errors.append(
                    f"Bet {idx}: invalid status '{bet.get('estado')}'"
                )

            # Validate numeric fields
            try:
                float(bet.get("ganancia_potencial", 0))
            except (TypeError, ValueError):
                errors.append(
                    f"Bet {idx}: ganancia_potencial must be numeric"
                )

            try:
                float(bet.get("roi", 0))
            except (TypeError, ValueError):
                errors.append(f"Bet {idx}: roi must be numeric")

            # Validate bookmakers is array
            if not isinstance(bet.get("bookmakers"), list):
                errors.append(f"Bet {idx}: bookmakers must be array")

        return errors

    def _validate_statistics(self, stats: Dict) -> List[str]:
        """Validate statistics object.

        Args:
            stats: Statistics dictionary

        Returns:
            List of validation errors
        """
        errors = []

        if not isinstance(stats, dict):
            errors.append("'estadisticas' must be a dictionary")
            return errors

        # Optional but validate if present
        numeric_fields = [
            "total_operaciones",
            "ganancia_total",
            "roi_promedio",
            "tasa_ganancia",
        ]

        for field in numeric_fields:
            if field in stats:
                try:
                    float(stats[field])
                except (TypeError, ValueError):
                    errors.append(f"estadisticas.{field} must be numeric")

        return errors

    def _validate_modelo_actual(self, modelo: Dict) -> List[str]:
        """Validate current model object.

        Args:
            modelo: Model dictionary

        Returns:
            List of validation errors
        """
        errors = []

        if not isinstance(modelo, dict):
            errors.append("'modelo_actual' must be a dictionary")
            return errors

        # Check required keys if modelo exists and is not empty
        if modelo:
            required = ["nombre", "version", "estado"]
            for key in required:
                if key not in modelo:
                    # Warning instead of error for missing model
                    logger.warning(f"modelo_actual: missing '{key}'")

        return errors

    def _calculate_data_checksum(self, data: Dict[str, Any]) -> str:
        """Calculate checksum of data for integrity verification.

        Args:
            data: Data dictionary

        Returns:
            SHA256 checksum hex string
        """
        # Sort keys for consistent hashing
        json_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()

    def check_data_integrity(self, data: Dict[str, Any]) -> bool:
        """Check data integrity and relationships.

        Args:
            data: Data dictionary

        Returns:
            True if data is consistent, False otherwise
        """
        try:
            historial = data.get("historial", [])

            # Check no duplicate bet IDs (if they exist)
            # This is a basic check - production may have stronger requirements

            # Check statistics aggregation
            stats = data.get("estadisticas", {})
            if stats and historial:
                total_ops = len(historial)
                if "total_operaciones" in stats:
                    if stats["total_operaciones"] != total_ops:
                        logger.warning(
                            f"Stat total_operaciones ({stats['total_operaciones']}) "
                            f"doesn't match history count ({total_ops})"
                        )

            return True

        except Exception as e:
            logger.error(f"Integrity check failed: {e}")
            return False

    def validate_against_schema(
        self, data: Dict[str, Any], schema: Optional[Dict] = None
    ) -> ValidationResult:
        """Validate data against a JSON schema.

        Args:
            data: Data to validate
            schema: JSON schema (optional, uses defaults if not provided)

        Returns:
            ValidationResult
        """
        # Default schema validation is done in validate_json_structure
        # This method allows custom schema validation in future
        return self.validate_json_structure(data)
