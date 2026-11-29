from typing import Any

from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.request import Request as DRFRequest
from rest_framework.response import Response as DRFResponse
from rest_framework.status import (
    HTTP_200_OK,
    HTTP_201_CREATED,
)
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.abstracts.decorators import (
    validate_serializer_data,
)
from apps.abstracts.mixin import DRFResponseMixin
from apps.auths.models import User
from apps.auths.serializers import (
    UserLoginSerializer,
    UserRegisterSerializer,
    UserSerializer,
    UserUpdateSerializer,
)

ACCESS_TOKEN_HEADER="X-Access-Token"
REFRESH_TOKEN_HEADER="X-Refresh-Token"

class UserViewSet(DRFResponseMixin,ViewSet):
    """ViewSet for register, login and your own profile"""
    @action(
        methods=("POST",),
        detail=False,
        url_path="register",
        url_name="register",
        permission_classes=(AllowAny,)
    )
    @validate_serializer_data(serializer_class=UserRegisterSerializer)
    def register(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Create a new user"""
        serializer:UserRegisterSerializer=kwargs["serializer"]
        new_user:User=serializer.save()
        return self.get_drf_response(
            request=request,
            data=new_user,
            serializer_class=UserSerializer,
            status_code=HTTP_201_CREATED
        )
    @action(
            methods=("POST",),
            detail=False,
            url_path="login",
            url_name="login",
            permission_classes=(AllowAny,)
    )
    @validate_serializer_data(serializer_class=UserLoginSerializer)
    def login(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Login the user in the body,the token in the headers"""
        user:User=kwargs["validated_data"]["user"]
        refresh_token:RefreshToken=RefreshToken.for_user(user)

        return DRFResponse(
            data=UserSerializer(user).data,
            status=HTTP_200_OK,
            headers={
                ACCESS_TOKEN_HEADER:str(refresh_token.access_token),
                REFRESH_TOKEN_HEADER:str(refresh_token)
            },
        )

    @action(
        methods=("GET","PATCH",),
        detail=False,
        url_path="me",
        url_name="me"
    )
    def me(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Get-your profile / Patch -change your first and last name"""
        if request.method=="PATCH":
            return self._update_me(request,object=request.user)
        return self.get_drf_response(
            request=request,
            data=request.user,
            serializer_class=UserSerializer
        )
    @validate_serializer_data(serializer_class=UserUpdateSerializer)
    def _update_me(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Save the new first name and last name"""
        serializer:UserUpdateSerializer=kwargs["serializer"]
        updated_user:User=serializer.save()
        return self.get_drf_response(
            request=request,
            data=updated_user,
            serializer_class=UserSerializer
        )
class TokenRefreshHeaderView(TokenRefreshView):
    """Refresh token in the body->a new access token in the header"""
    def post(self,request:DRFRequest,*args:Any,**kwargs:Any)->DRFResponse:
        """Move the new access token from the body to the header"""
        response:DRFResponse=super().post(request,*args,**kwargs)
        response[ACCESS_TOKEN_HEADER]=response.data.pop("access")
        return response
        