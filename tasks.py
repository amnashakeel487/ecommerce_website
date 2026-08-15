from celery import Celery
from flask_mail import Mail, Message

mail = Mail()
celery = Celery(__name__)

def make_celery(app):
    celery.conf.update(
        broker_url=app.config['CELERY_BROKER_URL'],
        result_backend=app.config['CELERY_RESULT_BACKEND'],
        task_always_eager=app.config.get('CELERY_TASK_ALWAYS_EAGER', False),
        task_eager_propagates=True
    )

    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    mail.init_app(app)
    return celery

@celery.task(name='tasks.send_order_confirmation_email')
def send_order_confirmation_email(recipient_email, order_data):
    """
    Asynchronous Celery task to send order confirmation emails using Flask-Mail (SMTP).
    """
    if not recipient_email:
        print("No recipient email provided for order confirmation.")
        return False

    order_id = order_data.get('id', 'N/A')
    total = order_data.get('total', 0.0)
    items = order_data.get('items', [])

    items_html = ""
    for i in items:
        p_name = i.get('product_name') or i.get('product', {}).get('name', 'Product')
        qty = i.get('qty', 1)
        price = i.get('unit_price') or i.get('product', {}).get('price', 0.0)
        items_html += f"<li>{p_name} x {qty} - Rs. {price:,.2f}</li>"

    html_body = f"""
    <h2>Thank you for your order with Verve Audio Co.!</h2>
    <p>Your order <strong>{order_id}</strong> has been confirmed and is being processed.</p>
    <h3>Order Summary:</h3>
    <ul>
        {items_html}
    </ul>
    <p><strong>Total Paid:</strong> Rs. {total:,.2f}</p>
    <p>Estimated delivery is within 3–5 business days.</p>
    <br>
    <p>Warm regards,<br>The Verve Audio Co. Team</p>
    """

    msg = Message(
        subject=f"Verve Audio — Order Confirmation #{order_id}",
        recipients=[recipient_email],
        html=html_body
    )

    from flask import current_app
    if current_app and (current_app.config.get('TESTING') or current_app.config.get('MAIL_SUPPRESS_SEND')):
        print(f"[TESTING MODE] Order confirmation email logged for {recipient_email} (Order #{order_id})")
        return True

    try:
        mail.send(msg)
        print(f"Order confirmation email sent successfully to {recipient_email} for order {order_id}")
        return True
    except Exception as e:
        print(f"Failed to send email to {recipient_email}: {str(e)}")
        return False
