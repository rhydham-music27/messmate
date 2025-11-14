from django.conf import settings
from django.core.mail import EmailMultiAlternatives, send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from orders.models import Order


def _order_email_recipient(order: Order) -> str:
    try:
        return order.customer.email or ''
    except Exception:
        return ''


def _format_currency(amount):
    try:
        return f"₹{float(amount):.2f}"
    except Exception:
        return str(amount)


def _build_order_items_list(order: Order) -> str:
    try:
        items = getattr(order, 'items', None)
        if items is None:
            from orders.models import OrderItem  # local import to avoid circular
            items = OrderItem.objects.filter(order=order).select_related('menu_item')
        lines = []
        for it in items:
            name = getattr(it.menu_item, 'name', 'Item')
            qty = getattr(it, 'quantity', 1)
            lines.append(f"- {name} x{qty}")
        return "\n".join(lines)
    except Exception:
        return ""


STATUS_SUBJECTS = {
    'PLACED': 'Order Placed Successfully',
    'PREPARING': 'Order is Being Prepared',
    'READY': 'Order Ready for Pickup/Delivery',
    'OUT_FOR_DELIVERY': 'Order Out for Delivery',
    'DELIVERED': 'Order Delivered',
    'CANCELLED': 'Order Cancelled',
}


@receiver(post_save, sender=Order)
def send_order_status_notification(sender, instance: Order, created, **kwargs):
    if created:
        return
    try:
        previous = Order.objects.get(pk=instance.pk)
    except Order.DoesNotExist:
        previous = None
    except Exception:
        previous = None

    if previous and previous.status == instance.status:
        return

    recipient = _order_email_recipient(instance)
    if not recipient:
        return

    status = instance.status
    subject = STATUS_SUBJECTS.get(status, f'Order Update - {status}')

    order_number = getattr(instance, 'order_number', instance.pk)
    restaurant_name = getattr(getattr(instance, 'restaurant', None), 'name', 'Restaurant')
    items_list = _build_order_items_list(instance)
    total_amount = _format_currency(getattr(instance, 'total_amount', 0))
    address = getattr(instance, 'delivery_address', '')
    when = timezone.now().strftime('%b %d, %Y %I:%M %p')

    text_message = (
        f"Hello,\n\n"
        f"Your order #{order_number} at {restaurant_name} has an update: {status}.\n\n"
        f"Items:\n{items_list}\n\n"
        f"Total: {total_amount}\n"
        f"Delivery Address: {address}\n\n"
        f"Time: {when}\n\n"
        f"Thank you for using MessMate!"
    )

    html_message = f"""
        <p>Hello,</p>
        <p>Your order <strong>#{order_number}</strong> at <strong>{restaurant_name}</strong> has an update: <strong>{status.replace('_',' ')}</strong>.</p>
        <p><strong>Items:</strong><br><pre style="white-space:pre-wrap;">{items_list}</pre></p>
        <p><strong>Total:</strong> {total_amount}<br>
           <strong>Delivery Address:</strong> {address}</p>
        <p><em>Time:</em> {when}</p>
        <p>Thank you for using <strong>MessMate</strong>!</p>
    """

    from_email = getattr(settings, 'DEFAULT_FROM_EMAIL', 'MessMate <noreply@messmate.local>')

    try:
        msg = EmailMultiAlternatives(subject, text_message, from_email, [recipient])
        msg.attach_alternative(html_message, "text/html")
        msg.send(fail_silently=True)
    except Exception:
        # Fallback to plain text
        try:
            send_mail(subject, text_message, from_email, [recipient], fail_silently=True)
        except Exception:
            pass
