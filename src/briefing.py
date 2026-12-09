"""Briefing diario por e-mail com as novidades das edicoes ainda nao reportadas."""
import json
import os
import smtplib
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from html import escape
from pathlib import Path

RAIZ = Path(__file__).parent.parent
ESTADO = RAIZ / "data" / "estado.json"
MARCA = RAIZ / "data" / "briefing.json"
SITE = os.environ.get("SITE_URL", "")
BASE = "https://consultaexternadoe.mpce.mp.br"


def brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") if v is not None else ""


def fmt(d):
    return "/".join(reversed(d.split("-")))


def carrega_novos():
    est = json.loads(ESTADO.read_text())["edicoes"]
    ja = set(json.loads(MARCA.read_text())["enviadas"]) if MARCA.exists() else set()
    novos = {k: v for k, v in est.items() if k not in ja}
    atos = []
    for k, v in novos.items():
        f = RAIZ / "data" / "atos" / f"{v['data']}-{v['edicao']}.json"
        if f.exists():
            atos += json.loads(f.read_text())
    return novos, atos


def monta(novos, atos):
    por = {ab: [a for a in atos if ab in a["abas"]] for ab in ("lara", "normativos", "diarias", "diarias_pgj", "diarias_esporte", "caucaia", "revogacoes", "designacoes", "colegio", "editais", "licitacoes")}
    datas = sorted(v["data"] for v in novos.values())
    periodo = fmt(datas[0]) if datas[0] == datas[-1] else f"{fmt(datas[0])} a {fmt(datas[-1])}"
    L, H = [], []

    def sec(titulo, linhas):
        if not linhas:
            return
        L.append(f"\n{titulo}")
        H.append(f"<h3 style='margin:18px 0 6px;color:#063226;font-size:15px'>{escape(titulo)}</h3><ul style='margin:0;padding-left:18px'>")
        for txt, url in linhas:
            L.append(f"- {txt}" + (f" ({url})" if url else ""))
            li = escape(txt)
            H.append(f"<li style='margin:4px 0'>{li}" + (f" <a style='color:#83503f' href='{url}'>PDF</a>" if url else "") + "</li>")
        H.append("</ul>")

    def pdf(a):
        return f"{BASE}/download?data={a['data']}&edicao={a['edicao_id']}"

    sec("Lara Dourado Mapurunga", [(f"{a['titulo']} ({fmt(a['data'])})", pdf(a)) for a in por["lara"]])
    sec("Atos normativos", [(f"{a['titulo']} – {a['grupo'].replace('ATOS DO ','').replace('ATOS DA ','').title()}", pdf(a)) for a in por["normativos"]])
    ab = [a for a in por["editais"] if a.get("edital_aberto")]
    sec("Editais de remoção e promoção", [(f"{a['edital_tipo']}: {a['titulo']}" + (" (aberto)" if a.get("edital_aberto") else ""), pdf(a)) for a in por["editais"]])
    sec("Colégio de Procuradores", [(a["titulo"], pdf(a)) for a in por["colegio"]])
    sec("Respondências – Caucaia", [(a["titulo"], pdf(a)) for a in por["caucaia"]][:15])
    sec("Designações para grupos e órgãos", [(f"{a['designacao']['pessoas'][:90]} – {a['designacao']['destino'][:120]} ({a['titulo']})", pdf(a)) for a in por["designacoes"]][:20])
    sec("Revogações – Secretaria-Geral", [(f"{a['titulo']}: {a['revogacao_tipo'].lower()}" + (f" a Portaria nº {a['revogada'].rstrip('/')}" if a.get("revogada") else ""), pdf(a)) for a in por["revogacoes"]][:20])
    def lin_diaria(a, d):
        return (f"{d['pessoa'] or '(não identificado)'}: {d['qtd']} diária(s), {d['destino']}" + (f" – {d['evento'][:80]}" if d.get("evento") else "")
                + (" [revogação]" if d["revogacao"] else "") + f" (Portaria nº {a['numero']})", pdf(a))
    sec("Diárias do PGJ", [lin_diaria(a, d) for a in por["diarias_pgj"] for d in a["diarias"] if d.get("pgj")])
    sec("Diárias – eventos esportivos", [lin_diaria(a, d) for a in por["diarias_esporte"] for d in a["diarias"]])
    lic = sorted(por["licitacoes"], key=lambda a: -(a["licitacao"].get("valor") or 0))
    sec(f"Licitações e contratações ({len(lic)}; total {brl(sum(a['licitacao'].get('valor') or 0 for a in lic))})",
        [(f"{a['licitacao']['modalidade']}: {a['licitacao']['contratado'][:70] or a['titulo']} – {brl(a['licitacao'].get('valor'))}", pdf(a)) for a in lic[:8]])
    reg = [(a, d) for a in por["diarias"] for d in a["diarias"] if not d["revogacao"] and d.get("na_aba", True)]
    if reg:
        dest = Counter(d["destino"] for a, d in reg if d["destino"]).most_common(3)
        sec("Diárias (membros)", [(f"{len(reg)} concessões, {sum(d['qtd'] for a, d in reg):g} diárias, {len({d['pessoa'] for a, d in reg})} pessoas. Destinos mais frequentes: " + "; ".join(f"{k} ({v})" for k, v in dest), "")])

    resumo = ", ".join(f"{n} {t}" for n, t in (
        (len(por['lara']), "ato(s) com Lara"), (len(por['normativos']), "normativo(s)"), (len(ab), "edital(is) aberto(s)"),
        (len(por['colegio']), "do Colégio"), (len(por['caucaia']), "de Caucaia"), (len(por['designacoes']), "designação(ões) p/ grupos"),
        (len(por['revogacoes']), "revogação(ões)"), (len(por['diarias_pgj']), "diária(s) do PGJ"), (len(por['diarias_esporte']), "diária(s) esportiva(s)"), (len(lic), "licitação(ões)")) if n) or "sem novidades nas abas monitoradas"
    assunto = f"DOE-MPCE {periodo}: {resumo}"
    rodape = f"\n\nSite completo: {SITE}" if SITE else ""
    texto = f"Briefing do Diário Oficial do MPCE – {periodo}\n{len(novos)} edição(ões) nova(s), {len(atos)} atos classificados.{''.join(l + chr(10) for l in L)}{rodape}\n"
    html = f"<div style='font:14px/1.5 Arial,sans-serif;color:#22271f;max-width:640px'><h2 style='color:#063226;margin:0'>Diário Oficial do MPCE</h2><p style='color:#55605a;margin:2px 0 0'>{periodo} · {len(novos)} edição(ões) nova(s)</p>{''.join(H) or '<p>Sem novidades nas abas monitoradas.</p>'}" + (f"<p style='margin-top:20px'><a style='color:#83503f' href='{SITE}'>Abrir o site completo</a></p>" if SITE else "") + "</div>"
    return assunto, texto, html


