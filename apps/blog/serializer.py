from rest_framework.serializers import IntegerField, ModelSerializer

from apps.auths.models import User
from apps.blog.models import Category, Comment, Post, Tag


class AuthorSerializer(ModelSerializer):
    """Short user data inside a post or a comment"""
    class Meta:
        """Meta data of the Serializer"""

        model=User
        fields=(
            "id",
            "first_name",
            "last_name"
        )

class CategorySerializer(ModelSerializer):
    """Serializer for categories"""

    class Meta:
        """Meta data of the Serializer"""

        model=Category
        fields=(
            "id",
            "name",
            "slug"
        )


class TagSerializer(ModelSerializer):
    """Serializer for tags"""

    class Meta:
        """Meta data of the Serializer"""

        model=Tag
        fields=(
            "id",
            "name",
            "slug"
        )



class PostBaseSerializer(ModelSerializer):
    """Base Serializer for post model"""

    class Meta:
        """Meta data of the Serializer"""

        model=Post
        fields="__all__"


class PostListSerializer(PostBaseSerializer):
    """A post in the list-objects instead of ids"""
    author=AuthorSerializer(read_only=True)
    category=CategorySerializer(read_only=True)
    tags=TagSerializer(many=True,read_only=True)
    comments_count=IntegerField(read_only=True)

    class Meta(PostBaseSerializer.Meta):
        """Meta data of the Serializer"""

        
        fields=(
            "id",
            "title",
            "slug",
            "author",
            "category",
            "tags",
            "comments_count",
            "created_at"
        )


class PostDetailSerializer(PostListSerializer):
    """One post-the list fields+body and updated_at"""

    class Meta(PostListSerializer.Meta):
        """Meta data of the Serializer"""
        fields=(*PostListSerializer.Meta.fields,"body","updated_at")

class PostWriteSerializer(PostBaseSerializer):
    """Input for creating and changing a post"""
    class Meta(PostBaseSerializer.Meta):
        """Meta data of the Serializer"""

        fields=(
            "title",
            "body",
            "category",
            "tags",
            "status"
        )

class CommentSerializer(ModelSerializer):
    """A comment in the answer"""
    author=AuthorSerializer(read_only=True)

    class Meta:
        """Meta data of the serializer"""

        model=Comment
        fields=(
            "id",
            "author",
            "body",
            "created_at"
        )

class CommentCreateSerializer(ModelSerializer):
    """Input for a new comment"""
    class Meta:
        """Meta data of the Serializer"""
        model=Comment
        fields=("body",)
