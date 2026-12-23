from django.db import models
from django.utils import timezone


class Conversation(models.Model):
    state = models.JSONField()                  # the dictionary from conversation.py
    messages = models.JSONField(default=list)   # what was said, for the console
    tms_api_key = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)
    events = models.JSONField(default=list)     # the timeline: [{"at": ..., "text": ...}]
    resolved_at = models.DateTimeField(null=True)

    def log(self, text):
        self.events.append({"at": timezone.now().isoformat(), "text": text})
