"""
DRF-wrapped API views for the users app.

Same pattern as jobs/api_views.py — thin wrappers
around existing auth logic with Swagger documentation.
"""

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema

from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from .models import Profile
from .serializers import (
    RegisterSerializer, RegisterResponseSerializer,
    LoginSerializer, LoginResponseSerializer
)


@extend_schema(
    summary="Register a new user",
    description="Creates a new user account with a profile. Role must be 'employee' or 'employer'. Username must be unique.",
    request=RegisterSerializer,
    responses={200: RegisterResponseSerializer}
)
@api_view(['POST'])
def register_user(request):
    username = request.data.get("username")
    password = request.data.get("password")
    role = request.data.get("role")

    if not username or not password or not role:
        return Response(
            {"error": "username, password and role are required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if role not in ["employee", "employer"]:
        return Response(
            {"error": "Invalid role"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if User.objects.filter(username=username).exists():
        return Response(
            {"error": "Username already exists"},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = User.objects.create_user(
        username=username,
        password=password
    )

    Profile.objects.create(
        user=user,
        role=role
    )

    return Response({
        "message": "User registered successfully",
        "user_id": user.id,
        "username": user.username,
        "role": role
    })


@extend_schema(
    summary="Login",
    description="Authenticates a user with username and password. Returns user details and role on success.",
    request=LoginSerializer,
    responses={200: LoginResponseSerializer}
)
@api_view(['POST'])
def login_user(request):
    username = request.data.get("username")
    password = request.data.get("password")

    if not username or not password:
        return Response(
            {"error": "username and password are required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = authenticate(
        username=username,
        password=password
    )

    if user is None:
        return Response(
            {"error": "Invalid username or password"},
            status=status.HTTP_401_UNAUTHORIZED
        )

    profile = Profile.objects.get(user=user)

    return Response({
        "message": "Login successful",
        "user_id": user.id,
        "username": user.username,
        "role": profile.role
    })
