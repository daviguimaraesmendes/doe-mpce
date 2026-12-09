import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from classifica import classifica  # noqa: E402


def ato(texto, grupo=""):
    return classifica({"ato_id": "1", "grupo": grupo, "texto": texto})


def test_diaria():
    a = ato("Portaria Nº 1/2026/SERH\nFortaleza, 2 de outubro de 2026\nRESOLVE CONCEDER à Servidora MARIA SOUZA\nLIMA, Técnico Ministerial, matrícula n° 1, o pagamento de 02 diárias, cada uma no valor unitário de R$ 415,00, totalizando R$ 830,00, em virtude do evento X, realizado em Carnaubal/CE, no período de 03/10/2026 a 04/10/2026")
    d = a["diarias"][0]
    assert "diarias" not in a["abas"] and not d["membro"] and d["pessoa"] == "Maria Souza Lima" and d["qtd"] == 2 and d["destino"] == "Carnaubal/CE" and d["valor_total"] == 830.0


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


SEGE = "ATOS DA SECRETARIA GERAL"
SERH = "ATOS DA SECRETARIA DE GESTÃO DE PESSOAS"


def test_diaria_fracionada_e_servidor_fora_da_aba():
    a = ato("Portaria Nº 8654/2026/SERH\nRESOLVE CONCEDER ao Servidor ROBERTO CÉSAR NASCIMENTO LINO, Sargento da Policia Militar, matrícula funcional n° 1, lotado na Assistência Militar, o pagamento de 0,5 diária, no valor de R$ 207,50, descontando o Auxilio Alimentação de R$ 77,23 do total de diárias, totalizando o montante individual de R$ 130,27, em virtude das Ações, realizado em Massapê/CE, no dia 29/10/2026", SERH)
    d = a["diarias"][0]
    assert d["qtd"] == 0.5 and d["pessoa"] == "Roberto César Nascimento Lino" and not d["membro"] and "diarias" not in a["abas"]


def test_diaria_varios_beneficiarios_e_membro():
    a = ato("Portaria Nº 9/2026/SERH\nRESOLVE DESIGNAR Dr. WANDER DE ALMEIDA TIMBÓ, Promotor de Justiça, matrícula 1, e o Servidor JOAO SILVA, Técnico, para participar do evento Operação de Segurança na Final da Copa do Brasil 2026, a ser realizado em Brasília/DF, no período de 05/12/2026 a 06/12/2026, concedendo: Ao membro WANDER DE ALMEIDA TIMBÓ o pagamento de 03 diárias, cada uma no valor unitário de R$ 1.545,54, totalizando R$ 4.636,62, Ao servidor JOAO SILVA o pagamento de 2,5 diárias, cada uma no valor unitário de R$ 415,00", SERH)
    d = a["diarias"]
    assert [x["pessoa"] for x in d] == ["Wander de Almeida Timbó", "Joao Silva"]
    assert d[0]["membro"] and d[0]["na_aba"] and not d[1]["na_aba"] and d[1]["qtd"] == 2.5
    assert "diarias" in a["abas"] and "diarias_esporte" in a["abas"] and "Copa do Brasil" in d[0]["evento"]


def test_servidora_incluida_e_pgj():
    a = ato("Portaria Nº 1/2026/SERH\nRESOLVE DESIGNAR a Servidora ALANE GONCALVES PINTO, Assessor de Cerimonial, matrícula 1, para participar do evento Posse, a ser realizado em Aracaju/SE, no dia 16/11/2026, concedendo: À servidora ALANE GONCALVES PINTO o pagamento de 2,5 diárias", SERH)
    assert a["diarias"][0]["na_aba"] and "diarias" in a["abas"]
    b = ato("Portaria Nº 0673/2026/SEGEP\nRESOLVE REVOGAR, com a consequente devolução das diárias, a Portaria nº 8395/2026, que designou o DR. HERBET GONÇALVES SANTOS, Promotor de Justiça, matrícula 1, para participar da CARAVANA, realizada em Quixadá/CE, a qual concedeu-lhe o pagamento de 03 diárias", SERH)
    assert "diarias_pgj" in b["abas"] and b["diarias"][0]["revogacao"]


def test_caucaia_so_secretaria_geral():
    t = "Portaria Nº 9442/2026/SEGE\nRESOLVE DESIGNAR A PROMOTORA DE JUSTIÇA MARIA, titular da 9ª Promotoria de Justiça de Caucaia, para, sem prejuízo de suas atribuições, representar o Ministério Público junto à 5ª Promotoria de Justiça de Caucaia"
    assert "caucaia" in ato(t, SEGE)["abas"]
    assert "caucaia" not in ato(t, "ATOS DA PROMOTORIA DE JUSTIÇA")["abas"]


def test_revogacao_sege():
    a = ato("Portaria Nº 9396/2026/SEGE\nRESOLVE TORNAR SEM EFEITO, a Portaria n° 9365/2026/SEGE datada de 28/10/2026, no que se refere à designação", SEGE)
    assert "revogacoes" in a["abas"] and a["revogada"].startswith("9365/2026") and a["revogacao_tipo"] == "Torna sem efeito"


def test_designacao_grupo():
    a = ato("Portaria Nº 9745/2026/SEGE\nRESOLVE DESIGNAR A PROMOTORA DE JUSTIÇA CAMILA GOMES BARBOSA, titular da 174ª Promotoria de Justiça de Fortaleza, para, sem prejuízo de suas atribuições, integrar o Grupo de Atuação Especial de Combate à Sonegação Fiscal - GAESF, com ônus para a Procuradoria-Geral de Justiça.", SEGE)
    assert "designacoes" in a["abas"] and "GAESF" in a["designacao"]["destino"] and a["designacao"]["pessoas"] == "Camila Gomes Barbosa"
    b = ato("Portaria Nº 1/2026/SEGE\nRESOLVE DESIGNAR O PROMOTOR DE JUSTIÇA FULANO, titular da 50ª Promotoria de Justiça de Fortaleza, para, sem prejuízo de suas atribuições, representar o Ministério Público junto à 191ª Promotoria de Justiça de Fortaleza, a partir de 03/11/2026", SEGE)
    assert "designacoes" not in b["abas"]


def test_segmenta_ultimo_ato_sem_marcador():
    from extrai import segmenta
    atos = segmenta("ATOS DA SECRETARIA GERAL\nInicio do ato: 1\nA\nFinal do ato: 1\nInicio do ato: 2\nB")
    assert [a["ato_id"] for a in atos] == ["1", "2"]
