from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Ticket, Reply


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ["id", "username", "password"]

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
        )


class UserOutSerializer(serializers.ModelSerializer):
    role = serializers.CharField(source="profile.role", read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "role"]


class TicketSerializer(serializers.ModelSerializer):
    owner_id = serializers.IntegerField(source="owner.id", read_only=True)

    class Meta:
        model = Ticket
        fields = ["id", "subject", "description", "status", "owner_id"]
        read_only_fields = ["owner_id"]


class ReplySerializer(serializers.ModelSerializer):
    ticket_id = serializers.IntegerField(source="ticket.id", read_only=True)

    class Meta:
        model = Reply
        fields = ["id", "ticket_id", "author", "text", "created_at"]
        read_only_fields = ["ticket_id", "created_at"]