def main():
    if not ESTADO.exists():
        return
    if "--marcar" in sys.argv:  # carga historica: marca tudo como ja reportado, sem enviar
        est = json.loads(ESTADO.read_text())["edicoes"]
        MARCA.write_text(json.dumps({"enviadas": sorted(est)}, indent=1))
        print(f"{len(est)} edições marcadas como já reportadas.")
        return
    novos, atos = carrega_novos()
    teste = "--teste" in sys.argv or "--teste-destinatario" in sys.argv
    if teste:  # so a edicao mais recente, sem marcar; --teste envia so ao remetente, --teste-destinatario ao BRIEFING_TO
        ultima = max(novos or json.loads(ESTADO.read_text())["edicoes"], key=lambda k: int(k))
        e = json.loads(ESTADO.read_text())["edicoes"][ultima]
        novos = {ultima: e}
        f = RAIZ / "data" / "atos" / f"{e['data']}-{e['edicao']}.json"
        atos = json.loads(f.read_text()) if f.exists() else []
    if not novos:
        print("Nenhuma edição nova para reportar.")
        return
    assunto, texto, html = monta(novos, atos)
    if teste:
        assunto = "[TESTE] " + assunto
    user, senha = os.environ.get("SMTP_USER"), os.environ.get("SMTP_PASS")
    if "--simular" in sys.argv or not (user and senha):
        print(("[simulação] " if "--simular" in sys.argv else "[sem SMTP_USER/SMTP_PASS: não enviado] ") + assunto + "\n" + texto)
        return
    m = EmailMessage()
    dest = os.environ.get("BRIEFING_TO") or user  # secret vazio tambem cai no remetente
    if "--teste" in sys.argv:
        dest = user
    m["Subject"], m["From"], m["To"] = assunto, f"Monitor DOE-MPCE <{user}>", dest
    m.set_content(texto)
    m.add_alternative(html, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as s:
        s.login(user, senha)
        s.send_message(m)
    if teste:
        print("Briefing de TESTE enviado:", assunto, "| destinatários:", len(dest.split(",")))
        return
    ja = set(json.loads(MARCA.read_text())["enviadas"]) if MARCA.exists() else set()
    MARCA.write_text(json.dumps({"enviadas": sorted(ja | set(novos))}, indent=1))
    print("Briefing enviado:", assunto)


if __name__ == "__main__":
    main()
