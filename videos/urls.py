from django.urls import path
from . import admin_views
from . import views

urlpatterns = [
    path('upload/', views.upload_video),
    path("list_all/", views.list_all_videos),
    path("mine/", views.list_user_videos),
    path("video/<int:video_id>/", views.get_single_video),
    path("details/<int:video_id>/", views.video_details),
    path("video/<int:video_id>/view/", views.increase_view),
    path("video/<int:video_id>/like/", views.like_video),
    path("video/<int:video_id>/dislike/", views.dislike_video),
    path("video/<int:video_id>/comment/", views.add_comment),
    path("video/<int:video_id>/comments/", views.list_comments),
    path("comments/delete/<int:id>/", views.delete_comment),
    path("channel/<str:channel_username>/subscribe/", views.subscribe_toggle),
    path("update/<int:video_id>/", views.update_video),
    path("delete/<int:video_id>/", views.delete_video),
    path("admin/user/<int:id>/videos/", admin_views.admin_user_videos),
    path("admin/video/<int:id>/delete/", admin_views.admin_delete_video),
    path("admin/comment/<int:id>/delete/", admin_views.admin_delete_comment),
    path("admin/user/<int:id>/totals/", admin_views.admin_user_totals),
    path('user/info/',views.user_info),
    path("video/<int:id>/",views. watch_video),
    path("membership/create/<str:username>/", views.create_membership_order),
    path("membership/verify/", views.verify_membership_payment),

  
    path("admin/memberships/overview/", admin_views.admin_membership_overview),
    path("admin/memberships/",admin_views.admin_all_memberships),
    path("admin/user/<int:id>/memberships/",admin_views.admin_user_memberships),

]
