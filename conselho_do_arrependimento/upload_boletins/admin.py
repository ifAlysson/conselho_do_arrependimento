from django.contrib import admin

from .models import Aluno, Disciplina, Nota, Turma


@admin.register(Turma)
class TurmaAdmin(admin.ModelAdmin):
    list_display = ("nome", "ano_letivo")
    list_filter = ("ano_letivo",)


@admin.register(Aluno)
class AlunoAdmin(admin.ModelAdmin):
    list_display = ("nome", "turma")
    list_filter = ("turma",)
    search_fields = ("nome",)


@admin.register(Disciplina)
class DisciplinaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nome")
    search_fields = ("codigo", "nome")


@admin.register(Nota)
class NotaAdmin(admin.ModelAdmin):
    list_display = ("aluno", "disciplina", "periodo", "valor", "faltas", "situacao")
    list_filter = ("periodo", "disciplina", "situacao")
    search_fields = ("aluno__nome",)
    autocomplete_fields = ("aluno",)
