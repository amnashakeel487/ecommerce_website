import uuid
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    orders = db.relationship('Order', backref='user', lazy=True)
    cart = db.relationship('Cart', backref='user', uselist=False, lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Product(db.Model):
    __tablename__ = 'products'

    id = db.Column(db.String(50), primary_key=True) # e.g. 'p1', 'p2'
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False, index=True)
    price = db.Column(db.Float, nullable=False)
    old_price = db.Column(db.Float, nullable=True)
    stock = db.Column(db.Integer, nullable=False, default=0)
    rating = db.Column(db.Float, nullable=False, default=5.0)
    reviews = db.Column(db.Integer, nullable=False, default=0)
    description = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(500), nullable=False)
    gallery = db.Column(db.JSON, nullable=False, default=list) # List of image URLs
    colors = db.Column(db.JSON, nullable=False, default=list)  # List of color hex/name strings
    tag = db.Column(db.String(50), nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'price': self.price,
            'oldPrice': self.old_price,
            'stock': self.stock,
            'rating': self.rating,
            'reviews': self.reviews,
            'desc': self.description,
            'description': self.description,
            'image': self.image,
            'gallery': self.gallery,
            'colors': self.colors,
            'tag': self.tag
        }

class Cart(db.Model):
    __tablename__ = 'carts'

    id = db.Column(db.String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, unique=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    items = db.relationship('CartItem', backref='cart', lazy=True, cascade='all, delete-orphan')

    def totals(self):
        subtotal = 0.0
        count = 0
        formatted_items = []
        for item in self.items:
            p = db.session.get(Product, item.product_id)
            if p:
                item_total = p.price * item.qty
                subtotal += item_total
                count += item.qty
                formatted_items.append({
                    'id': item.product_id,
                    'qty': item.qty,
                    'color': item.color or '',
                    'product': p.to_dict(),
                    'item_total': round(item_total, 2)
                })
        subtotal = round(subtotal, 2)
        shipping = round(3360.0 if (subtotal > 0 and subtotal <= 42000) else 0.0, 2)
        tax = round(subtotal * 0.07, 2)
        total = round(subtotal + shipping + tax, 2)

        return {
            'cart_id': self.id,
            'user_id': self.user_id,
            'items': formatted_items,
            'count': count,
            'subtotal': subtotal,
            'shipping': shipping,
            'tax': tax,
            'total': total
        }

class CartItem(db.Model):
    __tablename__ = 'cart_items'

    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.String(64), db.ForeignKey('carts.id'), nullable=False, index=True)
    product_id = db.Column(db.String(50), db.ForeignKey('products.id'), nullable=False)
    qty = db.Column(db.Integer, nullable=False, default=1)
    color = db.Column(db.String(50), nullable=True, default='')

    product = db.relationship('Product', lazy=True)

class Order(db.Model):
    __tablename__ = 'orders'

    id = db.Column(db.String(64), primary_key=True) # e.g. 'VRV-A1B2C3'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True) # Nullable for guest checkout
    customer_email = db.Column(db.String(120), nullable=True)
    customer_name = db.Column(db.String(120), nullable=True)
    shipping_address = db.Column(db.JSON, nullable=True)
    status = db.Column(db.String(50), nullable=False, default='pending') # 'pending', 'paid', 'failed', 'cancelled'
    subtotal = db.Column(db.Float, nullable=False, default=0.0)
    shipping = db.Column(db.Float, nullable=False, default=0.0)
    tax = db.Column(db.Float, nullable=False, default=0.0)
    total = db.Column(db.Float, nullable=False, default=0.0)
    stripe_session_id = db.Column(db.String(255), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'customer_email': self.customer_email,
            'customer_name': self.customer_name,
            'status': self.status,
            'subtotal': self.subtotal,
            'shipping': self.shipping,
            'tax': self.tax,
            'total': self.total,
            'stripe_session_id': self.stripe_session_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'items': [item.to_dict() for item in self.items]
        }

class OrderItem(db.Model):
    __tablename__ = 'order_items'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(64), db.ForeignKey('orders.id'), nullable=False, index=True)
    product_id = db.Column(db.String(50), db.ForeignKey('products.id'), nullable=False)
    qty = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False)
    color = db.Column(db.String(50), nullable=True, default='')

    product = db.relationship('Product', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'order_id': self.order_id,
            'product_id': self.product_id,
            'qty': self.qty,
            'unit_price': self.unit_price,
            'color': self.color,
            'product_name': self.product.name if self.product else None,
            'image': self.product.image if self.product else None
        }
