from rest_framework import serializers


class DatasetUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    name = serializers.CharField(required=False, allow_blank=True)


class RunRequestSerializer(serializers.Serializer):
    dataset_id = serializers.CharField()
    run_label = serializers.CharField(required=False, allow_blank=True)
    async_mode = serializers.BooleanField(required=False, default=False)
