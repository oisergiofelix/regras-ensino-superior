import copy
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import json  # noqa: E402

from regras import (  # noqa: E402
    ARQUIVO_ARVORE, Norma, Regra, arvore_md, artigos_citados, artigos_do_texto, base_legal, carregar_normas,
    comparar, pendencias, publicar, validar_conjunto, validar_datas, validar_normas, validar_regra, verificar_arvore,
    resumo_do_artigo, termos_da_norma,
    LIMITE_PAGINA, grava_indices,
    artigos_por_assunto, validar_assuntos, verificar_site,
    com_links_de_artigo,
)

HOJE = date(2026, 12, 21)
CAMINHO = "regras/docente/RA-DOC-900-exemplo.md"


def cab_base(**extra):
    cab = {
        "id": "RA-DOC-900",
        "titulo": "Exemplo",
        "tema": "docente",
        "enunciado": "Uma regra de exemplo.",
        "fontes": [{"titulo": "Lei", "url": "https://exemplo.gov.br", "tipo": "norma"}],
        "vigente_desde": "2020-01-01",
        "vigente_ate": None,
        "escopo": {"organizacao": ["todas"], "uf": ["todas"], "modalidade": ["todas"], "nivel": ["graduacao"]},
        "status": "vigente",
        "confianca": "alta",
        "relacionadas": [],
        "criado_em": "2026-12-01",
        "atualizado_em": "2026-12-01",
        "conferido_em": "2026-12-01",
        "historico": [{"data": "2026-12-01", "tipo": "criacao", "descricao": "Criada."}],
    }
    cab.update(extra)
    return cab


def regra(cab=None, corpo="## O que diz\n\nTexto."):
    return Regra(CAMINHO, cab or cab_base(), corpo)


def com_linha(cab, data, tipo, descricao="Mudança."):
    novo = copy.deepcopy(cab)
    novo["historico"].insert(0, {"data": data, "tipo": tipo, "descricao": descricao})
    return novo


def test_regra_valida_nao_tem_erros():
    assert validar_conjunto([regra()], HOJE) == []


def test_datas_precisam_bater_com_o_historico():
    cab = com_linha(cab_base(), "2026-12-10", "conferencia")
    erros = validar_datas(cab, HOJE)
    assert any("'conferido_em' deve ser '2026-12-10'" in e for e in erros)
    cab["conferido_em"] = "2026-12-10"
    assert validar_datas(cab, HOJE) == []


def test_texto_atualiza_mas_nao_conta_como_conferencia():
    cab = com_linha(cab_base(), "2026-12-10", "texto")
    cab["atualizado_em"] = "2026-12-10"
    assert validar_datas(cab, HOJE) == []


def test_historico_fora_de_ordem_ou_no_futuro():
    cab = cab_base(historico=[
        {"data": "2026-11-01", "tipo": "conferencia", "descricao": "x"},
        {"data": "2026-12-01", "tipo": "criacao", "descricao": "y"},
    ])
    assert any("em ordem" in e for e in validar_datas(cab, HOJE))
    cab = cab_base(historico=[{"data": "2027-01-01", "tipo": "criacao", "descricao": "x"}])
    assert any("no futuro" in e for e in validar_datas(cab, HOJE))


def test_confianca_alta_exige_norma_ou_oficial():
    cab = cab_base(fontes=[{"titulo": "Blog", "url": "https://x.com", "tipo": "secundaria"}])
    assert any("confiança alta" in e for e in validar_regra(regra(cab), HOJE))


def test_regra_nao_pode_ser_apagada():
    erros, _ = comparar(regra(), None)
    assert any("não podem ser apagadas" in e for e in erros)


def test_mudanca_de_conteudo_exige_linha_de_alteracao():
    depois = cab_base(enunciado="Outro enunciado.")
    erros, _ = comparar(regra(), regra(depois))
    assert any("não tem linha nova" in e for e in erros)

    depois = com_linha(depois, "2026-12-15", "texto")
    erros, _ = comparar(regra(), regra(depois))
    assert any("linha 'alteracao'" in e for e in erros)

    depois["historico"][0]["tipo"] = "alteracao"
    erros, mudanca = comparar(regra(), regra(depois))
    assert erros == []
    assert mudanca.tipo == "alterada" and mudanca.campos == ["enunciado"]


