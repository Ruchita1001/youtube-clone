from django.urls import path
from .views import get_users
from .views import get_users, create_user, update_user, delete_user, get_single_user
from . import views
from .views import user_info

urlpatterns = [
    path('register/', views.register_view, name='register_api'),
    path('login/', views.login_view, name='login_api'),
    path('user/info/',user_info, name='user_info'),
    path("logout/",views.logout_user, name="logout"),
    path('users/', get_users),
    path('users/create/', create_user),
    path('users/<int:id>/', get_single_user),
    path('users/update/<int:id>/', update_user),
    path('users/delete/<int:id>/', delete_user)
]
