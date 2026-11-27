from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("api", "0012_question_item_key"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="AdaptiveMastery", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("best_score", models.FloatField(default=0)),
            ("updated_at", models.DateTimeField(auto_now=True)),
            ("topic", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="api.topic")),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="adaptive_mastery", to=settings.AUTH_USER_MODEL)),
        ], options={"constraints":[models.UniqueConstraint(fields=["user","topic"],name="adaptive_user_topic_unique")]}),
    ]
