"""Metadados dos atos e as seis regras de classificacao."""
import json
import re
import unicodedata
from pathlib import Path

REGRAS = json.loads((Path(__file__).parent.parent / "config" / "regras.json").read_text())


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def letras(s):
    """So letras minusculas sem acento: tolera texto justificado com letras espacadas e hifenizacao."""
    return re.sub(r"[^a-z]", "", sem_acento(s).lower())


def plano(texto):
    t = re.sub(r"-\n(?=[a-zà-ú])", "", texto)  # hifenizacao de fim de linha
    return re.sub(r"\s+", " ", t).strip()


def tem(texto_letras, termo):
    return letras(termo) in texto_letras


RE_TITULO = re.compile(
    r"^(?P<tipo>[A-Za-zÀ-ú/ ()ªº.\-]+?)\s+(?:N[ºo°]\.?|n\.)\s*(?P<num>\d[\w./\-ºª]*)", re.I
)


def titulo_e_tipo(texto):
    primeira = texto.split("\n", 1)[0].strip()
    m = RE_TITULO.match(primeira)
    if m:
        tipo = m.group("tipo").strip().title()
        for a, b in ((" De ", " de "), (" Do ", " do "), (" Da ", " da ")):
            tipo = tipo.replace(a, b)
        return primeira, tipo, m.group("num")
    return primeira, primeira.strip().title()[:60], ""


MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()


def data_do_ato(flat):
    m = re.search(r"Fortaleza,?\s*(?:aos\s*)?(\d{1,2})\s*de\s*([A-Za-zçÇ]+)\s*de\s*(\d{4})", flat)
    if m and m.group(2).lower() in MESES:
        return f"{m.group(3)}-{MESES.index(m.group(2).lower()) + 1:02d}-{int(m.group(1)):02d}"
    return ""


# ---------- diarias ----------
RE_CONCEDER = re.compile(
    r"CONCED\w+\s+(?:(?:à|ao|aos|às|a)\s+)?(?P<pessoa>.+?),\s*(?:matr|T[ée]cnic|Analista|Assessor|Promotor|Procurador|Servidor|lotad|CPF|portador|ocupante|[A-Za-zÀ-ú ]+,\s*matr)",
    re.S,
)
RE_QTD = re.compile(r"pagamento\s+de\s+(\d+|um|uma|dois|duas|tr[êe]s|quatro|cinco)\s+di[áa]rias?", re.I)
RE_DEST = re.compile(r"\bem\s+((?:[A-ZÀ-Ú][\wÀ-ú'’\-]*\s?(?:d[aeo]s?\s)?)+)\s*/\s*([A-Z]{2})\b")
RE_PERIODO = re.compile(r"per[íi]odo\s+de\s+(\d{2}/\d{2}/\d{4})\s+a\s+(\d{2}/\d{2}/\d{4})")
RE_SAIDA = re.compile(r"sa[íi]da\s+no\s+dia\s+(\d{2}/\d{2}/\d{4})")
RE_RET = re.compile(r"retorno\s+no\s+dia\s+(\d{2}/\d{2}/\d{4})")
RE_DIA = re.compile(r"\bno\s+dia\s+(\d{2}/\d{2}/\d{4})")
RE_DESIGNOU = re.compile(r"designou\s+(?:o|a)\s+(?:DR\.?|DRA\.?|Dr\.?|Dra\.?)?\s*(?:Servidor(?:a)?\s+|Promotor(?:a)?(?: de Justiça)?\s+)?(?P<p>[A-ZÀ-Ú][A-ZÀ-Ú ]{5,}?),")
RE_UNIT = re.compile(r"valor\s+unit[áa]rio\s+de\s+R\$\s*([\d.,]+)")
RE_TOTAL = re.compile(r"(?:totalizando(?:\s+o\s+montante\s+individual\s+de)?|montante\s+individual\s+de)\s+R\$\s*([\d.,]+)")
NUM = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "tres": 3, "quatro": 4, "cinco": 5}
RE_TITULO_PESSOA = re.compile(
    r"^(?:Servidor(?:a|\(a\))?|Promotor(?:a)?(?:\(a\))?(?: de Justiça)?|Procurador(?:a)?(?:\(a\))?(?: de Justiça)?|Dr\.?a?|Sr\.?a?)\s+"
)


def dmy(s):
    d, m, a = s.split("/")
    return f"{a}-{m}-{d}"


def brl(s):
    try:
        return float(s.rstrip(".,").replace(".", "").replace(",", "."))
    except ValueError:
        return None


def nome_proprio(n):
    n = n.title() if n.isupper() else n
    return re.sub(r"\b(De|Da|Do|Das|Dos|E)\b", lambda m: m.group(1).lower(), n)


