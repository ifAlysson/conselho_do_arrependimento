# upload_boletins/parser.py
"""Leitor das planilhas de boletim (.xlsx) do conselho de classe.

Formato esperado em cada aba:
    linha 0  -> código da disciplina (mesclado nas 3 colunas do grupo)
    linha 1  -> carga horária ("21H de 80H") — ignorada
    linha 2  -> rótulos N / F / Sit.
    linha 3+ -> um aluno por linha

Cada grupo de três colunas (N, F, Sit.) é uma disciplina. Códigos repetidos
são a mesma disciplina com professores diferentes: os dados dos dois grupos
são fundidos em um único registro por aluno/disciplina/período.
"""

import re
import unicodedata
from decimal import Decimal, InvalidOperation

from openpyxl import load_workbook


class ErroPlanilha(Exception):
    """Erro de formato que deve ser mostrado ao coordenador."""


# rótulos aceitos na linha de cabeçalho -> campo do model
ROTULOS = {
    "n": "nota",
    "nota": "nota",
    "notas": "nota",
    "f": "faltas",
    "falta": "faltas",
    "faltas": "faltas",
    "sit": "situacao",
    "situacao": "situacao",
}

# "21H de 80H" — linha de carga horária, não é código de disciplina
CARGA = re.compile(r"^\d+\s*h\s*de\s*\d+\s*h$", re.I)

# colunas da esquerda que nunca são nome de aluno
IGNORAR = {"aluno", "alunos", "nome", "media", "total", "situacao"}

VAZIOS = {"", "-", "--", "—", "–"}


# --------------------------------------------------------------------------
# normalização
# --------------------------------------------------------------------------

def _norm(valor):
    """Minúsculo, sem acento, sem ponto final, espaços colapsados."""
    if valor is None:
        return ""
    t = unicodedata.normalize("NFKD", str(valor))
    t = t.encode("ascii", "ignore").decode().strip().lower().rstrip(".")
    return re.sub(r"\s+", " ", t)


def _decimal(valor):
    """'6,50' -> Decimal('6.50'); '-' -> None."""
    if isinstance(valor, (int, float, Decimal)):
        return Decimal(str(valor))
    t = str(valor or "").strip().replace(",", ".")
    if t in VAZIOS:
        return None
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def _inteiro(valor):
    """'-' e vazio -> 0 faltas."""
    if isinstance(valor, (int, float)):
        return int(valor)
    t = str(valor or "").strip()
    if t in VAZIOS:
        return 0
    try:
        return int(float(t.replace(",", ".")))
    except ValueError:
        return 0


def _celula(linha, indice):
    if indice is None or indice >= len(linha):
        return None
    return linha[indice]


def _limpar_nome(texto):
    """'ALICE MENDES (ALICE MENDES)' -> 'ALICE MENDES'."""
    t = str(texto).strip()
    m = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", t)
    if m and _norm(m.group(1)) == _norm(m.group(2)):
        t = m.group(1).strip()
    return re.sub(r"\s+", " ", t)


def periodo_da_aba(nome):
    """'Etapa 1' -> '1B'; 'Prova Final' -> 'PF'."""
    t = _norm(nome)
    if "final" in t:
        return "PF"
    m = re.search(r"([1-4])", t)
    if m:
        return f"{m.group(1)}B"
    raise ErroPlanilha(f"Não identifiquei o período na aba {nome!r}.")


# --------------------------------------------------------------------------
# leitura
# --------------------------------------------------------------------------

def _identificador(linhas, idx_rotulo, inicio, fim):
    """Sobe a partir da linha de rótulos até achar o código da disciplina,
    pulando a linha de carga horária."""
    for i in range(idx_rotulo - 1, -1, -1):
        linha = linhas[i]
        for col in range(inicio, min(fim, len(linha))):
            valor = linha[col]
            if valor is None:
                continue
            texto = str(valor).strip()
            if texto and not CARGA.match(texto):
                return texto
    return None


def _achar_rotulos(linhas):
    """Índice da linha que tem pelo menos dois rótulos N/F/Sit."""
    for i, linha in enumerate(linhas[:8]):
        if sum(1 for c in linha if _norm(c) in ROTULOS) >= 2:
            return i
    return None


def _agrupar_colunas(rotulos):
    """Cada 'N' abre um grupo; F e Sit. seguintes entram nele."""
    grupos, atual = [], None
    for col, rotulo in enumerate(rotulos):
        campo = ROTULOS.get(rotulo)
        if campo == "nota":
            atual = {"ordem": len(grupos), "colunas": {}, "inicio": col, "fim": col}
            grupos.append(atual)
        if campo and atual:
            atual["colunas"][campo] = col
            atual["fim"] = col
    return grupos


def _nome_aluno(linha, ate):
    """Primeiro texto não vazio à esquerda do primeiro grupo."""
    for c in linha[:ate]:
        if c is None or isinstance(c, (int, float)):
            continue
        t = str(c).strip()
        if t and _norm(t) not in IGNORAR:
            return _limpar_nome(t)
    return None


def ler_aba(ws, periodo):
    """Devolve a lista de registros de uma aba."""
    linhas = list(ws.iter_rows(values_only=True))
    if not linhas:
        raise ErroPlanilha(f"A aba {ws.title!r} está vazia.")

    idx = _achar_rotulos(linhas)
    if idx is None:
        raise ErroPlanilha(f"Não achei a linha N/F/Sit. em {ws.title!r}.")

    largura = max(len(l) for l in linhas[: idx + 1])
    rotulos = [_norm(c) for c in linhas[idx]] + [""] * (largura - len(linhas[idx]))

    grupos = _agrupar_colunas(rotulos)
    if not grupos:
        raise ErroPlanilha(f"Nenhuma disciplina encontrada em {ws.title!r}.")

    # código de cada grupo — sem desambiguar: códigos iguais são a mesma disciplina
    for g in grupos:
        bruto = _identificador(linhas, idx, g["inicio"], g["fim"] + 1)
        g["codigo_bruto"] = bruto
        g["codigo"] = bruto or f"SEM-CODIGO-{g['ordem']}"

    primeira = min(g["inicio"] for g in grupos)

    # acumula por (aluno, código, período) para fundir os grupos repetidos
    registros = {}

    for linha in linhas[idx + 1:]:
        nome = _nome_aluno(linha, primeira)
        if not nome:
            continue

        for g in grupos:
            nota = _decimal(_celula(linha, g["colunas"].get("nota")))
            faltas = _inteiro(_celula(linha, g["colunas"].get("faltas")))
            situacao = str(_celula(linha, g["colunas"].get("situacao")) or "").strip()
            if situacao in VAZIOS:
                situacao = ""

            # grupo do outro professor: nada lançado, não gera registro
            if nota is None and faltas == 0 and not situacao:
                continue

            chave = (nome, g["codigo"], periodo)
            reg = registros.setdefault(chave, {
                "aluno": nome,
                "disciplina_codigo": g["codigo"],
                "disciplina_nome": g["codigo_bruto"] or g["codigo"],
                "periodo": periodo,
                "nota": None,
                "faltas": 0,
                "situacao": "",
            })
            if nota is not None:
                reg["nota"] = nota
            if faltas:
                reg["faltas"] = faltas
            if situacao:
                reg["situacao"] = situacao

    return list(registros.values())


def ler_planilha(arquivo):
    """Lê todas as abas e devolve uma lista única de registros."""
    wb = load_workbook(arquivo, data_only=True)
    registros = []
    for ws in wb.worksheets:
        registros.extend(ler_aba(ws, periodo_da_aba(ws.title)))
    return registros
