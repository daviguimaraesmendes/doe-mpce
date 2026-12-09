import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from classifica import classifica  # noqa: E402


def ato(texto, grupo=""):
    return classifica({"ato_id": "1", "grupo": grupo, "texto": texto})


def test_diaria():
    a = ato("Portaria Nº 1/2026/SERH\nFortaleza, 2 de outubro de 2026\nRESOLVE CONCEDER à Servidora MARIA SOUZA\nLIMA, Técnico Ministerial, matrícula n° 1, o pagamento de 02 diárias, cada uma no valor unitário de R$ 415,00, totalizando R$ 830,00, em virtude do evento X, realizado em Carnaubal/CE, no período de 03/10/2026 a 04/10/2026")
    d = a["diarias"][0]
    assert "diarias" in a["abas"] and d["pessoa"] == "Maria Souza Lima" and d["qtd"] == 2 and d["destino"] == "Carnaubal/CE" and d["valor_total"] == 830.0


def test_normativo_e_colegio():
    a = ato("Resolução Nº 177/2026 OECPJ\nFortaleza, 25 de novembro de 2026\nTexto", "ATOS DO COLÉGIO DE PROCURADORES DE JUSTIÇA")
    assert "normativos" in a["abas"] and "colegio" in a["abas"]


def test_ato_normativo_titulo():
    assert ato("Ato normativo Nº 644/2026-GAB\ntexto")["tipo"] == "Ato Normativo"


def test_lara_com_hifenizacao():
    assert "lara" in ato("Portaria X\nDesigno LARA DOURADO MAPU-\nRUNGA PEREIRA, Promotora")["abas"]


def test_edital_arquivamento_nao_conta():
    assert "editais" not in ato("Edital Nº 1/2026\nEDITAL DE CIENTIFICAÇÃO DE ARQUIVAMENTO promoção de arquivamento")["abas"]
    assert "editais" in ato("Edital Nº 201/2026\nEDITAL DE ABERTURA DE INSCRIÇÕES PARA REMOÇÃO")["abas"]


def test_qtd_digitada_errada():
    a = ato("Portaria Nº 2/2026/SERH\nRESOLVE CONCEDER ao Servidor JOSE ANDRE BARRETO JUNIOR, Assessor, matrícula n° 1, o pagamento de 020 diárias, cada uma no valor unitário de R$ 415,00, totalizando R$ 830,00, realizado em Potiretama/CE, no dia 24/10/2026")
    assert a["diarias"][0]["qtd"] == 2
