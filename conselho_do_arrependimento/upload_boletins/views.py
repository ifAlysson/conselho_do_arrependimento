from django.db import transaction
from django.shortcuts import get_object_or_404, render, redirect
from decimal import Decimal, ROUND_HALF_UP
from .models import Aluno, Disciplina, Nota, Turma
from .parser import ErroPlanilha, ler_planilha


def upload(request):
    if request.method != "POST":
        return render(request, "upload.html")

    nome_turma = request.POST.get("turma", "").strip()
    ano = request.POST.get("ano", "").strip()
    arquivo = request.FILES.get("planilha")

    if not (nome_turma and ano and arquivo):
        return render(request, "upload.html", {"erro": "Informe turma, ano e arquivo."})

    try:
        registros = ler_planilha(arquivo)
    except ErroPlanilha as e:
        return render(request, "upload.html", {"erro": str(e)})

    with transaction.atomic():
        turma, _ = Turma.objects.get_or_create(nome=nome_turma, ano_letivo=int(ano))

        for r in registros:
            aluno, _ = Aluno.objects.get_or_create(nome=r["aluno"], turma=turma)
            disciplina, _ = Disciplina.objects.get_or_create(
                codigo=r["disciplina_codigo"],
                defaults={"nome": r["disciplina_nome"]},
            )
            Nota.objects.update_or_create(
                aluno=aluno,
                disciplina=disciplina,
                periodo=r["periodo"],
                defaults={
                    "valor": r["nota"],
                    "faltas": r["faltas"],
                    "situacao": r["situacao"],
                },
            )

    return render(request, "upload.html", {
        "ok": f"{len(registros)} notas importadas para {turma}."
    })

def turmas(request):
    lista = Turma.objects.prefetch_related("alunos").all()
    return render(request, "turmas.html", {"turmas": lista})

def aluno(request, pk):
    ETAPAS = ("1B", "2B", "3B", "4B")
    NOMES_DISCIPLINAS = {
    "INT.3899": "Desenho Assistido por Computador",
    "INT.3900": "Materiais de Construção",
    "INT.3901": "Desenho Arquitetônico I",
    "INT.3902": "Informática",
    "INT.3903": "Física",
    "INT.3904": "Química",
    "INT.3905": "Educação Física",
    "INT.3906": "Filosofia",
    "INT.3907": "Sociologia",
    "INT.3908": "Artes",
    "INT.3909": "Educação Física",
    "INT.3910": "Matemática",
    "INT.3911": "Língua Inglesa",
    "INT.3912": "Geografia",
    "INT.3913": "História",
    "INT.3914": "Língua Portuguesa",
}
    media_ano_letivo = []
    total_faltas_ano_letivo = 0

    
    aluno = get_object_or_404(Aluno.objects.select_related("turma"), pk=pk)
    notas = aluno.notas.select_related("disciplina").all()

    por_disciplina = {}
    for nota in notas:
        por_disciplina.setdefault(nota.disciplina, {})[nota.periodo] = nota

    linhas = []
    for disciplina in sorted(por_disciplina, key=lambda d: d.codigo):
        celulas = por_disciplina[disciplina]
        valores = [
            celulas[c].valor
            for c in ETAPAS
            if c in celulas and celulas[c].valor is not None
        ]

        media = None
        if valores:
            media = (sum(valores) / len(valores)).quantize(
                Decimal("0.2"), rounding=ROUND_HALF_UP
            )

        linhas.append({
            "materia": NOMES_DISCIPLINAS.get(disciplina.codigo, disciplina.codigo),
            "etapas": [celulas.get(c) for c in ETAPAS],
            "final": celulas.get("PF"),
            "media": media,
            "total_faltas": sum((n.faltas or 0) for n in celulas.values()),
        })

        media_ano_letivo.append(linhas[len(linhas) - 1]["media"])
        total_faltas_ano_letivo += linhas[len(linhas) - 1]["total_faltas"]
    
    #media_ano_letivo = sum(media_ano_letivo) / len(media_ano_letivo)
 
    return render(request, "aluno.html", {
        "aluno": aluno,
        "linhas": linhas,
        "media_ano_letivo": media_ano_letivo,
        "total_faltas_ano_letivo": total_faltas_ano_letivo
    })


def deletar_turma(request, id):
    turma = get_object_or_404(Turma, id=id)
    turma.delete()
    return redirect('turmas')