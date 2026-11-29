from typing import Any

from django.contrib.auth.password_validation import (
    validate_password as django_validate_password,
)
from rest_framework.serializers import (
    CharField,
    EmailField,
    ModelSerializer,
    Serializer,
    ValidationError,
)

from apps.auths.models import User


class UserBaseSerializer(ModelSerializer):
    """Base serializer for the User model"""
    class Meta:
        """Meta data of the serializer"""
        model=User
        fields="__all__"
        

class UserSerializer(UserBaseSerializer):
     """Base data of serializer"""
     class Meta(UserBaseSerializer.Meta):
          """Meta data of the Serializer"""
          fields=(
                    "id",
                    "email",
                    "first_name",
                    "last_name"
                  )
      
          
class UserRegisterSerializer(UserBaseSerializer):
    """Serializer for creating a new user"""

    EMAIL_EXISTS_ERROR_MESSAGE="A user with this email already exists"
    class Meta(UserBaseSerializer.Meta):
            """Meta data of the serializer"""
            fields=(
                "id",
                "email",
                "first_name",
                "last_name",
                "password"
            )
            extra_kwargs={#noqa:RUF012
                 "password":{"write_only":True},
                 "email":{"validators":[]}
                 
            }
    def validate_email(self,value:str)->str:
         """Save the email in lower case and check that is unique"""
         email:str=value.lower()
         if User.objects.filter(email=email).exists():
              raise ValidationError(self.EMAIL_EXISTS_ERROR_MESSAGE)
         return email

    def validate_password(self,value:str)->str:
         """Check the password with AUTH_PASSWORD_VALIDATORS"""
         user:User=User(
              email=self.initial_data.get("email",""),
              first_name=self.initial_data.get("first_name",""),
              last_name=self.initial_data.get("last_name","")
         )
         django_validate_password(password=value,user=user)
         return value
    def create(self,validated_data:dict[str,Any])->User:
         """Create the user with one INSERT and a hashed password"""
         return User.objects.create_user(**validated_data)

class UserLoginSerializer(Serializer):
     """Serializer for user login"""
     INVALID_CREDENTIALS_MESSAGE="Invalid email or password"
     email=EmailField(required=True)
     password=CharField(required=True,write_only=True) 
     def validate_email(self,value:str)->str:
          """The email works in any case"""
          return value.lower()

     def validate(self,attrs:dict[str,Any])->dict[str,Any]:
          """Find the user.One message for all errors"""
          user:User|None=User.objects.filter(email=attrs["email"]).first()

          if(
               user is None
               or not user.check_password(raw_password=attrs["password"])
               or not user.is_active
             ):
               raise ValidationError(detail=self.INVALID_CREDENTIALS_MESSAGE)
          attrs["user"]=user
          return attrs

class UserUpdateSerializer(UserBaseSerializer):
     """Serializer for changing your own profile"""
     class Meta(UserBaseSerializer.Meta):
          """Meta data of the Serializer"""
          fields=(
               "first_name",
               "last_name"
          )
