# youtubeclone/accounts/auth.py
from django.http import JsonResponse
from accounts.models import AuthToken

def authenticate_token(request):
    auth_header = request.headers.get("Authorization")

    if not auth_header:
        return None

    # Header format: "Bearer TOKEN"
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
    else:
        token = auth_header  # fallback

    try:
        auth = AuthToken.objects.get(token=token)
        return auth.user
    except AuthToken.DoesNotExist:
        return None
