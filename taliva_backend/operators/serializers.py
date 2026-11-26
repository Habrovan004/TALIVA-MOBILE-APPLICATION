from rest_framework import serializers

from .models import (
    OperatorMembership,
    OperatorOrganization,
)


class OperatorOrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperatorOrganization
        fields = [
            "id",
            "legal_name",
            "trading_name",
            "email",
            "phone",
            "country",
            "region",
            "address",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "status", "created_at"]


class OperatorApplicationCreateSerializer(serializers.Serializer):
    organization = OperatorOrganizationSerializer()


class OperatorApplicationReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approved", "rejected"])
    review_notes = serializers.CharField(max_length=2000, allow_blank=True)


class OperatorMembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperatorMembership
        fields = ["id", "user", "role", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_is_active(self, value):
        if value is False:
            raise serializers.ValidationError(
                "Use membership removal workflow; inactive creation is not supported."
            )
        return value


class OperatorVerificationReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approved", "rejected", "suspended"])
    notes = serializers.CharField(max_length=2000, allow_blank=True)
