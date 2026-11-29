from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.blog.views import CategoryViewSet, TagViewSet

router=DefaultRouter(trailing_slash=False)
router.register(prefix="categories",viewset=CategoryViewSet,basename="category")
router.register(prefix="tags",viewset=TagViewSet,basename="tag")
urlpatterns=[
    path("v1/",include(router.urls)),
]