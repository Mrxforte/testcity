from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.response import Response
from data.ai.teacher import teach

class TeacherInput(serializers.Serializer):
    question = serializers.CharField(max_length=1000)
    subject = serializers.CharField(max_length=100)
    grade = serializers.IntegerField(min_value=1, max_value=11)
    topic_id = serializers.IntegerField(min_value=1, required=False)

class TeacherAnonThrottle(AnonRateThrottle):
    rate = "5/min"

class TeacherUserThrottle(UserRateThrottle):
    rate = "10/min"

@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([TeacherAnonThrottle, TeacherUserThrottle])
def teacher(request):
    data = TeacherInput(data=request.data)
    data.is_valid(raise_exception=True)
    return Response(teach(**data.validated_data))
