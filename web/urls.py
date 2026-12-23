from django.urls import path

from . import views

urlpatterns = [
    path("", views.home),
    path("api/chat/start", views.chat_start),
    path("api/chat/message", views.chat_message),
    path("api/eval/conversations", views.eval_start),
    path("api/eval/conversations/<int:number>/messages", views.eval_message),
]
