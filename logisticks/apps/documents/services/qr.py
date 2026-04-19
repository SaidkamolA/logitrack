import io

import qrcode
from django.core.files.base import ContentFile


def generate_order_qr(order_id: int) -> ContentFile:
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(f"logitrack:order:{order_id}")
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return ContentFile(buf.read(), name=f"order_{order_id}_qr.png")
