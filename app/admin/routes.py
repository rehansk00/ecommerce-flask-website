"""
Admin Blueprint - Dashboard, Product CRUD, Order & User Management
"""

import os
import re
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from werkzeug.utils import secure_filename
from database.models import get_db
from functools import wraps

admin_bp = Blueprint('admin', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def slugify(text):
    """Generate URL-friendly slug from name."""
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[-\s]+', '-', text).strip('-')
    return text or 'category'


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or not session.get('is_admin'):
            flash('Admin access required.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


# ─── Bulk Delete Products ───────────────────────────────────────────────────

@admin_bp.route('/products/delete_all', methods=['POST'])
@admin_required
def delete_all_products():
    """Delete all products from database and remove their image files."""
    db = get_db()
    try:
        # Get all products before deletion to remove their image files
        products = db.execute("SELECT image FROM products").fetchall()
        uploads = current_app.config['UPLOAD_FOLDER']
        
        # Delete image files from filesystem
        for product in products:
            if product['image'] and product['image'] != 'default.jpg':
                image_path = os.path.join(uploads, product['image'])
                if os.path.exists(image_path):
                    try:
                        os.remove(image_path)
                    except OSError as e:
                        print(f"Warning: Could not delete {product['image']}: {e}")
        
        # Delete dependent rows in order_items and cart first (from database)
        db.execute("DELETE FROM order_items")
        db.execute("DELETE FROM cart")
        # Delete all products from database
        db.execute("DELETE FROM products")
        db.commit()
        db.close()
        flash('All products and their images deleted from database and file system!', 'success')
    except Exception as e:
        db.close()
        flash(f'Error deleting products: {str(e)}', 'error')
    return redirect(url_for('admin.products'))


# ─── Dashboard ────────────────────────────────────────────────────────────────

@admin_bp.route('/')
@admin_required
def dashboard():
    db = get_db()
    stats = {
        'total_users': db.execute("SELECT COUNT(*) FROM users WHERE is_admin = 0").fetchone()[0],
        'total_products': db.execute("SELECT COUNT(*) FROM products").fetchone()[0],
        'total_orders': db.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        'total_revenue': db.execute("SELECT COALESCE(SUM(total), 0) FROM orders WHERE status != 'cancelled'").fetchone()[0],
    }
    recent_orders = db.execute("""
        SELECT o.*, u.name as user_name, u.email
        FROM orders o JOIN users u ON o.user_id = u.id
        ORDER BY o.created_at DESC LIMIT 5
    """).fetchall()
    low_stock = db.execute("SELECT * FROM products WHERE stock < 10 ORDER BY stock ASC LIMIT 5").fetchall()
    total_categories = db.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    db.close()
    return render_template('admin/dashboard.html', stats=stats, recent_orders=recent_orders, low_stock=low_stock, total_categories=total_categories)


# ─── Products ─────────────────────────────────────────────────────────────────

@admin_bp.route('/products')
@admin_required
def products():
    db = get_db()
    items = db.execute("""
        SELECT p.*, c.name as category_name
        FROM products p LEFT JOIN categories c ON p.category_id = c.id
        ORDER BY p.created_at DESC
    """).fetchall()
    db.close()
    return render_template('admin/products.html', products=items)


@admin_bp.route('/products/add', methods=['GET', 'POST'])
@admin_required
def add_product():
    db = get_db()
    categories = db.execute("SELECT * FROM categories").fetchall()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        price = request.form.get('price', type=float)
        stock = request.form.get('stock', 0, type=int)
        category_id = request.form.get('category_id', type=int)
        featured = 1 if request.form.get('featured') else 0

        if not name or not price:
            flash('Name and price are required.', 'error')
            db.close()
            return render_template('admin/product_form.html', categories=categories, product=None)

        image_filename = 'default.jpg'
        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            try:
                filename = secure_filename(file.filename)
                # Add timestamp to avoid filename conflicts
                import time
                filename = f"{int(time.time())}_{filename}"
                uploads = current_app.config['UPLOAD_FOLDER']
                file.save(os.path.join(uploads, filename))
                image_filename = filename
            except Exception as e:
                flash(f'Error uploading image: {str(e)}', 'error')
                db.close()
                return render_template('admin/product_form.html', categories=categories, product=None)

        try:
            # INSERT product into database
            db.execute("""
                INSERT INTO products (name, description, price, stock, category_id, image, featured)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (name, description, price, stock, category_id, image_filename, featured))
            # COMMIT the transaction to save to database
            db.commit()
            db.close()
            flash('Product added successfully to database!', 'success')
            return redirect(url_for('admin.products'))
        except Exception as e:
            db.close()
            flash(f'Error adding product to database: {str(e)}', 'error')
            return render_template('admin/product_form.html', categories=categories, product=None)

    db.close()
    return render_template('admin/product_form.html', categories=categories, product=None)


@admin_bp.route('/products/edit/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def edit_product(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    categories = db.execute("SELECT * FROM categories").fetchall()

    if not product:
        flash('Product not found.', 'error')
        return redirect(url_for('admin.products'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        price = request.form.get('price', type=float)
        stock = request.form.get('stock', 0, type=int)
        category_id = request.form.get('category_id', type=int)
        featured = 1 if request.form.get('featured') else 0

        image_filename = product['image']
        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            try:
                filename = secure_filename(file.filename)
                # Add timestamp to avoid filename conflicts
                import time
                filename = f"{int(time.time())}_{filename}"
                uploads = current_app.config['UPLOAD_FOLDER']
                file.save(os.path.join(uploads, filename))
                
                # Delete old image if it's not the default
                if product['image'] and product['image'] != 'default.jpg':
                    old_path = os.path.join(uploads, product['image'])
                    if os.path.exists(old_path):
                        try:
                            os.remove(old_path)
                        except OSError as e:
                            print(f"Warning: Could not delete old image {product['image']}: {e}")
                
                image_filename = filename
            except Exception as e:
                flash(f'Error uploading image: {str(e)}', 'error')
                db.close()
                return render_template('admin/product_form.html', categories=categories, product=product)

        try:
            # UPDATE product in database
            db.execute("""
                UPDATE products SET name=?, description=?, price=?, stock=?, category_id=?, image=?, featured=?
                WHERE id=?
            """, (name, description, price, stock, category_id, image_filename, featured, product_id))
            # COMMIT the transaction to save to database
            db.commit()
            db.close()
            flash('Product updated successfully in database!', 'success')
            return redirect(url_for('admin.products'))
        except Exception as e:
            db.close()
            flash(f'Error updating product in database: {str(e)}', 'error')
            return render_template('admin/product_form.html', categories=categories, product=product)

    db.close()
    return render_template('admin/product_form.html', categories=categories, product=product)


@admin_bp.route('/products/delete/<int:product_id>', methods=['POST'])
@admin_required
def delete_product(product_id):
    """Delete a product from database and remove its image file."""
    db = get_db()
    try:
        # Get product details before deletion
        product = db.execute("SELECT image FROM products WHERE id = ?", (product_id,)).fetchone()
        
        if product:
            # Delete image file from filesystem if it's not the default image
            if product['image'] and product['image'] != 'default.jpg':
                uploads = current_app.config['UPLOAD_FOLDER']
                image_path = os.path.join(uploads, product['image'])
                if os.path.exists(image_path):
                    try:
                        os.remove(image_path)
                    except OSError as e:
                        print(f"Warning: Could not delete image {product['image']}: {e}")
            
            # Delete from database
            db.execute("DELETE FROM products WHERE id = ?", (product_id,))
            db.commit()
            db.close()
            flash('Product and its image deleted from database and file system!', 'success')
        else:
            db.close()
            flash('Product not found.', 'error')
    except Exception as e:
        db.close()
        flash(f'Error deleting product: {str(e)}', 'error')
    return redirect(url_for('admin.products'))


# ─── Categories ───────────────────────────────────────────────────────────────

@admin_bp.route('/categories')
@admin_required
def categories():
    db = get_db()
    all_categories = db.execute("""
        SELECT c.*, COUNT(p.id) as product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id
        GROUP BY c.id
        ORDER BY c.name ASC
    """).fetchall()
    db.close()
    return render_template('admin/categories.html', categories=all_categories)


@admin_bp.route('/categories/add', methods=['GET', 'POST'])
@admin_required
def add_category():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        slug_input = request.form.get('slug', '').strip()
        if not name:
            flash('Category name is required.', 'error')
            return redirect(url_for('admin.add_category'))
        slug = slug_input if slug_input else slugify(name)
        db = get_db()
        try:
            db.execute("INSERT INTO categories (name, slug) VALUES (?, ?)", (name, slug))
            db.commit()
            flash(f'Category "{name}" added successfully!', 'success')
        except Exception as e:
            if 'UNIQUE' in str(e):
                flash('A category with this name or slug already exists.', 'error')
            else:
                flash('Could not add category.', 'error')
        finally:
            db.close()
        return redirect(url_for('admin.categories'))
    return render_template('admin/category_form.html', category=None)


@admin_bp.route('/categories/edit/<int:category_id>', methods=['GET', 'POST'])
@admin_required
def edit_category(category_id):
    db = get_db()
    category = db.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    if not category:
        db.close()
        flash('Category not found.', 'error')
        return redirect(url_for('admin.categories'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        slug_input = request.form.get('slug', '').strip()
        if not name:
            flash('Category name is required.', 'error')
            db.close()
            return render_template('admin/category_form.html', category=category)
        slug = slug_input if slug_input else slugify(name)
        try:
            db.execute("UPDATE categories SET name = ?, slug = ? WHERE id = ?", (name, slug, category_id))
            db.commit()
            flash('Category updated successfully!', 'success')
        except Exception as e:
            if 'UNIQUE' in str(e):
                flash('Another category already has this name or slug.', 'error')
            else:
                flash('Could not update category.', 'error')
        db.close()
        return redirect(url_for('admin.categories'))

    db.close()
    return render_template('admin/category_form.html', category=category)


@admin_bp.route('/categories/delete/<int:category_id>', methods=['POST'])
@admin_required
def delete_category(category_id):
    db = get_db()
    category = db.execute("SELECT * FROM categories WHERE id = ?", (category_id,)).fetchone()
    if not category:
        db.close()
        flash('Category not found.', 'error')
        return redirect(url_for('admin.categories'))
    # Unlink products from this category (set category_id to NULL)
    db.execute("UPDATE products SET category_id = NULL WHERE category_id = ?", (category_id,))
    db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    db.commit()
    db.close()
    flash(f'Category "{category["name"]}" deleted. Its products are now uncategorized.', 'info')
    return redirect(url_for('admin.categories'))


# ─── Orders ───────────────────────────────────────────────────────────────────

@admin_bp.route('/orders')
@admin_required
def orders():
    db = get_db()
    status_filter = request.args.get('status', '').strip()
    query = """
        SELECT o.*, u.name as user_name, u.email, COUNT(oi.id) as item_count
        FROM orders o
        JOIN users u ON o.user_id = u.id
        LEFT JOIN order_items oi ON o.id = oi.order_id
    """
    params = []
    if status_filter:
        query += " WHERE o.status = ?"
        params.append(status_filter)
    query += " GROUP BY o.id ORDER BY o.created_at DESC"
    all_orders = db.execute(query, params).fetchall() if params else db.execute(query).fetchall()
    db.close()
    return render_template('admin/orders.html', orders=all_orders, status_filter=status_filter)


@admin_bp.route('/orders/<int:order_id>')
@admin_required
def order_detail(order_id):
    db = get_db()
    order = db.execute("""
        SELECT o.*, u.name as user_name, u.email
        FROM orders o JOIN users u ON o.user_id = u.id
        WHERE o.id = ?
    """, (order_id,)).fetchone()
    items = db.execute("""
        SELECT oi.*, p.name, p.image
        FROM order_items oi JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = ?
    """, (order_id,)).fetchall()
    db.close()
    return render_template('admin/order_detail.html', order=order, items=items)


@admin_bp.route('/orders/<int:order_id>/status', methods=['POST'])
@admin_required
def update_order_status(order_id):
    status = request.form.get('status')
    valid_statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']
    if status in valid_statuses:
        db = get_db()
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        db.commit()
        db.close()
        flash('Order status updated.', 'success')
    return redirect(url_for('admin.order_detail', order_id=order_id))


# ─── Users ────────────────────────────────────────────────────────────────────

@admin_bp.route('/users')
@admin_required
def users():
    db = get_db()
    all_users = db.execute("""
        SELECT u.*, COUNT(o.id) as order_count
        FROM users u LEFT JOIN orders o ON u.id = o.user_id
        WHERE u.is_admin = 0
        GROUP BY u.id
        ORDER BY u.created_at DESC
    """).fetchall()
    db.close()
    return render_template('admin/users.html', users=all_users)
