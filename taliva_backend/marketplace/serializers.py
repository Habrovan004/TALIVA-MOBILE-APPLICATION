from rest_framework import serializers

from .models import Listing, ListingAvailability, ListingCategory, ListingDestination


class ListingCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingCategory
        fields = ["id", "name", "slug", "is_active"]
        read_only_fields = ["id"]


class ListingDestinationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingDestination
        fields = ["id", "name", "region", "country"]
        read_only_fields = ["id"]


class ListingSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=ListingCategory.objects.filter(is_active=True),
    )
    destinations = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=ListingDestination.objects.all(),
    )

    class Meta:
        model = Listing
        fields = [
            "id",
            "organization",
            "category",
            "destinations",
            "title",
            "description",
            "price",
            "currency",
            "duration_hours",
            "capacity",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "organization", "created_at", "updated_at"]

    def validate_currency(self, value):
        if value.upper() != "TZS":
            raise serializers.ValidationError("The initial market supports TZS only.")
        return value.upper()


class ListingAvailabilitySerializer(serializers.ModelSerializer):
    available_capacity = serializers.IntegerField(min_value=1)
    start_time = serializers.TimeField(required=True, allow_null=False)

    class Meta:
        model = ListingAvailability
        fields = [
            "id",
            "listing",
            "start_date",
            "start_time",
            "end_date",
            "total_capacity",
            "available_capacity",
        ]
        read_only_fields = ["id", "listing", "total_capacity"]


class PublicListingAvailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingAvailability
        fields = ["id", "start_date", "start_time", "end_date", "available_capacity"]
        read_only_fields = fields


class ListingAvailabilityStartTimeSerializer(serializers.Serializer):
    start_time = serializers.TimeField(required=True, allow_null=False)

    def to_internal_value(self, data):
        if hasattr(data, "keys"):
            unexpected = set(data.keys()) - {"start_time"}
            if unexpected:
                raise serializers.ValidationError(
                    {key: ["This field is not accepted."] for key in sorted(unexpected)}
                )
        return super().to_internal_value(data)
