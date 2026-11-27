import json
from collections import Counter
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from api.models import Topic
from data.ai.visual_catalog import TARGETS, validate_scenario

class Command(BaseCommand):
    help="Validate visual scenario JSON files and report actual coverage."
    def add_arguments(self,parser):
        parser.add_argument("directory")
        parser.add_argument("--require-complete",action="store_true")
    def handle(self,*args,**opts):
        counts=Counter()
        ids=set()
        signatures=set()
        directory=Path(opts["directory"])
        if not directory.is_dir():
            raise CommandError("Scenario directory missing")
        for path in sorted(directory.rglob("*.json")):
            item=validate_scenario(json.loads(path.read_text(encoding="utf-8")))
            if item["id"] in ids:
                raise CommandError("Duplicate scenario ID: "+item["id"])
            signature=(item["topic_id"],item["renderer"],json.dumps(item["steps"],sort_keys=True,ensure_ascii=False))
            if signature in signatures:
                raise CommandError("Duplicate animation: "+item["id"])
            if not Topic.objects.filter(pk=item["topic_id"],document__grade=item["grade"]).exists():
                raise CommandError("Unknown topic or grade: "+item["id"])
            ids.add(item["id"])
            signatures.add(signature)
            counts[item["subject"]]+=1
        for subject,target in TARGETS.items():
            self.stdout.write(f"{subject}: {counts[subject]}/{target}")
        self.stdout.write(f"Total: {sum(counts.values())}/{sum(TARGETS.values())}")
        if opts["require_complete"] and any(counts[s]<n for s,n in TARGETS.items()):
            raise CommandError("Visual curriculum incomplete")
