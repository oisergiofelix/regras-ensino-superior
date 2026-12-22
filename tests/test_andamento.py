import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from andamento import agente_do_pr, andamento, arvore_com_agentes, normas_do_pr  # noqa: E402
from regras import carregar_normas  # noqa: E402
from test_regras import _raiz_exemplo  # noqa: E402

IDS = {"CF-1988", "LEI-1-2000", "DEC-1-2001"}


def pr(numero, estado="open", merged=False, body="", branch="", files=()):
    return {"number": numero, "state": estado, "merged": merged, "body": body, "branch": branch, "files": list(files)}


def test_agente_vem_da_linha_do_rodape_ou_do_branch():
    assert agente_do_pr(pr(1, body="Agente: claude-pessoal\nMexe em: LEI-1-2000")) == "claude"
    assert agente_do_pr(pr(1, body="...\nPreparado com [Codex](https://openai.com/codex/)")) == "codex"
    assert agente_do_pr(pr(1, body="🤖 Generated with [Claude Code](https://claude.com/claude-code)")) == "claude"
    assert agente_do_pr(pr(1, branch="codex/fies")) == "codex"
    assert agente_do_pr(pr(1, branch="sem-prefixo")) is None
    # A linha Agente vale mais que o branch.
    assert agente_do_pr(pr(1, body="Agente: codex", branch="claude/x")) == "codex"


def test_so_conta_a_norma_que_ganha_texto_ou_esta_reservada():
    ids = IDS
    extrai = {"filename": "normas/leis/LEI-1-2000.md", "patch": "-extracao: planejada\n+extracao: completa"}
    grande = {"filename": "normas/leis/LEI-1-2000.md", "patch": None}
    historico = {"filename": "normas/leis/LEI-1-2000-historico.md", "patch": "+x"}
    planejada = {"filename": "normas/decretos/DEC-1-2001.md", "patch": "+extracao: planejada"}
    arvore = {"filename": "normas/ARVORE.md", "patch": None}
    assert normas_do_pr(pr(1, files=[extrai]), ids) == {"LEI-1-2000"}
    assert normas_do_pr(pr(1, files=[grande]), ids) == {"LEI-1-2000"}
    assert normas_do_pr(pr(1, files=[historico]), ids) == {"LEI-1-2000"}
    assert normas_do_pr(pr(1, files=[planejada, arvore]), ids) == set()
    assert normas_do_pr(pr(1, body="Agente: claude\nMexe em: DEC-1-2001, RA-REG-002, scripts/x.py"), ids) == {"DEC-1-2001"}


def test_andamento_separa_feito_de_fazendo_e_ignora_fechado():
    extrai = [{"filename": "normas/leis/LEI-1-2000.md", "patch": None}]
    prs = [
        pr(3, body="Agente: codex", files=extrai),
        pr(1, estado="closed", merged=True, branch="claude/lei", files=extrai),
        pr(2, estado="closed", merged=False, branch="codex/lei", files=extrai),
    ]
    assert andamento(prs, IDS) == {"LEI-1-2000": {"feito": [("claude", 1)], "fazendo": [("codex", 3)]}}


def test_arvore_com_agentes_poe_o_logo_ao_lado_da_norma(tmp_path):
    normas = carregar_normas(_raiz_exemplo(tmp_path))
    situacao = {"DEC-1-2001": {"feito": [], "fazendo": [("codex", 7)]}}
    md = arvore_com_agentes(normas, [], situacao, datetime(2026, 12, 21, 18, 0, tzinfo=timezone.utc))
    linha = next(l for l in md.split("\n") if "Decreto de exemplo" in l and l.lstrip().startswith("- "))
    assert 'alt="Codex"' in linha
    assert "**fazendo** [#7](https://github.com/oisergiofelix/regras-ensino-superior/pull/7)" in linha
    assert "(https://github.com/oisergiofelix/regras-ensino-superior/blob/main/normas/decretos/DEC-1-2001.md)" in linha
    assert md.startswith("# Quem está fazendo o quê")
    assert "21/12/2026 às 18:00" in md


def test_roadmap_html_leva_os_dados_e_escapa_o_fechamento_de_script(tmp_path):
    from andamento import dados_roadmap, inicial_html
    normas = carregar_normas(_raiz_exemplo(tmp_path))
    situacao = {"DEC-1-2001": {"feito": [], "fazendo": [("claude", 9)]}}
    dados = dados_roadmap(normas, [], situacao, datetime(2026, 12, 21, 18, 0, tzinfo=timezone.utc))
    raiz = dados["raizes"][0]
    assert raiz["id"] == "CF-1988"
    educacao = next(r for r in raiz["ramos"] if r["ramo"] == "educacao")
    decreto = educacao["normas"][0]["filhos"][0]
    assert decreto["id"] == "DEC-1-2001" and decreto["fazendo"] is True
    dados["raizes"][0]["titulo"] = "</script><b>"
    pagina = inicial_html(dados)
    assert "__DADOS__" not in pagina and "</script><b>" not in pagina


