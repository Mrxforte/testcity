"""Stateless signed practice batches; persistent mastery is a future migration."""
from django.core import signing
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from api.models import Question, Topic
from api.teacher import TeacherUserThrottle

class PracticeInput(serializers.Serializer):
    topic_id = serializers.IntegerField(min_value=1)

class AssessmentInput(serializers.Serializer):
    ticket = serializers.CharField(max_length=4000)
    answers = serializers.DictField(child=serializers.ChoiceField(choices=["A","B","C","D"]), max_length=20)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([TeacherUserThrottle])
def practice(request):
    data = PracticeInput(data=request.data)
    data.is_valid(raise_exception=True)
    topic = Topic.objects.filter(pk=data.validated_data["topic_id"]).first()
    if not topic:
        return Response({"detail":"Mavzu topilmadi."}, status=404)
    rows = list(Question.objects.filter(topic=topic, verification_status="VERIFIED", question_type="SINGLE_CHOICE").order_by("pk")[:20])
    if len(rows) < 10:
        return Response({"detail":"Baholash uchun savollar yetarli emas."}, status=409)
    ticket = signing.dumps({"user":str(request.user.pk),"topic":topic.pk,"ids":[q.pk for q in rows]}, salt="adaptive-practice")
    return Response({"ticket":ticket,"topic":topic.title,"questions":[{"id":q.pk,"text":q.text,"options":{"A":q.option_a,"B":q.option_b,"C":q.option_c,"D":q.option_d}} for q in rows]})

@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([TeacherUserThrottle])
def assess(request):
    data = AssessmentInput(data=request.data)
    data.is_valid(raise_exception=True)
    try:
        batch = signing.loads(data.validated_data["ticket"],salt="adaptive-practice",max_age=3600)
    except signing.BadSignature:
        return Response({"detail":"Mashq muddati tugagan yoki noto‘g‘ri."},status=400)
    if batch["user"] != str(request.user.pk):
        return Response(status=403)
    answers = data.validated_data["answers"]
    if set(answers) != {str(i) for i in batch["ids"]}:
        return Response({"detail":"Barcha savollarga javob bering."},status=400)
    rows = list(Question.objects.filter(pk__in=batch["ids"],topic_id=batch["topic"],verification_status="VERIFIED"))
    if len(rows) != len(batch["ids"]):
        return Response({"detail":"Savollar yangilangan. Mashqni qayta boshlang."},status=409)
    errors = [{"id":q.pk,"correct":q.correct_option,"explanation":q.explanation or q.short_explanation,"source":q.source_citation} for q in rows if answers[str(q.pk)] != q.correct_option]
    score = 100 * (len(rows)-len(errors))/len(rows)
    return Response({"score":score,"mastered":score>=85,"mistakes":errors,"recommendation":"Keyingi mavzuga tayyor" if score>=85 else "Mavzuni qayta o‘rganing va mashq qiling"})
