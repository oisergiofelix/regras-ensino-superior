import copy
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from regras import Regra, comparar, validar_conjunto, validar_datas, validar_regra  # noqa: E402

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
