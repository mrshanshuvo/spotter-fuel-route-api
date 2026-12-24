from rest_framework import serializers


class RouteRequestSerializer(serializers.Serializer):
    start = serializers.CharField(
        max_length=200,
        help_text="Start location within the USA (e.g. 'New York, NY' or '40.7128,-74.0060').",
    )
    finish = serializers.CharField(
        max_length=200,
        help_text="Finish location within the USA (e.g. 'Los Angeles, CA' or '34.0522,-118.2437').",
    )
