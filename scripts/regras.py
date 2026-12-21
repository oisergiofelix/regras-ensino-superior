#!/usr/bin/env python3
"""Ferramenta das Regras Abertas do Ensino Superior.

    python scripts/regras.py verificar [--base REF] [--resumo ARQUIVO]
        Valida todas as regras. Com --base, valida também o que mudou em
        relação a REF (por exemplo origin/main) e descreve as mudanças.

    python scripts/regras.py publicar --saida PASTA
        Gera regras.json e historico.json em PASTA.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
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


# ---------------------------------------------------------------- publicação

def _json_ok(valor):
    if isinstance(valor, date):
        return valor.isoformat()
    raise TypeError(f"valor não serializável: {valor!r}")


def publicar(regras: list[Regra], saida: Path) -> None:
    saida.mkdir(parents=True, exist_ok=True)
    ordenadas = sorted(regras, key=lambda r: r.id)
    itens = [{**r.cab, "arquivo": r.caminho} for r in ordenadas]
    ultima = max((str(r.cab["atualizado_em"]) for r in ordenadas), default=None)
    indice = {
        "nome": "Regras Abertas do Ensino Superior",
        "repositorio": "https://github.com/oisergiofelix/regras-ensino-superior",
        "licenca": "CC BY 4.0",
        "atualizado_em": ultima,
        "total": len(itens),
        "regras": itens,
    }
    eventos = sorted(
        ({"data": str(l["data"]), "id": r.id, "titulo": r.cab["titulo"], "tipo": l["tipo"],
          "descricao": l["descricao"]} for r in ordenadas for l in r.cab["historico"]),
        key=lambda e: (e["data"], e["id"]), reverse=True,
    )
    for nome, dados in (("regras.json", indice), ("historico.json", {"total": len(eventos), "eventos": eventos})):
        (saida / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=2, default=_json_ok) + "\n",
                                  encoding="utf-8")
    (saida / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>Regras Abertas do Ensino Superior</title>"
        "<h1>Regras Abertas do Ensino Superior</h1>"
        f"<p>{len(itens)} regras. Última atualização: {ultima}.</p>"
        "<ul><li><a href=regras.json>regras.json</a></li><li><a href=historico.json>historico.json</a></li>"
        "<li><a href=https://github.com/oisergiofelix/regras-ensino-superior>repositório</a></li></ul>\n",
        encoding="utf-8",
    )


# ---------------------------------------------------------------- linha de comando

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="comando", required=True)
    v = sub.add_parser("verificar", help="valida as regras e, com --base, as mudanças")
    v.add_argument("--base", help="ref do git para comparar, por exemplo origin/main")
    v.add_argument("--resumo", type=Path, help="arquivo onde anexar o relatório em markdown")
    p = sub.add_parser("publicar", help="gera os arquivos JSON")
    p.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        regras = carregar_todas()
    except (ValueError, yaml.YAMLError) as e:
        print(f"Erro de leitura: {e}", file=sys.stderr)
        return 1

    hoje = date.today()
    if args.comando == "publicar":
        erros = validar_conjunto(regras, hoje)
        if erros:
            print("\n".join(erros), file=sys.stderr)
            return 1
        publicar(regras, args.saida)
        print(f"{len(regras)} regras publicadas em {args.saida}")
        return 0

    erros = validar_conjunto(regras, hoje)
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
