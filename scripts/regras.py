#!/usr/bin/env python3
"""Ferramenta das Regras Abertas do Ensino Superior.

    python scripts/regras.py verificar [--base REF] [--resumo ARQUIVO]
        Valida as regras, as normas e os assuntos e gera o site numa pasta temporária para
        conferir links, tamanho das páginas e cobertura dos índices. Com --base, valida também o que mudou em
        relação a REF (por exemplo origin/main) e descreve as mudanças.

    python scripts/regras.py arvore
        Regera normas/ARVORE.md a partir do cabeçalho das normas.

    python scripts/regras.py publicar --saida PASTA
        Gera o site em PASTA: llms.txt, indice.json, regras.json, normas.json (catálogo),
        arvore.json, historico.json, llms-full.txt, index.html, a cópia dos textos em
        markdown e, para cada norma com artigos, uma página por artigo, o índice dos
        artigos, o índice de termos e o JSON da norma.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path, PurePosixPath

import yaml

try:
    from yaml import CSafeLoader as Loader
except ImportError:  # pragma: no cover
    from yaml import SafeLoader as Loader

RAIZ = Path(__file__).resolve().parent.parent
PADRAO_ARQUIVO = re.compile(r"^regras/[a-z]+/RA-[A-Z]{3}-\d{3}-[a-z0-9-]+\.md$")

TEMAS = {"regulacao": "REG", "avaliacao": "AVA", "docente": "DOC", "trabalhista": "TRB", "ead": "EAD"}
STATUS = {"vigente", "em_revisao", "historica", "a_confirmar"}
CONFIANCA = {"alta", "media", "baixa"}
TIPOS_FONTE = {"norma", "oficial", "secundaria"}
ESCOPO = {
    "organizacao": {"todas", "faculdade", "centro_universitario", "universidade"},
    "uf": {"todas", "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
           "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"},
    "modalidade": {"todas", "presencial", "semipresencial", "a_distancia"},
    "nivel": {"graduacao", "pos_lato_sensu"},
}

# Tipos de linha do histórico e o que cada um conta.
CRIACAO, ALTERACAO, TEXTO, CONFERENCIA = "criacao", "alteracao", "texto", "conferencia"
TIPOS_HISTORICO = {CRIACAO, ALTERACAO, TEXTO, CONFERENCIA}
CONTA_ATUALIZACAO = {CRIACAO, ALTERACAO, TEXTO}
CONTA_CONFERENCIA = {CRIACAO, ALTERACAO, CONFERENCIA}

CAMPOS_OBRIGATORIOS = (
    "id", "titulo", "tema", "enunciado", "fontes", "vigente_desde", "vigente_ate", "escopo",
    "status", "confianca", "criado_em", "atualizado_em", "conferido_em", "historico",
)
CAMPOS_DE_DATA = ("criado_em", "atualizado_em", "conferido_em", "historico")
CAMPOS_DE_REDACAO = {"titulo"}


# ---------------------------------------------------------------- leitura

@dataclass(frozen=True)
class Regra:
    caminho: str
    cab: dict
    corpo: str

    @property
    def id(self) -> str:
        return str(self.cab.get("id", ""))


def ler_texto(texto: str, caminho: str) -> Regra:
    if not texto.startswith("---\n"):
        raise ValueError(f"{caminho}: o arquivo precisa começar com o cabeçalho entre linhas '---'")
    fim = texto.find("\n---\n", 4)
    if fim == -1:
        raise ValueError(f"{caminho}: falta a linha '---' que fecha o cabeçalho")
    cab = yaml.load(texto[4:fim], Loader=Loader) or {}
    if not isinstance(cab, dict):
        raise ValueError(f"{caminho}: o cabeçalho precisa ser um conjunto de campos")
    return Regra(caminho, cab, texto[fim + 5:].strip())


def carregar_todas(raiz: Path = RAIZ) -> list[Regra]:
    regras = []
    for arquivo in sorted((raiz / "regras").glob("*/RA-*.md")):
        caminho = arquivo.relative_to(raiz).as_posix()
        regras.append(ler_texto(arquivo.read_text(encoding="utf-8"), caminho))
    return regras


def como_data(valor) -> date | None:
    """Aceita 'AAAA-MM-DD' ou uma data YAML. Devolve None se o valor não for uma data."""
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", valor):
        try:
            return date.fromisoformat(valor)
        except ValueError:
            return None
    return None


# ---------------------------------------------------------------- validação de uma regra

def validar_regra(r: Regra, hoje: date) -> list[str]:
    cab, erros = r.cab, []
    faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in cab]
    if faltando:
        return [f"{r.caminho}: faltam os campos {', '.join(faltando)}"]

    def erro(msg: str) -> None:
        erros.append(f"{r.caminho}: {msg}")

    tema = cab["tema"]
    if tema not in TEMAS:
        erro(f"tema '{tema}' não existe; use um de {', '.join(sorted(TEMAS))}")
    else:
        if not re.fullmatch(rf"RA-{TEMAS[tema]}-\d{{3}}", r.id):
            erro(f"id '{r.id}' fora do padrão RA-{TEMAS[tema]}-NNN")
        pasta = PurePosixPath(r.caminho).parent.name
        if pasta != tema:
            erro(f"o tema '{tema}' não bate com a pasta '{pasta}'")
    if not PADRAO_ARQUIVO.match(r.caminho) or not PurePosixPath(r.caminho).name.startswith(f"{r.id}-"):
        erro(f"o nome do arquivo deve ser '{r.id}-descricao-curta.md', em minúsculas e sem acentos")

    for campo in ("titulo", "enunciado"):
        if not isinstance(cab[campo], str) or not cab[campo].strip():
            erro(f"'{campo}' está vazio")
    if not r.corpo:
        erro("o texto abaixo do cabeçalho está vazio")

    erros += [f"{r.caminho}: {m}" for m in _validar_fontes(cab["fontes"], cab["confianca"])]
    erros += [f"{r.caminho}: {m}" for m in _validar_escopo(cab["escopo"])]

    if cab["status"] not in STATUS:
        erro(f"status '{cab['status']}' inválido; use um de {', '.join(sorted(STATUS))}")
    if cab["confianca"] not in CONFIANCA:
        erro(f"confianca '{cab['confianca']}' inválida; use um de {', '.join(sorted(CONFIANCA))}")

    desde, ate = cab["vigente_desde"], cab["vigente_ate"]
    if desde is not None and como_data(desde) is None:
        erro("'vigente_desde' deve ser uma data 'AAAA-MM-DD' ou null")
    if ate is not None and como_data(ate) is None:
        erro("'vigente_ate' deve ser uma data 'AAAA-MM-DD' ou null")
    if como_data(desde) and como_data(ate) and como_data(ate) < como_data(desde):
        erro("'vigente_ate' é anterior a 'vigente_desde'")
    if cab["status"] == "historica" and ate is None:
        erro("regra histórica precisa de 'vigente_ate'")

    rel = cab.get("relacionadas") or []
    if not isinstance(rel, list):
        erro("'relacionadas' deve ser uma lista de ids")
    elif r.id in rel:
        erro("a regra não pode se relacionar com ela mesma")

    erros += [f"{r.caminho}: {m}" for m in validar_datas(cab, hoje)]
    return erros


def _validar_fontes(fontes, confianca) -> list[str]:
    if not isinstance(fontes, list) or not fontes:
        return ["'fontes' precisa ter ao menos um item"]
    erros = []
    for n, f in enumerate(fontes, 1):
        if not isinstance(f, dict):
            erros.append(f"a fonte {n} precisa ter titulo, url e tipo")
            continue
        if not f.get("titulo"):
            erros.append(f"a fonte {n} está sem título")
        if not str(f.get("url", "")).startswith(("https://", "http://")):
            erros.append(f"a fonte {n} está sem URL válida")
        if f.get("tipo") not in TIPOS_FONTE:
            erros.append(f"a fonte {n} tem tipo '{f.get('tipo')}'; use norma, oficial ou secundaria")
    if confianca == "alta" and not any(isinstance(f, dict) and f.get("tipo") in {"norma", "oficial"} for f in fontes):
        erros.append("confiança alta exige ao menos uma fonte do tipo norma ou oficial")
    return erros


def _validar_escopo(escopo) -> list[str]:
    if not isinstance(escopo, dict):
        return ["'escopo' precisa ter organizacao, uf, modalidade e nivel"]
    erros = []
    for chave, aceitos in ESCOPO.items():
        valores = escopo.get(chave)
        if not isinstance(valores, list) or not valores:
            erros.append(f"escopo.{chave} precisa ser uma lista com ao menos um valor")
            continue
        invalidos = [v for v in valores if v not in aceitos]
        if invalidos:
            erros.append(f"escopo.{chave} com valor não aceito: {', '.join(map(str, invalidos))}")
    extras = set(escopo) - set(ESCOPO)
    if extras:
        erros.append(f"escopo com campos desconhecidos: {', '.join(sorted(extras))}")
    return erros


def validar_datas(cab: dict, hoje: date) -> list[str]:
    """O histórico é a fonte das datas. criado_em, atualizado_em e conferido_em precisam bater com ele."""
    historico = cab.get("historico")
    if not isinstance(historico, list) or not historico:
        return ["'historico' precisa ter ao menos a linha de criação"]

    erros, datas = [], []
    for n, linha in enumerate(historico, 1):
        if not isinstance(linha, dict):
            erros.append(f"a linha {n} do histórico precisa ter data, tipo e descricao")
            continue
        d = como_data(linha.get("data"))
        if d is None:
            erros.append(f"a linha {n} do histórico está sem data 'AAAA-MM-DD'")
        elif d > hoje:
            erros.append(f"a linha {n} do histórico tem data no futuro ({d})")
        if linha.get("tipo") not in TIPOS_HISTORICO:
            erros.append(f"a linha {n} do histórico tem tipo '{linha.get('tipo')}'; "
                         f"use {', '.join(sorted(TIPOS_HISTORICO))}")
        if not str(linha.get("descricao", "")).strip():
            erros.append(f"a linha {n} do histórico está sem descricao")
        datas.append(d)
    if erros:
        return erros

    if any(a < b for a, b in zip(datas, datas[1:])):
        erros.append("o histórico precisa estar em ordem, da linha mais recente para a mais antiga")
    criacoes = [n for n, l in enumerate(historico) if l["tipo"] == CRIACAO]
    if criacoes != [len(historico) - 1]:
        erros.append("o histórico precisa de uma única linha 'criacao', que é a última (a mais antiga)")
        return erros

    esperado = {
        "criado_em": datas[-1],
        "atualizado_em": next(d for d, l in zip(datas, historico) if l["tipo"] in CONTA_ATUALIZACAO),
        "conferido_em": next(d for d, l in zip(datas, historico) if l["tipo"] in CONTA_CONFERENCIA),
    }
    for campo, valor in esperado.items():
        if como_data(cab.get(campo)) != valor:
            erros.append(f"'{campo}' deve ser '{valor.isoformat()}', conforme o histórico")
    return erros


def validar_conjunto(regras: list[Regra], hoje: date) -> list[str]:
    erros, vistos = [], {}
    for r in regras:
        erros += validar_regra(r, hoje)
        if r.id in vistos:
            erros.append(f"{r.caminho}: id '{r.id}' repetido (também em {vistos[r.id]})")
        vistos.setdefault(r.id, r.caminho)
    for r in regras:
        for alvo in r.cab.get("relacionadas") or []:
            if alvo not in vistos:
                erros.append(f"{r.caminho}: relacionada '{alvo}' não existe")
    return erros


# ---------------------------------------------------------------- mudanças em relação à base

@dataclass
class Mudanca:
    id: str
    tipo: str                 # criada, alterada ou conferida
    campos: list[str]
    novas_linhas: list[dict]
    detalhes: list[str]


def comparar(antes: Regra | None, depois: Regra | None) -> tuple[list[str], Mudanca | None]:
    """Valida a transição de uma regra entre a base e o pull request."""
    if depois is None:
        return [f"{antes.caminho}: regras não podem ser apagadas. Marque como 'historica' "
                f"e preencha 'vigente_ate'."], None

    hist_novo = depois.cab.get("historico") or []
    if antes is None:
        if len(hist_novo) != 1 or hist_novo[0].get("tipo") != CRIACAO:
            return [f"{depois.caminho}: regra nova deve ter só a linha 'criacao' no histórico"], None
        return [], Mudanca(depois.id, "criada", [], hist_novo, [])

    erros = []
    if "historico" not in antes.cab:
        # Regra no formato anterior ao histórico: só garante que o id não mudou.
        if depois.id != antes.id:
            erros.append(f"{depois.caminho}: o id não pode mudar ({antes.id} → {depois.id})")
        return erros, Mudanca(depois.id, "migrada", [], hist_novo, ["passou a ter histórico"])
    if depois.id != antes.id:
        erros.append(f"{depois.caminho}: o id não pode mudar ({antes.id} → {depois.id}). Crie uma regra nova.")
    if como_data(depois.cab.get("criado_em")) != como_data(antes.cab.get("criado_em")):
        erros.append(f"{depois.caminho}: 'criado_em' não pode mudar")

    hist_antigo = antes.cab.get("historico") or []
    n_novas = len(hist_novo) - len(hist_antigo)
    if n_novas < 0 or hist_novo[n_novas:] != hist_antigo:
        erros.append(f"{depois.caminho}: linhas antigas do histórico não podem ser alteradas nem removidas; "
                     f"adicione linhas novas no topo")
        return erros, None
    novas = hist_novo[:n_novas]

    ignorar = set(CAMPOS_DE_DATA)
    campos = sorted(k for k in set(antes.cab) | set(depois.cab)
                    if k not in ignorar and antes.cab.get(k) != depois.cab.get(k))
    corpo_mudou = antes.corpo != depois.corpo
    tipos_novos = {l.get("tipo") for l in novas}

    if not campos and not corpo_mudou and not novas:
        return erros, None
    if CRIACAO in tipos_novos:
        erros.append(f"{depois.caminho}: só a primeira linha do histórico pode ser 'criacao'")
    if not novas:
        erros.append(f"{depois.caminho}: a regra mudou, mas não tem linha nova no histórico")
    elif set(campos) - CAMPOS_DE_REDACAO and ALTERACAO not in tipos_novos:
        erros.append(f"{depois.caminho}: mudou {', '.join(c for c in campos if c not in CAMPOS_DE_REDACAO)}; "
                     f"o histórico precisa de uma linha 'alteracao'")
    elif (campos or corpo_mudou) and not tipos_novos & {ALTERACAO, TEXTO}:
        erros.append(f"{depois.caminho}: o texto mudou; o histórico precisa de uma linha 'texto' ou 'alteracao'")
    elif not campos and not corpo_mudou and tipos_novos & {ALTERACAO, TEXTO}:
        erros.append(f"{depois.caminho}: o histórico diz que houve mudança, mas nada mudou além das datas")

    datas_antigas = [como_data(l.get("data")) for l in hist_antigo]
    if datas_antigas and any(como_data(l.get("data")) and como_data(l.get("data")) < datas_antigas[0] for l in novas):
        erros.append(f"{depois.caminho}: linhas novas do histórico não podem ser anteriores à última existente")

    detalhes = [_descrever_campo(c, antes.cab.get(c), depois.cab.get(c)) for c in campos]
    if corpo_mudou:
        detalhes.append("texto da regra alterado")
    tipo = "alterada" if campos or corpo_mudou else "conferida"
    return erros, Mudanca(depois.id, tipo, campos + (["texto"] if corpo_mudou else []), novas, detalhes)


def _descrever_campo(campo: str, antes, depois) -> str:
    if isinstance(antes, (str, int, float, type(None), date)) and isinstance(depois, (str, int, float, type(None), date)):
        a, d = (str(v).strip() if v is not None else "vazio" for v in (antes, depois))
        if len(a) <= 60 and len(d) <= 60:
            return f"{campo}: {a} → {d}"
        return f"{campo}: reescrito"
    if isinstance(antes, list) and isinstance(depois, list):
        return f"{campo}: {len(antes)} → {len(depois)} itens"
    return f"{campo}: alterado"


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=RAIZ, check=True, capture_output=True, text=True).stdout


def mudancas_desde(base: str) -> tuple[list[str], list[Mudanca]]:
    saida = _git("diff", "--name-status", "-M", "--no-color", f"{base}...HEAD", "--", "regras")
    erros, mudancas = [], []
    for linha in saida.splitlines():
        partes = linha.split("\t")
        status, caminhos = partes[0][0], partes[1:]
        antigo, novo = (caminhos[0], caminhos[-1]) if status == "R" else (caminhos[0], caminhos[0])
        if not (PADRAO_ARQUIVO.match(antigo) or PADRAO_ARQUIVO.match(novo)):
            continue
        antes = None if status == "A" else ler_texto(_git("show", f"{base}:{antigo}"), antigo)
        depois = None if status == "D" else ler_texto((RAIZ / novo).read_text(encoding="utf-8"), novo)
        e, m = comparar(antes, depois)
        erros += e
        if m:
            mudancas.append(m)
    return erros, mudancas


# ---------------------------------------------------------------- relatório

def relatorio(total: int, erros: list[str], mudancas: list[Mudanca] | None) -> str:
    linhas = ["## Verificação das regras", ""]
    linhas.append(f"{total} regras lidas. " + ("Nenhum erro." if not erros else f"{len(erros)} erro(s)."))
    if erros:
        linhas += ["", "### Erros", ""] + [f"- {e}" for e in erros]
    if mudancas is not None:
        linhas += ["", "### O que muda neste pull request", ""]
        if not mudancas:
            linhas.append("Nenhuma regra mudou.")
        else:
            linhas += ["| regra | mudança | detalhes | histórico novo |", "| --- | --- | --- | --- |"]
            for m in sorted(mudancas, key=lambda m: m.id):
                hist = "<br>".join(f"{l.get('data')} {l.get('tipo')}: {l.get('descricao')}" for l in m.novas_linhas)
                det = "<br>".join(m.detalhes) or "nenhum campo alterado"
                linhas.append(f"| {m.id} | {m.tipo} | {_celula(det)} | {_celula(hist)} |")
    return "\n".join(linhas) + "\n"


def _celula(texto: str) -> str:
    return texto.replace("|", "\\|").replace("\n", " ")


# ---------------------------------------------------------------- normas

SITE = "https://oisergiofelix.github.io/regras-ensino-superior"
REPOSITORIO = "https://github.com/oisergiofelix/regras-ensino-superior"
GITHUB_ARQUIVO = f"{REPOSITORIO}/blob/main"
VERSAO_FORMATO = 4

# tipo -> (pasta em normas/, degrau na escada, nome para leitura)
TIPOS_NORMA = {
    "constituicao": ("constituicao", 1, "Constituição"),
    "lei_complementar": ("leis", 2, "lei complementar"),
    "lei": ("leis", 2, "lei"),
    "decreto_lei": ("leis", 2, "decreto-lei"),
    "decreto": ("decretos", 3, "decreto"),
    "resolucao": ("resolucoes", 4, "resolução"),
    "parecer": ("resolucoes", 4, "parecer"),
    "portaria": ("portarias", 5, "portaria"),
    "instrumento": ("instrumentos", 6, "instrumento"),
    "nota_tecnica": ("instrumentos", 6, "nota técnica"),
    "convencao_coletiva": ("convencoes", None, "convenção coletiva"),
}
EMISSORES = {"Assembleia Nacional Constituinte", "Congresso Nacional", "Presidência da República", "CNE",
             "CONAES", "MEC", "INEP", "Sindicatos", "MTE", "ANPD", "CNLGBTQIA+"}
RAMOS = {
    "educacao": "Educação",
    "trabalho": "Trabalho do professor",
    "acesso_financiamento": "Acesso e financiamento do aluno",
    "consumidor": "Relação com o aluno como consumidor",
    "gerais": "Leis gerais que também valem para a instituição",
}
EXTRACAO = {"planejada", "trecho", "completa"}
SITUACAO_NORMA = {"vigente", "historica"}
CAMPOS_NORMA = ("id", "titulo", "tipo", "emissor", "ramo", "data", "publicado_em", "territorio", "fundamento",
                "situacao", "vigente_ate", "substituida_por", "extracao", "url_oficial", "conferido_em", "historico")
ANCORA = re.compile(r'^<a id="(art-\d+(?:-[a-z])?)"></a>$')
ROTULO_ARTIGO = re.compile(r"^\*\*(Art\. [^*]+?)\.?\*\*")
TITULOS_FORA_DA_LEI = {"Texto", "Sumário"}
ARQUIVO_ARVORE = "normas/ARVORE.md"
ARQUIVO_ASSUNTOS = "assuntos.yaml"
NOMES_TEMA = {
    "regulacao": ("Regulação", "papel do Estado, organização acadêmica, extensão"),
    "avaliacao": ("Avaliação", "avaliação do MEC e do INEP, CPC, NDE"),
    "docente": ("Corpo docente", "regimes de trabalho e forma de pagamento"),
    "trabalhista": ("Trabalhista", "hora-aula, janelas, redução de carga, dispensa"),
    "ead": ("Educação a distância", "formatos de oferta, atividade síncrona, mediador, cursos vedados"),
}


@dataclass(frozen=True)
class Norma:
    caminho: str
    cab: dict
    corpo: str
    artigos: list  # dicts com ancora, rotulo, localizacao, texto
    historico: dict  # ancora -> markdown do histórico do artigo

    @property
    def id(self) -> str:
        return str(self.cab.get("id", ""))

    @property
    def degrau(self):
        return TIPOS_NORMA.get(self.cab.get("tipo"), (None, None, None))[1]

    @property
    def apelido(self) -> str:
        return str(self.cab.get("apelido") or self.cab.get("titulo", ""))


def ancora_do_rotulo(rotulo: str) -> str | None:
    m = re.match(r"^Art\.\s*(\d+)\s*[º°]?\s*(-[A-Z])?", rotulo)
    return f"art-{m.group(1)}{(m.group(2) or '').lower()}" if m else None


def rotulo_da_ancora(ancora: str) -> str:
    m = re.match(r"^art-(\d+)(-[a-z])?$", ancora)
    if not m:
        return ancora
    n = int(m.group(1))
    return f"art. {n}{'º' if n < 10 else ''}{(m.group(2) or '').upper()}"


def artigos_do_texto(corpo: str) -> list[dict]:
    """Divide o corpo de uma norma em artigos, pelas âncoras <a id="art-N"></a>."""
    artigos, atual, titulos = [], None, {}
    for linha in corpo.split("\n"):
        m = ANCORA.match(linha.strip())
        cab = re.match(r"^(#{2,4}) (.+)$", linha)
        if m or cab or (linha.startswith("*") and not linha.startswith("**")):
            if atual:
                atual["texto"] = "\n".join(atual.pop("linhas")).strip()
                artigos.append(atual)
                atual = None
        if cab:
            nivel = len(cab.group(1))
            titulos = {n: t for n, t in titulos.items() if n < nivel}
            if cab.group(2) not in TITULOS_FORA_DA_LEI and not cab.group(2).startswith("Como ler"):
                titulos[nivel] = cab.group(2)
        elif m:
            atual = {"ancora": m.group(1), "localizacao": " > ".join(titulos[n] for n in sorted(titulos)),
                     "linhas": []}
        elif atual is not None:
            atual["linhas"].append(linha)
            if "rotulo" not in atual:
                r = ROTULO_ARTIGO.match(linha)
                if r:
                    atual["rotulo"] = r.group(1).strip()
    if atual:
        atual["texto"] = "\n".join(atual.pop("linhas")).strip()
        artigos.append(atual)
    for a in artigos:
        a.setdefault("rotulo", a["ancora"])
    return artigos


def historico_por_artigo(texto: str) -> dict:
    """Seções '### Art. N' do arquivo de histórico, por âncora."""
    partes = re.split(r"^### (Art\. .+)$", texto, flags=re.M)
    hist = {}
    for rotulo, conteudo in zip(partes[1::2], partes[2::2]):
        a = ancora_do_rotulo(rotulo)
        if a:
            hist[a] = conteudo.strip()
    return hist


def _e_arquivo_de_norma(arquivo: Path) -> bool:
    return arquivo.name not in ("README.md", "ARVORE.md") and not arquivo.stem.endswith("-historico")


def carregar_normas(raiz: Path = RAIZ) -> list[Norma]:
    normas = []
    pasta = raiz / "normas"
    if not pasta.is_dir():
        return normas
    for arquivo in sorted(pasta.rglob("*.md")):
        if not _e_arquivo_de_norma(arquivo):
            continue
        caminho = arquivo.relative_to(raiz).as_posix()
        lido = ler_texto(arquivo.read_text(encoding="utf-8"), caminho)
        hist = {}
        if lido.cab.get("historico") and (raiz / lido.cab["historico"]).is_file():
            hist = historico_por_artigo((raiz / lido.cab["historico"]).read_text(encoding="utf-8"))
        normas.append(Norma(caminho, lido.cab, lido.corpo, artigos_do_texto(lido.corpo), hist))
    return normas


def caminho_esperado(cab: dict) -> str | None:
    tipo = TIPOS_NORMA.get(cab.get("tipo"))
    if not tipo:
        return None
    pasta = f"normas/{tipo[0]}"
    if cab.get("tipo") == "convencao_coletiva":
        ufs = (cab.get("territorio") or {}).get("uf") or ["BR"]
        pasta += f"/{ufs[0] if len(ufs) == 1 and ufs[0] != 'todas' else 'BR'}"
    return f"{pasta}/{cab.get('id')}.md"


def validar_normas(normas: list[Norma], raiz: Path = RAIZ) -> list[str]:
    erros = []
    por_id = {}
    for n in normas:
        if n.id in por_id:
            erros.append(f"{n.caminho}: id '{n.id}' repetido (também em {por_id[n.id].caminho})")
        por_id[n.id] = n

    for n in normas:
        cab = n.cab

        def erro(msg: str) -> None:
            erros.append(f"{n.caminho}: {msg}")

        faltando = [c for c in CAMPOS_NORMA if c not in cab]
        if faltando:
            erro(f"faltam os campos {', '.join(faltando)}")
            continue
        if not re.fullmatch(r"[A-Z]+(-[A-Z0-9]+)+", n.id):
            erro(f"id '{n.id}' fora do padrão, como LEI-9394-1996 ou DEC-9235-2017")
        if cab["tipo"] not in TIPOS_NORMA:
            erro(f"tipo '{cab['tipo']}' não existe; use um de {', '.join(sorted(TIPOS_NORMA))}")
        elif n.caminho != caminho_esperado(cab):
            erro(f"o arquivo deveria estar em {caminho_esperado(cab)}")
        if cab["emissor"] not in EMISSORES:
            erro(f"emissor '{cab['emissor']}' não existe; use um de {', '.join(sorted(EMISSORES))}")
        if cab["ramo"] not in RAMOS:
            erro(f"ramo '{cab['ramo']}' não existe; use um de {', '.join(RAMOS)}")
        if cab["extracao"] not in EXTRACAO:
            erro(f"extracao '{cab['extracao']}' não existe; use um de {', '.join(sorted(EXTRACAO))}")
        if cab["situacao"] not in SITUACAO_NORMA:
            erro(f"situacao '{cab['situacao']}' não existe; use vigente ou historica")
        for campo in ("data", "publicado_em", "vigente_ate", "conferido_em"):
            if cab[campo] is not None and como_data(cab[campo]) is None:
                erro(f"'{campo}' precisa ser uma data 'AAAA-MM-DD' ou null")
        if cab["data"] is None and cab["conferido_em"] and cab["tipo"] not in {"instrumento", "nota_tecnica"}:
            erro("'data' só pode ficar vazia enquanto a norma não foi conferida")
        if cab["situacao"] == "historica" and not cab["vigente_ate"]:
            erro("norma histórica precisa de 'vigente_ate'")
        if cab["substituida_por"] and cab["substituida_por"] not in por_id:
            erro(f"'substituida_por' aponta para '{cab['substituida_por']}', que não está na árvore")
        territorio = cab["territorio"] if isinstance(cab["territorio"], dict) else None
        if not territorio or not isinstance(territorio.get("uf"), list) or not territorio["uf"]:
            erro("'territorio' precisa de 'uf' com uma lista, como [todas] ou [SP]")
        elif set(territorio["uf"]) - ESCOPO["uf"]:
            erro(f"uf desconhecida em 'territorio': {', '.join(sorted(set(territorio['uf']) - ESCOPO['uf']))}")
        if not cab.get("url_oficial") and not cab.get("outras_urls"):
            erro("precisa de 'url_oficial' ou de 'outras_urls'")

        # De onde vem: só a Constituição não tem pai.
        fundamento = cab["fundamento"] if isinstance(cab["fundamento"], list) else None
        if fundamento is None:
            erro("'fundamento' precisa ser uma lista")
        elif not fundamento and cab["tipo"] != "constituicao":
            erro("'fundamento' vazio: diga de qual norma esta deriva")
        else:
            for f in fundamento:
                pai = por_id.get(f.get("norma")) if isinstance(f, dict) else None
                if not pai:
                    erro(f"'fundamento' aponta para '{f.get('norma') if isinstance(f, dict) else f}', que não está na árvore")
                    continue
                if pai.id == n.id:
                    erro("a norma não pode ser fundamento de si mesma")
                if pai.cab.get("extracao") == "completa":
                    existentes = {a["ancora"] for a in pai.artigos}
                    faltam = [a for a in f.get("artigos") or [] if a not in existentes]
                    if faltam:
                        erro(f"'fundamento' cita {', '.join(faltam)} de {pai.id}, que não existe no texto")

        # Extração: texto no projeto exige artigos marcados e conferência.
        if cab["extracao"] != "planejada":
            if cab["tipo"] in {"instrumento", "nota_tecnica", "convencao_coletiva"}:
                conteudo = re.search(r"^## Conteúdo extraído\s*$([\s\S]*?)(?=^## |\Z)", n.corpo, re.M)
                if not conteudo or not re.sub(r"[\s#*\-]", "", conteudo.group(1)):
                    erro("instrumento, nota técnica ou convenção extraída precisa de conteúdo em '## Conteúdo extraído'")
            elif not n.artigos:
                erro("norma extraída sem nenhum artigo marcado com <a id=\"art-N\"></a>")
            if not cab["conferido_em"]:
                erro("norma extraída precisa de 'conferido_em'")
            if not cab["url_oficial"]:
                erro("norma extraída precisa de 'url_oficial'")
        if cab["historico"] and not (raiz / cab["historico"]).is_file():
            erro(f"o histórico '{cab['historico']}' não existe")
        ancoras = [a["ancora"] for a in n.artigos]
        repetidas = sorted({a for a in ancoras if ancoras.count(a) > 1})
        if repetidas:
            erro(f"artigos com âncora repetida: {', '.join(repetidas)}")

    erros += _ciclos(normas)
    return erros


def _ciclos(normas: list[Norma]) -> list[str]:
    pais = {n.id: [f.get("norma") for f in n.cab.get("fundamento") or [] if isinstance(f, dict)] for n in normas}
    erros, estado = [], {}

    def visita(i, caminho):
        if estado.get(i) == 1:
            erros.append(f"normas: fundamento em ciclo: {' -> '.join(caminho + [i])}")
            return
        if estado.get(i) == 2 or i not in pais:
            return
        estado[i] = 1
        for p in pais[i]:
            visita(p, caminho + [i])
        estado[i] = 2

    for i in pais:
        visita(i, [])
    return erros


def _url_chave(url: str) -> str:
    url = url.strip().lower().split("#")[0].rstrip("/")
    return re.sub(r"^https?://(www\.)?", "", url)


def artigos_citados(titulo: str) -> list[str]:
    """Âncoras dos artigos citados no título de uma fonte, como 'Lei X, arts. 4º e 6º'."""
    ancoras = []
    for trecho in re.findall(r"\barts?\.\s*([^;()]*)", titulo, flags=re.I):
        for num, suf in re.findall(r"(\d+)\s*[º°]?\s*(-[A-Z])?", trecho):
            ancoras.append(f"art-{num}{suf.lower()}")
    return ancoras


def base_legal(regras: list[Regra], normas: list[Norma]) -> dict:
    """Liga cada regra às normas que ela cita nas fontes, pelo link. Quando a fonte diz o
    artigo e a norma tem o texto no projeto, a ligação é com o artigo; senão, com a norma."""
    por_url = {}
    for n in normas:
        for u in [n.cab.get("url_oficial")] + list(n.cab.get("outras_urls") or []):
            if u:
                por_url[_url_chave(str(u))] = n
    ligacoes = {}
    for r in regras:
        for f in r.cab.get("fontes") or []:
            n = por_url.get(_url_chave(str(f.get("url", ""))))
            if not n:
                continue
            existentes = {a["ancora"] for a in n.artigos}
            citados = [a for a in artigos_citados(str(f.get("titulo", ""))) if a in existentes]
            for alvo in citados or [None]:
                if (n.id, alvo) not in ligacoes.get(r.id, []):
                    ligacoes.setdefault(r.id, []).append((n.id, alvo))
    return ligacoes


# ---------------------------------------------------------------- árvore

def filhos_por_norma(normas: list[Norma]) -> dict:
    """Pai principal de cada norma é o primeiro item de 'fundamento'."""
    filhos = {}
    for n in normas:
        fund = n.cab.get("fundamento") or []
        if fund and isinstance(fund[0], dict):
            filhos.setdefault(fund[0].get("norma"), []).append(n)
    for lista in filhos.values():
        lista.sort(key=lambda n: (n.degrau or 9, str(n.cab.get("data")), n.id))
    return filhos


def _origem(n: Norma, por_id: dict) -> str:
    partes = []
    for f in n.cab.get("fundamento") or []:
        pai = por_id.get(f.get("norma"))
        nome = pai.apelido if pai else f.get("norma")
        arts = ", ".join(rotulo_da_ancora(a) for a in f.get("artigos") or [])
        partes.append(f"{nome}{', ' + arts if arts else ''}")
    return "; ".join(partes)


def _rotulo_no(n: Norma, regras_da_norma: dict, por_id: dict) -> str:
    extracao = {"completa": "texto completo", "trecho": "trecho", "planejada": "planejada"}[n.cab["extracao"]]
    detalhes = [TIPOS_NORMA[n.cab["tipo"]][2], extracao]
    if n.cab["situacao"] == "historica":
        sub = por_id.get(n.cab.get("substituida_por"))
        detalhes.append(f"histórica{', substituída por ' + sub.apelido if sub else ''}")
    if not n.cab.get("conferido_em"):
        detalhes.append("a conferir")
    texto = f"[{n.cab['titulo']}]({Path(n.caminho).relative_to('normas').as_posix()}) ({'; '.join(detalhes)})"
    origem = _origem(n, por_id)
    if origem:
        texto += f". Vem de: {origem}"
    regras = regras_da_norma.get(n.id)
    if regras:
        texto += f". Regras: {', '.join(sorted(regras))}"
    return texto


def pendencias(normas: list[Norma], regras: list[Regra]) -> list[dict]:
    """O que falta fazer nas regras: a seção 'Em aberto' de cada uma, com as normas que ela cita."""
    ligacoes = base_legal(regras, normas)
    itens = []
    for r in sorted(regras, key=lambda r: r.id):
        texto = " ".join(_secao(r.corpo, "Em aberto").split())
        if texto:
            itens.append({"regra": r.id, "titulo": r.cab["titulo"], "texto": texto, "caminho": r.caminho,
                          "normas": sorted({nid for nid, _ in ligacoes.get(r.id, [])})})
    return itens


def arvore_md(normas: list[Norma], regras: list[Regra]) -> str:
    por_id = {n.id: n for n in normas}
    filhos = filhos_por_norma(normas)
    regras_da_norma = {}
    for rid, ligs in base_legal(regras, normas).items():
        for nid, _ in ligs:
            regras_da_norma.setdefault(nid, set()).add(rid)

    raizes = [n for n in normas if not n.cab.get("fundamento")]
    linhas = []

    def desce(n: Norma, nivel: int, vistos: set):
        if n.id in vistos:
            return
        vistos = vistos | {n.id}
        linhas.append(f"{'  ' * nivel}- {_rotulo_no(n, regras_da_norma, por_id)}")
        for f in filhos.get(n.id, []):
            desce(f, nivel + 1, vistos)

    for raiz in raizes:
        linhas.append(f"- {_rotulo_no(raiz, regras_da_norma, por_id)}")
        do_topo = filhos.get(raiz.id, [])
        for ramo, nome in RAMOS.items():
            do_ramo = [f for f in do_topo if f.cab.get("ramo") == ramo]
            if not do_ramo:
                continue
            linhas.append(f"  - **{nome}**")
            for f in do_ramo:
                desce(f, 2, {raiz.id})

    total = len(normas)
    extraidas = sum(1 for n in normas if n.cab.get("extracao") != "planejada")
    planejadas = [n for n in normas if n.cab.get("extracao") == "planejada"]
    a_conferir = sum(1 for n in normas if not n.cab.get("conferido_em"))

    roadmap = ["| degrau | norma | tipo | ramo | vem de |", "| --- | --- | --- | --- | --- |"]
    for n in sorted(planejadas, key=lambda n: (n.degrau or 9, list(RAMOS).index(n.cab["ramo"]), str(n.cab["data"]))):
        roadmap.append(f"| {n.degrau or 'ao lado'} | [{n.cab['titulo']}]({Path(n.caminho).relative_to('normas').as_posix()}) "
                       f"| {TIPOS_NORMA[n.cab['tipo']][2]} | {RAMOS[n.cab['ramo']]} | {_origem(n, por_id)} |")

    return "\n".join([
        "# Árvore de normas",
        "",
        "<!-- Arquivo gerado por `python scripts/regras.py arvore`. Não edite à mão: mude o cabeçalho das normas e rode o comando. -->",
        "",
        "Esta é a árvore das normas que a base cobre ou vai cobrir. Cada norma aparece embaixo da norma de onde vem, "
        "com o artigo, quando ele é conhecido. A [escada de normas](README.md) explica os degraus.",
        "",
        f"São {total} normas: {extraidas} já com texto no projeto e {len(planejadas)} planejadas. "
        f"{a_conferir} ainda não foram conferidas na fonte oficial e aparecem com a marca \"a conferir\".",
        "",
        "Como ler cada linha: o nome leva ao arquivo da norma; entre parênteses vêm o tipo, o estado da extração "
        "(texto completo, trecho ou planejada) e a situação; \"Vem de\" diz de qual norma e artigo ela deriva; "
        "\"Regras\" lista as regras da base que citam a norma. Uma norma que deriva de mais de uma aparece embaixo da primeira, "
        "e as outras ficam em \"Vem de\".",
        "",
        "## Árvore",
        "",
        *linhas,
        "",
        "## O que falta extrair",
        "",
        "Em ordem de degrau. Ao extrair uma norma, os filhos que ela revela entram aqui como planejados.",
        "",
        *(roadmap if planejadas else ["Nenhuma norma planejada no momento."]),
        "",
        "## O que falta conferir nas regras",
        "",
        "Vem da seção \"Em aberto\" de cada regra. Quando o ponto for resolvido, apague-o da regra e rode o comando.",
        "",
        *(f"- [{p['regra']}](../{p['caminho']}): {_links_para_a_arvore(p['texto'])}" for p in pendencias(normas, regras)),
        "",
    ])


def _links_para_a_arvore(texto: str) -> str:
    """Links escritos na regra (../../normas/x) passam a valer a partir de normas/."""
    return texto.replace("](../../normas/", "](")


def arvore_json(normas: list[Norma], regras_da_norma: dict, a_fazer: list[dict] = ()) -> dict:
    """A árvore aninhada: cada norma com os filhos que vêm dela (pelo primeiro fundamento)."""
    filhos = filhos_por_norma(normas)

    def no(n: Norma, vistos: set) -> dict:
        vistos = vistos | {n.id}
        return {
            "id": n.id, "titulo": n.cab["titulo"], "tipo": n.cab["tipo"], "degrau": n.degrau, "ramo": n.cab["ramo"],
            "extracao": n.cab["extracao"], "situacao": n.cab["situacao"], "fundamento": n.cab["fundamento"],
            "conferido_em": n.cab["conferido_em"], "url": f"{SITE}/{n.caminho}",
            "regras": sorted(regras_da_norma.get(n.id, [])),
            "filhos": [no(f, vistos) for f in filhos.get(n.id, []) if f.id not in vistos],
        }

    return {"versao_formato": VERSAO_FORMATO, "site": SITE, "total": len(normas),
            "ramos": RAMOS,
            "pendencias": [{**p, "url": f"{SITE}/{p['caminho']}"} for p in a_fazer],
            "raizes": [no(n, set()) for n in normas if not n.cab.get("fundamento")]}


def verificar_arvore(normas: list[Norma], regras: list[Regra], raiz: Path = RAIZ) -> list[str]:
    if not normas:
        return []
    arquivo = raiz / ARQUIVO_ARVORE
    atual = arquivo.read_text(encoding="utf-8") if arquivo.is_file() else ""
    if atual != arvore_md(normas, regras):
        return [f"{ARQUIVO_ARVORE}: está desatualizada; rode python scripts/regras.py arvore"]
    return []


# ---------------------------------------------------------------- publicação

def _json_ok(valor):
    if isinstance(valor, date):
        return valor.isoformat()
    raise TypeError(f"valor não serializável: {valor!r}")


def _grava_json(caminho: Path, dados) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2, default=_json_ok) + "\n", encoding="utf-8")


def _copia(raiz: Path, saida: Path, caminho: str) -> None:
    destino = saida / caminho
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes((raiz / caminho).read_bytes())


def _titulo_md(texto: str, padrao: str) -> str:
    m = re.search(r"^# (.+)$", texto, flags=re.M)
    return m.group(1).strip() if m else padrao


def _secao(texto: str, titulo: str) -> str:
    m = re.search(rf"^## {re.escape(titulo)}\n(.*?)(?=^## |\Z)", texto, flags=re.M | re.S)
    return m.group(1).strip() if m else ""


# Índices leves: o agente acha o artigo sem baixar o texto inteiro da norma.

PALAVRAS_COMUNS = set("""
ainda além antes aquele aquela após assim através cada caput como conforme contra deste desta desse dessa
dele dela deles delas depois desde dever deverá deverão devem devidamente disposto entre essa esse esta este
estas estes forma inciso incisos lhes mais mediante menos mesmo mesma nela nele nesta neste nessa nesse onde
outra outro outras outros para parágrafo parágrafos pela pelas pelo pelos poderá poderão pode podem porque
qualquer quando quanto quais qual quem respectivo respectiva respectivos respectivas salvo seja sejam sempre
sendo será serão seus suas sobre também tanto todas todos toda todo termos alínea alíneas artigo artigos
deve dois duas três quatro cinco seis sete oito nove lei leis decreto decretos portaria resolução redação
dada incluído incluída revogado revogada vide regulamento vigência nº art arts
cujo cuja cujos cujas sido tenha tenham dentro fora estar está estejam esteja foram forem fosse ser serem
apenas somente inclusive exceto caso casos modo meio partir sejam seu sua ainda desta dessa nestes nestas
referido referida referidos referidas previsto prevista previstos previstas observado observada observados
respeitado respeitada respeitados dispõe trata trate aquelas aqueles estiver estiverem houver puder
isso isto aquilo numa numas nunca então cujas quer vezes nestes daquele daquela
""".split())

NOTA_DE_EDICAO = re.compile(
    r"\s*\((?:[“\"]?(?:caput|parágrafo|inciso|alínea|artigo)[^()]{0,40})?"
    r"(?:redação|incluíd|revogad|vide|regulament|vigência|acrescid|renumerad|com redação)[^()]*(?:\([^()]*\)[^()]*)*\)",
    flags=re.I)


def texto_limpo(a: dict) -> str:
    """O texto do artigo sem marcação, sem o rótulo e sem as notas de quem alterou o quê."""
    texto = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", a["texto"])
    texto = re.sub(r"<[^>]+>|[*_`#>]", "", texto)
    def sem_rotulo(t: str) -> str:
        return re.sub(r"^Art\.\s*[\d.]+\s*[º°o]?(-[A-Z]+)?(?![a-zà-ú])\s*[.\-–]?\s*", "", " ".join(t.split()))

    # Artigo revogado só tem a nota: nesse caso ela fica.
    return sem_rotulo(NOTA_DE_EDICAO.sub("", texto)) or sem_rotulo(texto)


def resumo_do_artigo(a: dict, limite: int = 160) -> str:
    texto = texto_limpo(a)
    if len(texto) <= limite:
        return texto
    return texto[:limite].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


# Página que passa disso é dividida: ferramentas de leitura cortam arquivos grandes.
LIMITE_PAGINA = 20_000

SUFIXOS = ("amentos", "imentos", "amento", "imento", "adoras", "adores", "adora", "ador", "ações", "ação",
           "idades", "idade", "mente", "ados", "adas", "idos", "idas", "ado", "ada", "ido", "ida", "ais", "al")


def radical(palavra: str) -> str:
    """Corte grosseiro de terminação, só para juntar variantes como saneador, saneadoras e saneamento."""
    for sufixo in SUFIXOS:
        if palavra.endswith(sufixo) and len(palavra) - len(sufixo) >= 4:
            return palavra.removesuffix(sufixo)
    base = palavra[:-1] if palavra.endswith("s") else palavra
    return base[:-1] if base[-1] in "aeo" and len(base) > 4 else base


def _palavras(texto: str) -> set[str]:
    texto = texto.lower().replace("ü", "u")  # textos antigos escrevem "freqüência"
    return {p for p in re.findall(r"[a-zà-öø-ÿ]+(?:-[a-zà-öø-ÿ]+)*", texto)
            if len(p) >= 4 and p not in PALAVRAS_COMUNS and not re.fullmatch(r"[ivxl]+", p)}


def termos_da_norma(artigos: list[dict]) -> dict[str, list[str]]:
    """Índice remissivo: das palavras para os artigos onde aparecem. Variantes dividem a linha
    ("saneador/saneamento"). Termo que está em mais de um quinto dos artigos não ajuda a escolher
    e fica de fora."""
    onde = {}
    for i, a in enumerate(artigos):
        for p in _palavras(texto_limpo(a)):
            onde.setdefault(p, set()).add(i)
    grupos = {}
    for p in sorted(onde):
        grupos.setdefault(radical(p), []).append(p)
    teto = max(10, len(artigos) // 5)
    termos = {}
    for palavras in grupos.values():
        juntos = set().union(*(onde[p] for p in palavras))
        # Grupo comum demais: cada variante volta a valer sozinha.
        linhas = [(palavras, juntos)] if len(juntos) <= teto else [([p], onde[p]) for p in palavras]
        for nomes, indices in linhas:
            if len(indices) <= teto:
                termos["/".join(nomes)] = [artigos[i]["ancora"] for i in sorted(indices)]
    return dict(sorted(termos.items()))


def em_partes(blocos: list, limite: int) -> list[list]:
    """Agrupa blocos (chave, texto) sem passar do limite de caracteres por grupo."""
    partes, tamanho = [[]], 0
    for bloco in blocos:
        if partes[-1] and tamanho + len(bloco[1]) > limite:
            partes.append([])
            tamanho = 0
        partes[-1].append(bloco)
        tamanho += len(bloco[1]) + 1
    return partes


def grava_paginado(caminho: str, saida: Path, cabecalho: list[str], blocos: list, descreve) -> None:
    """Grava o índice numa página só ou, se for grande, numa capa com o que há em cada parte."""
    base = caminho.removesuffix(".md")
    teto = LIMITE_PAGINA - len("\n".join(cabecalho)) - 200
    total = sum(len(t) + 1 for _, t in blocos)
    if total > teto:  # partes de tamanho parecido, sem sobrar uma quase vazia
        teto = min(teto, total // -(-total // teto) + max(len(t) for _, t in blocos))
    partes = em_partes(blocos, teto)
    if len(partes) == 1:
        paginas = {caminho: cabecalho + [t for _, t in partes[0]]}
    else:
        capa = cabecalho + ["Está dividido em partes. Abra só a que interessa:", ""]
        paginas = {caminho: capa}
        for i, parte in enumerate(partes, 1):
            capa.append(f"- [Parte {i}]({SITE}/{base}-{i}.md): {descreve([c for c, _ in parte])}")
            paginas[f"{base}-{i}.md"] = [cabecalho[0] + f" (parte {i} de {len(partes)})", "",
                                         f"Todas as partes: {SITE}/{caminho}", ""] + [t for _, t in parte]
    for arquivo, linhas in paginas.items():
        destino = saida / arquivo
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def grava_indices(n: Norma, citado_por: dict, saida: Path) -> None:
    cabecalho = [
        f"# Índice de artigos: {n.cab['titulo']}",
        "",
        "Uma linha por artigo, com o começo da redação. Abra o link para ler o texto. "
        f"Para procurar por assunto: {SITE}/normas/{n.id}/termos.md",
        "",
    ]
    blocos, local = [], object()
    for a in n.artigos:
        regras = citado_por.get((n.id, a["ancora"]))
        sufixo = f" (regras: {', '.join(regras)})" if regras else ""
        linha = f"- [{a['rotulo']}]({SITE}/normas/{n.id}/{a['ancora']}.md): {resumo_do_artigo(a)}{sufixo}"
        if a["localizacao"] != local:
            local = a["localizacao"]
            linha = f"\n## {local or 'Sem divisão'}\n\n{linha}"
        blocos.append((a, linha))

    def artigos_da_parte(artigos):
        locais = dict.fromkeys(a["localizacao"].split(" > ")[-1].rstrip(".") for a in artigos if a["localizacao"])
        return f"{artigos[0]['rotulo']} a {artigos[-1]['rotulo']}" + (f". {'; '.join(locais)}" if locais else "")

    grava_paginado(f"normas/{n.id}/indice.md", saida, cabecalho, blocos, artigos_da_parte)

    cabecalho = [
        f"# Termos: {n.cab['titulo']}",
        "",
        "Índice remissivo: em que artigos cada palavra aparece, com as variantes na mesma linha. "
        "Palavras presentes em boa parte da norma ficam de fora. "
        f"Para ler um artigo, troque N em {SITE}/normas/{n.id}/art-N.md pelo número da lista, como 1 ou 2-a. "
        f"Se vierem vários números, veja do que trata cada um no índice dos artigos: {SITE}/normas/{n.id}/indice.md",
        "",
    ]
    blocos = [(t, f"{t}: {', '.join(a.removeprefix('art-') for a in arts)}")
              for t, arts in termos_da_norma(n.artigos).items()]
    grava_paginado(f"normas/{n.id}/termos.md", saida, cabecalho, blocos,
                  lambda ts: f"de \"{ts[0].split('/')[0]}\" a \"{ts[-1].split('/')[0]}\"")


# Assuntos: a ponte entre o que se pergunta e as palavras da lei.

def carregar_assuntos(raiz: Path = RAIZ) -> list[dict]:
    arquivo = raiz / ARQUIVO_ASSUNTOS
    return yaml.load(arquivo.read_text(encoding="utf-8"), Loader=Loader) or [] if arquivo.is_file() else []


def _padrao(expressao: str) -> str:
    expressao = expressao.lower().replace("ü", "u")
    if expressao.endswith("*"):
        return r"\b" + re.escape(expressao[:-1]) + r"\w*"
    return r"\b" + re.escape(expressao) + r"\b"


# Assunto que casa com mais que isso numa norma não ajuda a escolher o artigo.
MAXIMO_POR_NORMA = 12


def artigos_por_assunto(assuntos: list[dict], normas: list[Norma]) -> list[tuple[dict, list]]:
    """Para cada assunto, os artigos de cada norma que usam alguma das expressões."""
    textos = [(n, [(a, texto_limpo(a).lower().replace("ü", "u")) for a in n.artigos])
              for n in sorted(normas, key=lambda n: (n.degrau or 9, n.id)) if n.cab.get("extracao") != "planejada"]
    achados = []
    for assunto in assuntos:
        padrao = re.compile("|".join(_padrao(e) for e in assunto.get("buscar") or [" "]))
        por_norma = []
        for n, artigos in textos:
            if assunto.get("normas") and n.id not in assunto["normas"]:
                continue
            casam = [a for a, texto in artigos if padrao.search(texto)]
            if casam:
                por_norma.append((n, casam))
        achados.append((assunto, por_norma))
    return achados


def validar_assuntos(assuntos: list, normas: list[Norma]) -> list[str]:
    if not assuntos:
        return []
    erros = [f"{ARQUIVO_ASSUNTOS}: cada item precisa de 'assunto' e de uma lista em 'buscar': {a}"
             for a in assuntos if not (isinstance(a, dict) and a.get("assunto") and a.get("buscar"))]
    if erros:
        return erros
    ids = {n.id for n in normas}
    cobertas = set()
    for assunto, por_norma in artigos_por_assunto(assuntos, normas):
        nome = assunto["assunto"]
        erros += [f"{ARQUIVO_ASSUNTOS}: '{nome}' cita a norma '{i}', que não está na árvore"
                  for i in assunto.get("normas") or [] if i not in ids]
        if not por_norma:
            erros.append(f"{ARQUIVO_ASSUNTOS}: '{nome}' não casa com nenhum artigo")
        for n, artigos in por_norma:
            cobertas.add(n.id)
            if len(artigos) > MAXIMO_POR_NORMA:
                erros.append(f"{ARQUIVO_ASSUNTOS}: '{nome}' casa com {len(artigos)} artigos de {n.id}; "
                             f"use uma expressão mais precisa (máximo {MAXIMO_POR_NORMA})")
    erros += [f"{ARQUIVO_ASSUNTOS}: {n.id} tem artigos e não aparece em nenhum assunto; acrescente um"
              for n in normas if n.artigos and n.cab.get("extracao") != "planejada" and n.id not in cobertas]
    return erros


LINK_DE_ARTIGO = re.compile(r"\]\((?:\.\./)+normas/[a-z_]+/(?:[A-Z]{2}/)?([A-Z0-9-]+)\.md#(art-[0-9a-z-]+)\)")


def com_links_de_artigo(texto: str, existentes: set) -> str:
    """No site, um link para um artigo abre a página dele, e não a norma inteira."""
    def troca(m):
        return f"]({SITE}/normas/{m[1]}/{m[2]}.md)" if (m[1], m[2]) in existentes else m[0]
    return LINK_DE_ARTIGO.sub(troca, texto)


def pagina_do_artigo(n: Norma, a: dict, regras_ligadas: list[Regra]) -> str:
    i = n.artigos.index(a)
    vizinhos = [f"Artigo {nome}: {SITE}/normas/{n.id}/{n.artigos[j]['ancora']}.md"
                for nome, j in (("anterior", i - 1), ("seguinte", i + 1)) if 0 <= j < len(n.artigos)]
    linhas = [
        f"# {a['rotulo']}: {n.cab['titulo']}",
        "",
        *([f"Localização na norma: {a['localizacao']}."] if a["localizacao"] else []),
        f"Texto oficial: {n.cab['url_oficial']}. Conferido em {n.cab['conferido_em']}.",
        f"Norma completa: {SITE}/{n.caminho}#{a['ancora']}",
        f"Outros artigos: {SITE}/normas/{n.id}/indice.md",
        *vizinhos,
        "",
        "## Texto vigente",
        "",
        a["texto"],
        "",
    ]
    if n.cab.get("historico"):
        mudou = a["ancora"] in n.historico
        linhas += ["## Histórico", "",
                   f"Redações anteriores e mudanças: {SITE}/normas/{n.id}/{a['ancora']}-historico.md" if mudou
                   else "Nenhuma mudança registrada desde a publicação original.", ""]
    if regras_ligadas:
        linhas += ["## Regras da base que citam este artigo", ""]
        linhas += [f"- [{r.id}]({SITE}/{r.caminho}): {r.cab['titulo']}" for r in regras_ligadas]
        linhas.append("")
    return "\n".join(linhas)


def grava_indices_gerais(regras: list[Regra], normas: list[Norma], assuntos: list, citado_por: dict,
                         saida: Path) -> None:
    """Os índices por onde se entra: regras de cada tema, normas com texto e assuntos."""
    for tema, (nome, _) in NOMES_TEMA.items():
        # As que valem hoje vêm primeiro; as históricas, no fim.
        do_tema = sorted((r for r in regras if r.cab["tema"] == tema), key=lambda r: r.cab["status"] == "historica")
        if not do_tema:
            continue
        blocos = [(r.id, f"- [{r.id}]({SITE}/{r.caminho}): {r.cab['titulo']} "
                         f"(status {r.cab['status']}, confiança {r.cab['confianca']})") for r in do_tema]
        grava_paginado(f"regras/{tema}/indice.md", saida,
                       [f"# Regras: {nome}", "", f"Outros temas, assuntos e normas: {SITE}/llms.txt", ""],
                       blocos, lambda ids: f"{ids[0]} a {ids[-1]}")

    com_texto = [n for n in normas if n.cab.get("extracao") != "planejada"]
    blocos = []
    for ramo, nome in [(None, "Constituição"), *RAMOS.items()]:
        do_ramo = sorted((n for n in com_texto if (None if n.cab["tipo"] == "constituicao" else n.cab["ramo"]) == ramo),
                         key=lambda n: (n.degrau or 9, n.id))
        for i, n in enumerate(do_ramo):
            links = (f"; [artigos]({SITE}/normas/{n.id}/indice.md), [termos]({SITE}/normas/{n.id}/termos.md)"
                     if n.artigos else "")
            if n.cab.get("historico"):
                links += f", [histórico]({SITE}/{n.cab['historico']})"
            abrangencia = {"completa": "texto completo", "trecho": "trecho"}[n.cab["extracao"]]
            linha = f"- [{n.cab['titulo']}]({SITE}/{n.caminho}): {abrangencia}{links}"
            blocos.append((n.id, f"\n## {nome}\n\n{linha}" if i == 0 else linha))
    grava_paginado("normas/indice.md", saida,
                   ["# Normas com texto no projeto", "",
                    f"De onde vem cada uma: {SITE}/normas/README.md. Todas, inclusive as planejadas: {SITE}/{ARQUIVO_ARVORE}", ""],
                   blocos, lambda ids: f"{ids[0]} a {ids[-1]}")

    blocos = []
    for assunto, por_norma in artigos_por_assunto(assuntos, normas):
        linhas = [f"\n## {assunto['assunto']}", ""]
        if assunto.get("tambem"):
            linhas += [f"Também: {', '.join(assunto['tambem'])}.", ""]
        for n, artigos in por_norma:
            links = ", ".join(f"[{a['rotulo']}]({SITE}/normas/{n.id}/{a['ancora']}.md)" for a in artigos)
            linhas.append(f"- {n.apelido}: {links}")
        ligadas = sorted({i for n, artigos in por_norma for a in artigos for i in citado_por.get((n.id, a["ancora"]), [])})
        if ligadas:
            caminho = {r.id: r.caminho for r in regras}
            linhas.append(f"- Regras da base: {', '.join(f'[{i}]({SITE}/{caminho[i]})' for i in ligadas)}")
        blocos.append((assunto["assunto"], "\n".join(linhas)))
    grava_paginado("assuntos.md", saida,
                   ["# Assuntos", "",
                    "Do assunto para o artigo de lei. A lista vem da busca de expressões no texto e não é exaustiva. "
                    f"Se o assunto não está aqui, use o índice de termos de cada norma, em {SITE}/normas/indice.md", ""],
                   blocos, lambda nomes: "; ".join(nomes))


def publicar(regras: list[Regra], saida: Path, raiz: Path = RAIZ) -> None:
    saida.mkdir(parents=True, exist_ok=True)
    ordenadas = sorted(regras, key=lambda r: r.id)
    normas = carregar_normas(raiz)
    ligacoes = base_legal(ordenadas, normas)
    existentes = {(n.id, a["ancora"]) for n in normas if n.cab.get("extracao") != "planejada" for a in n.artigos}
    por_id = {r.id: r for r in ordenadas}
    norma_por_id = {n.id: n for n in normas}

    def url_artigo(nid: str, ancora: str) -> str:
        return f"{SITE}/normas/{nid}/{ancora}.md"

    # regras.json e historico.json
    itens = []
    for r in ordenadas:
        itens.append({
            **r.cab,
            "arquivo": r.caminho,
            "url": f"{SITE}/{r.caminho}",
            "url_github": f"{GITHUB_ARQUIVO}/{r.caminho}",
            "base_legal": [
                {"norma": nid,
                 "artigo": next(a["rotulo"] for a in norma_por_id[nid].artigos if a["ancora"] == anc) if anc else None,
                 "url": url_artigo(nid, anc) if anc else f"{SITE}/{norma_por_id[nid].caminho}"}
                for nid, anc in ligacoes.get(r.id, [])],
            "corpo": com_links_de_artigo(r.corpo, existentes),
        })
    ultima = max((str(r.cab["atualizado_em"]) for r in ordenadas), default=None)
    _grava_json(saida / "regras.json", {
        "nome": "Regras Abertas do Ensino Superior",
        "versao_formato": VERSAO_FORMATO,
        "repositorio": REPOSITORIO,
        "site": SITE,
        "licenca": "CC BY 4.0",
        "atualizado_em": ultima,
        "total": len(itens),
        "regras": itens,
    })
    _grava_json(saida / "indice.json", {
        "versao_formato": VERSAO_FORMATO, "site": SITE, "total": len(ordenadas),
        "regras": [{**{c: r.cab.get(c) for c in ("id", "titulo", "tema", "status", "confianca", "escopo",
                                                  "vigente_ate", "conferido_em")},
                    "url": f"{SITE}/{r.caminho}"} for r in ordenadas],
    })
    eventos = sorted(
        ({"data": str(l["data"]), "id": r.id, "titulo": r.cab["titulo"], "tipo": l["tipo"],
          "descricao": l["descricao"]} for r in ordenadas for l in r.cab["historico"]),
        key=lambda e: (e["data"], e["id"]), reverse=True,
    )
    _grava_json(saida / "historico.json", {"versao_formato": VERSAO_FORMATO, "total": len(eventos), "eventos": eventos})

    # normas.json (catálogo) e, por norma, o JSON, os índices e uma página por artigo
    citado_por, regras_da_norma = {}, {}
    for rid, ligs in ligacoes.items():
        for nid, anc in ligs:
            regras_da_norma.setdefault(nid, set()).add(rid)
            if anc:
                citado_por.setdefault((nid, anc), []).append(rid)
    filhos = filhos_por_norma(normas)
    lista_normas = []
    for n in sorted(normas, key=lambda n: (n.degrau or 9, n.id)):
        artigos = []
        for a in (n.artigos if n.cab.get("extracao") != "planejada" else []):
            regras_ligadas = [por_id[i] for i in citado_por.get((n.id, a["ancora"]), [])]
            pagina = saida / "normas" / n.id / f"{a['ancora']}.md"
            pagina.parent.mkdir(parents=True, exist_ok=True)
            pagina.write_text(pagina_do_artigo(n, a, regras_ligadas), encoding="utf-8")
            if n.cab.get("historico") and a["ancora"] in n.historico:
                pagina.with_name(f"{a['ancora']}-historico.md").write_text(
                    f"# Histórico do {a['rotulo']}: {n.cab['titulo']}\n\nTexto vigente: "
                    f"{SITE}/normas/{n.id}/{a['ancora']}.md\n\n{n.historico[a['ancora']]}\n", encoding="utf-8")
            artigos.append({
                "id": f"{n.id}-{a['ancora']}",
                "artigo": a["rotulo"],
                "localizacao": a["localizacao"],
                "texto": a["texto"],
                "historico": n.historico.get(a["ancora"]) if n.cab.get("historico") else None,
                "regras": [r.id for r in regras_ligadas],
                "url": url_artigo(n.id, a["ancora"]),
            })
        dados = {
            **{c: n.cab[c] for c in CAMPOS_NORMA},
            "apelido": n.cab.get("apelido"),
            "outras_urls": n.cab.get("outras_urls") or [],
            "degrau": n.degrau,
            "filhos": [f.id for f in filhos.get(n.id, [])],
            "regras": sorted(regras_da_norma.get(n.id, [])),
            "arquivo": n.caminho,
            "url": f"{SITE}/{n.caminho}",
            "url_github": f"{GITHUB_ARQUIVO}/{n.caminho}",
            "url_historico": f"{SITE}/{n.cab['historico']}" if n.cab.get("historico") else None,
            "total_artigos": len(artigos),
            "url_indice": None,
            "url_termos": None,
            "url_dados": None,
        }
        if artigos:
            dados["url_indice"] = f"{SITE}/normas/{n.id}/indice.md"
            dados["url_termos"] = f"{SITE}/normas/{n.id}/termos.md"
            dados["url_dados"] = f"{SITE}/normas/{n.id}.json"
            grava_indices(n, citado_por, saida)
            _grava_json(saida / "normas" / f"{n.id}.json",
                        {"versao_formato": VERSAO_FORMATO, "site": SITE, **dados, "artigos": artigos})
        lista_normas.append(dados)
    _grava_json(saida / "normas.json", {"versao_formato": VERSAO_FORMATO, "site": SITE, "total": len(lista_normas),
                                        "normas": lista_normas})
    _grava_json(saida / "arvore.json", arvore_json(normas, regras_da_norma, pendencias(normas, ordenadas)))
    # Endereço antigo da árvore: só redireciona para o roadmap.
    (saida / "arvore.html").write_text(Path(__file__).with_name("arvore.html").read_text(encoding="utf-8"), encoding="utf-8")

    # Textos em markdown, nos mesmos caminhos do repositório.
    copiados = [r.caminho for r in ordenadas]
    if (raiz / "temas").is_dir():
        copiados += [p.relative_to(raiz).as_posix() for p in sorted((raiz / "temas").glob("*.md"))]
    if (raiz / "normas").is_dir():
        copiados += [p.relative_to(raiz).as_posix() for p in sorted((raiz / "normas").rglob("*.md"))]
    copiados += [c for c in ("COMO-FUNCIONA.md", "README.md", "ROADMAP.md", "AGENTS.md", "CONTRIBUTING.md", "glossario.md", "fontes.md", "LICENSE") if (raiz / c).is_file()]
    copiados += [p.relative_to(raiz).as_posix() for p in sorted((raiz / "docs" / "imagens").glob("*.png"))]
    for c in copiados:
        _copia(raiz, saida, c)
        if c.startswith(("regras/", "temas/")):
            destino = saida / c
            destino.write_text(com_links_de_artigo(destino.read_text(encoding="utf-8"), existentes), encoding="utf-8")

    grava_indices_gerais(ordenadas, normas, carregar_assuntos(raiz), citado_por, saida)
    temas = [(p.relative_to(raiz).as_posix(), _titulo_md(p.read_text(encoding="utf-8"), p.stem))
             for p in sorted((raiz / "temas").glob("*.md"))] if (raiz / "temas").is_dir() else []
    agentes = (raiz / "AGENTS.md").read_text(encoding="utf-8") if (raiz / "AGENTS.md").is_file() else ""
    (saida / "llms.txt").write_text(llms_txt(ordenadas, temas, agentes), encoding="utf-8")
    (saida / "llms-full.txt").write_text(com_links_de_artigo(llms_full(ordenadas, temas, raiz), existentes), encoding="utf-8")
    (saida / "index.html").write_text(com_nova_guia(index_html(ordenadas, normas, temas, ultima)), encoding="utf-8")


def llms_txt(regras: list[Regra], temas: list, agentes: str) -> str:
    """Um mapa curto: diz por onde entrar. As listas ficam nos índices, que crescem sem pesar aqui."""
    l = [
        "# Regras Abertas do Ensino Superior",
        "",
        "> Base pública das regras de gestão acadêmica do ensino superior privado brasileiro (graduação, sistema "
        "federal de ensino): regulação e avaliação, corpo docente, regras trabalhistas do professor e educação a "
        "distância. Cada regra traz fonte, vigência, escopo, status, confiança e histórico. Conteúdo sob CC BY 4.0.",
        "",
    ]
    consulta = _secao(agentes, "Consulta")
    if consulta:
        l += ["## Como responder com esta base", "", consulta, ""]
    l += ["## Regras por tema", "", "Cada índice traz uma frase com a resposta de cada regra.", ""]
    for tema, (nome, assunto) in NOMES_TEMA.items():
        total = sum(1 for r in regras if r.cab["tema"] == tema)
        if total:
            l.append(f"- [{nome}]({SITE}/regras/{tema}/indice.md): {assunto} ({total})")
    l += [
        "",
        "## Lei",
        "",
        f"- [Assuntos]({SITE}/assuntos.md): do assunto para o artigo (frequência, transferência, anuidade, estágio, dados pessoais)",
        f"- [Normas com texto]({SITE}/normas/indice.md): cada uma com índice de artigos e de termos",
        "",
    ]
    if temas:
        l += ["## Temas, para contexto do setor", ""] + [f"- [{t}]({SITE}/{c})" for c, t in temas] + [""]
    l += [
        "## Outros",
        "",
        f"- [Glossário]({SITE}/glossario.md)",
        f"- [Fontes]({SITE}/fontes.md)",
        f"- [Como a base funciona]({SITE}/COMO-FUNCIONA.md): as regras do produto",
        f"- [Instruções completas para agentes]({SITE}/AGENTS.md)",
        f"- [Repositório]({REPOSITORIO})",
        "",
        "## Carga em lote",
        "",
        "Para programas que carregam a base. São arquivos grandes: não os abra para responder uma pergunta.",
        "",
        f"- [indice.json]({SITE}/indice.json): as regras sem o corpo",
        f"- [regras.json]({SITE}/regras.json): as regras completas, com a base legal",
        f"- [normas.json]({SITE}/normas.json): catálogo das normas, com o link do JSON de cada uma (`url_dados`)",
        f"- [arvore.json]({SITE}/arvore.json): a árvore de normas",
        f"- [historico.json]({SITE}/historico.json): mudanças nas regras",
        f"- [llms-full.txt]({SITE}/llms-full.txt): regras, temas e glossário num arquivo só",
        "",
    ]
    return "\n".join(l)


def llms_full(regras: list[Regra], temas: list, raiz: Path) -> str:
    partes = ["# Regras Abertas do Ensino Superior: texto completo",
              "",
              f"Todas as regras, temas e o glossário. Índice e instruções em {SITE}/llms.txt. "
              f"As leis ficam fora deste arquivo: comece pelas normas listadas no llms.txt.",
              ""]
    for r in regras:
        partes += [f"\n---\nfonte: {SITE}/{r.caminho}\n---\n", (raiz / r.caminho).read_text(encoding="utf-8").strip()]
    for c, _ in temas:
        partes += [f"\n---\nfonte: {SITE}/{c}\n---\n", (raiz / c).read_text(encoding="utf-8").strip()]
    if (raiz / "glossario.md").is_file():
        partes += [f"\n---\nfonte: {SITE}/glossario.md\n---\n", (raiz / "glossario.md").read_text(encoding="utf-8").strip()]
    return "\n".join(partes) + "\n"


# Na mesma guia ficam só as âncoras e as páginas do site, que têm menu para voltar.
NA_MESMA_GUIA = ("#", "./", "roadmap.html", "indice.html")


def com_nova_guia(pagina: str) -> str:
    """Links que saem das páginas do site (outro endereço ou arquivo de texto) abrem em nova guia."""
    def troca(m):
        abre, href = m[0], m[1]
        if href.startswith(NA_MESMA_GUIA) or "target=" in abre:
            return abre
        return abre.replace("<a ", '<a target="_blank" rel="noopener" ', 1)
    return re.sub(r"""<a [^>]*?href=["']?([^"'\s>]*)[^>]*>""", troca, pagina)


def index_html(regras: list[Regra], normas: list[Norma], temas: list, ultima) -> str:
    e = html.escape

    def lista(itens):
        return "<ul>" + "".join(f'<li><a href="{e(h)}">{e(t)}</a>{e(x)}</li>' for h, t, x in itens) + "</ul>"

    return (
        "<!doctype html><html lang=pt-BR><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        "<title>Regras Abertas do Ensino Superior</title>"
        "<link rel=alternate type=text/plain href=llms.txt title=llms.txt>"
        "<style>body{font-family:system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;line-height:1.5}</style>"
        "<h1>Regras Abertas do Ensino Superior</h1>"
        "<p>Base pública das regras de gestão acadêmica do ensino superior privado brasileiro. "
        f"{len(regras)} regras. Última atualização: {e(str(ultima))}.</p>"
        '<p><a href="roadmap.html">Ver o roadmap</a>, com a árvore de normas e o que falta documentar.</p>'
        "<h2>Para agentes e sistemas</h2>"
        + lista([("llms.txt", "llms.txt", ": resumo, instruções de uso e lista de tudo o que está publicado"),
                 ("AGENTS.md", "AGENTS.md", ": instruções para agentes"),
                 ("COMO-FUNCIONA.md", "Como a base funciona", ": as regras do produto"),
                 ("indice.json", "indice.json", ": lista curta das regras"),
                 ("regras.json", "regras.json", ": todas as regras"),
                 ("normas.json", "normas.json", ": catálogo das normas"),
                 ("arvore.json", "arvore.json", ": árvore de normas"),
                 ("historico.json", "historico.json", ": mudanças nas regras"),
                 ("llms-full.txt", "llms-full.txt", ": regras, temas e glossário num arquivo só")])
        + "<h2>Normas</h2>"
        + lista([("normas/README.md", "Escada de normas", ""), (ARQUIVO_ARVORE, "Árvore de normas", "")]
                + [(n.caminho, n.cab["titulo"], "") for n in sorted(normas, key=lambda n: (n.degrau or 9, n.id))
                   if n.cab.get("extracao") != "planejada"])
        + "<h2>Temas</h2>" + lista([(c, t, "") for c, t in temas])
        + "<h2>Regras</h2>" + lista([(r.caminho, f"{r.id}: {r.cab['titulo']}", f" ({r.cab['status']})") for r in regras])
        + f'<p><a href="{REPOSITORIO}">Repositório no GitHub</a></p></html>\n'
    )


# ---------------------------------------------------------------- checagem do site

LIMITE_LLMS = 8_000
PAGINAS_DE_ENTRADA = ("llms.txt", "assuntos*.md", "normas/indice*.md", "regras/*/indice*.md",
                      "normas/*/indice*.md", "normas/*/termos*.md")


def verificar_site(saida: Path) -> list[str]:
    """O que o site gerado precisa cumprir para um agente conseguir lê-lo."""
    erros = []
    for padrao in PAGINAS_DE_ENTRADA:
        for p in sorted(saida.glob(padrao)):
            limite = LIMITE_LLMS if p.name == "llms.txt" else LIMITE_PAGINA
            tamanho = len(p.read_text(encoding="utf-8"))
            if tamanho > limite:
                erros.append(f"site: {p.relative_to(saida).as_posix()} tem {tamanho} caracteres; o limite é {limite}")
    # Links para páginas geradas. roadmap.html sai de andamento.py e art-N.md é o modelo de endereço.
    quebrados = set()
    gerados = [p for padrao in (*PAGINAS_DE_ENTRADA, "normas/*/art-*.md", "regras/*/*.md", "temas/*.md", "*.json", "normas/*.json")
               for p in saida.glob(padrao)]
    for p in gerados:
        for url in re.findall(re.escape(SITE) + r"/[^\s)\"'`<>]+", p.read_text(encoding="utf-8")):
            alvo = url[len(SITE) + 1:].split("#")[0].rstrip(".,;:")
            if alvo and alvo != "roadmap.html" and "art-N" not in alvo and not (saida / alvo).is_file():
                quebrados.add(f"site: link quebrado em {p.relative_to(saida).as_posix()}: {alvo}")
    # Link de artigo que não virou página própria faria o agente abrir a norma inteira.
    for p in sorted([*saida.glob("regras/*/*.md"), *saida.glob("temas/*.md")]):
        for m in LINK_DE_ARTIGO.finditer(p.read_text(encoding="utf-8")):
            erros.append(f"site: {p.relative_to(saida).as_posix()} aponta para {m[1]}#{m[2]}, "
                         f"que não tem página de artigo")
    return erros + sorted(quebrados)


# ---------------------------------------------------------------- linha de comando

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="comando", required=True)
    v = sub.add_parser("verificar", help="valida as regras e, com --base, as mudanças")
    v.add_argument("--base", help="ref do git para comparar, por exemplo origin/main")
    v.add_argument("--resumo", type=Path, help="arquivo onde anexar o relatório em markdown")
    p = sub.add_parser("publicar", help="gera o site publicado")
    p.add_argument("--saida", type=Path, required=True)
    sub.add_parser("arvore", help=f"regera {ARQUIVO_ARVORE} a partir do cabeçalho das normas")
    args = parser.parse_args(argv)

    try:
        regras = carregar_todas()
        normas = carregar_normas()
    except (ValueError, yaml.YAMLError) as e:
        print(f"Erro de leitura: {e}", file=sys.stderr)
        return 1

    hoje = date.today()
    if args.comando == "arvore":
        erros = validar_normas(normas)
        if erros:
            print("\n".join(erros), file=sys.stderr)
            return 1
        (RAIZ / ARQUIVO_ARVORE).write_text(arvore_md(normas, regras), encoding="utf-8")
        print(f"{ARQUIVO_ARVORE} gerada com {len(normas)} normas")
        return 0
    if args.comando == "publicar":
        erros = validar_conjunto(regras, hoje) + validar_normas(normas) + verificar_arvore(normas, regras)
        if erros:
            print("\n".join(erros), file=sys.stderr)
            return 1
        publicar(regras, args.saida)
        print(f"{len(regras)} regras e {len(normas)} normas publicadas em {args.saida}")
        return 0

    erros = (validar_conjunto(regras, hoje) + validar_normas(normas) + verificar_arvore(normas, regras)
             + validar_assuntos(carregar_assuntos(), normas))
    if not erros:
        with tempfile.TemporaryDirectory() as pasta:
            publicar(regras, Path(pasta))
            erros += verificar_site(Path(pasta))
    mudancas = None
    if args.base:
        e, mudancas = mudancas_desde(args.base)
        erros += e
    texto = relatorio(len(regras), erros, mudancas)
    print(texto)
    if args.resumo:
        with args.resumo.open("a", encoding="utf-8") as f:
            f.write(texto)
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
