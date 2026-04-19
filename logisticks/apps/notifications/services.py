from django.contrib.auth import get_user_model

from .models import Notification

User = get_user_model()


def notify(user, kind: str, title: str, body: str = "", payload: dict | None = None):
    return Notification.objects.create(
        user=user,
        kind=kind,
        title=title,
        body=body,
        payload=payload or {},
    )


def notify_many(users, kind: str, title: str, body: str = "", payload: dict | None = None):
    rows = [
        Notification(user=u, kind=kind, title=title, body=body, payload=payload or {})
        for u in users
    ]
    return Notification.objects.bulk_create(rows)
