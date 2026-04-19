"""
ONE ID OAuth2-ready stubs: wire real URLs via settings.ONE_ID_OAUTH2_*.
"""
from django.conf import settings
from django.http import HttpResponseRedirect
from django.urls import reverse
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView


class OneIdStartView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        auth_url = getattr(settings, "ONE_ID_OAUTH2_AUTHORIZATION_URL", "") or ""
        client_id = getattr(settings, "ONE_ID_OAUTH2_CLIENT_ID", "") or ""
        redirect = getattr(settings, "ONE_ID_OAUTH2_REDIRECT_URI", "") or request.build_absolute_uri(
            reverse("oauth_oneid_callback")
        )
        if not auth_url or not client_id:
            return Response(
                {
                    "detail": "ONE_ID OAuth2 not configured. Set ONE_ID_AUTH_URL and ONE_ID_CLIENT_ID.",
                    "redirect_uri": redirect,
                },
                status=501,
            )
        url = f"{auth_url}?response_type=code&client_id={client_id}&redirect_uri={redirect}&scope=openid"
        return HttpResponseRedirect(url)


class OneIdCallbackView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        code = request.GET.get("code")
        if not code:
            return Response({"detail": "Missing code."}, status=400)
        return Response(
            {
                "detail": "Exchange code for tokens at ONE_ID_OAUTH2_TOKEN_URL and link one_id_sub on User.",
                "code_received": bool(code),
            }
        )
