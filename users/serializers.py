from rest_framework import serializers
from .models import Profile


class ProfileSerializer(serializers.ModelSerializer):
    """Serializes the Profile model for API responses."""
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Profile
        fields = [
            'id', 'username', 'role', 'phone_number',
            'bio', 'location', 'date_of_birth',
            'company_name', 'designation'
        ]


class RegisterSerializer(serializers.Serializer):
    """Documents the input for user registration."""
    username = serializers.CharField()
    password = serializers.CharField()
    role = serializers.ChoiceField(choices=['employee', 'employer'])


class LoginSerializer(serializers.Serializer):
    """Documents the input for user login."""
    username = serializers.CharField()
    password = serializers.CharField()


class LoginResponseSerializer(serializers.Serializer):
    """Documents the response from login."""
    message = serializers.CharField()
    user_id = serializers.IntegerField()
    username = serializers.CharField()
    role = serializers.CharField()


class RegisterResponseSerializer(serializers.Serializer):
    """Documents the response from registration."""
    message = serializers.CharField()
    user_id = serializers.IntegerField()
    username = serializers.CharField()
    role = serializers.CharField()
