from django.db import models


class Conversation(models.Model):
    state = models.JSONField()                  # the dictionary from conversation.py
    messages = models.JSONField(default=list)   # what was said, for the console
    tms_api_key = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)
