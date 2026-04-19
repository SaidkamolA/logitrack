import io

from django.core.files.base import ContentFile
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def generate_waybill_pdf(order) -> ContentFile:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = h - 50
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "LogiTrack — Electronic Waybill")
    y -= 30
    c.setFont("Helvetica", 11)
    lines = [
        f"Order ID: {order.pk}",
        f"Status: {order.status}",
        f"Pickup: {order.cargo.pickup_address}",
        f"Delivery: {order.cargo.delivery_address}",
        f"Buyer: {order.buyer.email}",
        f"Supplier: {order.supplier.email}",
        f"Driver: {order.driver.email if order.driver else '—'}",
        f"Truck: {order.truck.plate_number if order.truck else '—'}",
    ]
    for line in lines:
        c.drawString(50, y, line)
        y -= 18
    c.showPage()
    c.save()
    buf.seek(0)
    return ContentFile(buf.read(), name=f"waybill_order_{order.pk}.pdf")
