"""Validators for betting service data."""
import re
from typing import List, Tuple
from app.services.exceptions import ValidationError


class BetValidator:
    """Validates bet data before persistence."""
    
    # Valid sports (English names)
    VALID_SPORTS = {
        'football', 'basketball', 'tennis', 'cricket', 'baseball',
        'hockey', 'rugby', 'american_football', 'volleyball', 'golf',
        'mma', 'boxing', 'badminton', 'table_tennis', 'esports'
    }
    
    # Valid bet statuses
    VALID_STATUSES = {'pending', 'won', 'lost', 'void', 'cancelled'}
    
    # ROI bounds (percentage)
    MIN_ROI = -100.0
    MAX_ROI = 10000.0
    
    # Profit bounds
    MIN_PROFIT = 0.0
    MAX_PROFIT = 1_000_000.0
    
    # Stake bounds
    MIN_STAKE = 0.01
    MAX_STAKE = 1_000_000.0
    
    @staticmethod
    def validate_sport(sport: str) -> bool:
        """Validate sport name (must be in VALID_SPORTS).
        
        Args:
            sport: Sport name to validate
            
        Returns:
            True if valid
            
        Raises:
            ValidationError: If invalid
        """
        sport_lower = sport.lower().strip() if sport else ""
        if sport_lower not in BetValidator.VALID_SPORTS:
            valid_list = ", ".join(sorted(BetValidator.VALID_SPORTS))
            raise ValidationError(
                f"Invalid sport: {sport}. Must be one of: {valid_list}",
                field="sport"
            )
        return True
    
    @staticmethod
    def validate_status(status: str) -> bool:
        """Validate bet status.
        
        Args:
            status: Status to validate
            
        Returns:
            True if valid
            
        Raises:
            ValidationError: If invalid
        """
        status_lower = status.lower().strip() if status else ""
        if status_lower not in BetValidator.VALID_STATUSES:
            valid_list = ", ".join(sorted(BetValidator.VALID_STATUSES))
            raise ValidationError(
                f"Invalid status: {status}. Must be one of: {valid_list}",
                field="status"
            )
        return True
    
    @staticmethod
    def validate_roi(roi: float) -> bool:
        """Validate ROI percentage.
        
        Args:
            roi: ROI percentage
            
        Returns:
            True if valid
            
        Raises:
            ValidationError: If invalid
        """
        try:
            roi_val = float(roi)
        except (TypeError, ValueError):
            raise ValidationError(
                f"Invalid ROI: {roi}. Must be a number.",
                field="roi"
            )
        
        if not (BetValidator.MIN_ROI <= roi_val <= BetValidator.MAX_ROI):
            raise ValidationError(
                f"ROI out of range: {roi_val}. Must be between "
                f"{BetValidator.MIN_ROI} and {BetValidator.MAX_ROI}",
                field="roi"
            )
        return True
    
    @staticmethod
    def validate_profit(profit: float) -> bool:
        """Validate potential profit.
        
        Args:
            profit: Potential profit amount
            
        Returns:
            True if valid
            
        Raises:
            ValidationError: If invalid
        """
        try:
            profit_val = float(profit)
        except (TypeError, ValueError):
            raise ValidationError(
                f"Invalid profit: {profit}. Must be a number.",
                field="potential_profit"
            )
        
        if profit_val < BetValidator.MIN_PROFIT:
            raise ValidationError(
                f"Profit cannot be negative: {profit_val}",
                field="potential_profit"
            )
        
        if profit_val > BetValidator.MAX_PROFIT:
            raise ValidationError(
                f"Profit too large: {profit_val}. Max: {BetValidator.MAX_PROFIT}",
                field="potential_profit"
            )
        return True
    
    @staticmethod
    def validate_bookmakers(bookmakers: List[dict]) -> bool:
        """Validate bookmakers list.
        
        Each bookmaker must have: name, odds, (optional) stake
        
        Args:
            bookmakers: List of bookmaker dictionaries
            
        Returns:
            True if valid
            
        Raises:
            ValidationError: If invalid
        """
        if not isinstance(bookmakers, list):
            raise ValidationError(
                "Bookmakers must be a list",
                field="bookmakers"
            )
        
        if not bookmakers:
            raise ValidationError(
                "At least one bookmaker required",
                field="bookmakers"
            )
        
        if len(bookmakers) > 10:
            raise ValidationError(
                f"Too many bookmakers: {len(bookmakers)}. Max: 10",
                field="bookmakers"
            )
        
        for idx, bm in enumerate(bookmakers):
            if not isinstance(bm, dict):
                raise ValidationError(
                    f"Bookmaker {idx} must be a dictionary",
                    field="bookmakers"
                )
            
            # Required fields
            if 'name' not in bm or not str(bm['name']).strip():
                raise ValidationError(
                    f"Bookmaker {idx} missing 'name'",
                    field="bookmakers"
                )
            
            if 'odds' not in bm:
                raise ValidationError(
                    f"Bookmaker {idx} missing 'odds'",
                    field="bookmakers"
                )
            
            try:
                odds = float(bm['odds'])
                if odds < 1.0:
                    raise ValidationError(
                        f"Bookmaker {idx} odds must be >= 1.0: {odds}",
                        field="bookmakers"
                    )
            except (TypeError, ValueError):
                raise ValidationError(
                    f"Bookmaker {idx} odds must be numeric: {bm.get('odds')}",
                    field="bookmakers"
                )
        
        return True
    
    @staticmethod
    def validate_roi_profit_match(roi: float, profit: float, 
                                 stake: float = 100.0) -> bool:
        """Verify ROI matches profit/stake ratio.
        
        Formula: ROI = (profit / stake) * 100
        
        Args:
            roi: Reported ROI percentage
            profit: Reported profit
            stake: Stake amount (default 100)
            
        Returns:
            True if match
            
        Raises:
            ValidationError: If mismatch
        """
        try:
            roi_val = float(roi)
            profit_val = float(profit)
            stake_val = float(stake)
        except (TypeError, ValueError):
            raise ValidationError(
                "ROI, profit, and stake must be numeric"
            )
        
        if stake_val == 0:
            raise ValidationError("Stake cannot be zero")
        
        # Calculate expected ROI from profit/stake
        expected_roi = (profit_val / stake_val) * 100
        
        # Allow 0.1% tolerance for rounding
        tolerance = 0.1
        if abs(roi_val - expected_roi) > tolerance:
            raise ValidationError(
                f"ROI mismatch: reported {roi_val}%, "
                f"but profit {profit_val} with stake {stake_val} = {expected_roi}%"
            )
        
        return True
    
    @staticmethod
    def validate_confidence_score(score: float) -> bool:
        """Validate model confidence score (0-100).
        
        Args:
            score: Confidence score
            
        Returns:
            True if valid
            
        Raises:
            ValidationError: If invalid
        """
        try:
            score_val = float(score)
        except (TypeError, ValueError):
            raise ValidationError(
                f"Invalid confidence score: {score}. Must be numeric.",
                field="confidence_score"
            )
        
        if not (0 <= score_val <= 100):
            raise ValidationError(
                f"Confidence score out of range: {score_val}. Must be 0-100.",
                field="confidence_score"
            )
        
        return True


