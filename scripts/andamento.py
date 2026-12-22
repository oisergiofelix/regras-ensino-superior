#!/usr/bin/env python3
"""Quem está fazendo o quê: a árvore de normas com o agente de cada extração.

    python scripts/andamento.py
        Lê os pull requests do repositório com o `gh` e imprime a árvore de normas
        com o logo do agente ao lado de cada norma: quem extraiu (pull request
        mesclado) e quem está extraindo (pull request aberto).

    python scripts/andamento.py --html PASTA/index.html
        Grava a página inicial do site, com o resumo do andamento, e ao lado dela
        o roadmap.html, com a árvore de normas e o que falta fazer.

O workflow Andamento grava a saída na issue com o label `andamento`, e o workflow
Publicar grava a página inicial do site. Os dois rodam no push do main e a cada meia hora. O arquivo normas/ARVORE.md não muda: ele
continua gerado só pelos cabeçalhos das normas.

O agente de um pull request sai, nesta ordem, da linha `Agente:` do corpo, do
rodapé que cada ferramenta põe na descrição ou do prefixo do branch.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))

from regras import (  # noqa: E402
    RAIZ, RAMOS, REPOSITORIO, SITE, TIPOS_NORMA, _origem, arvore_md, base_legal, carregar_normas, carregar_todas, filhos_por_norma,
    pendencias,
)

REPO = REPOSITORIO.removeprefix("https://github.com/")

AGENTES = {
    "claude": ("Claude", "https://avatars.githubusercontent.com/u/76263028?s=40&v=4"),
    "codex": ("Codex", "https://avatars.githubusercontent.com/u/14957082?s=40&v=4"),
}
RODAPES = {
    "claude": ("claude.com/claude-code", "Generated with [Claude Code]"),
    "codex": ("openai.com/codex", "Preparado com [Codex]"),
}
LINHA_AGENTE = re.compile(r"^\s*Agente:\s*`?([A-Za-z][\w-]*)", re.MULTILINE | re.IGNORECASE)
LINHA_MEXE_EM = re.compile(r"^\s*Mexe em:\s*(.+)$", re.MULTILINE | re.IGNORECASE)
EXTRAI = re.compile(r"^\+extracao:\s*(completa|trecho)\s*$", re.MULTILINE)


def agente_do_pr(pr: dict) -> str | None:
    corpo = pr.get("body") or ""
    m = LINHA_AGENTE.search(corpo)
    if m:
        nome = m.group(1).lower()
        for chave in AGENTES:
            if nome.startswith(chave):
                return chave
    for chave, marcas in RODAPES.items():
        if any(marca in corpo for marca in marcas):
            return chave
    branch = pr.get("branch") or ""
    for chave in AGENTES:
        if branch.startswith(chave):
            return chave
    return None


def normas_do_pr(pr: dict, ids: set[str]) -> set[str]:
    """As normas que o pull request extrai ou reserva.

    Conta a norma listada em `Mexe em:` e a norma cujo arquivo o pull request
    passa a ter texto: o histórico muda, o diff é grande demais para o GitHub
    mostrar, ou o cabeçalho ganha `extracao: completa` ou `trecho`. Um pull
    request que só cria a norma como planejada ou ajusta o cabeçalho não conta.
    """
    achadas = set()
    m = LINHA_MEXE_EM.search(pr.get("body") or "")
    if m:
        achadas |= {i for i in re.findall(r"[A-Z][A-Z0-9-]+", m.group(1)) if i in ids}
    for arq in pr.get("files") or []:
        caminho = PurePosixPath(arq["filename"])
        if caminho.parts[:1] != ("normas",) or caminho.suffix != ".md":
            continue
        historico = caminho.stem.endswith("-historico")
        nid = caminho.stem.removesuffix("-historico")
        if nid not in ids:
            continue
        patch = arq.get("patch")
        if historico or patch is None or EXTRAI.search(patch):
            achadas.add(nid)
    return achadas


def andamento(prs: list[dict], ids: set[str]) -> dict[str, dict[str, list]]:
    """Para cada norma, os pull requests mesclados (`feito`) e abertos (`fazendo`)."""
    resultado: dict[str, dict[str, list]] = {}
    for pr in sorted(prs, key=lambda p: p["number"]):
        if pr["state"] == "open":
            estado = "fazendo"
        elif pr.get("merged"):
            estado = "feito"
        else:
            continue
        agente = agente_do_pr(pr)
        if not agente:
            continue
        for nid in normas_do_pr(pr, ids):
            resultado.setdefault(nid, {"feito": [], "fazendo": []})[estado].append((agente, pr["number"]))
    return resultado


def _logo(agente: str) -> str:
    nome, url = AGENTES[agente]
    return f'<img src="{url}" width="16" height="16" alt="{nome}" title="{nome}">'


def _marcas(item: dict) -> str:
    partes = [f"{_logo(a)} [#{n}]({REPOSITORIO}/pull/{n})" for a, n in item["feito"]]
    partes += [f"{_logo(a)} **fazendo** [#{n}]({REPOSITORIO}/pull/{n})" for a, n in item["fazendo"]]
    return " ".join(partes)


def arvore_com_agentes(normas: list, regras: list, situacao: dict, agora: datetime) -> str:
    base = arvore_md(normas, regras)
    links = {n.id: f"]({Path(n.caminho).relative_to('normas').as_posix()})" for n in normas}
    # Os links da árvore são relativos a normas/; na issue precisam apontar para o repositório.
    linhas = []
    for linha in base.split("\n"):
        for nid, link in links.items():
            if link in linha and nid in situacao:
                linha = linha.replace(link, f"{link} {_marcas(situacao[nid])}", 1)
        linhas.append(linha)
    corpo = "\n".join(linhas)
    corpo = re.sub(r"\]\((?!https?://)([^)]+\.md)\)", rf"]({REPOSITORIO}/blob/main/normas/\1)", corpo)
    inicio = corpo.index("## Árvore")

    fazendo = sum(len(v["fazendo"]) for v in situacao.values())
    legenda = " · ".join(f"{_logo(a)} {nome}" for a, (nome, _) in AGENTES.items())
    return "\n".join([
        "# Quem está fazendo o quê",
        "",
        f"Atualizado em {agora:%d/%m/%Y às %H:%M} (UTC), a partir dos pull requests. "
        f"Não edite: o workflow Andamento reescreve esta issue a cada meia hora e a cada merge.",
        "",
        f"{legenda}. O logo com o número diz quem extraiu a norma, pelo pull request mesclado. "
        f"Com **fazendo**, o pull request está aberto: outro agente não deve pegar a mesma norma. "
        f"Hoje há {fazendo} extração(ões) em andamento.",
        "",
        f"Para reservar uma norma, siga [Trabalho em paralelo entre agentes]({REPOSITORIO}/blob/main/AGENTS.md) "
        f"e ponha o id dela na linha `Mexe em:` do pull request.",
        "",
        corpo[inicio:],
    ])


def _gh_linhas(caminho: str) -> list[dict]:
    saida = subprocess.run(["gh", "api", "--paginate", caminho, "--jq", ".[]"],
                           check=True, capture_output=True, text=True).stdout
    return [json.loads(l) for l in saida.splitlines() if l.strip()]


def buscar_prs(repo: str = REPO) -> list[dict]:
    prs = []
    for p in _gh_linhas(f"repos/{repo}/pulls?state=all&per_page=100"):
        aberto, mesclado = p["state"] == "open", bool(p.get("merged_at"))
        if not (aberto or mesclado):
            continue
        arquivos = _gh_linhas(f"repos/{repo}/pulls/{p['number']}/files?per_page=100")
        prs.append({
            "number": p["number"], "state": p["state"], "merged": mesclado, "body": p.get("body") or "",
            "branch": p["head"]["ref"],
            "files": [{"filename": a["filename"], "patch": a.get("patch")} for a in arquivos],
        })
    return prs


def dados_roadmap(normas: list, regras: list, situacao: dict, agora: datetime) -> dict:
    """A árvore com o estado de cada norma, no formato que a página lê."""
    por_id = {n.id: n for n in normas}
    filhos = filhos_por_norma(normas)
    regras_da_norma: dict[str, set] = {}
    for rid, ligs in base_legal(regras, normas).items():
        for nid, _ in ligs:
            regras_da_norma.setdefault(nid, set()).add(rid)

    def prs(item: list) -> list:
        return [{"agente": a, "pr": n, "url": f"{REPOSITORIO}/pull/{n}"} for a, n in item]

    def no(n, vistos: set) -> dict:
        vistos = vistos | {n.id}
        s = situacao.get(n.id, {"feito": [], "fazendo": []})
        return {
            "id": n.id, "titulo": n.cab["titulo"], "tipo": TIPOS_NORMA[n.cab["tipo"]][2], "degrau": n.degrau,
            "ramo": n.cab["ramo"], "extracao": n.cab["extracao"], "conferida": bool(n.cab.get("conferido_em")),
            "historica": n.cab["situacao"] == "historica", "origem": _origem(n, por_id),
            "url": f"{REPOSITORIO}/blob/main/{n.caminho}", "regras": sorted(regras_da_norma.get(n.id, [])),
            "feito": prs(s["feito"]), "fazendo": prs(s["fazendo"]),
            "filhos": [no(f, vistos) for f in filhos.get(n.id, []) if f.id not in vistos],
        }

    raizes = []
    for r in (n for n in normas if not n.cab.get("fundamento")):
        item = no(r, set())
        item["filhos"] = []
        item["ramos"] = [{"ramo": chave, "nome": nome,
                          "normas": [no(f, {r.id}) for f in filhos.get(r.id, []) if f.cab.get("ramo") == chave]}
                         for chave, nome in RAMOS.items()]
        raizes.append(item)
    ligacoes = base_legal(regras, normas)

    def base(rid: str) -> list:
        itens = []
        for nid, anc in ligacoes.get(rid, []):
            n = por_id[nid]
            rotulo = next((a["rotulo"] for a in n.artigos if a["ancora"] == anc), None) if anc else None
            url = f"{SITE}/normas/{nid}/{anc}.md" if anc else f"{REPOSITORIO}/blob/main/{n.caminho}"
            itens.append({"norma": n.apelido, "artigo": rotulo, "url": url})
        return itens

    lista_regras = [{
        "id": r.id, "tema": r.cab["tema"], "titulo": r.cab["titulo"], "enunciado": r.cab["enunciado"], "status": r.cab["status"],
        "confianca": r.cab["confianca"], "vigente_desde": str(r.cab["vigente_desde"] or "") or None,
        "conferido_em": str(r.cab["conferido_em"]), "fontes": r.cab["fontes"], "base_legal": base(r.id),
        "url": f"{SITE}/{r.caminho}",
    } for r in sorted(regras, key=lambda r: r.id)]
    return {"atualizado_em": agora.isoformat(timespec="minutes"), "repositorio": REPOSITORIO, "site": SITE,
            "total_regras": len(regras), "regras": lista_regras,
            "agentes": {a: {"nome": nome, "logo": logo} for a, (nome, logo) in AGENTES.items()},
            "raizes": raizes}


MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro")


def _estado(n: dict) -> str:
    if n["extracao"] != "planejada":
        return "feita"
    return "fazendo" if n["fazendo"] else "livre"


def itens_do_roadmap(texto: str) -> list[dict]:
    """Os itens de ROADMAP.md: linhas `- **Título.** Descrição`, agrupadas pelo `###` acima delas."""
    itens, grupo = [], ""
    for linha in texto.splitlines():
        if linha.startswith("### "):
            grupo = linha[4:].strip()
        m = re.match(r"- \*\*(.+?)\*\*(.*)$", linha)
        if m:
            itens.append({"grupo": grupo, "titulo": m[1].rstrip("."), "texto": m[2].strip()})
    return itens


def _sem_links(texto: str) -> str:
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texto)


def a_fazer_html(itens: list[dict], em_aberto: list[dict]) -> str:
    e = html.escape
    linhas, grupo = [], ""
    for i in itens:
        if i.get("grupo") and i["grupo"] != grupo:
            grupo = i["grupo"]
            linhas.append(f"<h3>{e(grupo)}</h3>")
        linhas.append(f'<div class="item"><b>{e(i["titulo"])}</b><span>{e(_sem_links(i["texto"]))}</span></div>')
    if em_aberto:
        linhas.append("<h3>Pontos em aberto nas regras</h3>")
    linhas += [f'<div class="item"><b><a href="{e(SITE)}/{e(p["caminho"])}">{e(p["regra"])}: {e(p["titulo"])}</a></b>'
               f'<span>{e(_sem_links(p["texto"]))}</span></div>' for p in em_aberto]
    return "".join(linhas) or '<div class="item">Nada pendente.</div>'


def _no_html(n: dict, nivel: int, agentes: dict) -> str:
    e = html.escape

    def chip(p: dict, classe: str, texto: str) -> str:
        g = agentes[p["agente"]]
        return (f'<a class="chip{classe}" href="{e(p["url"])}"><img src="{e(g["logo"])}" alt="{e(g["nome"])}" '
                f'title="{e(g["nome"])}" width="18" height="18" loading="lazy">{texto}{p["pr"]}</a>')

    chips = [chip(p, "", "#") for p in n["feito"]] + [chip(p, " a", "extraindo #") for p in n["fazendo"]]
    if not chips:
        chips = [f'<span class="chip l">{"com texto" if n["extracao"] != "planejada" else "a documentar"}</span>']
    detalhes = [n["tipo"]]
    if n["historica"]:
        detalhes.append("histórica")
    if not n["conferida"]:
        detalhes.append("fonte a conferir")
    # O recuo já mostra a norma de origem; só vale escrever quando há mais de uma.
    if ";" in (n["origem"] or ""):
        detalhes.append("vem de " + n["origem"])
    if n["regras"]:
        detalhes.append("1 regra" if len(n["regras"]) == 1 else f'{len(n["regras"])} regras')
    return (f'<div class="no" style="--n:{nivel}" data-e="{_estado(n)}"><div class="nome"><a href="{e(n["url"])}">'
            f'{e(n["titulo"])}</a><span>{e(" · ".join(detalhes))}</span></div><div class="chips">{"".join(chips)}</div></div>')


def _regra_html(r: dict) -> str:
    """A regra em texto, para quem lê a página sem rodar script: buscadores e LLMs."""
    e = html.escape
    base = [f'<a href="{e(b["url"])}">{e(b["norma"])}{", " + e(b["artigo"]) if b["artigo"] else ""}</a>'
            for b in r["base_legal"]]
    fontes = [f'<a href="{e(f["url"])}">{e(f["titulo"])}</a>' for f in r["fontes"]]
    status = {"historica": "histórica", "em_revisao": "em revisão", "a_confirmar": "a confirmar"}
    dados = [f'Situação: {status.get(r["status"], r["status"])}', f'confiança {r["confianca"]}',
             f'conferida em {e(r["conferido_em"])}']
    if r["vigente_desde"]:
        dados.insert(1, f'vale desde {e(r["vigente_desde"])}')
    legal = f'Base legal: {"; ".join(base)}. ' if base else ""
    return (f'<article id="{e(r["id"])}"><h3>{e(r["id"])}: {e(r["titulo"])}</h3><p>{e(r["enunciado"])}</p>'
            f'<p>{" · ".join(dados)}. {legal}Fonte: {"; ".join(fontes)}. <a href="{e(r["url"])}">Regra completa</a></p></article>')


def partes_da_pagina(dados: dict) -> dict:
    """Os trechos prontos em HTML: a árvore, os números e a barra aparecem sem depender de script."""
    e = html.escape
    todas: list[dict] = []
    blocos = []

    def desce(n: dict, nivel: int, linhas: list) -> None:
        todas.append(n)
        linhas.append(_no_html(n, nivel, dados["agentes"]))
        for f in n["filhos"]:
            desce(f, nivel + 1, linhas)

    for r in dados["raizes"]:
        todas.append(r)
        blocos.append(_no_html(r, 0, dados["agentes"]))
        for g in r["ramos"]:
            if not g["normas"]:
                continue
            linhas: list[str] = []
            antes = len(todas)
            for n in g["normas"]:
                desce(n, 1, linhas)
            blocos.append(f'<details class="ramo" open><summary>{e(g["nome"])}<span>{len(todas) - antes}</span></summary>'
                          f'{"".join(linhas)}</details>')

    total = len(todas) or 1
    conta = {k: sum(1 for n in todas if _estado(n) == k) for k in ("feita", "fazendo", "livre")}
    numeros = [(dados["total_regras"], "regras publicadas"), (len(todas), "normas mapeadas"),
               (conta["feita"], "com texto no projeto"), (conta["fazendo"], "sendo extraídas agora")]
    quando = datetime.fromisoformat(dados["atualizado_em"])
    agentes = "".join(
        f'<span><img src="{e(g["logo"])}" alt="" width="18" height="18" loading="lazy">{e(g["nome"])}</span>'
        for g in dados["agentes"].values())
    filtros = [("todas", "Todas", len(todas)), ("livre", "A documentar", conta["livre"]),
               ("fazendo", "Em andamento", conta["fazendo"]), ("feita", "Com texto", conta["feita"])]
    return {
        "__ARVORE__": "".join(blocos),
        "__FILTROS__": "".join(f'<button data-f="{f}" aria-pressed="{str(f == "todas").lower()}">{t} · {n}</button>'
                              for f, t, n in filtros),
        "__REGRAS__": "".join(_regra_html(r) for r in dados["regras"]),
        "__NUMEROS__": "".join(f"<div><b data-n>{n}</b><span>{t}</span></div>" for n, t in numeros),
        "__FEITAS__": f"{100 * conta['feita'] / total:.1f}%",
        "__FAZENDO__": f"{100 * conta['fazendo'] / total:.1f}%",
        "__LEGENDA__": f'<span><i class="f"></i>com texto</span><span><i class="a"></i>sendo extraída</span>'
                       f'<span><i></i>a documentar</span>{agentes}',
        "__QUANDO__": f"{quando.day} de {MESES[quando.month - 1]} de {quando.year}",
    }


def _montar(modelo: str, partes: dict) -> str:
    pasta = Path(__file__).resolve().parent
    partes = {**partes, "__CSS__": (pasta / "site.css").read_text(encoding="utf-8")}
    return re.sub("|".join(partes), lambda m: partes[m.group(0)], (pasta / modelo).read_text(encoding="utf-8"))


def inicial_html(dados: dict) -> str:
    partes = partes_da_pagina(dados)
    # Ao script vai só o que a busca usa.
    leves = {c: dados[c] for c in ("repositorio", "site", "regras")}
    partes["__DADOS__"] = json.dumps(leves, ensure_ascii=False).replace("</", "<\\/")
    return _montar("pagina-inicial.html", partes)


def roadmap_html(dados: dict, itens: list[dict] = (), em_aberto: list[dict] = ()) -> str:
    partes = partes_da_pagina(dados)
    partes["__AFAZER__"] = a_fazer_html(list(itens), list(em_aberto))
    partes["__REPOSITORIO__"] = REPOSITORIO
    return _montar("roadmap.html", partes)


def mapa_do_site(caminhos: list[str] = ()) -> str:
    urls = "".join(f"<url><loc>{html.escape(f'{SITE}/{c}')}</loc></url>"
                   for c in ("", "roadmap.html", "indice.html", "llms.txt", "llms-full.txt", *caminhos))
    return f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--html", type=Path, help="grava a página do roadmap neste caminho")
    args = parser.parse_args(argv)
    normas, regras = carregar_normas(), carregar_todas()
    situacao = andamento(buscar_prs(), {n.id for n in normas})
    agora = datetime.now(timezone.utc)
    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        dados = dados_roadmap(normas, regras, situacao, agora)
        args.html.write_text(inicial_html(dados), encoding="utf-8")
        lista = RAIZ / "ROADMAP.md"
        itens = itens_do_roadmap(lista.read_text(encoding="utf-8")) if lista.is_file() else []
        (args.html.parent / "roadmap.html").write_text(
            roadmap_html(dados, itens, pendencias(normas, sorted(regras, key=lambda r: r.id))), encoding="utf-8")
        caminhos = [r.caminho for r in regras] + [n.caminho for n in normas]
        (args.html.parent / "sitemap.xml").write_text(mapa_do_site(caminhos), encoding="utf-8")
        shutil.copyfile(Path(__file__).resolve().parent / "compartilhamento.png", args.html.parent / "compartilhamento.png")
        print(f"{args.html} gravada")
    else:
        print(arvore_com_agentes(normas, regras, situacao, agora))
    return 0


if __name__ == "__main__":
    sys.exit(main())
