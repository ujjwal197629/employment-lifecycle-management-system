from rest_framework.views import APIView
from rest_framework.viewsets import ReadOnlyModelViewSet

from .serializers import AppConfigSerializer, PageSerializer
from .models import AppConfiguration, Page
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.decorators import action
from django.conf import settings


class AppConfigView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        config = AppConfiguration.objects.get()
        serializer = AppConfigSerializer(config, context={"request": request})
        res = serializer.data
        # res["current_version"] = settings.APP_VERSION
        # res["file"] = settings.APP_URL
        return Response(res)
        # return Response(serializer.data)


class PageViewSet(ReadOnlyModelViewSet):
    queryset = Page.objects.all()
    serializer_class = PageSerializer
    lookup_field = "slug"
    permission_classes = [AllowAny]

    @action(detail=False, methods=["GET"], url_path="privacy-policy")
    def privacy_policy(self, request):
        obj = Page.objects.get(slug="privacy-policy")
        serializer = self.get_serializer(obj)
        return Response(serializer.data)

    @action(detail=False, methods=["GET"], url_path="terms-and-conditions")
    def terms_and_conditions(self, request):
        obj = Page.objects.get(slug="terms-and-conditions")
        serializer = self.get_serializer(obj)
        return Response(serializer.data)
