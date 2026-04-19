import hashlib
import secrets

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import authentication, exceptions

from apps.users.models import ApiKey


def _hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


class ApiKeyAuthentication(authentication.BaseAuthentication):
    """
    Corporate B2B: Authorization: Api-Key <secret>
    or X-Api-Key: <secret>
    """

    keyword = "Api-Key"

    def authenticate(self, request):
        header = request.headers.get("Authorization") or ""
        key = None
        if header.startswith(self.keyword + " "):
            key = header[len(self.keyword) + 1 :].strip()
        if not key:
            key = request.headers.get("X-Api-Key")
        if not key:
            return None

        digest = _hash_key(key)
        try:
            api = (
                ApiKey.objects.select_related("organization")
                .filter(key_hash=digest, is_active=True)
                .get()
            )
        except ApiKey.DoesNotExist:
            raise exceptions.AuthenticationFailed("Invalid API key")

        if api.expires_at and api.expires_at < timezone.now():
            raise exceptions.AuthenticationFailed("API key expired")

        api.last_used_at = timezone.now()
        api.save(update_fields=["last_used_at"])

        org = api.organization
        if not org.owner_id:
            raise exceptions.AuthenticationFailed("Organization misconfigured")
        user = get_user_model().objects.get(pk=org.owner_id)
        request.api_key = api
        request.organization = org
        return (user, None)


def generate_api_key_secret() -> tuple[str, str]:
    """Returns (raw_key, sha256_hex). Store only hash."""
    raw = secrets.token_urlsafe(32)
    return raw, _hash_key(raw)
