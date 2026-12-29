"""
AgriSense - Flask Application
Data-Driven Agricultural Decision Support System
"""
import os
import sys

from flask import Flask

sys.path.insert(0, os.path.dirname(__file__))
import config


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = config.SECRET_KEY
    app.config['DEBUG'] = config.DEBUG
    app.config['MAX_CONTENT_LENGTH'] = config.MAX_IMAGE_SIZE  # 10 MB upload limit
    app.config['UPLOAD_FOLDER'] = config.UPLOAD_DIR

    # Ensure directories exist
    for d in [config.DATA_RAW_DIR, config.DATA_PROCESSED_DIR,
              config.ML_MODELS_DIR, config.PLOTS_DIR,
              config.UPLOAD_DIR, config.WEATHER_CACHE_DIR,
              config.TRANSLATIONS_DIR]:
        os.makedirs(d, exist_ok=True)

    # Initialize database
    from database.database import init_db
    init_db()

    # Register routes
    from routes.main_routes import main_bp
    from routes.api_routes import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix='/api')

    # Add template context
    @app.context_processor
    def inject_globals():
        return {
            'app_name': 'AgriSense',
            'tagline': 'Data-driven decisions for smarter farming'
        }

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
