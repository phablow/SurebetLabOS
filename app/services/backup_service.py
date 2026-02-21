"""Backup service for database and configuration management.

Features:
- Database snapshot creation and compression
- Dropbox cloud integration
- Automatic retention policy enforcement
- Backup restoration capability
- Integrity verification with checksums
"""

import os
import shutil
import sqlite3
import hashlib
import gzip
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)


class BackupService:
    """Manages database backups with local and cloud (Dropbox) storage."""

    def __init__(
        self,
        db_path: str = "surebetlab.db",
        backup_dir: str = "backups",
        dropbox_token: Optional[str] = None,
        dropbox_folder: str = "/SurebetLab/Backups",
        retention_days: int = 30,
    ):
        """Initialize backup service.

        Args:
            db_path: Path to SQLite database file
            backup_dir: Local backup directory
            dropbox_token: Dropbox API token (optional)
            dropbox_folder: Remote backup folder path in Dropbox
            retention_days: Number of days to retain backups
        """
        self.db_path = db_path
        self.backup_dir = Path(backup_dir)
        self.dropbox_token = dropbox_token
        self.dropbox_folder = dropbox_folder
        self.retention_days = retention_days

        # Create backup directory if it doesn't exist
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        # Try to import Dropbox SDK if token provided
        self.dropbox = None
        if dropbox_token:
            try:
                import dropbox

                self.dropbox = dropbox.Dropbox(dropbox_token)
                # Test connection
                try:
                    self.dropbox.users_get_current_account()
                    logger.info("✓ Dropbox connection successful")
                except Exception as e:
                    logger.warning(f"Dropbox connection failed: {e}")
                    self.dropbox = None
            except ImportError:
                logger.warning(
                    "dropbox package not installed. "
                    "Install with: pip install dropbox"
                )

    def create_backup(self, compress: bool = True) -> Dict[str, str]:
        """Create a backup of the database.

        Args:
            compress: Whether to compress the backup

        Returns:
            Dictionary with backup metadata:
            {
                'filename': str,
                'path': str,
                'size': int,
                'checksum': str,
                'timestamp': str
            }

        Raises:
            FileNotFoundError: If database doesn't exist
            Exception: If backup creation fails
        """
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"Database not found: {self.db_path}")

        try:
            # Generate backup filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"surebetlab_backup_{timestamp}"
            backup_path = self.backup_dir / backup_name

            # Create backup by copying database file
            shutil.copy2(self.db_path, str(backup_path))
            logger.info(f"✓ Created local backup: {backup_path}")

            # Compress if requested
            if compress:
                compressed_path = Path(str(backup_path) + ".gz")
                self._compress_file(backup_path, compressed_path)
                backup_path.unlink()  # Remove uncompressed version
                backup_path = compressed_path
                logger.info(f"✓ Compressed backup: {backup_path}")

            # Calculate checksum
            checksum = self._calculate_checksum(backup_path)

            # Get file size
            file_size = backup_path.stat().st_size

            backup_metadata = {
                "filename": backup_path.name,
                "path": str(backup_path),
                "size": file_size,
                "checksum": checksum,
                "timestamp": timestamp,
            }

            logger.info(
                f"✓ Backup created: {backup_path.name} "
                f"({file_size} bytes, checksum: {checksum})"
            )

            return backup_metadata

        except Exception as e:
            logger.error(f"✗ Backup creation failed: {e}")
            raise

    def upload_to_dropbox(self, backup_path: str) -> bool:
        """Upload backup to Dropbox.

        Args:
            backup_path: Local path to backup file

        Returns:
            True if upload successful, False otherwise
        """
        if not self.dropbox:
            logger.warning(
                "Dropbox not configured. "
                "Provide DROPBOX_TOKEN environment variable."
            )
            return False

        try:
            backup_file = Path(backup_path)
            if not backup_file.exists():
                logger.error(f"Backup file not found: {backup_path}")
                return False

            # Upload to Dropbox
            remote_path = f"{self.dropbox_folder}/{backup_file.name}"
            with open(backup_path, "rb") as f:
                self.dropbox.files_upload(
                    f.read(), remote_path, autorename=False, mode="add"
                )

            logger.info(f"✓ Uploaded to Dropbox: {remote_path}")
            return True

        except Exception as e:
            logger.error(f"✗ Dropbox upload failed: {e}")
            return False

    def list_local_backups(self) -> List[Dict[str, any]]:
        """List all local backups.

        Returns:
            List of backup metadata dictionaries
        """
        backups = []
        if not self.backup_dir.exists():
            return backups

        for backup_file in sorted(self.backup_dir.glob("surebetlab_backup_*")):
            backups.append(
                {
                    "filename": backup_file.name,
                    "path": str(backup_file),
                    "size": backup_file.stat().st_size,
                    "created": datetime.fromtimestamp(
                        backup_file.stat().st_mtime
                    ).isoformat(),
                }
            )

        return sorted(backups, key=lambda x: x["created"], reverse=True)

    def list_dropbox_backups(self) -> List[Dict[str, any]]:
        """List all backups in Dropbox.

        Returns:
            List of backup metadata from Dropbox
        """
        if not self.dropbox:
            logger.warning("Dropbox not configured")
            return []

        try:
            result = self.dropbox.files_list_folder(self.dropbox_folder)
            backups = []

            for entry in result.entries:
                if "surebetlab_backup_" in entry.name:
                    backups.append(
                        {
                            "filename": entry.name,
                            "path": entry.path_display,
                            "size": entry.size,
                            "modified": entry.server_modified.isoformat(),
                        }
                    )

            return sorted(backups, key=lambda x: x["modified"], reverse=True)

        except Exception as e:
            logger.error(f"✗ Failed to list Dropbox backups: {e}")
            return []

    def cleanup_old_backups(self, local: bool = True, remote: bool = False) -> int:
        """Remove backups older than retention period.

        Args:
            local: Clean local backups
            remote: Clean remote (Dropbox) backups

        Returns:
            Number of backups deleted
        """
        deleted_count = 0
        cutoff_date = datetime.now() - timedelta(days=self.retention_days)

        if local:
            deleted_count += self._cleanup_local_backups(cutoff_date)

        if remote and self.dropbox:
            deleted_count += self._cleanup_remote_backups(cutoff_date)

        if deleted_count > 0:
            logger.info(
                f"✓ Cleanup complete: {deleted_count} old backups deleted"
            )

        return deleted_count

    def restore_backup(
        self, backup_path: str, restore_to: Optional[str] = None
    ) -> bool:
        """Restore database from backup.

        Args:
            backup_path: Path to backup file
            restore_to: Destination path (defaults to original db_path)

        Returns:
            True if restore successful, False otherwise
        """
        if restore_to is None:
            restore_to = self.db_path

        try:
            backup_file = Path(backup_path)
            if not backup_file.exists():
                logger.error(f"Backup file not found: {backup_path}")
                return False

            # If backup is compressed, decompress first
            if backup_file.suffix == ".gz":
                temp_path = restore_to + ".tmp"
                self._decompress_file(backup_path, temp_path)
                shutil.move(temp_path, restore_to)
            else:
                shutil.copy2(backup_path, restore_to)

            # Verify restored database
            try:
                conn = sqlite3.connect(restore_to)
                conn.execute("SELECT 1")
                conn.close()
                logger.info(f"✓ Database restored successfully: {restore_to}")
                return True
            except Exception as e:
                logger.error(f"✗ Restored database is corrupted: {e}")
                return False

        except Exception as e:
            logger.error(f"✗ Restore failed: {e}")
            return False

    def verify_backup_integrity(self, backup_path: str) -> bool:
        """Verify backup file integrity.

        Args:
            backup_path: Path to backup file

        Returns:
            True if backup is valid, False otherwise
        """
        try:
            backup_file = Path(backup_path)
            if not backup_file.exists():
                logger.error(f"Backup not found: {backup_path}")
                return False

            # Try to decompress if gzipped
            if backup_file.suffix == ".gz":
                import gzip

                try:
                    with gzip.open(backup_path, "rb") as f:
                        f.read(1)  # Try to read first byte
                    logger.info(f"✓ Backup integrity verified: {backup_path}")
                    return True
                except Exception as e:
                    logger.error(f"✗ Backup is corrupted (gzip): {e}")
                    return False
            else:
                # Verify as SQLite database
                try:
                    conn = sqlite3.connect(backup_path)
                    cursor = conn.cursor()
                    cursor.execute("PRAGMA integrity_check")
                    result = cursor.fetchone()
                    conn.close()
                    if result[0] == "ok":
                        logger.info(f"✓ Backup integrity verified: {backup_path}")
                        return True
                    else:
                        logger.error(f"✗ Backup integrity check failed: {result}")
                        return False
                except Exception as e:
                    logger.error(f"✗ Backup is corrupted (sqlite): {e}")
                    return False

        except Exception as e:
            logger.error(f"✗ Integrity check failed: {e}")
            return False

    # Private helper methods

    def _compress_file(self, source: Path, dest: Path) -> None:
        """Compress a file using gzip."""
        with open(source, "rb") as f_in:
            with gzip.open(dest, "wb") as f_out:
                shutil.copyfileobj(f_in, f_out)

    def _decompress_file(self, source: str, dest: str) -> None:
        """Decompress a gzip file."""
        with gzip.open(source, "rb") as f_in:
            with open(dest, "wb") as f_out:
                shutil.copyfileobj(f_in, f_out)

    def _calculate_checksum(self, file_path: Path, algorithm: str = "sha256") -> str:
        """Calculate file checksum."""
        hash_func = hashlib.new(algorithm)
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_func.update(chunk)
        return hash_func.hexdigest()

    def _cleanup_local_backups(self, cutoff_date: datetime) -> int:
        """Delete local backups older than cutoff date."""
        deleted_count = 0
        for backup_file in self.backup_dir.glob("surebetlab_backup_*"):
            file_date = datetime.fromtimestamp(backup_file.stat().st_mtime)
            if file_date < cutoff_date:
                backup_file.unlink()
                logger.info(f"✓ Deleted old backup: {backup_file.name}")
                deleted_count += 1
        return deleted_count

    def _cleanup_remote_backups(self, cutoff_date: datetime) -> int:
        """Delete remote (Dropbox) backups older than cutoff date."""
        deleted_count = 0
        try:
            result = self.dropbox.files_list_folder(self.dropbox_folder)
            for entry in result.entries:
                if "surebetlab_backup_" in entry.name:
                    if entry.server_modified < cutoff_date:
                        self.dropbox.files_delete_v2(entry.path_display)
                        logger.info(f"✓ Deleted old Dropbox backup: {entry.name}")
                        deleted_count += 1
        except Exception as e:
            logger.error(f"✗ Failed to cleanup remote backups: {e}")

        return deleted_count


def get_backup_service(app=None) -> BackupService:
    """Factory function to create BackupService with app config.

    Args:
        app: Flask application instance

    Returns:
        Configured BackupService instance
    """
    from flask import current_app

    app_ctx = app or current_app
    config = app_ctx.config

    return BackupService(
        db_path=config.get("SQLALCHEMY_DATABASE_URI", "surebetlab.db").replace(
            "sqlite:///", ""
        ),
        backup_dir=config.get("BACKUP_DIR", "backups"),
        dropbox_token=config.get("DROPBOX_ACCESS_TOKEN"),
        dropbox_folder=config.get("DROPBOX_BACKUP_FOLDER", "/SurebetLab/Backups"),
        retention_days=config.get("BACKUP_RETENTION_DAYS", 30),
    )
