from rest_framework import generics, permissions, viewsets
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Address
from .serializers import AddressSerializer, RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"
    serializer_class = RegisterSerializer


class LoginView(TokenObtainPairView):
    """JWT login, rate-limited per client IP to slow password guessing."""

    throttle_scope = "auth"


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer

    def get_queryset(self):
        # Scoped to the caller — no cross-user access by construction.
        return Address.objects.filter(user=self.request.user)
