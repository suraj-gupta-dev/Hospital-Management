from django.conf import settings
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

JWT = settings.SIMPLE_JWT


def set_auth_cookies(response, access=None, refresh=None):
    secure = not settings.DEBUG
    if access:
        response.set_cookie(
            settings.ACCESS_COOKIE_NAME, str(access),
            max_age=int(JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()),
            httponly=True,
            secure=secure,
            samesite="Lax",
            path="/"
        )
    if refresh:
        response.set_cookie(
            settings.REFRESH_COOKIE_NAME, str(access),
            max_age=int(JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()),
            httponly=True,
            secure=secure,
            samesite="Lax",
            path=settings.REFRESH_COOKIE_PATH,
        )


@method_decorator(ensure_csrf_cookie, name="dispatch") # also sets the csrftoken cookie
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = TokenObtainPairSerializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True) # checks email + password
        except TokenError as e:
            raise InvalidToken(e.args[0])
        data = serializer.validated_data
        response = Response({"detail": "Logged In"})    
        set_auth_cookies(response, data["access"], data["refresh"])
        return response


class RefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if not refresh:
            return Response({"detail": "No refresh token"}, status=401)
        
        serializer = TokenRefreshSerializer(data={"refresh": refresh})

        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as e:
            raise InvalidToken(e.args[0])
        
        data = serializer.validated_data  # new access + rotated refresh
        response = Response({"detail": "Refreshed"})
        set_auth_cookies(response, data["access"], data["refresh"])
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        token = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if token:
            try:
                RefreshToken(token).blacklist()
            except TokenError:
                pass
        response = Response(status=204)
        response.delete_cookie(settings.ACCESS_COOKIE_NAME, path="/")
        response.delete_cookie(settings.REFRESH_COOKIE_NAME, path=settings.REFRESH_COOKIE_PATH)
        return response