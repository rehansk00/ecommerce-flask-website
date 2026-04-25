"""
Shop Blueprint - Product listing, detail, cart, checkout, orders
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from database.models import get_db
from functools import wraps

shop_bp = Blueprint('shop', __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue.', 'info')
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated


# ─── Home / Product Listing ───────────────────────────────────────────────────

@shop_bp.route('/')
def index():
    db = get_db()
    featured = db.execute("""
        SELECT p.*, c.name as category_name
        FROM products p LEFT JOIN categories c ON p.category_id = c.id
        WHERE p.featured = 1 AND p.stock > 0
        LIMIT 8
    """).fetchall()
    categories = db.execute("SELECT * FROM categories").fetchall()
    db.close()
    return render_template('shop/index.html', featured=featured, categories=categories)


@shop_bp.route('/products')
def products():
    db = get_db()
    search = request.args.get('q', '').strip()
    category_slug = request.args.get('category', '')
    sort = request.args.get('sort', 'newest')

    query = """
        SELECT p.*, c.name as category_name
        FROM products p LEFT JOIN categories c ON p.category_id = c.id
        WHERE p.stock > 0
    """
    params = []

    if search:
        query += " AND (p.name LIKE ? OR p.description LIKE ?)"
        params += [f'%{search}%', f'%{search}%']

    if category_slug:
        query += " AND c.slug = ?"
        params.append(category_slug)

    order_map = {
        'newest': 'p.created_at DESC',
        'price_asc': 'p.price ASC',
        'price_desc': 'p.price DESC',
        'name': 'p.name ASC',
    }
    query += f" ORDER BY {order_map.get(sort, 'p.created_at DESC')}"

    items = db.execute(query, params).fetchall()
    categories = db.execute("SELECT * FROM categories").fetchall()
    db.close()
    return render_template('shop/products.html', products=items, categories=categories,
                           search=search, selected_category=category_slug, sort=sort)


@shop_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    db = get_db()
    product = db.execute("""
        SELECT p.*, c.name as category_name
        FROM products p LEFT JOIN categories c ON p.category_id = c.id
        WHERE p.id = ?
    """, (product_id,)).fetchone()

    if not product:
        flash('Product not found.', 'error')
        return redirect(url_for('shop.products'))

    related = db.execute("""
        SELECT * FROM products
        WHERE category_id = ? AND id != ? AND stock > 0
        LIMIT 4
    """, (product['category_id'], product_id)).fetchall()
    db.close()
    return render_template('shop/product_detail.html', product=product, related=related)


# ─── Buy Now (add to cart & go to checkout) ───────────────────────────────────

@shop_bp.route('/product/<int:product_id>/buy-now', methods=['POST'])
@login_required
def buy_now(product_id):
    quantity = request.form.get('quantity', 1, type=int)
    if quantity < 1:
        quantity = 1
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ? AND stock > 0", (product_id,)).fetchone()
    if not product:
        flash('Product not available.', 'error')
        db.close()
        return redirect(url_for('shop.products'))
    # Add or update cart
    existing = db.execute("SELECT * FROM cart WHERE user_id = ? AND product_id = ?",
                          (session['user_id'], product_id)).fetchone()
    qty = min(quantity, product['stock'])
    if existing:
        new_qty = min(existing['quantity'] + qty, product['stock'])
        db.execute("UPDATE cart SET quantity = ? WHERE id = ?", (new_qty, existing['id']))
    else:
        db.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)",
                   (session['user_id'], product_id, qty))
    db.commit()
    db.close()
    return redirect(url_for('shop.checkout'))


# ─── Cart ─────────────────────────────────────────────────────────────────────

@shop_bp.route('/cart')
@login_required
def cart():
    db = get_db()
    items = db.execute("""
        SELECT c.id, c.quantity, p.id as product_id, p.name, p.price, p.image, p.stock
        FROM cart c JOIN products p ON c.product_id = p.id
        WHERE c.user_id = ?
    """, (session['user_id'],)).fetchall()

    total = sum(i['price'] * i['quantity'] for i in items)
    db.close()
    return render_template('shop/cart.html', cart_items=items, total=total)


@shop_bp.route('/cart/add', methods=['POST'])
@login_required
def add_to_cart():
    product_id = request.form.get('product_id', type=int)
    quantity = request.form.get('quantity', 1, type=int)

    if not product_id or quantity < 1:
        flash('Invalid request.', 'error')
        return redirect(request.referrer or url_for('shop.products'))

    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ? AND stock > 0", (product_id,)).fetchone()
    if not product:
        flash('Product not available.', 'error')
        db.close()
        return redirect(request.referrer or url_for('shop.products'))

    existing = db.execute("SELECT * FROM cart WHERE user_id = ? AND product_id = ?",
                          (session['user_id'], product_id)).fetchone()

    if existing:
        new_qty = min(existing['quantity'] + quantity, product['stock'])
        db.execute("UPDATE cart SET quantity = ? WHERE id = ?", (new_qty, existing['id']))
    else:
        qty = min(quantity, product['stock'])
        db.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)",
                   (session['user_id'], product_id, qty))

    db.commit()
    db.close()
    flash(f'"{product["name"]}" added to cart!', 'success')
    return redirect(request.referrer or url_for('shop.cart'))


@shop_bp.route('/cart/update', methods=['POST'])
@login_required
def update_cart():
    cart_id = request.form.get('cart_id', type=int)
    quantity = request.form.get('quantity', type=int)

    db = get_db()
    if quantity and quantity > 0:
        db.execute("UPDATE cart SET quantity = ? WHERE id = ? AND user_id = ?",
                   (quantity, cart_id, session['user_id']))
    else:
        db.execute("DELETE FROM cart WHERE id = ? AND user_id = ?", (cart_id, session['user_id']))
    db.commit()
    db.close()
    return redirect(url_for('shop.cart'))


@shop_bp.route('/cart/remove/<int:cart_id>', methods=['POST'])
@login_required
def remove_from_cart(cart_id):
    db = get_db()
    db.execute("DELETE FROM cart WHERE id = ? AND user_id = ?", (cart_id, session['user_id']))
    db.commit()
    db.close()
    flash('Item removed from cart.', 'info')
    return redirect(url_for('shop.cart'))


# ─── Checkout & Orders ────────────────────────────────────────────────────────

@shop_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    from flask import current_app
    db = get_db()
    cart_items = db.execute("""
        SELECT c.id, c.quantity, p.id as product_id, p.name, p.price, p.image, p.stock
        FROM cart c JOIN products p ON c.product_id = p.id
        WHERE c.user_id = ?
    """, (session['user_id'],)).fetchall()

    if not cart_items:
        flash('Your cart is empty.', 'info')
        return redirect(url_for('shop.cart'))

    subtotal = sum(i['price'] * i['quantity'] for i in cart_items)
    free_min = current_app.config.get('FREE_DELIVERY_MIN', 500)
    shipping_fee = current_app.config.get('SHIPPING_FEE', 50)
    total = subtotal if subtotal >= free_min else subtotal + shipping_fee

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        address = request.form.get('address', '').strip()
        city = request.form.get('city', '').strip()
        zipcode = request.form.get('zip', '').strip()
        payment = request.form.get('payment', 'cod')

        if not all([name, address, city, zipcode]):
            flash('Please fill in all delivery address fields.', 'error')
            return render_template('shop/checkout.html', cart_items=cart_items, total=subtotal)

        # Create order (total includes shipping when applicable)
        cursor = db.execute("""
            INSERT INTO orders (user_id, total, shipping_name, shipping_address, shipping_city, shipping_zip, payment_method)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (session['user_id'], total, name, address, city, zipcode, payment))
        order_id = cursor.lastrowid

        # Create order items & update stock
        for item in cart_items:
            db.execute("INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
                       (order_id, item['product_id'], item['quantity'], item['price']))
            db.execute("UPDATE products SET stock = stock - ? WHERE id = ?",
                       (item['quantity'], item['product_id']))

        # Clear cart
        db.execute("DELETE FROM cart WHERE user_id = ?", (session['user_id'],))
        db.commit()
        db.close()
        flash(f'Order #{order_id} placed successfully! Thank you for your purchase.', 'success')
        return redirect(url_for('shop.order_success', order_id=order_id))

    db.close()
    return render_template('shop/checkout.html', cart_items=cart_items, total=subtotal)


