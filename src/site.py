"""Agrega data/atos/*.json em docs/dados.js (consumido pelo docs/index.html)."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).parent.parent
ABAS = ["lara", "normativos", "diarias", "diarias_pgj", "diarias_esporte", "caucaia", "revogacoes", "designacoes", "colegio", "editais", "licitacoes"]
SO_DIARIAS = {"diarias", "diarias_pgj", "diarias_esporte"}


def main():
    atos, abas = {}, {a: [] for a in ABAS}
    for f in sorted((RAIZ / "data" / "atos").glob("*.json")):
        for a in json.loads(f.read_text()):
            k = f"{a['edicao_id']}-{a['ato_id']}"
            if k in atos:
                continue
            atos[k] = a
            for ab in a["abas"]:
                if ab in abas:
                    abas[ab].append(k)
    # atos so de diarias (a maioria) vao com texto resumido; o completo carrega sob demanda (docs/textos/<edicao>.js)
    textos = {}
    for k, a in atos.items():
        if a["abas"] and set(a["abas"]) <= SO_DIARIAS and len(a["texto"]) > 450:
            textos.setdefault(a["edicao_id"], {})[a["ato_id"]] = a["texto"]
            a["texto_completo"] = a["texto"]
    pasta = RAIZ / "docs" / "textos"
    pasta.mkdir(exist_ok=True)
    for f in pasta.glob("*.js"):
        f.unlink()
    for ed, tx in textos.items():
        (pasta / f"{ed}.js").write_text("window.TXT=Object.assign(window.TXT||{}," + json.dumps(tx, ensure_ascii=False, separators=(",", ":")) + ");\n")
    for a in atos.values():
        if a.pop("texto_completo", None):
            a["texto"] = a["texto"][:450].rsplit(" ", 1)[0] + " …"
            a["truncado"] = True
    for ab in ABAS:
        abas[ab].sort(key=lambda k: (atos[k]["data"], atos[k]["ato_id"]), reverse=True)
    est = json.loads((RAIZ / "data" / "estado.json").read_text()) if (RAIZ / "data" / "estado.json").exists() else {"edicoes": {}}
    datas = sorted(e["data"] for e in est["edicoes"].values())
    fortaleza = timezone(timedelta(hours=-3))
    dados = {
        "gerado_em": datetime.now(fortaleza).strftime("%d/%m/%Y %H:%M"),
        "edicoes": {"total": len(datas), "primeira": datas[0] if datas else "", "ultima": datas[-1] if datas else ""},
        "atos": atos,
        "abas": abas,
    }
    (RAIZ / "docs" / "dados.js").write_text("window.DADOS=" + json.dumps(dados, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print({ab: len(v) for ab, v in abas.items()}, "atos unicos:", len(atos))


if __name__ == "__main__":
    main()
