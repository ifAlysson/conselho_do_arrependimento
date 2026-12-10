from django.urls import path
from . import views

urlpatterns = [
    path("", views.listar_turmas, name="turmas"),
    path("upload/", views.upload_boletins, name="upload"),
]