class BettingDataValidator:
    """Validates complete betting data objects."""
    
    @staticmethod
    def validate_bet_data(data: dict, allow_incomplete: bool = False) -> Tuple[bool, List[str]]:
        """Validate complete bet data dictionary.
        
        Args:
            data: Bet data to validate
            allow_incomplete: If True, optional fields can be missing
            
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        # Required fields
        required_fields = ['sport', 'bookmakers', 'potential_profit', 'roi']
        
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: {field}")
                continue
            
            try:
                if field == 'sport':
                    BetValidator.validate_sport(data[field])
                elif field == 'status':
                    BetValidator.validate_status(data[field])
                elif field == 'bookmakers':
                    BetValidator.validate_bookmakers(data[field])
                elif field == 'potential_profit':
                    BetValidator.validate_profit(data[field])
                elif field == 'roi':
                    BetValidator.validate_roi(data[field])
            except ValidationError as e:
                errors.append(str(e))
        
        # Optional fields with validation
        optional_validations = {
            'status': BetValidator.validate_status,
            'confidence_score': BetValidator.validate_confidence_score,
        }
        
        for field, validator in optional_validations.items():
            if field in data and data[field] is not None:
                try:
                    validator(data[field])
                except ValidationError as e:
                    errors.append(str(e))
        
        # Cross-field validation
        if 'roi' in data and 'potential_profit' in data and 'bookmakers' in data:
            try:
                # Use first bookmaker's stake if available
                stake = 100.0
                if data['bookmakers'] and 'stake' in data['bookmakers'][0]:
                    stake = data['bookmakers'][0]['stake']
                
                BetValidator.validate_roi_profit_match(
                    data['roi'],
                    data['potential_profit'],
                    stake
                )
            except ValidationError as e:
                errors.append(str(e))
        
        return len(errors) == 0, errors
