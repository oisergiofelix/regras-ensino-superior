#!/usr/bin/env python3
"""Extrai normas do texto compilado do Planalto para o formato de normas/.

    python scripts/planalto.py texto ARQUIVO.htm [--de "Art. 317"] [--ate "Art. 325"]
        Imprime o texto vigente em markdown: sumário, títulos, âncoras
        <a id="art-N"></a> e rótulos de artigo em negrito. O texto riscado
        (revogado) fica de fora. Sem --de, começa no primeiro título ou no
        art. 1º; sem --ate, para no fecho ("Brasília, ...").

    python scripts/planalto.py historico ARQUIVO.htm [--original ARQUIVO.txt] [--ano-original AAAA]
        [--de ...] [--ate ...]
        Imprime as seções do arquivo de histórico: normas que mudaram a lei,
        artigos que nunca mudaram e as versões de cada dispositivo, artigo por
        artigo. Com --original (o texto como publicado, um parágrafo por linha),
        a versão que bate com ele leva a marca "AAAA, texto original".

Baixe a página com o endereço sem "www" (planalto.gov.br/ccivil_03/...): o
endereço com "www" costuma recusar a conexão. A página vem em cp1252.

Os avisos (dispositivo repetido, artigo revogado por inteiro) saem no stderr e
pedem conferência manual antes de publicar.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from collections import OrderedDict, defaultdict
from html.parser import HTMLParser

# ---------------------------------------------------------------- leitura do HTML


class Extrator(HTMLParser):
    """Um parágrafo por item; cada parágrafo é uma lista de pedaços [texto, riscado]."""

    VAZIAS = {"br", "img", "meta", "hr", "input", "link", "col", "area", "base", "wbr"}
    BLOCOS = {"p", "div", "tr", "h1", "h2", "h3", "h4", "table"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pilha = []  # (tag, riscado) dos elementos inline abertos
        self.pula = 0
        self.paragrafos = []
        self.atual = []

    @property
    def riscado(self) -> bool:
        return any(r for _, r in self.pilha)

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self.pula += 1
            return
        if tag in self.BLOCOS or tag == "br":
            self.quebra()
        if tag in self.BLOCOS:
            # Um bloco novo encerra qualquer riscado inline que ficou aberto no HTML.
            self.pilha = []
            return
        if tag in self.VAZIAS:
            return
        estilo = (dict(attrs).get("style") or "").replace(" ", "").lower()
        self.pilha.append((tag, tag in ("strike", "s", "del") or "line-through" in estilo))

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head"):
            self.pula = max(0, self.pula - 1)
            return
        if tag in self.BLOCOS:
            self.quebra()
            self.pilha = []
            return
        for i in range(len(self.pilha) - 1, -1, -1):
            if self.pilha[i][0] == tag:
                del self.pilha[i:]
                break

    def handle_data(self, data):
        if not self.pula:
            self.atual.append((data, self.riscado))

    def quebra(self):
        pedacos = []
        for t, r in self.atual:
            if pedacos and pedacos[-1][1] == r:
                pedacos[-1][0] += t
            else:
                pedacos.append([t, r])
        pedacos = [[re.sub(r"\s+", " ", t), r] for t, r in pedacos if t.strip()]
        if pedacos:
            pedacos[0][0] = pedacos[0][0].lstrip()
            pedacos[-1][0] = pedacos[-1][0].rstrip()
            self.paragrafos.append(pedacos)
        self.atual = []


def ler_html(caminho: str) -> list:
    bruto = open(caminho, "rb").read()
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError:
        texto = bruto.decode("cp1252", errors="replace")
    e = Extrator()
    e.feed(texto)
    e.quebra()
    return e.paragrafos


def vivo(p) -> str:
    return re.sub(r"\s+", " ", "".join(t for t, r in p if not r)).strip()


def riscado(p) -> str:
    return re.sub(r"\s+", " ", "".join(t for t, r in p if r)).strip()


TITULO = re.compile(r"^(TÍTULO|Título|CAPÍTULO|Capítulo|SEÇÃO|Seção|SUBSEÇÃO|Subseção|LIVRO|Livro)\s+[IVXLC]+(-[A-Z])?\s*$")
ART = re.compile(r"^Art\.\s*(\d+(?:\.\d{3})*)\s*([º°o])?\s*(-[A-Z])?\s*\.?")
FECHO = re.compile(r"^Brasília,")


def recorte(pars: list, de: str | None, ate: str | None, fecho: bool = False) -> list:
    """Do início do texto da norma até o fecho, ou entre --de e --ate (prefixos de linha).
    Com fecho=True, inclui a data e as assinaturas."""
    def comeca(p, prefixo):
        return vivo(p).startswith(prefixo) or riscado(p).startswith(prefixo)

    if de:
        ini = next(i for i, p in enumerate(pars) if comeca(p, de))
    else:
        ini = next(i for i, p in enumerate(pars)
                   if TITULO.match(vivo(p) or riscado(p)) or ART.match(vivo(p) or riscado(p)))
    if ate:
        fim = next((i for i in range(ini + 1, len(pars)) if comeca(pars[i], ate)), len(pars))
    else:
        fim = next((i for i in range(ini, len(pars)) if FECHO.match(vivo(pars[i]))), len(pars))
        if fecho:
            fim = next((i for i in range(fim, len(pars)) if vivo(pars[i]).startswith("Este texto não substitui")), len(pars))
    return pars[ini:fim]


def numero_artigo(m) -> tuple[str, str]:
    """('art-317', 'Art. 317') a partir do match de ART."""
    n = int(m.group(1).replace(".", ""))
    suf = m.group(3) or ""
    ponto = "." if m.group(0).rstrip().endswith(".") else ""
    return f"art-{n}{suf.lower()}", f"Art. {m.group(1)}{'º' if n < 10 else ''}{suf}{ponto}"


# ---------------------------------------------------------------- texto vigente

ANOTACAO_SOLTA = re.compile(r"^\((Incluíd|Redação|Renumerad|Vide|Revogad|Acrescid|Vigência|Regulamento)", re.I)
RUIDO = re.compile(r"\s*\((Regulamento|Vigência|Vide [^)]*|Produção de efeito[^)]*)\)", re.I)
PEQUENAS = {"da", "de", "do", "das", "dos", "e", "à", "às", "a", "o", "os", "as", "em", "no", "na", "nos", "nas", "ao", "aos"}


def _nome(t: str) -> str:
    if t.isupper():
        p = t.lower().split()
        t = " ".join(w if (i and w in PEQUENAS) else w.capitalize() for i, w in enumerate(p))
    return t


def _rotulo_titulo(t: str) -> str:
    palavra, num = t.split(None, 1)
    return f"{palavra.capitalize()} {num.upper()}"


def _slug(t: str) -> str:
    return re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-")


def texto_md(pars: list, avisos: list) -> str:
    nivel_de = {"livro": 2, "título": 2, "capítulo": 3, "seção": 4, "subseção": 4}
    # Os níveis usados dependem da norma: o primeiro tipo de título que aparece vira ##.
    tipos = []
    for p in pars:
        t = vivo(p)
        if TITULO.match(t):
            k = t.split()[0].lower()
            if k not in tipos:
                tipos.append(k)
    ordem = sorted(tipos, key=lambda k: nivel_de[k])
    nivel = {k: 2 + min(i, 2) for i, k in enumerate(ordem)}

    out, sumario, ancoras = [], [], set()
    art_atual, vistos = None, {}
    i = 0
    while i < len(pars):
        p = pars[i]
        t = vivo(p)
        r = riscado(p)
        if not t or (ANOTACAO_SOLTA.match(t) and ART.match(r)):
            # Artigo revogado por inteiro: o Planalto deixa só o texto riscado.
            m = ART.match(r)
            if m:
                # Pula anotações e "Vigência encerrada": se a medida provisória que revogou o
                # artigo caducou, o texto antigo volta logo abaixo e o artigo continua valendo.
                proximo = next((vivo(q) for q in pars[i + 1:]
                                if vivo(q) and not ANOTACAO_SOLTA.match(vivo(q))
                                and not vivo(q).startswith("Vigência encerrada")), "")
                pm = ART.match(proximo)
                if not (pm and numero_artigo(pm)[0] == numero_artigo(m)[0]):
                    ancora, rotulo = numero_artigo(m)
                    rev = re.search(r"\((Revogad[oa][^)]*)\)", t + " " + r)
                    nota = re.sub(r"^(Revogad[oa])\s+(Lei|Medida|Decreto|Emenda)", r"\1 pela \2", rev.group(1).strip()) if rev else "Revogado"
                    nota = f"({nota}.)"
                    if ancora not in ancoras:
                        out += [f'<a id="{ancora}"></a>', "", f"**{rotulo}** {nota}", ""]
                        ancoras.add(ancora)
                        avisos.append(f"{rotulo} está todo riscado: conferir a norma que o revogou")
            i += 1
            continue
        if ANOTACAO_SOLTA.match(t):
            i += 1
            continue
        t = RUIDO.sub("", t).strip()
        if not t:
            i += 1
            continue
        if TITULO.match(t):
            # O nome vem no parágrafo seguinte; pula anotações e nomes antigos riscados.
            k = t.split()[0].lower()
            titulo = _rotulo_titulo(t)
            j = i + 1
            while j < len(pars) and j <= i + 4 and (not vivo(pars[j]) or ANOTACAO_SOLTA.match(vivo(pars[j]))):
                j += 1
            nome = RUIDO.sub("", vivo(pars[j])).strip() if j < len(pars) else ""
            if nome and not ART.match(nome) and not TITULO.match(nome):
                nome = re.sub(r"\s*\((Incluíd|Redação)[^)]*\)", "", nome)
                titulo += f". {_nome(nome)}"
                i = j
            out += [f"{'#' * nivel[k]} {titulo}", ""]
            sumario.append((nivel[k] - 2, titulo))
            i += 1
            continue
        m = ART.match(t)
        if m:
            ancora, rotulo = numero_artigo(m)
            if ancora in ancoras:
                avisos.append(f"{rotulo} aparece duas vezes no texto vigente: conferir")
            ancoras.add(ancora)
            art_atual, vistos = rotulo, {}
            out += [f'<a id="{ancora}"></a>', "", f"**{rotulo}** {t[m.end():].strip()}", ""]
        else:
            d = re.match(r"^(§\s*\d+\s*[º°o]?\s*(-[A-Z])?|Parágrafo único|[IVXL]+(-[A-Z])?\s*[-–])", t)
            if d and art_atual:
                chave = re.sub(r"[\s.º°o–-]", "", d.group(1))
                if not chave[0] in "IVXL":
                    # Um parágrafo novo recomeça a contagem dos incisos.
                    vistos = {c: v for c, v in vistos.items() if c[0] not in "IVXL"}
                if chave in vistos:
                    avisos.append(f"{art_atual}: '{d.group(1).strip()}' aparece duas vezes; conferir se sobrou texto revogado")
                vistos[chave] = True
            out += [t, ""]
        i += 1

    # Título que ficou sem nenhum artigo no fim do recorte não entra.
    while out and (not out[-1] or out[-1].startswith("#")):
        if out[-1].startswith("#"):
            sumario.pop()
        out.pop()
    partes = []
    if sumario:
        partes += ["## Sumário", ""]
        partes += [f"{'  ' * n}- [{t}](#{_slug(t)})" for n, t in sumario]
        partes += [""]
    return "\n".join(partes + out).rstrip() + "\n"


# ---------------------------------------------------------------- histórico

ANOT = re.compile(r"\(([^()]*?)\)")
NORMA = re.compile(
    r"(Redação dada|Incluíd[oa]|Revogad[oa]|Renumerad[oa]|Acrescid[oa])\s*(?:pela|pelo)?\s*"
    r"(Lei Complementar|Lei|Medida Provisória|Emenda Constitucional|Decreto-[Ll]ei|Decreto)\s*n?[ºo°]?\s*([\d.]+)\s*,?\s*"
    r"de\s*(?:\d{1,2}\s*[º°]?\s*[./]\s*\d{1,2}\s*[./]\s*)?(\d{4})",
    re.I,
)
SIGLAS = {"lei": "Lei", "medida provisória": "Medida Provisória", "lei complementar": "Lei Complementar",
          "emenda constitucional": "Emenda Constitucional", "decreto-lei": "Decreto-Lei", "decreto": "Decreto"}
PAR = re.compile(r"^(§\s*\d+\s*[º°o]?\s*(-[A-Z])?\.?|Parágrafo único\.?)")
INC = re.compile(r"^([IVXL]+(-[A-Z])?)\s*[-–]")
ALI = re.compile(r"^([a-z])\)")


def eventos(t: str) -> list[dict]:
    ev = []
    for m in NORMA.finditer(t):
        verbo = m.group(1).lower()
        tipo = ("redacao" if verbo.startswith("reda") else "inclusao" if verbo.startswith(("inclu", "acresc"))
                else "revogacao" if verbo.startswith("revog") else "renumeracao")
        ev.append({"tipo": tipo, "norma": f"{SIGLAS[m.group(2).lower()]} nº {m.group(3)}", "ano": int(m.group(4))})
    return ev


def limpa(t: str) -> str:
    t = RUIDO.sub("", t)
    t = ANOT.sub(lambda m: "" if NORMA.search(m.group(1)) else m.group(0), t)
    t = re.sub(r"\((Redação|Incluíd|Revogad|Renumerad|Acrescid)[^()]*$", "", t)
    t = re.sub(r"\s*Vigência encerrada\s*", " ", t)
    return re.sub(r"\s+", " ", t).strip().rstrip(" .;")


def _chave_txt(t: str) -> str:
    t = re.sub(r"(\d)\s*o\b", r"\1", t)
    return re.sub(r"[^0-9a-záéíóúâêôãõçü]", "", t.lower().replace("º", "").replace("°", ""))


def _sem_rotulo(t: str) -> str:
    return re.sub(r"^(Art\.\s*[\d.]+\s*[º°o]?(-[A-Z])?\.?|§\s*\d+\s*[º°o]?(-[A-Z])?\.?|Parágrafo único\.?|"
                  r"[IVXL]+(-[A-Z])?\s*[-–]|[a-z]\))\s*", "", t)


def _norm_par(s: str) -> str:
    s = re.sub(r"[º°.\s]", "", s)
    s = re.sub(r"(\d)o", r"\1", s)
    return s.replace("Parágrafoúnico", "Parágrafo único")


def versoes_por_dispositivo(pars: list) -> OrderedDict:
    versoes = OrderedDict()
    art = par = inc = None
    pula_nome = False
    ordem = 0
    ultima = None
    for p in pars:
        principal = p[0][0].strip()
        if vivo(p).startswith("Vigência encerrada") and not riscado(p) and ultima is not None:
            # Às vezes a marca vem num parágrafo próprio, logo depois do texto da MP.
            ultima["mp_encerrada"] = True
            continue
        if TITULO.match(principal):
            pula_nome = True
            continue
        rot = limpa(principal)
        if not rot or rot.startswith("("):
            continue
        if pula_nome:
            pula_nome = False
            if not ART.match(rot):
                continue
        m = ART.match(rot)
        if m:
            # No histórico o rótulo é simples, como "Art. 4-A", para casar com "### Art. N".
            art = f"Art. {int(m.group(1).replace('.', ''))}{m.group(3) or ''}"
            par, inc = "caput", None
            chave = (art, "caput")
        elif PAR.match(rot):
            par, inc = _norm_par(PAR.match(rot).group(1)), None
            chave = (art, par)
        elif INC.match(rot):
            inc = INC.match(rot).group(1)
            chave = (art, par, inc)
        elif ALI.match(rot):
            chave = (art, par, inc, ALI.match(rot).group(1))
        else:
            chave = (art, par, inc, "texto")
        if art is None:
            continue
        corpo_riscado = p[0][1]
        txt_r, txt_v = riscado(p), vivo(p)
        proprios = eventos(txt_r if corpo_riscado else txt_v)
        vivos = eventos(txt_v) if corpo_riscado else []
        v = {
            "texto": limpa(txt_r if corpo_riscado else txt_v),
            "vigente": not corpo_riscado,
            "origem": next((e for e in proprios if e["tipo"] in ("redacao", "inclusao", "renumeracao")), None),
            "revogado_por": next((e for e in vivos + proprios if e["tipo"] == "revogacao"), None),
            "mp_encerrada": "Vigência encerrada" in txt_v,
            "ordem": ordem,
        }
        # "I - (revogado); (Redação dada pela Lei X)" é revogação feita pela Lei X.
        if v["vigente"] and re.search(r"\(revogad[oa]\)", v["texto"], re.I) and v["origem"]:
            v["revogado_por"] = dict(v["origem"], tipo="revogacao")
            v["origem"] = None
        ordem += 1
        versoes.setdefault(chave, []).append(v)
        ultima = v
    return versoes


def _bonito(r):
    m = re.match(r"^§(\d+)(-[A-Z])?$", r or "")
    if m:
        n = int(m.group(1))
        return f"§ {n}{'º' if n < 10 else ''}{m.group(2) or ''}"
    return r


def _nome_chave(k):
    partes = [_bonito(k[1]) if k[1] != "caput" else "caput"]
    if len(k) > 2 and k[2]:
        partes.append(f"inciso {k[2]}")
    if len(k) > 3:
        partes.append("texto" if k[3] == "texto" else f"alínea {k[3]}")
    if partes[0] == "caput" and len(partes) > 1:
        partes = partes[1:]
    return ", ".join(partes)


def _num_art(a: str):
    m = re.match(r"Art\. ([\d.]+?)(-[A-Z])?$", a)
    return (int(m.group(1).replace(".", "")), m.group(2) or "") if m else (0, a)


def historico_md(pars: list, original: set | None, ano_original: int | None) -> str:
    versoes = versoes_por_dispositivo(pars)

    por_norma = defaultdict(lambda: {"inclusao": set(), "redacao": set(), "revogacao": set(), "ano": None})
    for k, vs in versoes.items():
        for v in vs:
            if re.search(r"\(vetad[oa]\)", v["texto"], re.I):
                continue
            for e in (v["origem"], v["revogado_por"]):
                if e:
                    n = por_norma[e["norma"]]
                    n["redacao" if e["tipo"] == "renumeracao" else e["tipo"]].add(k)
                    n["ano"] = e["ano"]

    def num_norma(norma):
        return int(re.sub(r"\D", "", norma.split("nº")[1]))

    tabela = ["| ano | norma | incluiu | alterou | revogou | artigos |", "| --- | --- | --- | --- | --- | --- |"]
    for norma, d in sorted(por_norma.items(), key=lambda x: (x[1]["ano"], "Medida" not in x[0], num_norma(x[0]))):
        arts = sorted({k[0] for t in ("inclusao", "redacao", "revogacao") for k in d[t]}, key=_num_art)
        tabela.append(f"| {d['ano']} | {norma} | {len(d['inclusao']) or ''} | {len(d['redacao']) or ''} | "
                      f"{len(d['revogacao']) or ''} | {', '.join(a.replace('Art. ', '') for a in arts)} |")

    def cabecalho(v):
        o = v["origem"]
        if o:
            verbo = {"redacao": "redação dada pela", "inclusao": "incluído pela", "renumeracao": "renumerado pela"}[o["tipo"]]
            return f"{o['ano']}, {verbo} {o['norma']}"
        if original is not None and _chave_txt(v["texto"]) in original:
            return f"{ano_original}, texto original"
        return "texto anterior, sem data no Planalto"

    sem_mudanca, blocos = [], []
    arts = OrderedDict()
    for k, vs in versoes.items():
        arts.setdefault(k[0], []).append((k, vs))
    for a, itens in arts.items():
        mudou = any(len(vs) > 1 or vs[0]["origem"] or vs[0]["revogado_por"] or not vs[0]["vigente"] for _, vs in itens)
        if not mudou:
            sem_mudanca.append(a.replace("Art. ", ""))
            continue
        b = [f"### {a}", ""]
        for k, vs in itens:
            if len(vs) == 1 and vs[0]["vigente"] and not vs[0]["origem"] and not vs[0]["revogado_por"]:
                continue
            b += [f"**{_nome_chave(k)}**", ""]
            for i, v in enumerate(vs):
                vetado = v["vigente"] and re.search(r"\(vetad[oa]\)", v["texto"], re.I)
                marcador = v["vigente"] and re.search(r"\(revogad[oa]\)", v["texto"], re.I)
                revogado_por = v["revogado_por"]
                if vetado:
                    o = v["origem"] or v["revogado_por"]
                    quando = f"{o['ano']}, vetado na {o['norma']}" if o else "vetado"
                    b.append(f"- {quando}: o Congresso aprovou, o Presidente vetou e o dispositivo nunca valeu")
                    revogado_por = None
                elif not marcador:
                    igual_ao_primeiro = (i > 0 and not v["origem"]
                                         and re.sub(r"\W", "", v["texto"]) == re.sub(r"\W", "", vs[0]["texto"]))
                    if igual_ao_primeiro and vs[i - 1]["origem"] and "Medida" in vs[i - 1]["origem"]["norma"]:
                        b.append("- volta a valer o texto original, porque a mudança da medida provisória não foi "
                                 f"mantida quando ela virou lei: {v['texto']}")
                    elif i > 0 and vs[i - 1]["mp_encerrada"] and not v["origem"]:
                        b.append(f"- volta a valer o texto anterior: {v['texto']}")
                    else:
                        b.append(f"- {cabecalho(v)}: {v['texto']}")
                elif not revogado_por:
                    b.append("- revogado; o texto do Planalto não diz por qual norma")
                if v["mp_encerrada"]:
                    b.append("- a medida provisória perdeu a vigência sem virar lei, e o texto anterior voltou a valer")
                if not v["vigente"] and i == len(vs) - 1 and not revogado_por and not v["mp_encerrada"]:
                    alvo = None
                    for k2, vs2 in itens:
                        if k2 == k:
                            continue
                        for v2 in vs2:
                            x, y = _sem_rotulo(v["texto"]), _sem_rotulo(v2["texto"])
                            if v2["ordem"] <= v["ordem"] or re.search(r"\((revogad|vetad)", x + y, re.I) or len(x) < 25:
                                continue
                            if difflib.SequenceMatcher(None, x, y).ratio() > 0.9:
                                alvo = k2
                                break
                        if alvo:
                            break
                    if alvo:
                        b.append(f"- depois, o texto passou a ser o {_nome_chave(alvo)} deste artigo")
                    else:
                        b.append("- depois, saiu do texto com este número; o Planalto não indica a norma")
                if revogado_por:
                    b.append(f"- {revogado_por['ano']}, revogado pela {revogado_por['norma']}")
            b.append("")
        blocos.append("\n".join(b))

    return "\n".join([
        "## Normas que mudaram a lei", "",
        "As colunas incluiu, alterou e revogou contam dispositivos (caput, parágrafo, inciso ou alínea). "
        "A última coluna lista os artigos tocados.", "",
        *tabela, "",
        "## Artigos que nunca mudaram", "",
        ("Arts. " + ", ".join(sem_mudanca) + ".") if sem_mudanca else "Todos os artigos mudaram ao menos uma vez.", "",
        "## Artigo por artigo", "",
        "\n".join(blocos).rstrip(), "",
    ])


# ---------------------------------------------------------------- linha de comando

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="comando", required=True)
    for nome in ("texto", "historico"):
        p = sub.add_parser(nome)
        p.add_argument("arquivo")
        p.add_argument("--de", help="começa no parágrafo que começa com este texto, como 'Art. 317'")
        p.add_argument("--ate", help="para antes do parágrafo que começa com este texto")
        if nome == "historico":
            p.add_argument("--original", help="texto como publicado, um parágrafo por linha")
            p.add_argument("--ano-original", type=int)
    args = ap.parse_args(argv)

    pars = recorte(ler_html(args.arquivo), args.de, args.ate, fecho=args.comando == "texto")
    if args.comando == "texto":
        avisos = []
        sys.stdout.write(texto_md(pars, avisos))
        for a in avisos:
            print(f"aviso: {a}", file=sys.stderr)
    else:
        original = None
        if args.original:
            if not args.ano_original:
                ap.error("--original pede --ano-original")
            original = {_chave_txt(RUIDO.sub("", l)) for l in open(args.original, encoding="utf-8")}
        sys.stdout.write(historico_md(pars, original, args.ano_original))
    return 0


if __name__ == "__main__":
    sys.exit(main())
