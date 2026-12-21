import copy
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import json  # noqa: E402

from regras import (  # noqa: E402
    Norma, Regra, artigos_citados, artigos_do_texto, base_legal, carregar_normas, comparar, publicar,
    validar_conjunto, validar_datas, validar_normas, validar_regra,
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


# ---------------------------------------------------------------- normas e publicação

NORMA_MD = """---
id: LEI-1-2000
titulo: Lei de exemplo
tipo: lei
degrau: 2
abrangencia: completa
url_oficial: https://www.planalto.gov.br/exemplo.htm
conferido_em: '2026-12-21'
historico: normas/01-exemplo-historico.md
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

HISTORICO_MD = """# Histórico

### Art. 1

**caput**

- 1996, texto original: Art. 1º Texto antigo.
"""


def _raiz_exemplo(tmp_path):
    (tmp_path / "normas").mkdir(parents=True)
    (tmp_path / "normas" / "01-exemplo.md").write_text(NORMA_MD, encoding="utf-8")
    (tmp_path / "normas" / "01-exemplo-historico.md").write_text(HISTORICO_MD, encoding="utf-8")
    (tmp_path / "normas" / "README.md").write_text("# Escada\n", encoding="utf-8")
    (tmp_path / "regras" / "docente").mkdir(parents=True)
    (tmp_path / CAMINHO).write_text("---\nid: RA-DOC-900\n---\n\n## O que diz\n\nTexto.\n", encoding="utf-8")
    (tmp_path / "temas").mkdir()
    (tmp_path / "temas" / "01-exemplo.md").write_text("# Tema de exemplo\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("# Agentes\n\n## Consulta\n\n- Cite o id.\n", encoding="utf-8")
    return tmp_path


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


def test_regra_que_cita_artigo_fica_ligada_a_norma(tmp_path):
    normas = carregar_normas(_raiz_exemplo(tmp_path))
    fontes = [{"titulo": "Lei de exemplo, art. 1º", "url": "http://planalto.gov.br/exemplo.htm", "tipo": "norma"}]
    r = regra(cab_base(fontes=fontes))
    assert base_legal([r], normas) == {"RA-DOC-900": [("LEI-1-2000", "art-1")]}


def test_norma_com_campo_faltando_ou_ancora_repetida_da_erro():
    boa = {"id": "X", "titulo": "t", "tipo": "lei", "degrau": 2, "abrangencia": "completa",
           "url_oficial": "https://x", "conferido_em": "2026-12-21", "historico": None}
    art = {"ancora": "art-1", "rotulo": "Art. 1º", "localizacao": "", "texto": "t"}
    assert validar_normas([Norma("normas/x.md", boa, [art], {})]) == []
    sem_campo = {k: v for k, v in boa.items() if k != "degrau"}
    assert "faltam os campos degrau" in validar_normas([Norma("normas/x.md", sem_campo, [art], {})])[0]
    assert "repetida" in validar_normas([Norma("normas/x.md", boa, [art, art], {})])[0]


def test_publicar_gera_site_para_agentes(tmp_path):
    raiz = _raiz_exemplo(tmp_path / "repo")
    fontes = [{"titulo": "Lei de exemplo, art. 1º", "url": "https://www.planalto.gov.br/exemplo.htm", "tipo": "norma"}]
    saida = tmp_path / "site"
    publicar([regra(cab_base(fontes=fontes))], saida, raiz)

    for arquivo in ("llms.txt", "llms-full.txt", "index.html", "normas.json", "regras.json", "historico.json",
                    CAMINHO, "temas/01-exemplo.md", "normas/01-exemplo.md", "normas/LEI-1-2000/art-1.md"):
        assert (saida / arquivo).is_file(), arquivo

    indice = json.loads((saida / "regras.json").read_text(encoding="utf-8"))
    r = indice["regras"][0]
    assert indice["versao_formato"] == 2
    assert r["url"].endswith("/" + CAMINHO) and r["corpo"].startswith("## O que diz")
    assert r["base_legal"][0]["url"].endswith("/normas/LEI-1-2000/art-1.md")

    normas = json.loads((saida / "normas.json").read_text(encoding="utf-8"))
    art1 = normas["normas"][0]["artigos"][0]
    assert art1["regras"] == ["RA-DOC-900"] and "texto original" in art1["historico"]

    pagina = (saida / "normas/LEI-1-2000/art-2-a.md").read_text(encoding="utf-8")
    assert "Nenhuma mudança registrada" in pagina
    llms = (saida / "llms.txt").read_text(encoding="utf-8")
    assert "- Cite o id." in llms and "RA-DOC-900" in llms
