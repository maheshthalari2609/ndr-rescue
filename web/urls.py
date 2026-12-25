from django.urls import path

from . import console, views

urlpatterns = [
    path("", views.home),
    path("api/chat/start", views.chat_start),
    path("api/chat/message", views.chat_message),
    path("api/chat/poll", views.chat_poll),
    path("c/<str:token>", views.customer_link),
    path("api/cron/contact", views.cron_contact),
    path("ops", console.listing),
    path("ops/login", console.login),
    path("ops/<int:number>", console.detail),
    path("api/eval/conversations", views.eval_start),
    path("api/eval/conversations/<int:number>/messages", views.eval_message),
]
