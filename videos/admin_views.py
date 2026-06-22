from rest_framework.decorators import api_view
from rest_framework.response import Response
from accounts.auth import authenticate_token
from django.contrib.auth.models import User
from .models import Video, Comment
from django.db.models import Count
from videos.models import Video, Comment, Subscription, Like, VideoDislike
from videos.models import Membership
from django.db.models import Sum

@api_view(['GET'])
def admin_membership_overview(request):
    admin = authenticate_token(request)
    if not admin or not admin.is_superuser:
        return Response({"error": "Unauthorized"}, 401)

    total_members = Membership.objects.filter(is_paid=True).count()
    pending_members = Membership.objects.filter(is_paid=False).count()

    return Response({
        "total_active_members": total_members,
        "pending_payments": pending_members
    })

@api_view(['GET'])
def admin_user_memberships(request, id):
    admin = authenticate_token(request)
    if not admin or not admin.is_superuser:
        return Response({"error": "Unauthorized"}, 401)

    memberships = Membership.objects.filter(user_id=id).select_related("channel")

    return Response({
        "username": memberships.first().user.username if memberships.exists() else "",
        "memberships": [
            {
                "channel": m.channel.username,
                "status": "Paid" if m.is_paid else "Pending",
                "joined_at": m.joined_at
            }
            for m in memberships
        ]
    })

@api_view(['GET'])
def admin_all_memberships(request):
    admin = authenticate_token(request)
    if not admin or not admin.is_superuser:
        return Response({"error": "Unauthorized"}, 401)

    memberships = Membership.objects.select_related("user", "channel").order_by("-joined_at")

    return Response([
        {
            "id": m.id,
            "member": m.user.username,
            "channel": m.channel.username,
            "status": "Paid" if m.is_paid else "Pending",
            "order_id": m.order_id,
            "payment_id": m.payment_id,
            "joined_at": m.joined_at
        }
        for m in memberships
    ])

@api_view(['GET'])
def admin_user_videos(request,id):
    admin = authenticate_token(request)
    if not admin or not admin.is_superuser:
        return Response({"error":"Unauthorized"},401)

    user = User.objects.get(id=id)
    videos = Video.objects.filter(user=user)

    return Response([{
        "id":v.id,
        "title":v.title,
        "description": v.description,
        "video":v.video_file.url,
        "thumbnail":v.thumbnail.url if v.thumbnail else None,
        "likes":v.video_likes.count(),
        "dislikes":v.dislikes,
        "views":v.views,
        "comments":[
            {"id":c.id,"text":c.text}
            for c in v.comments.all()
        ]
    } for v in videos])

@api_view(['DELETE'])
def admin_delete_video(request,id):
    admin = authenticate_token(request)
    if not admin or not admin.is_superuser:
        return Response({"error":"Unauthorized"},401)

    Video.objects.get(id=id).delete()
    return Response({"message":"Video deleted"})


@api_view(['DELETE'])
def admin_delete_comment(request,id):
    admin = authenticate_token(request)
    if not admin or not admin.is_superuser:
        return Response({"error":"Unauthorized"},401)

    Comment.objects.get(id=id).delete()
    return Response({"message":"Comment deleted"})

@api_view(['GET'])
def admin_user_totals(request, id):
    admin = authenticate_token(request)
    if not admin or not admin.is_superuser:
        return Response({"error": "Unauthorized"}, 401)

    user = User.objects.get(id=id)
    total_videos = Video.objects.filter(user=user).count()
    total_comments = Comment.objects.filter(video__user=user).count()
    total_likes = Like.objects.filter(video__user=user).count()
    total_dislikes = VideoDislike.objects.filter(video__user=user).count()
    total_subscribers = Subscription.objects.filter(channel=user).count()

    return Response({
        "username": user.username,
        "total_videos": total_videos,
        "total_likes": total_likes,
        "total_dislikes": total_dislikes,
        "total_comments": total_comments,
        "total_subscribers": total_subscribers
    })
