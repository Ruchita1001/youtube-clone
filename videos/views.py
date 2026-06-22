from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.contrib.auth.models import User
from .models import Video, Comment, Like, Subscription, VideoDislike
from accounts.auth import authenticate_token
from django.db.models import F,Q
from django.db.models import Count
from django.contrib.auth.decorators import login_required
from django.conf import settings
import json
from videos.models import Comment,Membership
from .razorpay_client import client

@csrf_exempt
def create_membership_order(request, username):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error": "Login required"}, status=401)

    channel = get_object_or_404(User, username=username)

    if channel == user:
        return JsonResponse({"error": "Cannot join your own channel"}, status=400)

    amount = 99 * 100  # ₹99

    order = client.order.create({
        "amount": amount,
        "currency": "INR",
        "payment_capture": 1
    })

    Membership.objects.update_or_create(
        user=user,
        channel=channel,
        defaults={
            "order_id": order["id"],
            "is_paid": False
        }
    )

    return JsonResponse({
        "order_id": order["id"],
        "amount": amount,
        "key": settings.RAZORPAY_KEY_ID,
        "channel_username": channel.username
    })

@csrf_exempt
def verify_membership_payment(request):
    try:
        data = json.loads(request.body)

        client.utility.verify_payment_signature({
            "razorpay_order_id": data["razorpay_order_id"],
            "razorpay_payment_id": data["razorpay_payment_id"],
            "razorpay_signature": data["razorpay_signature"]
        })

        membership = Membership.objects.get(
            order_id=data["razorpay_order_id"]
        )

        membership.payment_id = data["razorpay_payment_id"]
        membership.is_paid = True
        membership.save()

        return JsonResponse({"status": "success"})

    except Exception as e:
        return JsonResponse({"status": "failed", "error": str(e)}, status=400)

def can_watch_video(user, channel):
    if user == channel:
        return True

    return Membership.objects.filter(
        user=user,
        channel=channel,
        is_paid=True
    ).exists()

def list_all_videos(request):
    user = authenticate_token(request)
    videos = Video.objects.select_related("user").annotate(
    comments_count=Count("comments")
)
    videos_data = []

    for v in videos:
        is_member = False

        if user and v.access_type == "members":
            is_member = Membership.objects.filter(
             user=user,
            channel=v.user,
             is_paid=True
            ).exists()

        videos_data.append({
            "id": v.id,
            "title": v.title,
            "description": v.description,
            "thumbnail_url": request.build_absolute_uri(v.thumbnail.url) if v.thumbnail else None,
            "views": v.views,
            "likes": v.likes,
            "dislikes": v.dislikes,
            "comments": v.comments_count,
            "uploaded_by": v.user.username,
            "uploaded_by_username": v.user.username,
            "access_type": v.access_type,

            "can_watch": (
            v.access_type == "public"
           or (user and (is_member or user == v.user))),

            "show_join": (
                v.access_type == "members"
                and user
                and not is_member
            )
        })

    return JsonResponse({"videos": videos_data})

@csrf_exempt
def upload_video(request):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=400)

    title = request.POST.get("title", "").strip()
    description = request.POST.get("description", "").strip()

    if not title:
        return JsonResponse({"error": "Title is required"}, status=400)

    if "video" not in request.FILES:
        return JsonResponse({"error": "No video file provided"}, status=400)

    video_file = request.FILES["video"]
    thumbnail_file = request.FILES.get("thumbnail", None)

    access_type = request.POST.get("access_type", "public")

    video = Video.objects.create(
        user=user,
        title=title,
        description=description,
        video_file=video_file,
        access_type=access_type
    )

    if thumbnail_file:
        video.thumbnail = thumbnail_file
        video.save()

    return JsonResponse({
        "message": "Uploaded successfully",
        "id": video.id,
        "title": video.title,
        "description": video.description,
        "video_file": video.video_file.url,  
        "thumbnail": video.thumbnail.url if video.thumbnail else None,
        "likes": video.likes,
        "dislikes": video.dislikes,
        "views": video.views,
        "uploaded_at": video.uploaded_at.strftime("%Y-%m-%d %H:%M:%S"),
        "uploaded_by": user.username
    }, status=201)

