import os
import uuid
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token, get_jwt_identity, jwt_required
)
import stripe

from config import Config
from models import db, User, Product, Cart, CartItem, Order, OrderItem
from tasks import make_celery, send_order_confirmation_email

app = Flask(__name__, static_folder=None)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
jwt = JWTManager(app)
CORS(app, supports_credentials=True)
celery = make_celery(app)

stripe.api_key = app.config['STRIPE_SECRET_KEY']

# Global JSON Error Handlers
@app.errorhandler(400)
def bad_request(e):
    return jsonify({'error': 'Bad Request', 'message': str(e.description if hasattr(e, 'description') else e)}), 400

@app.errorhandler(401)
def unauthorized(e):
    return jsonify({'error': 'Unauthorized', 'message': str(e.description if hasattr(e, 'description') else e)}), 401

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Not Found', 'message': str(e.description if hasattr(e, 'description') else 'Resource not found')}), 404

@app.errorhandler(422)
def unprocessable_entity(e):
    return jsonify({'error': 'Unprocessable Entity', 'message': str(e.description if hasattr(e, 'description') else e)}), 422

@app.errorhandler(500)
def internal_server_error(e):
    return jsonify({'error': 'Internal Server Error', 'message': 'An unexpected error occurred on the server.'}), 500

@jwt.unauthorized_loader
def custom_unauthorized_response(err_str):
    return jsonify({'error': 'Unauthorized', 'message': err_str}), 401

@jwt.invalid_token_loader
def custom_invalid_token_response(err_str):
    return jsonify({'error': 'Invalid Token', 'message': err_str}), 401

@jwt.expired_token_loader
def custom_expired_token_response(jwt_header, jwt_payload):
    return jsonify({'error': 'Token Expired', 'message': 'The token has expired. Please log in again.'}), 401


# Helper: Get active cart for current user or guest
def get_or_create_cart():
    user_id = None
    try:
        identity = get_jwt_identity()
        if identity:
            user_id = int(identity)
    except Exception:
        pass

    if user_id:
        user = db.session.get(User, user_id)
        if user:
            cart = Cart.query.filter_by(user_id=user.id).first()
            if not cart:
                cart = Cart(user_id=user.id)
                db.session.add(cart)
                db.session.commit()
            return cart

    # Fallback to guest cart_id from header or cookie or query param
    cart_id = request.headers.get('X-Cart-ID') or request.cookies.get('verve_cart_id')
    cart = None
    if cart_id:
        cart = db.session.get(Cart, cart_id)
    
    if not cart:
        cart_id = str(uuid.uuid4())
        cart = Cart(id=cart_id, user_id=None)
        db.session.add(cart)
        db.session.commit()

    return cart

def merge_carts(guest_cart_id, user_id):
    if not guest_cart_id:
        return
    guest_cart = db.session.get(Cart, guest_cart_id)
    if not guest_cart or guest_cart.user_id == user_id:
        return

    user_cart = Cart.query.filter_by(user_id=user_id).first()
    if not user_cart:
        user_cart = Cart(user_id=user_id)
        db.session.add(user_cart)
        db.session.commit()

    for g_item in guest_cart.items:
        existing = CartItem.query.filter_by(
            cart_id=user_cart.id,
            product_id=g_item.product_id,
            color=g_item.color or ''
        ).first()

        if existing:
            existing.qty += g_item.qty
        else:
            new_item = CartItem(
                cart_id=user_cart.id,
                product_id=g_item.product_id,
                qty=g_item.qty,
                color=g_item.color or ''
            )
            db.session.add(new_item)

    db.session.delete(guest_cart)
    db.session.commit()


# Serve static HTML/CSS/JS files for easy local dev
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    full_path = os.path.join(app.root_path, filename)
    if os.path.isfile(full_path):
        return send_from_directory(app.root_path, filename)
    return jsonify({'error': 'Not Found', 'message': f'Resource /{filename} not found'}), 404