RE_BENEF = re.compile(
    r"(?P<p>[A-ZÀ-Ú][A-ZÀ-Ú'’\- ]{5,}?)\s*,?\s+(?:o|a)\s+pagamento\s+de\s+(?P<q>\d+|um|uma|dois|duas|tr[êe]s|quatro|cinco)\s+di[áa]rias?"
)


def _qtd(q):
    q = q.lower()
    return int(q) if q.isdigit() else NUM.get(q, 0)


def corrige_qtd(qtd, unit, total):
    """Corrige erro de digitacao da fonte (ex.: '020 diarias') quando o total fecha com outra quantidade."""
    if unit and total and abs(unit * qtd - total) > 1 and round(total / unit) >= 1 and abs(unit * round(total / unit) - total) < 1:
        return round(total / unit)
    return qtd


def extrai_diarias(flat):
    """Lista de concessoes de diarias do ato (um registro por beneficiario)."""
    if not RE_QTD.search(flat):
        return []
    revoga = bool(re.search(r"REVOGAR|devolu[çc][ãa]o das di[áa]rias|ANULAR|TORNAR SEM EFEITO", flat))
    d = RE_DEST.search(flat)
    per = RE_PERIODO.search(flat)
    sa, rt, dia = RE_SAIDA.search(flat), RE_RET.search(flat), RE_DIA.search(flat)
    u, t = RE_UNIT.search(flat), RE_TOTAL.search(flat)
    comum = {
        "destino": f"{d.group(1).strip()}/{d.group(2)}" if d else "",
        "inicio": dmy(per.group(1)) if per else (dmy(dia.group(1)) if dia else (dmy(sa.group(1)) if sa else "")),
        "fim": dmy(per.group(2)) if per else (dmy(dia.group(1)) if dia else (dmy(rt.group(1)) if rt else "")),
        "saida": dmy(sa.group(1)) if sa else "",
        "retorno": dmy(rt.group(1)) if rt else "",
        "revogacao": revoga,
    }
    benef = [(RE_TITULO_PESSOA.sub("", m.group("p")).strip(), _qtd(m.group("q")), m.start()) for m in RE_BENEF.finditer(flat)]
    if not revoga and benef:
        regs = []
        for idx, (nome, qtd, pos) in enumerate(benef):
            fim = benef[idx + 1][2] if idx + 1 < len(benef) else len(flat)
            trecho = flat[pos:fim]
            un = RE_UNIT.search(trecho)
            tt = RE_TOTAL.search(trecho)
            unit = brl(un.group(1)) if un else None
            total = brl(tt.group(1)) if tt else (round(unit * qtd, 2) if unit and qtd else None)
            regs.append({**comum, "pessoa": nome_proprio(nome[-80:]), "qtd": corrige_qtd(qtd, unit, total), "valor_unitario": unit, "valor_total": total})
        return regs
    # revogacao/devolucao, ou texto fora do padrao: um registro so
    mq = RE_QTD.search(flat)
    qtd = _qtd(mq.group(1))
    pessoa = ""
    mp = RE_CONCEDER.search(flat)
    if mp:
        pessoa = RE_TITULO_PESSOA.sub("", mp.group("pessoa")).strip()
    elif RE_DESIGNOU.search(flat):
        pessoa = RE_DESIGNOU.search(flat).group("p").strip()
    else:
        mp = re.search(r"\b(?:Dra?\.|DRA?\.|Servidor(?:a|\(a\))?|membr[ao])\s+([A-ZÀ-Ú][A-ZÀ-Ú'’\- ]{5,}?)(?=,|\s+[oa]\s+pagamento)", flat)
        if mp:
            pessoa = mp.group(1).strip()
    unit = brl(u.group(1)) if u else None
    total = brl(t.group(1)) if t else (round(unit * qtd, 2) if unit and qtd else None)
    return [{**comum, "pessoa": nome_proprio(pessoa) if len(pessoa) < 80 else "", "qtd": corrige_qtd(qtd, unit, total), "valor_unitario": unit, "valor_total": total}]


RE_LIC_TOPO = r"licita|contrata[cç]ao direta|contrato n|registro de precos|pregao|adjudica|homologa|termo aditivo|concorrencia"
RE_MODALIDADE = [
    (r"aditivo", "Aditivo"), (r"inexigibilidade", "Inexigibilidade"), (r"dispensa", "Dispensa"), (r"preg[aã]o", "Pregão"),
    (r"concorr[eê]ncia", "Concorrência"), (r"registro de pre[cç]os", "Registro de preços"),
    (r"homologa", "Homologação"), (r"adjudica", "Adjudicação"), (r"termo aditivo", "Termo aditivo"), (r"contrato", "Contrato"),
]


