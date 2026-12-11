from django.db import models

class Turma(models.Model):
    nome = models.CharField(max_length=50)
    ano_letivo = models.PositiveIntegerField()

    class Meta:
        unique_together = ("nome", "ano_letivo")
        ordering = ["ano_letivo", "nome"]

    def __str__(self):
        return f"{self.nome} ({self.ano_letivo})"


class Aluno(models.Model):
    nome = models.CharField(max_length=150)
    turma = models.ForeignKey(Turma, on_delete=models.CASCADE, related_name="alunos")

    class Meta:
        unique_together = ("nome", "turma")
        ordering = ["nome"]

    def __str__(self):
        return f"{self.nome} — {self.turma}"


class Disciplina(models.Model):
    codigo = models.CharField(max_length=40, unique=True)
    nome = models.CharField(max_length=80)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return f"{self.codigo} — {self.nome}"


class Nota(models.Model):
    class Periodo(models.TextChoices):
        B1 = "1B", "1º Bimestre"
        B2 = "2B", "2º Bimestre"
        B3 = "3B", "3º Bimestre"
        B4 = "4B", "4º Bimestre"
        PF = "PF", "Prova Final"

    aluno = models.ForeignKey(Aluno, on_delete=models.CASCADE, related_name="notas")
    disciplina = models.ForeignKey(Disciplina, on_delete=models.CASCADE, related_name="notas")
    periodo = models.CharField(max_length=2, choices=Periodo.choices)
    valor = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    faltas = models.PositiveIntegerField(default=0)
    situacao = models.CharField(max_length=40, blank=True)

    class Meta:
        unique_together = ("aluno", "disciplina", "periodo")
        ordering = ["disciplina__nome", "periodo"]

