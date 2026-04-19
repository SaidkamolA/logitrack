from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Profile

User = get_user_model()


class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = (
            "company_name",
            "tax_id",
            "address",
            "city",
            "region",
            "country",
            "avatar",
        )


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "username",
            "phone",
            "role",
            "is_driver_approved",
            "preferred_language",
            "one_id_sub",
            "profile",
        )
        read_only_fields = fields


class ProfileInlineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ("company_name", "tax_id", "address", "city", "region", "country")


class UserMePatchSerializer(serializers.ModelSerializer):
    profile = ProfileInlineSerializer(required=False)

    class Meta:
        model = User
        fields = ("phone", "preferred_language", "profile")

    def to_representation(self, instance):
        return UserSerializer(instance, context=self.context).data

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", None)
        for k, v in validated_data.items():
            setattr(instance, k, v)
        instance.save()
        if profile_data:
            prof = instance.profile
            for k, v in profile_data.items():
                setattr(prof, k, v)
            prof.save()
        return instance


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    profile = ProfileSerializer(required=False)

    class Meta:
        model = User
        fields = ("email", "username", "password", "phone", "role", "preferred_language", "profile")

    def validate_role(self, value):
        if value == User.Role.ADMIN:
            raise serializers.ValidationError("Cannot register as admin via public API.")
        return value

    def create(self, validated_data):
        profile_data = validated_data.pop("profile", None)
        password = validated_data.pop("password")
        if not validated_data.get("username"):
            validated_data["username"] = validated_data["email"].split("@")[0][:150]
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        if profile_data:
            for k, v in profile_data.items():
                setattr(user.profile, k, v)
            user.profile.save()
        return user
