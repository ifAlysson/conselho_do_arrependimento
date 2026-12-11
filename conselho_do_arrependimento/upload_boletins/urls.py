from django.urls import path
from . import views

urlpatterns = [
    path("upload/", views.upload, name="upload"),
    path("", views.turmas, name="turmas"),
    path("aluno/<int:pk>/", views.aluno, name="aluno"),
    path("deletar_turma/<int:id>/", views.deletar_turma, name="deletar_turma")
]