@csrf_exempt
def watch_video(request, id):
    user = authenticate_token(request)
    video = get_object_or_404(Video, id=id)

    channel_id = video.user.id if video.user else None
    uploaded_by_username = video.user.username if video.user else "Unknown"

    can_watch = False
    if video.access_type == "public" or (user and video.user and user == video.user):
        can_watch = True
    elif video.access_type == "members" and user:
        can_watch = Membership.objects.filter(
            user=user,
            channel=video.user,
            is_paid=True
        ).exists()

    if video.access_type == "members" and not can_watch:
        action = "login" if not user else "join_membership"
        return JsonResponse(
            {"error": "Members only", "action": action, "channel": uploaded_by_username},
            status=401 if action=="login" else 403
        )

    return JsonResponse({
        "id": video.id,
        "title": video.title,
        "description": video.description,
        "video_url": request.build_absolute_uri(video.video_file.url),
        "thumbnail_url": request.build_absolute_uri(video.thumbnail.url) if video.thumbnail else None,
        "uploaded_by": uploaded_by_username,
        "access_type": video.access_type,
        "channel_id": video.user.id,
        "views": video.views,
        "likes": video.likes,
        "dislikes": video.dislikes,
        "is_uploader": user == video.user if user else False,
        "can_watch": can_watch
    })

@csrf_exempt
def get_single_video(request, video_id):
    video = get_object_or_404(Video, id=video_id)
    user = authenticate_token(request)

    if not user:
        return JsonResponse({"detail": "Authentication required"}, status=401)

    can_watch = True
    show_join = False
    if video.access_type == "members" and user != video.user:
        is_member = Membership.objects.filter(user=user, channel=video.user).exists()
        if not is_member:
            can_watch = False
            show_join = True

    liked = Like.objects.filter(user=user, video=video).exists()
    disliked = VideoDislike.objects.filter(user=user, video=video).exists()
    subscribed = Subscription.objects.filter(subscriber=user, channel=video.user).exists()

    return JsonResponse({
        "id": video.id,
        "title": video.title,
        "description": video.description,
        "uploaded_by": video.user.username,
        "video_url": request.build_absolute_uri(video.video_file.url),
        "thumbnail_url": request.build_absolute_uri(video.thumbnail.url) if video.thumbnail else None,
        "views": video.views,
        "likes": video.likes,
        "dislikes": video.dislikes,
        "liked": liked,
        "disliked": disliked,
        "subscribed": subscribed,
        "access_type": video.access_type,
        "can_watch": can_watch,
        "show_join": show_join,
        "channel_username": video.user.username,
    })

def list_user_videos(request):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    videos = Video.objects.filter(user=user)

    data = []
    for v in videos:
        data.append({
            "id": v.id,
            "title": v.title,
            "description": v.description,
            "views": v.views,
            "likes": v.likes,
            "dislikes": v.dislikes,
            "uploaded_at": v.uploaded_at.strftime("%Y-%m-%d %H:%M"),
            "video_url": request.build_absolute_uri(v.video_file.url) if v.video_file else "",
            "thumbnail_url": request.build_absolute_uri(v.thumbnail.url) if v.thumbnail else "",
            "access_type": v.access_type,
        })
    return JsonResponse({"videos": data})

def video_details(request, video_id):
    try:
        v = Video.objects.get(id=video_id)
    except Video.DoesNotExist:
        return JsonResponse({"error": "Video not found"}, status=404)

    data = {
        "id": v.id,
        "title": v.title,
        "description": v.description,
        "video_url": request.build_absolute_uri(v.video_file.url),
        "thumbnail_url": request.build_absolute_uri(v.thumbnail.url) if v.thumbnail else None,
        "uploaded_by": v.user.username if v.user else "Unknown",
    }
    return JsonResponse(data)

@csrf_exempt
def like_video(request, video_id):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error":"Unauthorized"}, status=401)

    video = get_object_or_404(Video, id=video_id)

    obj, created = Like.objects.get_or_create(
        user=user,
        video=video,
        defaults={"is_like": True}
    )

    if not created:
        if obj.is_like:
            obj.delete()
        else:
            obj.is_like = True
            obj.save()

    video.likes = Like.objects.filter(video=video, is_like=True).count()
    video.dislikes = Like.objects.filter(video=video, is_like=False).count()
    video.save()

    return JsonResponse({
        "likes": video.likes,
        "dislikes": video.dislikes
    })

@csrf_exempt
def dislike_video(request, video_id):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error":"Unauthorized"}, status=401)

    video = get_object_or_404(Video, id=video_id)

    obj, created = Like.objects.get_or_create(
        user=user,
        video=video,
        defaults={"is_like": False}
    )

    if not created:
        if not obj.is_like:
            obj.delete()
        else:
            obj.is_like = False
            obj.save()

    video.likes = Like.objects.filter(video=video, is_like=True).count()
    video.dislikes = Like.objects.filter(video=video, is_like=False).count()
    video.save()

    return JsonResponse({
        "likes": video.likes,
        "dislikes": video.dislikes
    })

