from typing import Any

from django.db.models import Count, Q, QuerySet
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.viewsets import ViewSet

from apps.abstracts.decorators import find_queryset_object_by_query_pk
from apps.abstracts.mixin import CachedListMixin, DRFResponseMixin
from apps.blog.constants import (
    CACHE_TIMEOUT_SECONDS,
    TAGS_CACHE_KEY,
)
from apps.blog.models import Category, Post, StatusType, Tag
from apps.blog.pagination import PostPagination
from apps.blog.serializer import (
    CategorySerializer,
    PostDetailSerializer,
    PostListSerializer,
    TagSerializer,
)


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

class PostViewSet(DRFResponseMixin,ViewSet):
    """Posts and their comments"""
    permission_classes=(IsAuthenticatedOrReadOnly,)

    def get_posts_with_relation(self)->QuerySet[Post]:
        """Posts with author,category,tags and comments"""
        return(
            Post.objects.select_related("author","category").prefetch_related("tags").annotate(comments_count=Count("comments"))
        )

    def get_visible_posts(self,request:DRFRequest)->QuerySet[Post]:
        """Published posts for everyone + your own drafts"""
        visible_filter:Q=Q(status=StatusType.PUBLISHED)
        if request.user.is_authenticated:
            visible_filter |=Q(author=request.user)
        return self.get_posts_with_relation().filter(visible_filter)

    def list(self,request:DRFRequest, *args:Any,**kwargs:Any)->DRFResponse:
        """Publushed posts,newest first,10 per page"""
        posts:QuerySet[Post]=self.get_posts_with_relation().filter(
            status=StatusType.PUBLISHED
        )
        category_slug:str| None=request.query_params.get("category")
        if category_slug:
            posts=posts.filter(category__slug=category_slug)

        return self.get_drf_response(
            request=request,
            data=posts.order_by("-created_at","-id"),
            serializer_class=PostListSerializer,
            many=True,
            paginator=PostPagination(),
        )
    @find_queryset_object_by_query_pk(queryset=get_visible_posts,entity_name="Post")
    def retrieve(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """One post,a draft only for its author"""
        post:Post=kwargs["object"]
        return self.get_drf_response(
            request=request,
            data=post,
            serializer_class=PostDetailSerializer
        )

