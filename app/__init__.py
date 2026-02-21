"""Flask application factory."""
import os
import time
import uuid
from flask import Flask, request, g
from flask_sqlalchemy import SQLAlchemy
from flask.cli import with_appcontext
import click
from app.utils.logging import configure_structlog, get_logger, bind_context, clear_context

# Initialize extensions
db = SQLAlchemy()
logger = None  # Will be initialized in create_app


def create_app(config_name: str = None) -> Flask:
    """Create and configure the Flask application.
    
    Args:
        config_name: Configuration name ('development', 'production', 'testing').
                    If None, uses FLASK_ENV or defaults to 'development'.
    
    Returns:
        Configured Flask application instance.
    """
    from app.config import config
    
    # Determine config name
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")
    
    # Create app
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    
    # Configure structured logging
    global logger
    json_output = config_name != "development"
    logger = configure_structlog(
        log_level=app.config.get("LOG_LEVEL", "INFO"),
        json_output=json_output
    )
    logger.info("app_initialized", config=config_name, json_output=json_output)
    
    # Register blueprints
    _register_blueprints(app)
    
    # Register CLI commands
    _register_cli_commands(app)
    _register_cli_backup_commands(app)
    
    # Register error handlers
    _register_error_handlers(app)
    
    # Register request/response hooks
    _register_request_hooks(app)
    
    # Register static file serving
    _register_static_routes(app)
    
    # Enable CORS for API
    _enable_cors(app)
    
    return app


def _enable_cors(app: Flask) -> None:
    """Enable CORS for API endpoints."""
    @app.after_request
    def add_cors_headers(response):
        """Add CORS headers to all responses."""
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-Request-ID'
        response.headers['Access-Control-Max-Age'] = '3600'
        
        if request.method == 'OPTIONS':
            response.status_code = 200
        
        return response


def _register_blueprints(app: Flask) -> None:
    """Register application blueprints."""
    from app.routes import users_bp, bets_bp, statistics_bp, models_bp
    from app.auth.routes import auth_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(bets_bp)
    app.register_blueprint(statistics_bp)
    app.register_blueprint(models_bp)


def _register_cli_commands(app: Flask) -> None:
    """Register Flask CLI commands."""
    import click
    
    @app.cli.command()
    def init_db():
        """Initialize the database."""
        with app.app_context():
            db.create_all()
            click.echo("Database initialized successfully.")
    
    @app.cli.command()
    def drop_db():
        """Drop all database tables (for development only)."""
        if not app.config.get("DEBUG"):
            click.echo("Error: Can only drop database in development mode.")
            return
        
        with app.app_context():
            db.drop_all()
            click.echo("Database dropped successfully.")
    
    @app.cli.command()
    def seed_db():
        """Seed the database with test data."""
        with app.app_context():
            click.echo("Database seeding not yet implemented.")


def _register_error_handlers(app: Flask) -> None:
    """Register error handlers for common HTTP errors."""
    from app.errors import APIError
    from app.api_utils import handle_api_error, error_response
    
    @app.errorhandler(APIError)
    def handle_api_error_handler(error):
        """Handle custom API errors."""
        return handle_api_error(error)
    
    @app.errorhandler(404)
    def not_found(error):
        return error_response(
            "NOT_FOUND",
            "Resource not found",
            http_code=404
        )
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return error_response(
            "INTERNAL_SERVER_ERROR",
            "Internal server error",
            http_code=500
        )


def _register_request_hooks(app: Flask) -> None:
    """Register before/after request hooks for structured logging."""
    
    @app.before_request
    def before_request():
        """Execute before each request - setup logging context."""
        # Generate unique request ID if not provided
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        g.request_id = request_id
        g.start_time = time.time()
        
        # Extract user ID from JWT if authenticated
        user_id = None
        if hasattr(g, 'user_id'):
            user_id = g.user_id
        
        # Bind request context to all logs
        bind_context(
            request_id=request_id,
            method=request.method,
            path=request.path,
            remote_addr=request.remote_addr,
            user_agent=request.headers.get("User-Agent", "unknown"),
            user_id=user_id
        )
        
        logger.info(
            "request_started",
            endpoint=request.endpoint or "unknown"
        )
    
    @app.after_request
    def after_request(response):
        """Execute after each request - log response."""
        # Calculate request duration
        duration_ms = (time.time() - g.get('start_time', time.time())) * 1000
        
        logger.info(
            "request_completed",
            status_code=response.status_code,
            duration_ms=round(duration_ms, 2),
            content_type=response.content_type
        )
        
        # Clear context for next request
        clear_context()
        
        return response
    
    @app.errorhandler(Exception)
    def log_exception(error):
        """Log unhandled exceptions."""
        logger.error(
            "unhandled_exception",
            error_type=type(error).__name__,
            error_message=str(error),
            exc_info=True
        )
        raise