@shop_bp.route('/order/success/<int:order_id>')
@login_required
def order_success(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ? AND user_id = ?",
                       (order_id, session['user_id'])).fetchone()
    db.close()
    if not order:
        return redirect(url_for('shop.index'))
    return render_template('shop/order_success.html', order=order)


@shop_bp.route('/return-refund-policy')
def return_refund_policy():
    return render_template('shop/return_refund_policy.html')


@shop_bp.route('/order/<int:order_id>/request-return', methods=['GET', 'POST'])
@login_required
def request_return(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ? AND user_id = ?",
                      (order_id, session['user_id'])).fetchone()
    if not order:
        db.close()
        flash('Order not found.', 'error')
        return redirect(url_for('shop.orders'))
    if request.method == 'POST':
        reason = request.form.get('reason', '').strip()
        req_type = request.form.get('type', 'return')
        if req_type not in ('return', 'refund'):
            req_type = 'return'
        db.execute("""
            INSERT INTO return_requests (order_id, user_id, reason, type)
            VALUES (?, ?, ?, ?)
        """, (order_id, session['user_id'], reason, req_type))
        db.commit()
        db.close()
        flash('Your return/refund request has been submitted. We will contact you shortly.', 'success')
        return redirect(url_for('shop.order_detail', order_id=order_id))
    db.close()
    return render_template('shop/request_return.html', order=order)


@shop_bp.route('/orders')
@login_required
def orders():
    db = get_db()
    user_orders = db.execute("""
        SELECT o.*, COUNT(oi.id) as item_count
        FROM orders o LEFT JOIN order_items oi ON o.id = oi.order_id
        WHERE o.user_id = ?
        GROUP BY o.id
        ORDER BY o.created_at DESC
    """, (session['user_id'],)).fetchall()
    db.close()
    return render_template('shop/orders.html', orders=user_orders)


@shop_bp.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ? AND user_id = ?",
                       (order_id, session['user_id'])).fetchone()
    if not order:
        flash('Order not found.', 'error')
        return redirect(url_for('shop.orders'))

    items = db.execute("""
        SELECT oi.*, p.name, p.image
        FROM order_items oi JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = ?
    """, (order_id,)).fetchall()
    db.close()
    return render_template('shop/order_detail.html', order=order, items=items)
