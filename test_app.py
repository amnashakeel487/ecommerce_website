import os
import json
import pytest
from app import app, db
from models import User, Product, Cart, CartItem, Order, OrderItem
from seed import seed_database

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['CELERY_TASK_ALWAYS_EAGER'] = True
    app.config['MAIL_SUPPRESS_SEND'] = True

    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            seed_database(app)
            yield client
            db.session.remove()
            db.drop_all()

def test_products_list_and_detail(client):
    res = client.get('/api/products')
    assert res.status_code == 200
    data = res.get_json()
    assert len(data) == 8

    # Filter by category
    res_cat = client.get('/api/products?category=Headphones')
    assert res_cat.status_code == 200
    data_cat = res_cat.get_json()
    assert all(p['category'] == 'Headphones' for p in data_cat)

    # Product detail
    res_single = client.get('/api/products/p1')
    assert res_single.status_code == 200
    data_single = res_single.get_json()
    assert data_single['name'] == 'Halcyon Over-Ear'

    # Product 404
    res_404 = client.get('/api/products/nonexistent')
    assert res_404.status_code == 404
    assert 'error' in res_404.get_json()

def test_auth_register_and_login(client):
    # Register
    res = client.post('/api/auth/register', json={
        'name': 'Test User',
        'email': 'testuser@example.com',
        'password': 'password123'
    })
    assert res.status_code == 201
    data = res.get_json()
    assert 'token' in data
    token = data['token']

    # Login
    res_login = client.post('/api/auth/login', json={
        'email': 'testuser@example.com',
        'password': 'password123'
    })
    assert res_login.status_code == 200
    assert 'token' in res_login.get_json()

    # Get Me
    res_me = client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'})
    assert res_me.status_code == 200
    assert res_me.get_json()['user']['email'] == 'testuser@example.com'

def test_cart_operations(client):
    # Add to cart as guest
    res_add = client.post('/api/cart/add', json={'id': 'p1', 'qty': 2, 'color': '#D4A537'})
    assert res_add.status_code == 200
    cart_data = res_add.get_json()
    assert cart_data['count'] == 2
    assert cart_data['subtotal'] == 139440.0 # 69720 * 2
    cart_id = cart_data['cart_id']

    # Update item qty
    res_patch = client.patch('/api/cart/item', json={'id': 'p1', 'color': '#D4A537', 'qty': 1}, headers={'X-Cart-ID': cart_id})
    assert res_patch.status_code == 200
    assert res_patch.get_json()['count'] == 1

    # Delete item
    res_del = client.delete('/api/cart/item', json={'id': 'p1', 'color': '#D4A537'}, headers={'X-Cart-ID': cart_id})
    assert res_del.status_code == 200
    assert res_del.get_json()['count'] == 0

def test_checkout_and_webhook_flow(client):
    # Add product to cart
    res_add = client.post('/api/cart/add', json={'id': 'p1', 'qty': 1, 'color': '#D4A537'})
    cart_id = res_add.get_json()['cart_id']

    # Get initial stock
    p_before = client.get('/api/products/p1').get_json()
    initial_stock = p_before['stock']

    # Create checkout session
    res_checkout = client.post('/api/checkout/create-session', json={
        'name': 'Buyer Name',
        'email': 'buyer@example.com',
        'shipping_address': {'address': '123 Audio St', 'city': 'Soundville', 'state': 'NY', 'zip': '10001'}
    }, headers={'X-Cart-ID': cart_id})
    assert res_checkout.status_code == 200
    ch_data = res_checkout.get_json()
    order_id = ch_data['order_id']

    # Verify pending order created
    res_order = client.get(f'/api/orders/{order_id}')
    assert res_order.status_code == 200
    assert res_order.get_json()['status'] == 'pending'

    # Trigger webhook payment succeeded
    webhook_payload = {
        'type': 'checkout.session.completed',
        'data': {
            'object': {
                'id': ch_data['session_id'],
                'client_reference_id': order_id,
                'customer_email': 'buyer@example.com'
            }
        }
    }
    res_wh = client.post('/api/webhooks/stripe', json=webhook_payload)
    assert res_wh.status_code == 200
    assert res_wh.get_json()['status'] == 'success'

    # Verify order status updated to paid
    res_order_paid = client.get(f'/api/orders/{order_id}')
    assert res_order_paid.get_json()['status'] == 'paid'

    # Verify stock decremented
    p_after = client.get('/api/products/p1').get_json()
    assert p_after['stock'] == initial_stock - 1
