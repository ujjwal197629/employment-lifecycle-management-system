from core.libs.serializers import CustomModelSerializer
from .models import AppConfiguration, Page


class AppConfigSerializer(CustomModelSerializer):
    class Meta:
        model = AppConfiguration
        exclude = ["id"]


class PageSerializer(CustomModelSerializer):
    class Meta:
        model = Page
        fields = "__all__"
