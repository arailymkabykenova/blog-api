from rest_framework.pagination import PageNumberPagination

from apps.blog.constants import POSTS_PAGE_SIZE


class PostPagination(PageNumberPagination):
    """10 posts per page(?page=2 gives the next page )"""
    page_size=POSTS_PAGE_SIZE