import json
from rest_framework.decorators import api_view
from django.contrib.auth import logout
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login
from rest_framework.response import Response
from rest_framework import status
from .models import Profile
from .serializers import UserSerializer
from django.views.decorators.cache import never_cache
from accounts.models import AuthToken
from .auth import authenticate_token
from rest_framework.permissions import AllowAny
from rest_framework.decorators import permission_classes

@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])   # ✅ ADD THIS
def login_view(request):
    email = request.data.get("email")
    password = request.data.get("password")

    try:
        user_obj = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response({"error": "Invalid credentials"}, status=401)

    user = authenticate(
        username=user_obj.username,
        password=password
    )

    if not user:
        return Response({"error": "Invalid credentials"}, status=401)

    token, _ = AuthToken.objects.get_or_create(user=user)

    return Response({
        "token": token.token,
        "username": user.username,
        "is_admin": user.is_superuser
    })
   
        
# -------------------------------
# USER INFO  (NO REDIRECT)
# -------------------------------
@csrf_exempt
def user_info(request):
    user = authenticate_token(request)

    if not user:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    return JsonResponse({
        "username": user.username,
        "email": user.email
    })

# -------------------------------
# GET ALL USERS
# -------------------------------
@api_view(['GET'])
def get_users(request):
    users = User.objects.all()
    serializer = UserSerializer(users, many=True)
    return Response(serializer.data)


# -------------------------------
# CREATE USER (ADMIN)
# -------------------------------
@api_view(['POST'])
def create_user(request):
    data = request.data

    user = User.objects.create_user(
        username=data["username"],
        email=data["email"],
        password=data["password"]
    )

    Profile.objects.create(
        user=user,
        name=data["name"],
        phone=data["phone"]
    )

    return Response({"message": "User created successfully"})


# -------------------------------
# UPDATE USER
# -------------------------------
@api_view(['PUT'])
def update_user(request, id):
    data = request.data

    try:
        user = User.objects.get(id=id)
        profile = Profile.objects.get(user=user)
    except:
        return Response({"error": "User not found"}, status=404)

    user.username = data.get("username", user.username)
    user.email = data.get("email", user.email)
    if data.get("password"):
        user.set_password(data["password"])
    user.save()

    profile.name = data.get("name", profile.name)
    profile.phone = data.get("phone", profile.phone)
    profile.save()

    return Response({"message": "User updated successfully"})


# -------------------------------
# DELETE USER
# -------------------------------
@csrf_exempt
@api_view(['DELETE'])
def delete_user(request, id):
    user = authenticate_token(request)

    # 🔐 Admin check
    if not user or not user.is_superuser:
        return Response({"error": "Unauthorized"}, status=401)

    try:
        u = User.objects.get(id=id)
        u.delete()
        return Response({"message": "User deleted"})
    except User.DoesNotExist:
        return Response({"error": "User not found"}, status=404)
# -------------------------------
# GET SINGLE USER
# -------------------------------
@api_view(['GET'])
def get_single_user(request, id):
    try:
        user = User.objects.get(id=id)
        profile = Profile.objects.get(user=user)
    except:
        return Response({"error": "User not found"}, status=404)

    data = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "name": profile.name,
        "phone": profile.phone
    }

    return Response(data)


# -------------------------------
# REGISTRATION
# -------------------------------
@csrf_exempt
@permission_classes([AllowAny])
def register_view(request):
    if request.method == "POST":
        data = json.loads(request.body)

        name = data.get("name")
        username = data.get("username")
        email = data.get("email")
        phone = data.get("phone")
        password = data.get("password")

        if User.objects.filter(username=username).exists():
            return JsonResponse({"error": "Username already exists"}, status=400)

        if User.objects.filter(email=email).exists():
            return JsonResponse({"error": "Email already exists"}, status=400)

        user = User.objects.create_user(username=username, email=email, password=password)
        Profile.objects.create(user=user, name=name, phone=phone)

        return JsonResponse({"success": "User registered successfully"})

# -------------------------------
# LOGOUT
# -------------------------------
@csrf_exempt
def logout_user(request):
    logout(request)
    return JsonResponse({"message": "Logged out successfully"}, status=200)
