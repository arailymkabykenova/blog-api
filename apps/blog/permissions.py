from typing import Any

from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request as DRFRequest

from apps.blog.models import Post


class IsPostAuthorOrStaffForDelete(BasePermission):
    """Read-everyone/change-only the author/delete-the author or a staff user"""

    message="Permission denied!You are not the author of this post"
    def has_object_permission(self,request:DRFRequest,view:Any,obj:Post)->bool:
        """Return true if the user may work with this post"""

        if request.method in SAFE_METHODS:
            return True
        is_author:bool=obj.author_id==request.user.id
        if request.method=="DELETE":
            return is_author or request.user.is_staff
        return is_author