def _register_static_routes(app: Flask) -> None:
    """Register routes for serving static files and SPA."""
    from flask import send_file, send_from_directory
    
    @app.route('/')
    def index():
        """Serve the main SPA index.html"""
        public_dir = os.path.join(os.path.dirname(__file__), '../public')
        return send_file(os.path.join(public_dir, 'index.html'))
    
    @app.route('/css/<path:filename>')
    def serve_css(filename):
        """Serve CSS files"""
        public_dir = os.path.join(os.path.dirname(__file__), '../public')
        return send_from_directory(os.path.join(public_dir, 'css'), filename)
    
    @app.route('/js/<path:filename>')
    def serve_js(filename):
        """Serve JavaScript files"""
        public_dir = os.path.join(os.path.dirname(__file__), '../public')
        return send_from_directory(os.path.join(public_dir, 'js'), filename)


def _register_cli_backup_commands(app: Flask) -> None:
    """Register CLI commands for backup management."""
    from app.services.backup_service import BackupService
    
    @app.cli.command("backup-create")
    @click.option("-c", "--compress", is_flag=True, help="Compress backup with gzip")
    @with_appcontext
    def create_backup(compress):
        """Create a backup of the database."""
        from app.services.backup_service import get_backup_service
        
        try:
            service = get_backup_service()
            metadata = service.create_backup(compress=compress)
            click.echo(f"✓ Backup created successfully:")
            click.echo(f"  Filename: {metadata['filename']}")
            click.echo(f"  Size: {metadata['size']:,} bytes")
            click.echo(f"  Path: {metadata['path']}")
            click.echo(f"  Checksum: {metadata['checksum']}")
        except Exception as e:
            click.echo(f"✗ Backup creation failed: {e}", err=True)
            raise click.Abort()
    
    @app.cli.command("backup-list")
    @with_appcontext
    def list_backups():
        """List all local backups."""
        from app.services.backup_service import get_backup_service
        
        try:
            service = get_backup_service()
            backups = service.list_local_backups()
            
            if not backups:
                click.echo("No backups found.")
                return
            
            click.echo(f"Found {len(backups)} backup(s):")
            click.echo()
            for backup in backups:
                click.echo(f"  {backup['filename']}")
                click.echo(f"    Size: {backup['size']:,} bytes")
                click.echo(f"    Created: {backup['created']}")
                click.echo()
        except Exception as e:
            click.echo(f"✗ Failed to list backups: {e}", err=True)
            raise click.Abort()
    
    @app.cli.command("backup-verify")
    @click.argument("backup_path")
    @with_appcontext
    def verify_backup(backup_path):
        """Verify backup integrity."""
        from app.services.backup_service import get_backup_service
        
        try:
            service = get_backup_service()
            is_valid = service.verify_backup_integrity(backup_path)
            
            if is_valid:
                click.echo(f"✓ Backup integrity verified: {backup_path}")
            else:
                click.echo(f"✗ Backup is corrupted: {backup_path}", err=True)
                raise click.Abort()
        except Exception as e:
            click.echo(f"✗ Verification failed: {e}", err=True)
            raise click.Abort()
    
    @app.cli.command("backup-cleanup")
    @click.option(
        "--local/--no-local",
        default=True,
        help="Clean local backups"
    )
    @click.option(
        "--remote/--no-remote",
        default=False,
        help="Clean remote (Dropbox) backups"
    )
    @with_appcontext
    def cleanup_backups(local, remote):
        """Remove backups older than retention period."""
        from app.services.backup_service import get_backup_service
        
        try:
            service = get_backup_service()
            deleted = service.cleanup_old_backups(local=local, remote=remote)
            click.echo(f"✓ Cleanup complete: {deleted} old backup(s) deleted")
        except Exception as e:
            click.echo(f"✗ Cleanup failed: {e}", err=True)
            raise click.Abort()