def test_conferencia_sem_mudanca_e_aceita():
    depois = com_linha(cab_base(), "2026-12-15", "conferencia")
    erros, mudanca = comparar(regra(), regra(depois))
    assert erros == [] and mudanca.tipo == "conferida"


def test_historico_antigo_e_imutavel():
    depois = com_linha(cab_base(), "2026-12-15", "conferencia")
    depois["historico"][1]["descricao"] = "Reescrita."
    erros, _ = comparar(regra(), regra(depois))
    assert any("não podem ser alteradas" in e for e in erros)


def test_id_nao_muda():
    depois = com_linha(cab_base(id="RA-DOC-901"), "2026-12-15", "alteracao")
    erros, _ = comparar(regra(), regra(depois))
    assert any("o id não pode mudar" in e for e in erros)


def test_regra_nova_so_com_criacao():
    erros, mudanca = comparar(None, regra())
    assert erros == [] and mudanca.tipo == "criada"


# ---------------------------------------------------------------- normas, árvore e publicação

CF_MD = """---
id: CF-1988
titulo: Constituição de exemplo
apelido: Constituição
tipo: constituicao
emissor: Assembleia Nacional Constituinte
ramo: educacao
data: '1988-10-05'
publicado_em: '1988-10-05'
territorio:
  uf: [todas]
fundamento: []
situacao: vigente
vigente_ate: null
substituida_por: null
extracao: trecho
url_oficial: https://www.planalto.gov.br/constituicao.htm
conferido_em: '2026-12-21'
historico: null
---

<a id="art-22"></a>

**Art. 22.** Compete à União legislar.
"""

NORMA_MD = """---
id: LEI-1-2000
titulo: Lei de exemplo
apelido: Lei 1
tipo: lei
emissor: Congresso Nacional
ramo: educacao
data: '2000-01-01'
publicado_em: '2000-01-02'
territorio:
  uf: [todas]
fundamento:
  - norma: CF-1988
    artigos: [art-22]
situacao: vigente
vigente_ate: null
substituida_por: null
extracao: completa
url_oficial: https://www.planalto.gov.br/exemplo.htm
conferido_em: '2026-12-21'
historico: normas/leis/LEI-1-2000-historico.md
---

# Lei de exemplo

## Título I. Das coisas

<a id="art-1"></a>

**Art. 1º** Primeiro artigo.

Parágrafo único. Detalhe.

## Título II. Das outras coisas

<a id="art-2-a"></a>

**Art. 2º-A** Segundo artigo.
"""

DECRETO_MD = """---
id: DEC-1-2001
titulo: Decreto de exemplo
apelido: Decreto 1
tipo: decreto
emissor: Presidência da República
ramo: educacao
data: '2001-01-01'
publicado_em: null
territorio:
  uf: [todas]
fundamento:
  - norma: LEI-1-2000
    artigos: [art-1]
situacao: vigente
vigente_ate: null
substituida_por: null
extracao: planejada
url_oficial: null
outras_urls:
  - https://terceiro.org/decreto.pdf
conferido_em: null
historico: null
---

# Decreto de exemplo
"""

HISTORICO_MD = """# Histórico

### Art. 1

**caput**

- 1996, texto original: Art. 1º Texto antigo.
"""