@csrf_exempt
def increase_view(request, video_id):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=400)

    try:
        video = Video.objects.get(id=video_id)
    except Video.DoesNotExist:
        return JsonResponse({"error": "Video not found"}, status=404)

    video.views += 1
    video.save()
    return JsonResponse({"views": video.views})

@csrf_exempt
def add_comment(request, video_id):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=400)

    data = json.loads(request.body)
    text = data.get("text")
    parent_id = data.get("parent")

    if not text:
        return JsonResponse({"error": "Comment cannot be empty"}, status=400)

    video = get_object_or_404(Video, id=video_id)

    parent = None
    if parent_id:
        parent = get_object_or_404(Comment, id=parent_id)

    comment = Comment.objects.create(video=video, user=user, text=text,parent=parent)

    return JsonResponse({
        "id": comment.id,
        "text": comment.text,
        "user": user.username,
        "parent": parent_id,
        "created_at": comment.created_at.strftime("%Y-%m-%d %H:%M:%S")
    })

@csrf_exempt
def delete_comment(request, id):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    if request.method != "DELETE":
        return JsonResponse({"error": "Invalid method"}, status=400)

    try:
        c = Comment.objects.get(id=id)
    except Comment.DoesNotExist:
        return JsonResponse({"error": "Comment not found"}, status=404)

    if c.user != user and not user.is_superuser:
        return JsonResponse({"error": "Not allowed"}, status=403)

    c.delete()
    return JsonResponse({"success": True})

def list_comments(request, video_id):
    video = get_object_or_404(Video, id=video_id)

    comments = Comment.objects.filter(
        video=video,
        parent__isnull=True
    ).order_by('-created_at')

    data = []
    for c in comments:
        data.append({
            "id": c.id,
            "user": c.user.username if c.user else "Deleted User",
            "text": c.text,
            "created_at": c.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "replies": [
                {
                    "id": r.id,
                    "user": r.user.username if r.user else "Deleted User",
                    "text": r.text,
                    "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S")
                }
                for r in c.replies.all().order_by("created_at")
            ]
        })

    return JsonResponse({"comments": data})

@csrf_exempt
def subscribe_toggle(request, channel_username):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=400)

    channel = get_object_or_404(User, username=channel_username)

    if user == channel:
        return JsonResponse({"error": "Cannot subscribe to yourself"}, status=400)

    existing = Subscription.objects.filter(subscriber=user, channel=channel)

    if existing.exists():
        # Unsubscribe
        existing.delete()
        return JsonResponse({
            "message": "Unsubscribed",
            "subscribers": channel.my_subscribers.count()  
        })

    Subscription.objects.create(subscriber=user, channel=channel)
    return JsonResponse({
        "message": "Subscribed",
        "subscribers": channel.my_subscribers.count()
    })

@csrf_exempt
def update_video(request, video_id):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    if request.method not in ["POST", "PUT"]:
        return JsonResponse({"error": "Invalid method"}, status=400)

    video = get_object_or_404(Video, id=video_id, user=user)

    if request.content_type == "application/json":
        data = json.loads(request.body)
        title = data.get("title")
        description = data.get("description")
    else:
        title = request.POST.get("title")
        description = request.POST.get("description")

    if title:
        video.title = title
    if description:
        video.description = description

    if "video" in request.FILES:
        video.video_file = request.FILES["video"]

    if "thumbnail" in request.FILES:
        video.thumbnail = request.FILES["thumbnail"]

    video.save()

    return JsonResponse({
        "message": "Video updated",
        "video": {
            "id": video.id,
            "title": video.title,
            "description": video.description,
            "thumbnail": video.thumbnail.url if video.thumbnail else None,
            "video_file": video.video_file.url
        }
    })

@csrf_exempt
def delete_video(request, video_id):
    user = authenticate_token(request)
    if not user:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    if request.method != "DELETE":
        return JsonResponse({"error": "Invalid method"}, status=400)

    video = get_object_or_404(Video, id=video_id, user=user)

    video.delete()
    return JsonResponse({"message": "Video deleted"})

@csrf_exempt
@api_view(["GET"])
def user_info(request):
    user = authenticate_token(request)
    if not user:
        return Response({"error": "Unauthorized"}, status=401)

    return Response({
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "subscribers": user.my_subscribers.count()
    })
