from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Profile

class UserSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="profile.name")
    phone = serializers.CharField(source="profile.phone")

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'name', 'phone']
