from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Video, Comment, Subscription

admin.site.register(Video)
admin.site.register(Comment)
admin.site.register(Subscription)
