from typing import Any

from django.db.models import Count, Q, QuerySet
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.status import HTTP_200_OK, HTTP_201_CREATED, HTTP_204_NO_CONTENT
from rest_framework.viewsets import ViewSet

from apps.abstracts.decorators import (
    find_queryset_object_by_query_pk,
    validate_serializer_data,
)
from apps.abstracts.mixin import CachedListMixin, DRFResponseMixin
from apps.blog.constants import (
    CACHE_TIMEOUT_SECONDS,
    CATEGORIES_CACHE_KEY,
    TAGS_CACHE_KEY,
)
from apps.blog.tasks import send_new_comment_email
from apps.blog.models import Category, Comment, Post, StatusType, Tag
from apps.blog.pagination import PostPagination
from apps.blog.permissions import IsPostAuthorOrStaffForDelete
from apps.blog.serializer import (
    CategorySerializer,
    CommentCreateSerializer,
    CommentSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.utils import make_unique_post_slug


class CategoryViewSet(CachedListMixin,ViewSet):
    """Categories only the list from the cache"""

    permission_classes=(AllowAny,)
    def list(self,request:DRFRequest,*args:Any,**kwrgs:Any)->DRFResponse:
        "All categories from A to Z"
        return self.get_cached_list_response(
            request=request,
            queryset=Category.objects.order_by("name"),
            serializer_class=CategorySerializer,
            cache_key=CATEGORIES_CACHE_KEY,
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
    permission_classes=(IsAuthenticatedOrReadOnly,IsPostAuthorOrStaffForDelete)
    published_posts=Post.objects.filter(status=StatusType.PUBLISHED)
    def get_posts_with_relations(self)->QuerySet[Post]:
        """Posts with author,category,tags and comments"""
        return(
            Post.objects.select_related("author","category").prefetch_related("tags").annotate(comments_count=Count("comments"))
        )

    def get_visible_posts(self,request:DRFRequest)->QuerySet[Post]:
        """Published posts for everyone + your own drafts"""
        visible_filter:Q=Q(status=StatusType.PUBLISHED)
        if request.user.is_authenticated:
            visible_filter |=Q(author=request.user)
        return self.get_posts_with_relations().filter(visible_filter)
    
    def get_post_detail_response(self,request:DRFRequest,post:Post,status_code:int=HTTP_200_OK)->DRFResponse:
        """Read the saved post agin with relations and comments"""
        post_with_relations:Post=self.get_posts_with_relations().get(pk=post.pk)
        return self.get_drf_response(
            request=request,
            data=post_with_relations,
            serializer_class=PostDetailSerializer,
            status_code=status_code
        )

    def list(self,request:DRFRequest, *args:Any,**kwargs:Any)->DRFResponse:
        """Publushed posts,newest first,10 per page"""
        posts:QuerySet[Post]=self.get_posts_with_relations().filter(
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
    @validate_serializer_data(serializer_class=PostWriteSerializer)
    def create(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Create a post,author our current user"""
        serializer:PostWriteSerializer=kwargs["serializer"]
        new_post:Post=serializer.save(
            author=request.user,
            slug=make_unique_post_slug(title=serializer.validated_data["title"],),
        )
        return self.get_post_detail_response(
            request=request,
            post=new_post,
            status_code=HTTP_201_CREATED
        )
    @find_queryset_object_by_query_pk(queryset=get_visible_posts,entity_name="Post")
    @validate_serializer_data(serializer_class=PostWriteSerializer)
    def partial_update(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Change the post - only author(slug doesn't change)"""
        post:Post=kwargs["object"]
        self.check_object_permissions(request,post)
        serializer:PostWriteSerializer=kwargs["serializer"]
        updated_post:Post=serializer.save()
        return self.get_post_detail_response(request=request,post=updated_post)

    @find_queryset_object_by_query_pk(queryset=get_visible_posts,entity_name="Post")
    def destroy(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Delete the post(author or staff)"""
        post:Post=kwargs["object"]
        self.check_object_permissions(request,post)
        post.delete()
        return DRFResponse(status=HTTP_204_NO_CONTENT)
    @action(
        methods=("GET","POST"),
        detail=True,
        url_path="comments",
        url_name="comments"
    )
    @find_queryset_object_by_query_pk(queryset=published_posts,entity_name="Post")
    def comments(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Get-comments of published posts and POST-add comment"""
        post:Post=kwargs["object"]
        if request.method=="POST":
            return self._create_comment(request,post=post)

        return self.get_drf_response(
            request=request,
            data=post.comments.select_related("author").order_by("created_at","id"),
            serializer_class=CommentSerializer,
            many=True,
        )
    @validate_serializer_data(serializer_class=CommentCreateSerializer)
    def _create_comment(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Save the comment"""
        post:Post=kwargs["post"]
        serializer:CommentCreateSerializer=kwargs["serializer"]
        new_comment:Comment=serializer.save(post=post,author=request.user)
        if post.author_id!=request.user.id:
            send_new_comment_email.delay(new_comment.id)

        return self.get_drf_response(
            request=request,
            data=new_comment,
            serializer_class=CommentSerializer,
            status_code=HTTP_201_CREATED
        )