from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import RegisterSerializer, UserMePatchSerializer, UserSerializer


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class ProfileMeView(generics.RetrieveUpdateAPIView):
    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return UserMePatchSerializer
        return UserSerializer

    def get_object(self):
        return self.request.user


class LoginView(TokenObtainPairView):
    """POST email + password — uses USERNAME_FIELD (email)."""

    pass
