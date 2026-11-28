"""Stateless signed practice batches; persistent mastery is a future migration."""
from django.core import signing
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from api.models import Question, Topic, AdaptiveMastery
from django.db import transaction
from api.teacher import TeacherUserThrottle

class PracticeInput(serializers.Serializer):
    topic_id = serializers.IntegerField(min_value=1)

class AssessmentInput(serializers.Serializer):
    ticket = serializers.CharField(max_length=4000)
    answers = serializers.DictField(child=serializers.ChoiceField(choices=["A", "B", "C", "D"]))

    def validate_answers(self, value):
        if len(value) > 20:
            raise serializers.ValidationError("20 tadan ko'p javob yuborilmaydi")
        return value

@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([TeacherUserThrottle])
def practice(request):
    data = PracticeInput(data=request.data)
    data.is_valid(raise_exception=True)
    topic = Topic.objects.filter(pk=data.validated_data["topic_id"]).first()
    if not topic:
        return Response({"detail":"Mavzu topilmadi."}, status=404)
    if topic.document_id and not unlocked(request.user, topic):
        return Response({"detail":"Avval oldingi mavzuni o‘zlashtiring."}, status=403)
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
    with transaction.atomic():
        mastery, _ = AdaptiveMastery.objects.select_for_update().get_or_create(user=request.user, topic_id=batch["topic"])
        if score > mastery.best_score:
            mastery.best_score = score
            mastery.save(update_fields=["best_score", "updated_at"])
    return Response({"score":score,"mastered":score>=85,"mistakes":errors,"recommendation":"Keyingi mavzuga tayyor" if score>=85 else "Mavzuni qayta o‘rganing va mashq qiling"})


def unlocked(user, topic):
    earlier = Topic.objects.filter(document_id=topic.document_id, parent_topic_id=topic.parent_topic_id).filter(order__lt=topic.order)
    mastered = AdaptiveMastery.objects.filter(user=user,best_score__gte=85).values("topic_id")
    return not earlier.exclude(pk__in=mastered).exists()

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def plan(request):
    try:
        book = int(request.query_params.get("book_id", ""))
    except ValueError:
        return Response({"detail":"book_id talab qilinadi."},status=400)
    scores = dict(AdaptiveMastery.objects.filter(user=request.user,topic__document_id=book).values_list("topic_id","best_score"))
    rows = Topic.objects.filter(document_id=book,parent_topic__isnull=True).order_by("order","pk")[:500]
    return Response({"topics":[{"id":t.pk,"title":t.title,"score":scores.get(t.pk,0),"unlocked":unlocked(request.user,t)} for t in rows]})