def _raiz_exemplo(tmp_path, arvore=True):
    for pasta in ("constituicao", "leis", "decretos"):
        (tmp_path / "normas" / pasta).mkdir(parents=True)
    (tmp_path / "normas/constituicao/CF-1988.md").write_text(CF_MD, encoding="utf-8")
    (tmp_path / "normas/leis/LEI-1-2000.md").write_text(NORMA_MD, encoding="utf-8")
    (tmp_path / "normas/leis/LEI-1-2000-historico.md").write_text(HISTORICO_MD, encoding="utf-8")
    (tmp_path / "normas/decretos/DEC-1-2001.md").write_text(DECRETO_MD, encoding="utf-8")
    (tmp_path / "normas" / "README.md").write_text("# Escada\n", encoding="utf-8")
    (tmp_path / "regras" / "docente").mkdir(parents=True)
    (tmp_path / CAMINHO).write_text("---\nid: RA-DOC-900\n---\n\n## O que diz\n\nTexto.\n", encoding="utf-8")
    (tmp_path / "temas").mkdir()
    (tmp_path / "temas" / "01-exemplo.md").write_text("# Tema de exemplo\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("# Agentes\n\n## Consulta\n\n- Cite o id.\n", encoding="utf-8")
    return tmp_path


def _fontes():
    return [{"titulo": "Lei de exemplo, art. 1º", "url": "http://planalto.gov.br/exemplo.htm", "tipo": "norma"},
            {"titulo": "Decreto de exemplo", "url": "https://terceiro.org/decreto.pdf", "tipo": "norma"}]


def _norma(normas, nid):
    return next(n for n in normas if n.id == nid)


def _com(n, **mudancas):
    cab = copy.deepcopy(n.cab)
    cab.update(mudancas)
    return Norma(n.caminho, cab, n.corpo, n.artigos, n.historico)


def test_artigos_saem_das_ancoras_com_localizacao():
    corpo = NORMA_MD.split("---\n", 2)[2]
    artigos = artigos_do_texto(corpo)
    assert [a["ancora"] for a in artigos] == ["art-1", "art-2-a"]
    assert artigos[0]["rotulo"] == "Art. 1º"
    assert artigos[0]["localizacao"] == "Título I. Das coisas"
    assert "Parágrafo único. Detalhe." in artigos[0]["texto"]
    assert "Segundo" not in artigos[0]["texto"]


def test_artigos_citados_no_titulo_da_fonte():
    assert artigos_citados("Lei 9.394/1996 (LDB), art. 52") == ["art-52"]
    assert artigos_citados("Decreto 9.235/2017, arts. 1º e 2º") == ["art-1", "art-2"]
    assert artigos_citados("Lei 1/2000, art. 2º-A") == ["art-2-a"]
    assert artigos_citados("Resolução CONAES 1/2010") == []


def test_regra_fica_ligada_ao_artigo_ou_a_norma_planejada(tmp_path):
    normas = carregar_normas(_raiz_exemplo(tmp_path))
    assert base_legal([regra(cab_base(fontes=_fontes()))], normas) == {
        "RA-DOC-900": [("LEI-1-2000", "art-1"), ("DEC-1-2001", None)]}


def test_normas_do_exemplo_sao_validas(tmp_path):
    raiz = _raiz_exemplo(tmp_path)
    assert validar_normas(carregar_normas(raiz), raiz) == []


def test_norma_com_campo_faltando_ou_ancora_repetida_da_erro(tmp_path):
    raiz = _raiz_exemplo(tmp_path)
    cf, lei, dec = (_norma(carregar_normas(raiz), i) for i in ("CF-1988", "LEI-1-2000", "DEC-1-2001"))
    cab = {k: v for k, v in lei.cab.items() if k != "ramo"}
    sem_campo = Norma(lei.caminho, cab, lei.corpo, lei.artigos, lei.historico)
    assert "faltam os campos ramo" in validar_normas([cf, sem_campo, dec], raiz)[0]
    repetida = Norma(lei.caminho, lei.cab, lei.corpo, lei.artigos + lei.artigos[:1], lei.historico)
    assert any("repetida" in e for e in validar_normas([cf, repetida, dec], raiz))


def test_fundamento_precisa_existir_e_citar_artigo_que_existe(tmp_path):
    raiz = _raiz_exemplo(tmp_path)
    cf, lei, dec = (_norma(carregar_normas(raiz), i) for i in ("CF-1988", "LEI-1-2000", "DEC-1-2001"))
    sem_pai = _com(dec, fundamento=[{"norma": "LEI-9-2099", "artigos": []}])
    assert "que não está na árvore" in validar_normas([cf, lei, sem_pai], raiz)[0]
    artigo_errado = _com(dec, fundamento=[{"norma": "LEI-1-2000", "artigos": ["art-99"]}])
    assert "art-99 de LEI-1-2000, que não existe" in validar_normas([cf, lei, artigo_errado], raiz)[0]
    # A Constituição está em trecho: o artigo citado dela não é conferido.
    trecho = _com(dec, fundamento=[{"norma": "CF-1988", "artigos": ["art-84"]}])
    assert validar_normas([cf, lei, trecho], raiz) == []
    orfa = _com(dec, fundamento=[])
    assert "'fundamento' vazio" in validar_normas([cf, lei, orfa], raiz)[0]


def test_norma_na_pasta_errada_ou_em_ciclo_da_erro(tmp_path):
    raiz = _raiz_exemplo(tmp_path)
    cf, lei, dec = (_norma(carregar_normas(raiz), i) for i in ("CF-1988", "LEI-1-2000", "DEC-1-2001"))
    fora = Norma("normas/leis/DEC-1-2001.md", dec.cab, dec.corpo, dec.artigos, dec.historico)
    assert "deveria estar em normas/decretos/DEC-1-2001.md" in validar_normas([cf, lei, fora], raiz)[0]
    ciclo = _com(lei, fundamento=[{"norma": "DEC-1-2001", "artigos": []}])
    assert any("ciclo" in e for e in validar_normas([cf, ciclo, dec], raiz))


def test_norma_extraida_precisa_de_conferencia(tmp_path):
    raiz = _raiz_exemplo(tmp_path)
    cf, lei, dec = (_norma(carregar_normas(raiz), i) for i in ("CF-1988", "LEI-1-2000", "DEC-1-2001"))
    erros = validar_normas([cf, _com(lei, conferido_em=None), dec], raiz)
    assert "norma extraída precisa de 'conferido_em'" in erros[0]


def test_arvore_poe_cada_norma_embaixo_da_de_origem(tmp_path):
    raiz = _raiz_exemplo(tmp_path)
    normas = carregar_normas(raiz)
    md = arvore_md(normas, [regra(cab_base(fontes=_fontes()))])
    linhas = [l for l in md.split("\n") if l.lstrip().startswith("- ")]
    assert linhas[0].startswith("- [Constituição de exemplo](constituicao/CF-1988.md)")
    assert linhas[1] == "  - **Educação**"
    assert linhas[2].startswith("    - [Lei de exemplo](leis/LEI-1-2000.md) (lei; texto completo). Vem de: Constituição, art. 22")
    assert linhas[3].startswith("      - [Decreto de exemplo](decretos/DEC-1-2001.md) (decreto; planejada; a conferir)")
    assert linhas[3].endswith("Regras: RA-DOC-900")
    assert "| 3 | [Decreto de exemplo](decretos/DEC-1-2001.md) |" in md


def test_arvore_desatualizada_da_erro(tmp_path):
    raiz = _raiz_exemplo(tmp_path)
    normas = carregar_normas(raiz)
    assert verificar_arvore(normas, [], raiz) == [f"{ARQUIVO_ARVORE}: está desatualizada; rode python scripts/regras.py arvore"]
    (raiz / ARQUIVO_ARVORE).write_text(arvore_md(normas, []), encoding="utf-8")
    assert verificar_arvore(normas, [], raiz) == []


def test_publicar_gera_site_para_agentes(tmp_path):
    raiz = _raiz_exemplo(tmp_path / "repo")
    saida = tmp_path / "site"
    publicar([regra(cab_base(fontes=_fontes()))], saida, raiz)

    for arquivo in ("llms.txt", "llms-full.txt", "index.html", "normas.json", "arvore.json", "regras.json",
                    "historico.json", CAMINHO, "temas/01-exemplo.md", "normas/leis/LEI-1-2000.md",
                    "normas/decretos/DEC-1-2001.md", "normas/LEI-1-2000/art-1.md"):
        assert (saida / arquivo).is_file(), arquivo
    assert not (saida / "normas/DEC-1-2001").exists()

    indice = json.loads((saida / "regras.json").read_text(encoding="utf-8"))
    r = indice["regras"][0]
    assert indice["versao_formato"] == 4
    assert r["url"].endswith("/" + CAMINHO) and r["corpo"].startswith("## O que diz")
    assert r["base_legal"][0]["url"].endswith("/normas/LEI-1-2000/art-1.md")
    assert r["base_legal"][1] == {"norma": "DEC-1-2001", "artigo": None,
                                  "url": "https://oisergiofelix.github.io/regras-ensino-superior/normas/decretos/DEC-1-2001.md"}

    normas = json.loads((saida / "normas.json").read_text(encoding="utf-8"))
    lei = next(n for n in normas["normas"] if n["id"] == "LEI-1-2000")
    assert lei["degrau"] == 2 and lei["filhos"] == ["DEC-1-2001"] and lei["regras"] == ["RA-DOC-900"]
    assert "artigos" not in lei and lei["total_artigos"] == 2
    assert lei["url_dados"].endswith("/normas/LEI-1-2000.json")
    dec = next(n for n in normas["normas"] if n["id"] == "DEC-1-2001")
    assert dec["url_dados"] is None and dec["url_indice"] is None
    art1 = json.loads((saida / "normas/LEI-1-2000.json").read_text(encoding="utf-8"))["artigos"][0]
    assert art1["regras"] == ["RA-DOC-900"] and "texto original" in art1["historico"]

    arvore = json.loads((saida / "arvore.json").read_text(encoding="utf-8"))
    assert arvore["raizes"][0]["id"] == "CF-1988"
    assert arvore["raizes"][0]["filhos"][0]["filhos"][0]["id"] == "DEC-1-2001"

    pagina = (saida / "normas/LEI-1-2000/art-2-a.md").read_text(encoding="utf-8")
    assert "Nenhuma mudança registrada" in pagina
    mudou = (saida / "normas/LEI-1-2000/art-1.md").read_text(encoding="utf-8")
    assert "art-1-historico.md" in mudou and "texto original" not in mudou
    assert "texto original" in (saida / "normas/LEI-1-2000/art-1-historico.md").read_text(encoding="utf-8")
    llms = (saida / "llms.txt").read_text(encoding="utf-8")
    assert "- Cite o id." in llms and "arvore.json" in llms
    assert "/regras/docente/indice.md" in llms and "/assuntos.md" in llms and "RA-DOC-900" not in llms
    assert "RA-DOC-900" in (saida / "regras/docente/indice.md").read_text(encoding="utf-8")
    assert "/normas/LEI-1-2000/indice.md" in (saida / "normas/indice.md").read_text(encoding="utf-8")

    indice_md = (saida / "normas/LEI-1-2000/indice.md").read_text(encoding="utf-8")
    assert "## Título I. Das coisas" in indice_md and "/normas/LEI-1-2000/art-2-a.md" in indice_md
    assert "(regras: RA-DOC-900)" in indice_md
    assert (saida / "normas/LEI-1-2000/termos.md").is_file()
    leve = json.loads((saida / "indice.json").read_text(encoding="utf-8"))["regras"][0]
    assert leve["id"] == "RA-DOC-900" and "corpo" not in leve


def test_em_aberto_das_regras_vira_pendencia_na_arvore(tmp_path):
    raiz = _raiz_exemplo(tmp_path)
    normas = carregar_normas(raiz)
    com = Regra("regras/docente/RA-DOC-900-x.md", {"id": "RA-DOC-900", "titulo": "X", "fontes": []},
                "## O que diz\n\nX.\n\n## Em aberto\n\nConferir o\nmanual.\n")
    sem = Regra("regras/docente/RA-DOC-901-y.md", {"id": "RA-DOC-901", "titulo": "Y", "fontes": []},
                "## O que diz\n\nY.\n")
    assert [(p["regra"], p["texto"]) for p in pendencias(normas, [sem, com])] == [("RA-DOC-900", "Conferir o manual.")]
    assert "- [RA-DOC-900](../regras/docente/RA-DOC-900-x.md): Conferir o manual." in arvore_md(normas, [com])


def test_instrumento_e_nota_extraidos_sem_artigos_exigem_conteudo_real(tmp_path):
    raiz = _raiz_exemplo(tmp_path)
    cf, lei, dec = (_norma(carregar_normas(raiz), i) for i in ("CF-1988", "LEI-1-2000", "DEC-1-2001"))
    for tipo in ("instrumento", "nota_tecnica"):
        cab = copy.deepcopy(dec.cab)
        cab.update(tipo=tipo, extracao="trecho", url_oficial="https://exemplo.gov.br/fonte",
                   data=None, conferido_em="2020-01-01")
        caminho = "normas/instrumentos/" + dec.id + ".md"
        texto = Norma(caminho, cab, "## Conteúdo extraído\n\nSíntese dos indicadores.", [], {})
        assert validar_normas([cf, lei, texto], raiz) == []
        vazio = Norma(caminho, cab, "## Conteúdo extraído\n\n", [], {})
        assert any("precisa de conteúdo" in e for e in validar_normas([cf, lei, vazio], raiz))
    lei_sem_artigos = Norma(lei.caminho, lei.cab, lei.corpo, [], lei.historico)
    assert any("sem nenhum artigo" in e for e in validar_normas([cf, lei_sem_artigos, dec], raiz))


def test_resumo_do_artigo_tira_rotulo_e_nota_de_alteracao():
    a = {"texto": "**Art. 2º-A** O [curso](x.md) dura um ano. (Redação dada pela Lei nº 1, de 2/1/2000)"}
    assert resumo_do_artigo(a) == "O curso dura um ano."
    assert resumo_do_artigo({"texto": "**Art. 3º** (Revogado pela Lei nº 1)"}) == "(Revogado pela Lei nº 1)"
    longo = resumo_do_artigo({"texto": "**Art. 4º** " + "palavra " * 60})
    assert len(longo) <= 161 and longo.endswith("palavra…")


def test_termos_ignoram_trema_e_palavras_de_toda_a_norma():
    artigos = [{"ancora": f"art-{i}", "texto": "**Art. 1º** instituição"} for i in range(1, 13)]
    artigos[0]["texto"] += " com freqüência"
    termos = termos_da_norma(artigos)
    assert termos["frequência"] == ["art-1"]
    assert "instituição" not in termos


def test_termos_juntam_variantes():
    artigos = [{"ancora": "art-1", "texto": "**Art. 1º** procedimento saneador"},
               {"ancora": "art-2", "texto": "**Art. 2º** medidas saneadoras"},
               {"ancora": "art-3", "texto": "**Art. 3º** fase de saneamento"}]
    assert termos_da_norma(artigos)["saneador/saneadoras/saneamento"] == ["art-1", "art-2", "art-3"]


def test_indice_grande_e_dividido_em_partes(tmp_path):
    artigos = [{"ancora": f"art-{i}", "rotulo": f"Art. {i}", "localizacao": "Capítulo I. Geral",
                "texto": f"**Art. {i}** " + "conteúdo " * 30} for i in range(1, 301)]
    pasta = tmp_path / "normas" / "LEI-1-2000"
    grava_indices(Norma("x", {"id": "LEI-1-2000", "titulo": "Lei grande"}, "", artigos, {}), {}, tmp_path)
    capa = (pasta / "indice.md").read_text(encoding="utf-8")
    partes = sorted(pasta.glob("indice-*.md"))
    assert len(partes) > 1 and "Art. 1 a Art. " in capa
    assert all(len(p.read_text(encoding="utf-8")) <= LIMITE_PAGINA for p in pasta.glob("*.md"))
    junto = "".join(p.read_text(encoding="utf-8") for p in partes)
    assert all(f"/art-{i}.md)" in junto for i in range(1, 301))


def test_titulo_editorial_nao_vira_localizacao():
    corpo = '## Como ler o texto abaixo\n\nNota.\n\n<a id="art-1"></a>\n\n**Art. 1º** Texto.\n'
    assert artigos_do_texto(corpo)[0]["localizacao"] == ""


def test_assunto_leva_ao_artigo_e_cobra_cobertura(tmp_path):
    normas = carregar_normas(_raiz_exemplo(tmp_path))
    lei = _norma(normas, "LEI-1-2000")
    assunto = {"assunto": "Detalhes", "buscar": ["detalhe*"]}
    [(_, por_norma)] = artigos_por_assunto([assunto], normas)
    assert [(n.id, [a["ancora"] for a in arts]) for n, arts in por_norma] == [("LEI-1-2000", ["art-1"])]
    assert not any("LEI-1-2000 tem artigos" in e for e in validar_assuntos([assunto], normas))
    nada = validar_assuntos([{"assunto": "Nada", "buscar": ["xyzzy"]}], normas)
    assert any("não casa" in e for e in nada) and any(f"{lei.id} tem artigos" in e for e in nada)


def test_checagem_do_site_acha_link_quebrado_e_pagina_grande(tmp_path):
    site = "https://oisergiofelix.github.io/regras-ensino-superior"
    (tmp_path / "llms.txt").write_text(f"[x]({site}/nao-existe.md) " + "a" * 9000, encoding="utf-8")
    erros = verificar_site(tmp_path)
    assert any("o limite é" in e for e in erros) and any("nao-existe.md" in e for e in erros)


def test_link_de_artigo_abre_so_o_artigo():
    texto = "[a](../../normas/leis/LEI-1-2000.md#art-1) [b](../../normas/leis/LEI-1-2000.md) [c](../../normas/leis/LEI-1-2000.md#art-9)"
    saida = com_links_de_artigo(texto, {("LEI-1-2000", "art-1")})
    assert "/normas/LEI-1-2000/art-1.md)" in saida
    assert "(../../normas/leis/LEI-1-2000.md)" in saida and "(../../normas/leis/LEI-1-2000.md#art-9)" in saida
