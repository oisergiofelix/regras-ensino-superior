"""Confere os campos de todas as regras. Sai com código 1 se encontrar erro."""

import re
import sys
from datetime import date

from regras_comum import RAIZ, arquivos_de_regra, ler_regra

TEMAS = {"regulacao": "REG", "avaliacao": "AVA", "docente": "DOC", "trabalhista": "TRB", "ead": "EAD"}
STATUS = {"vigente", "em_revisao", "historica", "a_confirmar"}
CONFIANCA = {"alta", "media", "baixa"}
TIPOS_FONTE = {"norma", "oficial", "secundaria"}
ORGANIZACAO = {"todas", "faculdade", "centro_universitario", "universidade"}
MODALIDADE = {"todas", "presencial", "semipresencial", "a_distancia"}
NIVEL = {"graduacao", "pos_lato_sensu"}
UFS = {"todas", "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
       "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"}
OBRIGATORIOS = ["id", "titulo", "tema", "enunciado", "fontes", "vigente_desde", "vigente_ate",
                "escopo", "status", "confianca", "conferido_em"]
DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def data_valida(valor, pode_ser_nula):
    if valor is None:
        return pode_ser_nula
    if not isinstance(valor, str) or not DATA.match(valor):
        return False
    try:
        date.fromisoformat(valor)
    except ValueError:
        return False
    return True


def validar(caminho, cab, ids_vistos):
    erros = []
    nome = caminho.relative_to(RAIZ)

    for campo in OBRIGATORIOS:
        if campo not in cab:
            erros.append(f"{nome}: falta o campo '{campo}'")
    if erros:
        return erros

    tema = cab["tema"]
    pasta = caminho.parent.name
    if tema not in TEMAS:
        erros.append(f"{nome}: tema '{tema}' não existe")
    elif pasta != tema:
        erros.append(f"{nome}: tema '{tema}' não bate com a pasta '{pasta}'")

    rid = cab["id"]
    if tema in TEMAS and not re.match(rf"^RA-{TEMAS[tema]}-\d{{3}}$", str(rid)):
        erros.append(f"{nome}: id '{rid}' fora do padrão RA-{TEMAS[tema]}-NNN")
    if not caminho.name.startswith(f"{rid}-"):
        erros.append(f"{nome}: o nome do arquivo deve começar com o id '{rid}-'")
    if rid in ids_vistos:
        erros.append(f"{nome}: id '{rid}' repetido (também em {ids_vistos[rid]})")
    ids_vistos[rid] = nome

    for campo in ("titulo", "enunciado"):
        if not isinstance(cab[campo], str) or not cab[campo].strip():
            erros.append(f"{nome}: '{campo}' vazio")

    fontes = cab["fontes"]
    if not isinstance(fontes, list) or not fontes:
        erros.append(f"{nome}: 'fontes' precisa ter ao menos um item")
    else:
        for i, f in enumerate(fontes):
            if not isinstance(f, dict):
                erros.append(f"{nome}: fonte {i + 1} mal formada")
                continue
            if not f.get("titulo"):
                erros.append(f"{nome}: fonte {i + 1} sem título")
            if not str(f.get("url", "")).startswith(("http://", "https://")):
                erros.append(f"{nome}: fonte {i + 1} sem URL válida")
            if f.get("tipo") not in TIPOS_FONTE:
                erros.append(f"{nome}: fonte {i + 1} com tipo '{f.get('tipo')}' inválido")

    if not data_valida(cab["vigente_desde"], True):
        erros.append(f"{nome}: 'vigente_desde' deve ser 'AAAA-MM-DD' entre aspas ou null")
    if not data_valida(cab["vigente_ate"], True):
        erros.append(f"{nome}: 'vigente_ate' deve ser 'AAAA-MM-DD' entre aspas ou null")
    if not data_valida(cab["conferido_em"], False):
        erros.append(f"{nome}: 'conferido_em' deve ser 'AAAA-MM-DD' entre aspas")

    escopo = cab["escopo"]
    if not isinstance(escopo, dict):
        erros.append(f"{nome}: 'escopo' deve ser um objeto")
    else:
        for chave, aceitos in (("organizacao", ORGANIZACAO), ("uf", UFS),
                               ("modalidade", MODALIDADE), ("nivel", NIVEL)):
            valores = escopo.get(chave)
            if not isinstance(valores, list) or not valores:
                erros.append(f"{nome}: escopo.{chave} deve ser uma lista não vazia")
                continue
            for v in valores:
                if v not in aceitos:
                    erros.append(f"{nome}: escopo.{chave} com valor '{v}' não aceito")

    if cab["status"] not in STATUS:
        erros.append(f"{nome}: status '{cab['status']}' inválido")
    if cab["confianca"] not in CONFIANCA:
        erros.append(f"{nome}: confianca '{cab['confianca']}' inválida")
    if cab["status"] == "historica" and cab["vigente_ate"] is None:
        erros.append(f"{nome}: regra histórica precisa de 'vigente_ate'")
    if cab["confianca"] == "alta" and not any(
            isinstance(f, dict) and f.get("tipo") in ("norma", "oficial") for f in fontes or []):
        erros.append(f"{nome}: confiança alta exige ao menos uma fonte do tipo norma ou oficial")

    rel = cab.get("relacionadas", [])
    if rel is not None and not isinstance(rel, list):
        erros.append(f"{nome}: 'relacionadas' deve ser uma lista")
    return erros


def main():
    arquivos = arquivos_de_regra()
    ids_vistos, erros, relacionadas = {}, [], {}
    for caminho in arquivos:
        try:
            cab, _ = ler_regra(caminho)
        except Exception as e:  # noqa: BLE001
            erros.append(f"{caminho.relative_to(RAIZ)}: {e}")
            continue
        erros.extend(validar(caminho, cab, ids_vistos))
        relacionadas[cab.get("id")] = cab.get("relacionadas") or []

    for rid, lista in relacionadas.items():
        for alvo in lista:
            if alvo not in ids_vistos:
                erros.append(f"{rid}: relacionada '{alvo}' não existe")

    if erros:
        print(f"{len(erros)} erro(s) em {len(arquivos)} regras:")
        for e in erros:
            print(f"  - {e}")
        sys.exit(1)
    print(f"{len(arquivos)} regras válidas.")


if __name__ == "__main__":
    main()