def extrai_licitacao(texto, flat):
    topo = sem_acento(texto[:900]).lower()
    if not re.search(RE_LIC_TOPO, topo) or re.search(r"cooperacao tecnica|convenio|estagio|cessao de uso", topo[:400]):
        return None
    modalidade = next((n for r, n in RE_MODALIDADE if re.search(sem_acento(r), topo)), "Licitação")

    def campo(rot, fim):
        m = re.search(rot + r"\s*:?\s*(.+?)\s*(?=" + fim + r")", flat, re.I)
        return m.group(1).strip()[:400] if m else ""

    valor = re.search(r"VALOR(?: TOTAL)?(?: DA CONTRATA[ÇC][ÃA]O| DO CONTRATO| ESTIMADO| GLOBAL)?\s*:?\s*R\$\s*([\d.,]+)", flat, re.I)
    contratado = campo("CONTRATAD[OA]", "VALOR|FUNDAMENTO|VIG[EÊ]NCIA|OBJETO")
    if not contratado:
        m = re.search(r"\bE\s+(?:A\s+)?EMPRESA\s+(.+?)(?:\.\s|\s+O MINIST)", flat[:700])
        contratado = m.group(1).strip() if m else ""
    objeto = campo("OBJETO(?: E FINALIDADE)?", "CONTRATANTE|CONTRATADO|VALOR|FUNDAMENTO|FORNECEDOR")
    if not objeto:
        m = re.search(r"tem por objeto\s+(.+?\.)\s", flat)
        objeto = m.group(1)[:400] if m else ""
    if not valor:
        valor = re.search(r"valor\s+(?:global|total|do aditivo|estimado)[^R]{0,60}R\$\s*([\d.,]+)", flat, re.I)
    return {
        "modalidade": modalidade,
        "pga": (re.search(r"PGA\s*N[ºo°]?\s*:?\s*([\d.\-]+)", flat) or [None, ""])[1],
        "interessado": campo("INTERESSADO", "OBJETO|FUNDAMENTO|CONTRATANTE|CONTRATADO"),
        "objeto": objeto,
        "contratado": contratado,
        "fundamento": campo("FUNDAMENTO(?: DA| DO)?(?: DISPENSA| INEXIGIBILIDADE)?(?: DE LICITA[ÇC][ÃA]O)?", "AUTORIZO|Fortaleza|$"),
        "valor": brl(valor.group(1)) if valor else None,
    }


def classifica(ato):
    """Acrescenta metadados e a lista de abas (`abas`) a que o ato pertence."""
    texto = ato["texto"]
    flat = plano(texto)
    lt = letras(texto)
    titulo, tipo, numero = titulo_e_tipo(texto)
    ato.update(titulo=titulo, tipo=tipo, numero=numero, data_ato=data_do_ato(flat))
    cab = letras(texto[:700])
    abas = []

    if any(tem(lt, n) for n in REGRAS["lara"]["nomes"]):
        abas.append("lara")

    tl = tipo.lower()
    if any(tl.startswith(t) for t in REGRAS["normativos"]["tipos"]) or any(tem(letras(texto[:120]), k) for k in REGRAS["normativos"]["no_titulo"]):
        abas.append("normativos")

    di = extrai_diarias(flat)
    if di:
        ato["diarias"] = di
        abas.append("diarias")

    if tem(lt, "caucaia") and any(re.search(p, flat, re.I) for p in REGRAS["caucaia"]["acao"]):
        abas.append("caucaia")
        ato["regional_caucaia"] = tem(lt, "regional de caucaia")

    if (
        tem(letras(ato.get("grupo", "")), "colegio de procuradores")
        or any(tem(letras(texto[:120]), k) for k in REGRAS["colegio"]["no_titulo"])
        or tl.endswith("/cpj")
        or tl.endswith(" cpj")
    ):
        abas.append("colegio")

    topo = sem_acento(texto[:900])
    if tl.startswith("edital") and re.search(REGRAS["editais"]["assunto"], topo, re.I) and not re.search(REGRAS["editais"]["excluir"], topo, re.I):
        abas.append("editais")
        ato["edital_aberto"] = bool(re.search(REGRAS["editais"]["abertura"], sem_acento(flat[:1500]), re.I))
        ato["edital_tipo"] = "Remoção" if re.search("remocao", topo, re.I) else "Promoção"

    if tl.startswith(("extrato", "aviso", "homologa", "resultado", "ata", "reaviso", "tomada", "pregao", "preg")):
        lic = extrai_licitacao(texto, flat)
        if lic:
            ato["licitacao"] = lic
            abas.append("licitacoes")

    ato["abas"] = abas
    return ato