def test_pagina_inicial_sai_com_a_arvore_pronta(tmp_path):
    from andamento import dados_roadmap, mapa_do_site, roadmap_html
    normas = carregar_normas(_raiz_exemplo(tmp_path))
    situacao = {"DEC-1-2001": {"feito": [], "fazendo": [("codex", 9)]}}
    pagina = roadmap_html(dados_roadmap(normas, [], situacao, datetime(2026, 12, 21, 18, 0, tzinfo=timezone.utc)))
    antes_do_script = pagina.split('<script id="dados"')[0]
    assert "Decreto de exemplo" in antes_do_script and "em andamento</span>" in antes_do_script
    assert "documentada</span>" in antes_do_script and "/pull/9" not in antes_do_script
    assert "21 de dezembro de 2026" in antes_do_script
    assert "<loc>https://oisergiofelix.github.io/regras-ensino-superior/</loc>" in mapa_do_site()
    assert "/regras/x.md</loc>" in mapa_do_site(["regras/x.md"])


def test_regras_saem_em_texto_no_html():
    from andamento import _regra_html
    html_ = _regra_html({"id": "RA-DOC-900", "titulo": "A <b>", "enunciado": "Texto da regra.", "status": "historica",
                         "confianca": "media", "conferido_em": "2026-12-21", "vigente_desde": None, "url": "u",
                         "base_legal": [{"norma": "LDB", "artigo": "Art. 52", "url": "a"}],
                         "fontes": [{"titulo": "Lei", "url": "f"}]})
    assert 'id="RA-DOC-900"' in html_ and "A &lt;b&gt;" in html_
    assert "Situação: histórica" in html_ and "LDB, Art. 52" in html_


def test_publicacao_grava_inicial_e_roadmap(tmp_path, monkeypatch):
    import andamento as modulo

    normas = carregar_normas(_raiz_exemplo(tmp_path))
    ids = [n.id for n in normas]
    prs = [pr(i, body="Agente: codex\nMexe em: " + ids[i % len(ids)])
           for i in range(1, 26)]
    monkeypatch.setattr(modulo, "carregar_normas", lambda: normas)
    monkeypatch.setattr(modulo, "carregar_todas", lambda: [])
    monkeypatch.setattr(modulo, "buscar_prs", lambda: prs)
    destino = tmp_path / "index.html"
    assert modulo.main(["--html", str(destino)]) == 0
    assert 'href="roadmap.html"' in destino.read_text()
    assert 'class="arvore"' not in destino.read_text()
    roadmap = (tmp_path / "roadmap.html").read_text()
    assert 'class="arvore"' in roadmap
    assert "em andamento</span>" in roadmap and "/pull/" not in roadmap.replace("/pulls", "")


def test_a_fazer_junta_a_lista_e_o_em_aberto():
    from andamento import a_fazer_html, itens_do_roadmap
    itens = itens_do_roadmap("## A fazer\n\n- **Revisão.** Falta [rotina](x.md) <b>.\n- outra linha\n")
    assert itens == [{"grupo": "", "titulo": "Revisão", "texto": "Falta [rotina](x.md) <b>."}]
    html_ = a_fazer_html(itens, [{"regra": "RA-DOC-900", "titulo": "T", "texto": "Conferir.", "caminho": "regras/x.md"}])
    assert "Falta rotina &lt;b&gt;." in html_ and "RA-DOC-900: T" in html_ and "/regras/x.md" in html_


def test_so_links_que_saem_do_site_abrem_em_nova_guia():
    from andamento import com_nova_guia
    for href in ("#usar", "./#quem", "roadmap.html", "indice.html"):
        assert "target=" not in com_nova_guia(f'<a href="{href}">x</a>'), href
    for href in ("https://github.com/x", "llms.txt", "CONTRIBUTING.md", "arvore.json", "${esc(r.url)}"):
        assert com_nova_guia(f'<a class="c" href="{href}">x</a>').startswith('<a target="_blank" rel="noopener" class="c"'), href
    assert com_nova_guia("<a href=llms.txt>x</a>").startswith('<a target="_blank"')
    assert com_nova_guia('<abbr title="x">y</abbr>') == '<abbr title="x">y</abbr>'
