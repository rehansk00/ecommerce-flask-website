"""
REST API Blueprint - JSON endpoints for cart operations and product search
"""

from flask import Blueprint, jsonify, request, session
from database.models import get_db
from functools import wraps

api_bp = Blueprint('api', __name__)


def api_login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated


@api_bp.route('/products', methods=['GET'])
def api_products():
    """Search/filter products via JSON."""
    db = get_db()
    q = request.args.get('q', '')
    category = request.args.get('category', '')
    limit = min(request.args.get('limit', 20, type=int), 100)

    query = "SELECT p.*, c.name as category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.stock > 0"
    params = []
    if q:
        query += " AND (p.name LIKE ? OR p.description LIKE ?)"
        params += [f'%{q}%', f'%{q}%']
    if category:
        query += " AND c.slug = ?"
        params.append(category)
    query += f" LIMIT {limit}"

    products = [dict(row) for row in db.execute(query, params).fetchall()]
    db.close()
    return jsonify({'products': products, 'count': len(products)})


@api_bp.route('/products/<int:product_id>', methods=['GET'])
def api_product(product_id):
    db = get_db()
    product = db.execute("""
        SELECT p.*, c.name as category_name
        FROM products p LEFT JOIN categories c ON p.category_id = c.id
        WHERE p.id = ?
    """, (product_id,)).fetchone()
    db.close()
    if not product:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(dict(product))


@api_bp.route('/cart', methods=['GET'])
@api_login_required
def api_cart():
    db = get_db()
    items = db.execute("""
        SELECT c.id, c.quantity, p.id as product_id, p.name, p.price, p.image
        FROM cart c JOIN products p ON c.product_id = p.id
        WHERE c.user_id = ?
    """, (session['user_id'],)).fetchall()
    cart = [dict(i) for i in items]
    total = sum(i['price'] * i['quantity'] for i in cart)
    db.close()
    return jsonify({'cart': cart, 'total': round(total, 2), 'count': len(cart)})


@api_bp.route('/cart/add', methods=['POST'])
@api_login_required
def api_add_to_cart():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'Invalid or missing JSON'}), 400
    product_id = data.get('product_id')
    quantity = data.get('quantity', 1)
    if product_id is None:
        return jsonify({'error': 'product_id required'}), 400

    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ? AND stock > 0", (product_id,)).fetchone()
    if not product:
        db.close()
        return jsonify({'error': 'Product not available'}), 400

    existing = db.execute("SELECT * FROM cart WHERE user_id = ? AND product_id = ?",
                          (session['user_id'], product_id)).fetchone()
    if existing:
        new_qty = min(existing['quantity'] + quantity, product['stock'])
        db.execute("UPDATE cart SET quantity = ? WHERE id = ?", (new_qty, existing['id']))
    else:
        db.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)",
                   (session['user_id'], product_id, min(quantity, product['stock'])))

    db.commit()

    count = db.execute("SELECT COALESCE(SUM(quantity), 0) FROM cart WHERE user_id = ?",
                       (session['user_id'],)).fetchone()[0]
    db.close()
    return jsonify({'success': True, 'cart_count': count})


@api_bp.route('/cart/remove/<int:cart_id>', methods=['DELETE'])
@api_login_required
def api_remove_from_cart(cart_id):
    db = get_db()
    db.execute("DELETE FROM cart WHERE id = ? AND user_id = ?", (cart_id, session['user_id']))
    db.commit()
    db.close()
    return jsonify({'success': True})


@api_bp.route('/categories', methods=['GET'])
def api_categories():
    db = get_db()
    categories = [dict(c) for c in db.execute("SELECT * FROM categories").fetchall()]
    db.close()
    return jsonify({'categories': categories})


@api_bp.route('/dashboard/stats', methods=['GET'])
def api_stats():
    if not session.get('is_admin'):
        return jsonify({'error': 'Forbidden'}), 403
    db = get_db()
    stats = {
        'users': db.execute("SELECT COUNT(*) FROM users WHERE is_admin=0").fetchone()[0],
        'products': db.execute("SELECT COUNT(*) FROM products").fetchone()[0],
        'orders': db.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        'revenue': db.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE status!='cancelled'").fetchone()[0],
    }
    db.close()
    return jsonify(stats)
