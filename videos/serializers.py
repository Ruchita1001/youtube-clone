from rest_framework import serializers
from .models import Video

class VideoSerializer(serializers.ModelSerializer):
    video_file = serializers.SerializerMethodField()
    thumbnail = serializers.SerializerMethodField()

    class Meta:
        model = Video
        fields = '__all__'

    def get_video_file(self, obj):
        request = self.context.get("request")
        if obj.video_file:
            return request.build_absolute_uri(obj.video_file.url)
        return None

    def get_thumbnail(self, obj):
        request = self.context.get("request")
        if obj.thumbnail:
            return request.build_absolute_uri(obj.thumbnail.url)
        return None
