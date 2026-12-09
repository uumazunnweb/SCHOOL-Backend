from rest_framework import serializers

from .models import Account, LoginEvent, RefreshSession


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ["id", "member_number", "full_name", "email", "phone", "email_verified", "phone_verified", "account_type",
                  "status", "is_platform_owner", "must_change_password", "language", "dob", "gender", "address", "bio", "photo", "date_joined"]
        read_only_fields = fields


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ["full_name", "photo", "language", "dob", "gender", "address", "bio"]


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=200)
    email = serializers.EmailField(required=False, allow_blank=True)           # optional
    phone = serializers.CharField(max_length=25)                                # required
    address = serializers.CharField(max_length=300)                             # required
    password = serializers.CharField(write_only=True, max_length=128)
    # No account_type here: everybody registers as a plain member. Roles are given only by the school admin.
    confirm_not_duplicate = serializers.BooleanField(required=False, default=False)


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField()
    password = serializers.CharField()


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RefreshSession
        fields = ["id", "device", "ip", "created_at", "last_used_at", "expires_at"]


class LoginEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginEvent
        fields = ["id", "success", "reason", "ip", "device", "created_at"]
