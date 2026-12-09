"""Extrai texto do PDF do DOE-MPCE (duas colunas por pagina) e segmenta em atos."""
import re
import pymupdf

TOPO, BASE = 45, 744  # corta cabecalho e rodape de cada pagina
RE_CAB = re.compile(r"^.{0,40}(?:feira|sábado|domingo|\d{4}| de)\s+Ministério Público do Estado do Ceará\s*$", re.M)
RE_INI = re.compile(r"Inicio do ato:\s*(\d+)")
RE_FIM = re.compile(r"Final do ato:\s*(\d+)")
RE_GRUPO = re.compile(r"^(ATOS? (?:DA|DO|DAS|DOS)\b.+|ESCOLA SUPERIOR DO MINIST.+)$")


def texto_colunas(pdf_path):
    """Texto na ordem de leitura: coluna esquerda e depois direita, pagina a pagina."""
    partes = []
    with pymupdf.open(pdf_path) as doc:
        for pag in doc:
            w = pag.rect.width
            for x0, x1 in ((0, w / 2), (w / 2, w)):
                t = pag.get_text("text", clip=pymupdf.Rect(x0, TOPO, x1, BASE), sort=True)
                partes.append(t)
    texto = "\n".join(partes)
    # cabecalho corrente que vaza em algumas paginas ("... 07 de dezembro de   Ministerio Publico do Estado do Ceara")
    return RE_CAB.sub("", texto)


def segmenta(texto):
    """Devolve lista de dicts {ato_id, grupo, texto}. Grupo = ultimo cabecalho 'ATOS DA/DO ...'."""
    linhas = [l.strip() for l in texto.splitlines()]
    atos, grupo, grupo_ato, atual, buf = [], "", "", None, []
    for l in linhas:
        if not l:
            continue
        m = RE_INI.search(l)
        if m:
            if atual is not None:  # ato anterior sem marcador de fim: fecha
                atos.append({"ato_id": atual, "grupo": grupo_ato, "texto": "\n".join(buf)})
            atual, buf, grupo_ato = m.group(1), [], grupo
            continue
        if RE_FIM.search(l):
            if atual is not None:
                atos.append({"ato_id": atual, "grupo": grupo_ato, "texto": "\n".join(buf)})
            atual, buf = None, []
            continue
        if atual is None:
            # cabecalho de grupo pode quebrar em 2 linhas
            if RE_GRUPO.match(l):
                grupo = l
            elif grupo and l.isupper() and len(l) < 40 and grupo.rstrip().endswith(("DE", "DA", "DO")):
                grupo = grupo + " " + l
            continue
        buf.append(l)
    if atual is not None and buf:  # ultimo ato da edicao sem marcador de fim
        atos.append({"ato_id": atual, "grupo": grupo_ato, "texto": "\n".join(buf)})
    return atos
