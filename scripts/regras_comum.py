"""Leitura das regras do Regras Abertas do Ensino Superior. Usado por validar.py e gerar_indice.py."""

from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
PASTA_REGRAS = RAIZ / "regras"


def ler_regra(caminho: Path):
    """Devolve (cabecalho, corpo) de um arquivo de regra."""
    texto = caminho.read_text(encoding="utf-8")
    if not texto.startswith("---\n"):
        raise ValueError("o arquivo não começa com um cabeçalho entre linhas '---'")
    fim = texto.find("\n---\n", 4)
    if fim == -1:
        raise ValueError("o cabeçalho não tem a linha '---' de fechamento")
    cabecalho = yaml.safe_load(texto[4:fim]) or {}
    corpo = texto[fim + 5:]
    return cabecalho, corpo


def arquivos_de_regra():
    return sorted(PASTA_REGRAS.glob("*/RA-*.md"))
