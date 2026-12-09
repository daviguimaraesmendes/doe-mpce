"""Baixa as edicoes do DOE-MPCE, extrai e classifica os atos, grava so o que interessa."""
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from classifica import classifica  # noqa: E402
from extrai import segmenta, texto_colunas  # noqa: E402

BASE = "https://consultaexternadoe.mpce.mp.br"
RAIZ = Path(__file__).parent.parent
ATOS = RAIZ / "data" / "atos"
CACHE = RAIZ / ".cache"
ESTADO = RAIZ / "data" / "estado.json"
UA = "Mozilla/5.0 (compatible; doe-mpce-monitor/1.0)"
MAX_TEXTO = 9000


def get(url, tentativas=4):
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == tentativas - 1:
                raise
            print(f"  falha ({e}); tentando de novo", file=sys.stderr)
            time.sleep(5 * (i + 1))


def edicoes_do_dia(d):
    return json.loads(get(f"{BASE}/edicoes?data={d.isoformat()}"))


def processa(d, ed):
    pdf = CACHE / f"{d.isoformat()}-{ed['edicao']}.pdf"
    if not pdf.exists():
        CACHE.mkdir(exist_ok=True)
        q = urllib.parse.urlencode({"data": d.isoformat(), "edicao": ed["id"]})
        pdf.write_bytes(get(f"{BASE}/download?{q}"))
    atos = [classifica(a) for a in segmenta(texto_colunas(pdf))]
    uteis = []
    for a in atos:
        if a["abas"]:
            a["texto"] = a["texto"][:MAX_TEXTO]
            a.update(data=d.isoformat(), edicao=ed["edicao"], edicao_id=ed["id"])
            uteis.append(a)
    ATOS.mkdir(parents=True, exist_ok=True)
    (ATOS / f"{d.isoformat()}-{ed['edicao']}.json").write_text(json.dumps(uteis, ensure_ascii=False, indent=1))
    return len(atos), len(uteis)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", help="AAAA-MM-DD (padrao: 7 dias atras)")
    ap.add_argument("--ate", help="AAAA-MM-DD (padrao: hoje)")
    ap.add_argument("--refazer", action="store_true", help="reprocessa edicoes ja registradas")
    ap.add_argument("--manter-pdf", action="store_true")
    a = ap.parse_args()
    fim = date.fromisoformat(a.ate) if a.ate else date.today()
    ini = date.fromisoformat(a.desde) if a.desde else fim - timedelta(days=7)
    estado = json.loads(ESTADO.read_text()) if ESTADO.exists() else {"edicoes": {}}
    d = ini
    while d <= fim:
        try:
            eds = edicoes_do_dia(d)
        except Exception as e:  # noqa: BLE001
            print(f"{d}: erro ao listar edicoes ({e})", file=sys.stderr)
            eds = []
        for ed in eds:
            k = str(ed["id"])
            if k in estado["edicoes"] and not a.refazer:
                continue
            try:
                total, uteis = processa(d, ed)
            except Exception as e:  # noqa: BLE001
                print(f"{d} ed {ed['edicao']}: erro ({e})", file=sys.stderr)
                continue
            estado["edicoes"][k] = {"data": d.isoformat(), "edicao": ed["edicao"], "atos": total, "uteis": uteis}
            print(f"{d} ed {ed['edicao']}: {total} atos, {uteis} relevantes")
            ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=1, sort_keys=True))
            if not a.manter_pdf:
                (CACHE / f"{d.isoformat()}-{ed['edicao']}.pdf").unlink(missing_ok=True)
            time.sleep(1)
        d += timedelta(days=1)
        time.sleep(0.3)


if __name__ == "__main__":
    main()
