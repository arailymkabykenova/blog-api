from typing import Any

from rest_framework.permissions import AllowAny
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.viewsets import ViewSet

from apps.abstracts.mixin import CachedListMixin
from apps.blog.constants import (
    CACHE_TIMEOUT_SECONDS,
    TAGS_CACHE_KEY,
)
from apps.blog.models import Category, Tag
from apps.blog.serializer import CategorySerializer, TagSerializer


class CategoryViewSet(CachedListMixin,ViewSet):
    """Categories only the list from the cache"""

    permission_classes=(AllowAny,)
    def list(self,request:DRFRequest,*args:Any,**kwrgs:Any)->DRFResponse:
        "All categories from A to Z"
        return self.get_cached_list_response(
            request=request,
            queryset=Category.objects.order_by("name"),
            serializer_class=CategorySerializer,
            cache_key=TAGS_CACHE_KEY,
            cache_timeout=CACHE_TIMEOUT_SECONDS
        )

class TagViewSet(CachedListMixin,ViewSet):
    """Tags only the list from the cache"""

    permission_classes=(AllowAny,)
    def list(self,request:DRFRequest,*args:Any,**kwrgs:Any)->DRFResponse:
        "All tag from A to Z"
        return self.get_cached_list_response(
            request=request,
            queryset=Tag.objects.order_by("name"),
            serializer_class=TagSerializer,
            cache_key=TAGS_CACHE_KEY,
            cache_timeout=CACHE_TIMEOUT_SECONDS
        )


