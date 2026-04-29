import os
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from .models import Diagnosis
from .serializers import DiagnosisSerializer, DiagnosisCreateSerializer
from .auth_middleware import jwt_required
from .rabbit import publish_diagnosis_job


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    return Response({'status': 'ok', 'service': 'api-service'})


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def diagnosis_list(request):

    # ── GET — list all diagnoses for this user ──────────────────────────
    if request.method == 'GET':
        from .auth_middleware import get_user_from_token
        user_data = get_user_from_token(request)
        if not user_data:
            return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

        diagnoses = Diagnosis.objects.filter(user_id=user_data['id'])
        serializer = DiagnosisSerializer(diagnoses, many=True, context={'request': request})
        return Response(serializer.data)

    # ── POST — create a new diagnosis ───────────────────────────────────
    if request.method == 'POST':
        from .auth_middleware import get_user_from_token
        user_data = get_user_from_token(request)
        if not user_data:
            return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

        serializer = DiagnosisCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        diagnosis = serializer.save(user_id=user_data['id'])

        # Publish to RabbitMQ for async processing
        published = publish_diagnosis_job(
            diagnosis_id=diagnosis.id,
            image_path=diagnosis.image.name,
        )

        if not published:
            diagnosis.status = 'failed'
            diagnosis.error_message = 'Failed to queue job'
            diagnosis.save()

        return Response(
            DiagnosisSerializer(diagnosis, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )


@api_view(['GET', 'DELETE'])
@permission_classes([AllowAny])
def diagnosis_detail(request, pk):
    from .auth_middleware import get_user_from_token
    user_data = get_user_from_token(request)
    if not user_data:
        return Response({'error': 'Authentication required'}, status=status.HTTP_401_UNAUTHORIZED)

    try:
        diagnosis = Diagnosis.objects.get(pk=pk, user_id=user_data['id'])
    except Diagnosis.DoesNotExist:
        return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = DiagnosisSerializer(diagnosis, context={'request': request})
        return Response(serializer.data)

    if request.method == 'DELETE':
        diagnosis.image.delete(save=False)
        diagnosis.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['POST'])
@permission_classes([AllowAny])
def diagnosis_result_callback(request):
    """
    Called by DL worker to update a diagnosis result.
    Internal endpoint — no user auth needed, only called service-to-service.
    """
    diagnosis_id = request.data.get('diagnosis_id')
    disease = request.data.get('disease')
    confidence = request.data.get('confidence')
    error = request.data.get('error')

    try:
        diagnosis = Diagnosis.objects.get(pk=diagnosis_id)
        if error:
            diagnosis.status = 'failed'
            diagnosis.error_message = error
        else:
            diagnosis.status = 'done'
            diagnosis.disease = disease
            diagnosis.confidence = confidence
        diagnosis.save()
        return Response({'message': 'updated'})
    except Diagnosis.DoesNotExist:
        return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)