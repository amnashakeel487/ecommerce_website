# Verve Audio Co. — Full-Stack E-Commerce Platform

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/Framework-Flask-green.svg)](https://flask.palletsprojects.com/)
[![Database](https://img.shields.io/badge/ORM-SQLAlchemy-red.svg)](https://www.sqlalchemy.org/)
[![Auth](https://img.shields.io/badge/Auth-Flask--JWT--Extended-orange.svg)](https://flask-jwt-extended.readthedocs.io/)
[![Payment](https://img.shields.io/badge/Payment-Stripe-purple.svg)](https://stripe.com/)
[![Async](https://img.shields.io/badge/Task_Queue-Celery%2BRedis-darkgreen.svg)](https://docs.celeryq.dev/)

**Verve Audio Co.** is a complete, production-grade e-commerce web application engineered for premium audio products (headphones, earbuds, and speakers). It features a static, responsive frontend powered by a Flask RESTful backend with server-side cart persistence, JWT authentication, Stripe payment processing, signature-verified webhooks, and asynchronous background email notifications via Celery & Redis. All prices and operations are configured in Pakistani Rupees (**Rs.** / PKR).

---

## Key Features

- **Product Catalog & Advanced Filtering**: Browse products with dynamic filtering by category, PKR price range slider (Rs. 20,000 – Rs. 120,000), minimum ratings, and sorting options (featured, top rated, price low/high).
- **JWT Authentication (`Flask-JWT-Extended`)**: Secure user registration and login endpoints returning JSON Web Tokens. Supports seamless merging of guest cart items into user accounts upon sign-in.
- **Dual Guest & User Cart System**: Full server-side cart persistence supporting guest sessions (via `verve_cart_id` cookie or `X-Cart-ID` header) and authenticated users (`Authorization: Bearer <JWT>`). Real-time cart drawer, count badge pulse animations, and toast notifications.
- **Stripe Checkout & Webhooks**: Integrated Stripe Checkout Session API (`POST /api/checkout/create-session`) with webhook verification (`POST /api/webhooks/stripe`). On payment success, the order is marked paid, product inventory is automatically decremented, and carts are cleared.
- **Asynchronous Email Task Queue (Celery + Redis + Flask-Mail)**: Fires non-blocking order confirmation email jobs using SMTP after payment confirmation webhooks.
- **Consistent JSON Error Handling**: Unified JSON error payloads across all HTTP status codes (`400`, `401`, `404`, `422`, `500`).
- **Comprehensive Test Suite & Postman Collection**: Includes automated pytest test suite (`test_app.py`) and a ready-to-import Postman v2.1 collection (`verve_postman_collection.json`).

---

## Tech Stack

| Domain | Technologies |
| :--- | :--- |
| **Backend API** | Python 3.12, Flask 3.0, Flask-Cors |
| **Database & ORM** | SQLite / PostgreSQL, SQLAlchemy 2.0, Flask-SQLAlchemy |
| **Authentication** | Flask-JWT-Extended, PyJWT, Werkzeug Security |
| **Payments** | Stripe Python SDK (`stripe.checkout.Session`, Webhook Signature Verification) |
| **Background Tasks** | Celery 5.6, Redis 8.0, Flask-Mail (SMTP) |
| **Frontend** | HTML5, Vanilla CSS3, JavaScript (ES6+ Fetch API) |
| **Testing** | pytest, pytest-asyncio, Werkzeug Test Client |

---

## Project Structure

```text
ecommerce_website/
├── app.py                      # Main Flask application, routes, CORS & error handlers
├── models.py                   # SQLAlchemy ORM models (User, Product, Cart, CartItem, Order, OrderItem)
├── config.py                   # App configuration (JWT, Database URI, Stripe, Mail, Celery)
├── seed.py                     # Database seeding script (Populates 8 products in PKR)
├── tasks.py                    # Celery asynchronous tasks & Flask-Mail setup
├── test_app.py                 # Automated pytest unit & integration test suite
├── requirements.txt            # Python dependencies
├── verve.db                    # SQLite Database instance
├── verve_postman_collection.json # Complete Postman API Collection
├── index.html                  # Landing page with hero section & featured products
├── shop.html                   # Product catalog with category, price & rating filters
├── product.html                # Product detail page with gallery & swatch selector
├── cart.html                   # Full cart view with item quantity management
├── checkout.html               # Customer shipping details & Stripe checkout trigger
├── login.html                  # User sign-in interface
├── register.html               # Account creation interface
├── order-success.html          # Order confirmation page displaying live order details
├── css/
│   └── style.css               # Core styling tokens, responsive layouts & micro-interactions
└── js/
    ├── main.js                 # Shared cart state API client, drawer UI & navbar behavior
    └── products.js             # API catalog fetcher & product sorting/filtering helpers
```

---

## API Documentation

### Products
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/products` | Get list of products. Accepts `category`, `maxPrice`, `sort`, `minRating`. |
| `GET` | `/api/products/<id>` | Get detailed information for a specific product by ID. |

### Authentication
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register new user. Expects `{name, email, password}`. Returns JWT token. |
| `POST` | `/api/auth/login` | Authenticate user. Expects `{email, password}`. Returns JWT token. |
| `GET` | `/api/auth/me` | Fetch authenticated user profile. Requires Bearer JWT token. |

### Cart Management
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/cart` | Get current cart items, subtotal, shipping, tax, and total. |
| `POST` | `/api/cart/add` | Add item to cart. Expects `{id, qty, color}`. |
| `PATCH` | `/api/cart/item` | Update item quantity. Expects `{id, color, qty}`. |
| `DELETE` | `/api/cart/item` | Remove item from cart. Expects `{id, color}`. |
| `POST` | `/api/cart/clear` | Clear all items from cart. |

### Checkout & Webhooks
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/checkout/create-session` | Pre-creates pending Order and builds Stripe Checkout Session URL. |
| `POST` | `/api/webhooks/stripe` | Processes Stripe webhook events (`checkout.session.completed`). |
| `GET` | `/api/orders/<order_id>` | Fetch order details for order confirmation page. |

---

## Getting Started

### Prerequisites
- **Python**: `3.10` or higher
- **Redis Server** *(Optional for Celery background worker)*

### Installation

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/amnashakeel487/ecommerce_website.git
   cd ecommerce_website
   ```

2. **Install Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables**:
   Create a `.env` file in the project root:
   ```env
   SECRET_KEY=your-flask-secret-key
   JWT_SECRET_KEY=your-jwt-secret-key
   STRIPE_SECRET_KEY=sk_test_your_stripe_secret_key
   STRIPE_PUBLISHABLE_KEY=pk_test_your_stripe_publishable_key
   STRIPE_WEBHOOK_SECRET=whsec_your_stripe_webhook_secret
   CELERY_BROKER_URL=redis://localhost:6379/0
   CELERY_RESULT_BACKEND=redis://localhost:6379/0
   MAIL_SERVER=smtp.gmail.com
   MAIL_PORT=587
   MAIL_USERNAME=your-email@gmail.com
   MAIL_PASSWORD=your-app-password
   ```

4. **Seed Database**:
   Populate SQLite database (`verve.db`) with products in PKR:
   ```bash
   python seed.py
   ```

5. **Run the Flask Development Server**:
   ```bash
   python app.py
   ```
   Open your browser and navigate to **`http://127.0.0.1:5000`**.

---

## Running Celery Background Worker

To run the background task queue for order confirmation emails:

```bash
celery -A app.celery worker --loglevel=info
```

*Note: In development and testing environments where Redis is inactive, task execution automatically falls back gracefully.*

---

## Testing & Verification

Run the automated test suite covering products, auth, cart, checkout, webhooks, and inventory management:

```bash
pytest -v
```

### Postman API Collection
Import `verve_postman_collection.json` into Postman to test all endpoints. The collection includes pre-request and test scripts to auto-capture JWT tokens and order IDs.

---

## License

Copyright © 2026 Verve Audio Co. All rights reserved.
