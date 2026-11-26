from rest_framework import serializers

from .models import Booking, BookingParticipant, BookingStatusHistory


class StrictInputMixin:
    def to_internal_value(self, data):
        if hasattr(data, "keys"):
            allowed = {field.field_name for field in self._writable_fields}
            unexpected = set(data.keys()) - allowed
            if unexpected:
                raise serializers.ValidationError(
                    {key: ["This field is not accepted."] for key in sorted(unexpected)}
                )
        return super().to_internal_value(data)


class BookingParticipantInputSerializer(StrictInputMixin, serializers.Serializer):
    full_name = serializers.CharField(max_length=255, allow_blank=False, trim_whitespace=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)


class BookingCreateSerializer(StrictInputMixin, serializers.Serializer):
    listing_id = serializers.IntegerField(min_value=1)
    availability_id = serializers.IntegerField(min_value=1)
    participant_count = serializers.IntegerField(min_value=1)
    participants = BookingParticipantInputSerializer(many=True, allow_empty=False, max_length=100)

    def validate(self, attrs):
        if attrs["participant_count"] != len(attrs["participants"]):
            raise serializers.ValidationError(
                {"participants": "Provide one participant record for each participant."}
            )
        return attrs


class BookingReasonSerializer(StrictInputMixin, serializers.Serializer):
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


class BookingParticipantSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookingParticipant
        fields = ["id", "full_name", "email", "phone"]


class BookingStatusHistorySerializer(serializers.ModelSerializer):
    actor_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = BookingStatusHistory
        fields = ["id", "previous_status", "new_status", "actor_id", "reason", "created_at"]


class BookingSerializer(serializers.ModelSerializer):
    listing_title = serializers.CharField(source="listing.title", read_only=True)
    organization_id = serializers.IntegerField(source="listing.organization_id", read_only=True)
    availability_start_date = serializers.DateField(
        source="availability.start_date", read_only=True
    )
    availability_start_time = serializers.TimeField(
        source="availability.start_time", read_only=True, allow_null=True
    )
    availability_end_date = serializers.DateField(source="availability.end_date", read_only=True)
    participants = BookingParticipantSerializer(many=True, read_only=True)
    status_history = BookingStatusHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "customer_id",
            "listing_id",
            "listing_title",
            "organization_id",
            "availability_id",
            "availability_start_date",
            "availability_start_time",
            "availability_end_date",
            "participant_count",
            "participants",
            "status",
            "payment_status",
            "price_snapshot",
            "currency",
            "expires_at",
            "created_at",
            "updated_at",
            "status_history",
        ]
        read_only_fields = fields
