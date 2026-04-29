from rest_framework import serializers
from .models import Diagnosis


class DiagnosisSerializer(serializers.ModelSerializer):
    class Meta:
        model = Diagnosis
        fields = (
            'id', 'user_id', 'image', 'status',
            'disease', 'confidence', 'error_message',
            'created_at', 'updated_at',
        )
        read_only_fields = (
            'id', 'user_id', 'status', 'disease',
            'confidence', 'error_message', 'created_at', 'updated_at',
        )


class DiagnosisCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Diagnosis
        fields = ('image',)