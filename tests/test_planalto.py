import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from planalto import historico_md, ler_html, recorte, texto_md  # noqa: E402

# Uma lei imaginária no formato do texto compilado do Planalto: texto antigo riscado
# (com <strike> ou com estilo line-through) logo antes do novo, e anotações entre parênteses.
HTML = """<html><head><title>L1</title></head><body>
<p>Presidência da República</p>
<p>LEI Nº 1, DE 1º DE JANEIRO DE 2000.</p>
<p>CAPÍTULO I</p>
<p>DAS COISAS</p>
<p>Art. 1º Primeiro artigo.</p>
<p><strike>§ 1º Texto antigo do parágrafo.</strike></p>
<p>§ 1º Texto novo do parágrafo. (Redação dada pela Lei nº 2, de 2010)</p>
<p>§ 2º Parágrafo incluído. (Incluído pela Lei nº 3, de 2015)</p>
<p>CAPÍTULO II</p>
<p><span style="text-decoration: line-through">DAS COISAS ANTIGAS</span></p>
<p>DAS OUTRAS COISAS</p>
<p><strike>Art. 2º Artigo que saiu.</strike> (Revogado pela Lei nº 4, de 2020)</p>
<p><strike>Art. 3º Artigo que uma medida provisória revogou. (Revogado pela Medida Provisória nº 5, de 2021)</strike></p>
<p>Vigência encerrada</p>
<p>Art. 3º Artigo que uma medida provisória revogou.</p>
<p>Art. 10. Décimo artigo.</p>
<p>I – primeiro inciso;</p>
<p>§ 1º Parágrafo com incisos:</p>
<p>I – outro primeiro inciso.</p>
<p>Brasília, 1º de janeiro de 2000.</p>
<p>FULANO</p>
<p>Este texto não substitui o publicado no DOU de 2.1.2000</p>
</body></html>
"""


def _pars(tmp_path, **kw):
    arquivo = tmp_path / "l1.htm"
    arquivo.write_bytes(HTML.encode("cp1252"))
    return recorte(ler_html(str(arquivo)), kw.get("de"), kw.get("ate"), fecho=kw.get("fecho", False))


def test_texto_vigente_sem_o_riscado_com_titulos_e_ancoras(tmp_path):
    avisos = []
    md = texto_md(_pars(tmp_path, fecho=True), avisos)
    assert "## Capítulo I. Das Coisas" in md
    assert "## Capítulo II. Das Outras Coisas" in md and "Antigas" not in md
    assert '<a id="art-1"></a>\n\n**Art. 1º** Primeiro artigo.' in md
    assert "Texto antigo" not in md and "§ 1º Texto novo do parágrafo. (Redação dada pela Lei nº 2, de 2010)" in md
    assert '<a id="art-10"></a>\n\n**Art. 10.** Décimo artigo.' in md
    assert md.rstrip().endswith("FULANO") and "Presidência" not in md
    assert "- [Capítulo I. Das Coisas](#capítulo-i-das-coisas)" in md


def test_artigo_revogado_por_inteiro_fica_no_lugar(tmp_path):
    avisos = []
    md = texto_md(_pars(tmp_path), avisos)
    assert '<a id="art-2"></a>\n\n**Art. 2º** (Revogado pela Lei nº 4, de 2020.)' in md
    assert any("Art. 2º está todo riscado" in a for a in avisos)


def test_medida_provisoria_caducada_nao_revoga(tmp_path):
    avisos = []
    md = texto_md(_pars(tmp_path), avisos)
    assert md.count('<a id="art-3"></a>') == 1
    assert "**Art. 3º** Artigo que uma medida provisória revogou." in md
    assert not any("Art. 3º" in a for a in avisos)


def test_incisos_recomecam_em_cada_paragrafo_sem_aviso(tmp_path):
    avisos = []
    texto_md(_pars(tmp_path), avisos)
    assert not any("duas vezes" in a for a in avisos)


def test_recorte_por_artigo(tmp_path):
    md = texto_md(_pars(tmp_path, de="Art. 3º", ate="Art. 10"), [])
    assert "Art. 1º" not in md and "Art. 10" not in md and "**Art. 3º**" in md
    assert "Capítulo" not in md


def test_historico_marca_cada_versao(tmp_path):
    original = {"1primeiroartigo", "1textoantigodoparágrafo"}
    md = historico_md(_pars(tmp_path), original, 2000)
    assert "| 2010 | Lei nº 2 |  | 1 |  | 1 |" in md
    assert "| 2015 | Lei nº 3 | 1 |  |  | 1 |" in md
    assert "| 2020 | Lei nº 4 |  |  | 1 | 2 |" in md
    assert "- 2000, texto original: § 1º Texto antigo do parágrafo" in md
    assert "- 2010, redação dada pela Lei nº 2: § 1º Texto novo do parágrafo" in md
    assert "- 2020, revogado pela Lei nº 4" in md
    assert "a medida provisória perdeu a vigência sem virar lei" in md
    assert "- volta a valer o texto anterior: Art. 3º Artigo que uma medida provisória revogou" in md
    assert "Arts. 10." in md


def test_sem_o_texto_original_a_versao_antiga_fica_sem_data(tmp_path):
    md = historico_md(_pars(tmp_path), None, None)
    assert "- texto anterior, sem data no Planalto: § 1º Texto antigo do parágrafo" in md