# -------------------------------------------------------------
# 1. PRODUCTS ENDPOINTS
# -------------------------------------------------------------
@app.route('/api/products', methods=['GET'])
def get_products():
    category = request.args.get('category')
    max_price = request.args.get('maxPrice', type=float)
    sort = request.args.get('sort')
    min_rating = request.args.get('minRating', type=float, default=0.0)

    query = Product.query

    if category and category != 'all':
        query = query.filter(Product.category == category)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
    if min_rating > 0:
        query = query.filter(Product.rating >= min_rating)

    products = query.all()

    if sort == 'price-asc':
        products.sort(key=lambda x: x.price)
    elif sort == 'price-desc':
        products.sort(key=lambda x: x.price, reverse=True)
    elif sort == 'rating':
        products.sort(key=lambda x: x.rating, reverse=True)

    return jsonify([p.to_dict() for p in products]), 200

@app.route('/api/products/<product_id>', methods=['GET'])
def get_product(product_id):
    p = db.session.get(Product, product_id)
    if not p:
        return jsonify({'error': 'Not Found', 'message': f'Product with id {product_id} not found'}), 404
    return jsonify(p.to_dict()), 200


# -------------------------------------------------------------
# 2. AUTH ENDPOINTS (JWT)
# -------------------------------------------------------------
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not name or not email or not password:
        return jsonify({'error': 'Bad Request', 'message': 'Name, email, and password are required'}), 400

    if len(password) < 6:
        return jsonify({'error': 'Bad Request', 'message': 'Password must be at least 6 characters long'}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Conflict', 'message': 'Email address is already registered'}), 400

    user = User(name=name, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    # Merge guest cart if guest cart ID header provided
    guest_cart_id = request.headers.get('X-Cart-ID') or data.get('cart_id')
    if guest_cart_id:
        merge_carts(guest_cart_id, user.id)

    access_token = create_access_token(identity=str(user.id))
    return jsonify({
        'token': access_token,
        'user': user.to_dict()
    }), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({'error': 'Bad Request', 'message': 'Email and password are required'}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Unauthorized', 'message': 'Invalid email or password'}), 401

    # Merge guest cart if guest cart ID header provided
    guest_cart_id = request.headers.get('X-Cart-ID') or data.get('cart_id')
    if guest_cart_id:
        merge_carts(guest_cart_id, user.id)

    access_token = create_access_token(identity=str(user.id))
    return jsonify({
        'token': access_token,
        'user': user.to_dict()
    }), 200

@app.route('/api/auth/me', methods=['GET'])
@jwt_required(optional=True)
def get_me():
    identity = get_jwt_identity()
    if not identity:
        return jsonify({'user': None}), 200
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({'user': None}), 200
    return jsonify({'user': user.to_dict()}), 200


# -------------------------------------------------------------
# 3. CART ENDPOINTS
# -------------------------------------------------------------
@app.route('/api/cart', methods=['GET'])
@jwt_required(optional=True)
def get_cart():
    cart = get_or_create_cart()
    res = jsonify(cart.totals())
    res.set_cookie('verve_cart_id', cart.id, max_age=30*24*3600, httponly=False)
    return res, 200

@app.route('/api/cart/add', methods=['POST'])
@jwt_required(optional=True)
def add_to_cart():
    data = request.get_json() or {}
    product_id = data.get('id') or data.get('product_id')
    qty = int(data.get('qty', 1))
    color = data.get('color', '').strip()

    if not product_id:
        return jsonify({'error': 'Bad Request', 'message': 'Product id is required'}), 400

    product = db.session.get(Product, product_id)
    if not product:
        return jsonify({'error': 'Not Found', 'message': f'Product {product_id} not found'}), 404

    cart = get_or_create_cart()
    existing_item = CartItem.query.filter_by(
        cart_id=cart.id,
        product_id=product_id,
        color=color
    ).first()

    if existing_item:
        existing_item.qty += qty
    else:
        new_item = CartItem(cart_id=cart.id, product_id=product_id, qty=qty, color=color)
        db.session.add(new_item)

    db.session.commit()
    res = jsonify(cart.totals())
    res.set_cookie('verve_cart_id', cart.id, max_age=30*24*3600, httponly=False)
    return res, 200

@app.route('/api/cart/item', methods=['PATCH'])
@jwt_required(optional=True)
def update_cart_item():
    data = request.get_json() or {}
    product_id = data.get('id') or data.get('product_id')
    color = data.get('color', '').strip()
    qty = int(data.get('qty', 1))

    if not product_id:
        return jsonify({'error': 'Bad Request', 'message': 'Product id is required'}), 400

    cart = get_or_create_cart()
    item = CartItem.query.filter_by(
        cart_id=cart.id,
        product_id=product_id,
        color=color
    ).first()

    if not item:
        return jsonify({'error': 'Not Found', 'message': 'Item not found in cart'}), 404

    if qty <= 0:
        db.session.delete(item)
    else:
        item.qty = qty

    db.session.commit()
    return jsonify(cart.totals()), 200

@app.route('/api/cart/item', methods=['DELETE'])
@jwt_required(optional=True)
def delete_cart_item():
    data = request.get_json() or {}
    product_id = data.get('id') or data.get('product_id') or request.args.get('id')
    color = data.get('color', '').strip() if request.is_json else (request.args.get('color') or '').strip()

    if not product_id:
        return jsonify({'error': 'Bad Request', 'message': 'Product id is required'}), 400

    cart = get_or_create_cart()
    item = CartItem.query.filter_by(
        cart_id=cart.id,
        product_id=product_id,
        color=color
    ).first()

    if item:
        db.session.delete(item)
        db.session.commit()

    return jsonify(cart.totals()), 200

@app.route('/api/cart/clear', methods=['POST', 'DELETE'])
@jwt_required(optional=True)
def clear_cart():
    cart = get_or_create_cart()
    CartItem.query.filter_by(cart_id=cart.id).delete()
    db.session.commit()
    return jsonify(cart.totals()), 200


# -------------------------------------------------------------
# 4. STRIPE CHECKOUT ENDPOINT
# -------------------------------------------------------------
@app.route('/api/checkout/create-session', methods=['POST'])
@jwt_required(optional=True)
def create_checkout_session():
    data = request.get_json() or {}
    cart = get_or_create_cart()
    totals = cart.totals()

    if not totals['items']:
        return jsonify({'error': 'Bad Request', 'message': 'Cart is empty'}), 400

    customer_email = data.get('email')
    customer_name = data.get('name')
    shipping_address = data.get('shipping_address')

    user_id = None
    try:
        identity = get_jwt_identity()
        if identity:
            user_id = int(identity)
            user = db.session.get(User, user_id)
            if user:
                customer_email = customer_email or user.email
                customer_name = customer_name or user.name
    except Exception:
        pass

    order_id = 'VRV-' + uuid.uuid4().hex[:8].upper()

    order = Order(
        id=order_id,
        user_id=user_id,
        customer_email=customer_email,
        customer_name=customer_name,
        shipping_address=shipping_address,
        status='pending',
        subtotal=totals['subtotal'],
        shipping=totals['shipping'],
        tax=totals['tax'],
        total=totals['total']
    )

    for item in totals['items']:
        order_item = OrderItem(
            order_id=order.id,
            product_id=item['id'],
            qty=item['qty'],
            unit_price=item['product']['price'],
            color=item['color']
        )
        db.session.add(order_item)

    db.session.add(order)
    db.session.commit()

    # Domain for redirect URLs
    domain_url = request.host_url.rstrip('/')

    line_items = []
    for item in totals['items']:
        line_items.append({
            'price_data': {
                'currency': 'pkr',
                'product_data': {
                    'name': item['product']['name'],
                    'images': [item['product']['image']],
                    'description': f"Color: {item['color']}" if item['color'] else None,
                },
                'unit_amount': int(round(item['product']['price'] * 100)),
            },
            'quantity': item['qty'],
        })

    # Add shipping if > 0
    if totals['shipping'] > 0:
        line_items.append({
            'price_data': {
                'currency': 'pkr',
                'product_data': {
                    'name': 'Standard Shipping',
                },
                'unit_amount': int(round(totals['shipping'] * 100)),
            },
            'quantity': 1,
        })

    # Add tax if > 0
    if totals['tax'] > 0:
        line_items.append({
            'price_data': {
                'currency': 'pkr',
                'product_data': {
                    'name': 'Estimated Tax',
                },
                'unit_amount': int(round(totals['tax'] * 100)),
            },
            'quantity': 1,
        })

    try:
        if app.config['STRIPE_SECRET_KEY'] and not app.config['STRIPE_SECRET_KEY'].startswith('sk_test_mock'):
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=line_items,
                mode='payment',
                customer_email=customer_email,
                client_reference_id=order.id,
                metadata={'order_id': order.id, 'cart_id': cart.id},
                success_url=f"{domain_url}/order-success.html?order_id={order.id}&session_id={{CHECKOUT_SESSION_ID}}",
                cancel_url=f"{domain_url}/checkout.html",
            )
            order.stripe_session_id = checkout_session.id
            db.session.commit()
            return jsonify({
                'checkout_url': checkout_session.url,
                'session_id': checkout_session.id,
                'order_id': order.id
            }), 200
        else:
            # Fallback mock session for local test mode when no live/valid Stripe key is provided
            mock_session_id = 'cs_test_' + uuid.uuid4().hex
            order.stripe_session_id = mock_session_id
            db.session.commit()
            return jsonify({
                'checkout_url': f"{domain_url}/order-success.html?order_id={order.id}&session_id={mock_session_id}",
                'session_id': mock_session_id,
                'order_id': order.id
            }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Stripe Error', 'message': str(e)}), 500


# -------------------------------------------------------------
# 5. WEBHOOK & ORDER STATUS ENDPOINTS
# -------------------------------------------------------------
@app.route('/api/webhooks/stripe', methods=['POST'])
def stripe_webhook():
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get('Stripe-Signature')
    webhook_secret = app.config.get('STRIPE_WEBHOOK_SECRET')

    event = None

    if sig_header and webhook_secret and not webhook_secret.startswith('whsec_mock'):
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, webhook_secret
            )
        except ValueError as e:
            return jsonify({'error': 'Invalid Payload', 'message': str(e)}), 400
        except stripe.error.SignatureVerificationError as e:
            return jsonify({'error': 'Invalid Signature', 'message': str(e)}), 400
    else:
        # Fallback payload parsing for testing
        data = request.get_json() or {}
        event = data

    event_type = event.get('type') if isinstance(event, dict) else getattr(event, 'type', None)
    event_data = event.get('data', {}).get('object', {}) if isinstance(event, dict) else getattr(getattr(event, 'data', None), 'object', {})

    if event_type in ['checkout.session.completed', 'payment_intent.succeeded']:
        session_obj = event_data
        order_id = None
        
        # Check metadata or client_reference_id
        if isinstance(session_obj, dict):
            order_id = session_obj.get('metadata', {}).get('order_id') or session_obj.get('client_reference_id') or session_obj.get('order_id')
            stripe_session_id = session_obj.get('id')
        else:
            order_id = getattr(session_obj, 'client_reference_id', None) or getattr(session_obj, 'metadata', {}).get('order_id')
            stripe_session_id = getattr(session_obj, 'id', None)

        order = None
        if order_id:
            order = db.session.get(Order, order_id)
        if not order and stripe_session_id:
            order = Order.query.filter_by(stripe_session_id=stripe_session_id).first()

        if order and order.status != 'paid':
            order.status = 'paid'
            
            # Decrement product stock
            for item in order.items:
                product = db.session.get(Product, item.product_id)
                if product:
                    product.stock = max(0, product.stock - item.qty)

            # Clear associated user/guest cart
            if order.user_id:
                user_cart = Cart.query.filter_by(user_id=order.user_id).first()
                if user_cart:
                    CartItem.query.filter_by(cart_id=user_cart.id).delete()

            db.session.commit()

            # Trigger Celery background email task
            email_recipient = order.customer_email
            if not email_recipient and order.user_id:
                u = db.session.get(User, order.user_id)
                if u:
                    email_recipient = u.email

            if email_recipient:
                try:
                    if app.config.get('TESTING') or app.config.get('CELERY_TASK_ALWAYS_EAGER'):
                        send_order_confirmation_email(email_recipient, order.to_dict())
                    else:
                        send_order_confirmation_email.delay(email_recipient, order.to_dict())
                except Exception as ex:
                    print(f"Celery dispatch fallback to sync: {ex}")
                    send_order_confirmation_email(email_recipient, order.to_dict())

            return jsonify({'status': 'success', 'order_id': order.id}), 200

    return jsonify({'status': 'ignored'}), 200

@app.route('/api/orders/<order_id>', methods=['GET'])
def get_order(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        order = Order.query.filter_by(stripe_session_id=order_id).first()
    if not order:
        return jsonify({'error': 'Not Found', 'message': f'Order {order_id} not found'}), 404
    return jsonify(order.to_dict()), 200


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Auto-seed products if database is empty
        if Product.query.count() == 0:
            from seed import seed_database
            seed_database(app)

    app.run(host='0.0.0.0', port=5000, debug=True)
