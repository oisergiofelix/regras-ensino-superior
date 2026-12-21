"""Gera regras.json com o cabeçalho de todas as regras e o caminho de cada arquivo.

Com --checar, não grava: sai com código 1 se o regras.json estiver desatualizado.
"""

import json
import sys

from regras_comum import RAIZ, arquivos_de_regra, ler_regra

SAIDA = RAIZ / "regras.json"


def montar():
    regras = []
    for caminho in arquivos_de_regra():
        cab, _ = ler_regra(caminho)
        item = dict(cab)
        item["arquivo"] = caminho.relative_to(RAIZ).as_posix()
        regras.append(item)
    regras.sort(key=lambda r: r["id"])
    conferencias = [r["conferido_em"] for r in regras if r.get("conferido_em")]
    return {
        "nome": "Regras Abertas do Ensino Superior",
        "descricao": "Regras de gestão acadêmica do ensino superior privado brasileiro",
        "licenca": "CC BY 4.0",
        "ultima_conferencia": max(conferencias) if conferencias else None,
        "total": len(regras),
        "regras": regras,
    }


def main():
    conteudo = json.dumps(montar(), ensure_ascii=False, indent=2) + "\n"
    if "--checar" in sys.argv:
        atual = SAIDA.read_text(encoding="utf-8") if SAIDA.exists() else ""
        if atual != conteudo:
            print("regras.json desatualizado. Rode: python scripts/gerar_indice.py")
            sys.exit(1)
        print("regras.json em dia.")
        return
    SAIDA.write_text(conteudo, encoding="utf-8")
    print(f"regras.json gerado com {json.loads(conteudo)['total']} regras.")


if __name__ == "__main__":
    main()
