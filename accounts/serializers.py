from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import Address, User, UserProfile


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ["username", "email", "password", "first_name", "last_name"]
    def validate_email(self, v):
        if User.objects.filter(email__iexact=v).exists():
            raise serializers.ValidationError("Email already registered.")
        return v.lower()
    def validate(self, d):
        validate_password(d["password"], User(username=d["username"], email=d["email"]))
        return d
    def create(self, d):
        u = User.objects.create_user(**d)
        UserProfile.objects.create(user=u)
        return u


class ProfileSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(source="profile.phone", required=False, allow_blank=True)
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "phone", "email_verified"]
        read_only_fields = ["id", "username", "email", "email_verified"]
    def update(self, inst, d):
        phone = d.pop("profile", {}).get("phone")
        inst = super().update(inst, d)
        if phone is not None:
            p, _ = UserProfile.objects.get_or_create(user=inst); p.phone = phone; p.save()
        return inst


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        exclude = ["user"]
