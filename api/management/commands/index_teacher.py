import hashlib
import os
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from api.models import HistoricalChunk
from data.ai.semantic import initialize, embed

class Command(BaseCommand):
    help = "Index existing textbook chunks across all subjects; reruns skip unchanged content."

    def add_arguments(self, parser):
        parser.add_argument("--limit",type=int,default=0)

    def handle(self,*args,**options):
        if connection.vendor != "postgresql":
            raise CommandError("PostgreSQL with pgvector required")
        initialize()
        count=0
        for chunk in HistoricalChunk.objects.order_by("pk").iterator(chunk_size=200):
            text=chunk.normalized_text or chunk.text
            if not text.strip():
                continue
            fingerprint=hashlib.sha256((os.environ["TEACHER_EMBEDDING_MODEL"]+"\n"+text).encode()).hexdigest()
            with connection.cursor() as cursor:
                cursor.execute("SELECT fingerprint FROM teacher_vectors WHERE chunk_id=%s",[chunk.pk])
                if cursor.fetchone()==(fingerprint,):
                    continue
            vector=embed(text,"RETRIEVAL_DOCUMENT")
            with connection.cursor() as cursor:
                cursor.execute("INSERT INTO teacher_vectors(chunk_id,fingerprint,embedding) VALUES(%s,%s,%s::vector) ON CONFLICT(chunk_id) DO UPDATE SET fingerprint=EXCLUDED.fingerprint, embedding=EXCLUDED.embedding",[chunk.pk,fingerprint,vector])
            count+=1
            if options["limit"] and count>=options["limit"]:
                break
        self.stdout.write(str(count)+" chunks indexed")
