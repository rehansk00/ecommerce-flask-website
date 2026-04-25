"""
E-Commerce Flask Application Factory
Initializes the app with all blueprints, extensions, and configurations.
"""

import os
from flask import Flask, session, g
from dotenv import load_dotenv

load_dotenv()


def create_app():
    app = Flask(__name__,
                template_folder='../templates',
                static_folder='../static')

    # --- Configuration ---
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['DATABASE'] = os.getenv('DATABASE_PATH', 'database/ecommerce.db')
    app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads')
    app.config['MAX_CONTENT_LENGTH'] = int(os.getenv('MAX_CONTENT_LENGTH', 16777216))
    app.config['WTF_CSRF_ENABLED'] = True
    app.config['CURRENCY_SYMBOL'] = '₹'
    app.config['FREE_DELIVERY_MIN'] = 500
    app.config['SHIPPING_FEE'] = 50

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # --- Register Blueprints ---
    from app.auth.routes import auth_bp
    from app.shop.routes import shop_bp
    from app.admin.routes import admin_bp
    from app.api.routes import api_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(shop_bp, url_prefix='/')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(api_bp, url_prefix='/api')

    # --- Serve uploaded product images ---
    from flask import send_from_directory, abort
    @app.route('/uploads/<path:filename>')
    def serve_upload(filename):
        """Serve images from uploads folder, with fallback to static products folder"""
        if not filename or '..' in filename:
            abort(404)
        
        # Security: only use basename
        safe_filename = os.path.basename(filename)
        
        # Try uploads folder first
        uploads = app.config['UPLOAD_FOLDER']
        upload_path = os.path.join(uploads, safe_filename)
        if os.path.exists(upload_path) and os.path.isfile(upload_path):
            return send_from_directory(uploads, safe_filename)
        
        # Fallback to static products folder
        static_products = os.path.join(app.static_folder, 'images', 'products')
        static_path = os.path.join(static_products, safe_filename)
        if os.path.exists(static_path) and os.path.isfile(static_path):
            return send_from_directory(static_products, safe_filename)
        
        # If not found, try using default.jpg
        default_path = os.path.join(uploads, 'default.jpg')
        if os.path.exists(default_path) and os.path.isfile(default_path):
            return send_from_directory(uploads, 'default.jpg')
        
        # Last resort: serve placeholder from static
        return send_from_directory(static_products, 'placeholder.jpg')

    # --- Context Processor: inject user, cart count, and product_image_url ---
    @app.context_processor
    def inject_globals():
        from database.models import get_db
        user = None
        cart_count = 0
        if 'user_id' in session:
            db = get_db()
            try:
                user = db.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
                cart_count = db.execute(
                    "SELECT COALESCE(SUM(quantity), 0) FROM cart WHERE user_id = ?",
                    (session['user_id'],)
                ).fetchone()[0]
            finally:
                db.close()
        # Product image URL: try uploads first, then fallback to static
        def product_image_url(filename):
            from flask import url_for
            import os
            # Always try to serve from uploads route first
            if filename:
                safe_filename = os.path.basename(filename)
                # Return uploads URL - serve_upload route will handle fallbacks
                return url_for('serve_upload', filename=safe_filename)
            # fallback to placeholder
            return url_for('static', filename='images/products/placeholder.jpg')
        return dict(
            current_user=user,
            cart_count=cart_count,
            product_image_url=product_image_url,
            currency_symbol='₹',
            free_delivery_min=app.config.get('FREE_DELIVERY_MIN', 500),
            shipping_fee=app.config.get('SHIPPING_FEE', 50),
        )

    # --- Error Handlers ---
    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        from flask import render_template
        return render_template('500.html'), 500

    return app
