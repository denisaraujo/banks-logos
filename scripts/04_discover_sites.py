#!/usr/bin/env python3
"""Descobre o site oficial dos participantes sem logo e sem site cadastrado no BCB, via busca web (DuckDuckGo HTML).
Grava data/sites_descobertos.json {ispb: {"url":..., "query":..., "metodo": "ddg"|"manual"}}. Resultados manuais em
data/sites_manuais.json têm prioridade. Marcado para revisão humana: a busca pode acertar o site errado."""
import json, re, subprocess, time, html, sys
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote
ROOT = Path(__file__).resolve().parents[1]; DATA = ROOT / "data"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
BLOCK = re.compile(r"gov\.br|linkedin|facebook|instagram|youtube|twitter|x\.com|reclameaqui|cnpj|consultacnpj|econodata|casadosdados|jusbrasil|escavador|glassdoor|wikipedia|serasa|boavista|bcb|b3\.com|empresaqui|guiamais|apontador|telelistas|cadastroempresa|informecadastral|solutudo|infojobs|indeed|gupy|vagas|crunchbase|bloomberg|google|apple\.com|play\.google|trustpilot|dnb\.com|zoominfo|rocketreach|pipedrive|olx|mercadolivre|amazon|cnpja|situacao-cadastral|receita|portaldatransparencia|diariooficial|jornal|noticia|g1\.|uol\.|folha|estadao|valor|infomoney|exame|startupi|fintechs|finsiders|neofeed|brazil ?journal|medium\.com|github|pix\.com|open ?finance", re.I)

def ddg(q):
    url = "https://html.duckduckgo.com/html/?q=" + subprocess.run(["python3","-I","-c","import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1]))", q], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["curl", "-sL", "--max-time", "30", "-A", UA, url], capture_output=True)
    out = []
    for m in re.finditer(r'class="result__a"[^>]*href="([^"]+)"', r.stdout.decode(errors="ignore")):
        href = html.unescape(m.group(1))
        if "uddg=" in href: href = unquote(parse_qs(urlparse(href).query).get("uddg", [href])[0])
        out.append(href)
    return out

def clean_name(n):
    n = re.sub(r"\b(INSTITUI[CÇ][AÃ]O DE PAGAMENTOS?|SOCIEDADE DE CR[EÉ]DITO DIRETO|LTDA\.?|S\.?A\.?|S/A\.?|IP|SCD|SCFI|SERVI[CÇ]OS FINANCEIROS|SOLU[CÇ][OÕ]ES (EM|DE) PAGAMENTOS?|REPRESENTA[CÇ][AÃ]O COMERCIAL|E INTERMEDIA[CÇ][AÃ]O DE PAGAMENTO|E SECURITIZADORA DE CR[EÉ]DITOS|CR[EÉ]DITO, FINANCIAMENTO E INVESTIMENTO|EM LIQUIDA[CÇ][AÃ]O EXTRAJUDICIAL|SOCIEDADE DE CR[EÉ]DITO AO MICROEMPREENDEDOR E [AÀ] EMPRESA DE PEQUENO PORTE|COOPERATIVA DE CR[EÉ]DITO( E INVESTIMENTO| M[UÚ]TUO)?( DE LIVRE ADMISS[AÃ]O)?|DO ESTADO D[OE]|-)\b", " ", n, flags=re.I)
    return re.sub(r"\s+", " ", n).strip()

def main():
    missing = json.load(open(DATA / "sem_logo.json"))
    manual = json.load(open(DATA / "sites_manuais.json")) if (DATA / "sites_manuais.json").exists() else {}
    prev = json.load(open(DATA / "sites_descobertos.json")) if (DATA / "sites_descobertos.json").exists() else {}
    out = dict(prev)
    for p in missing:
        if p["site"] or any(p["dominios"]): continue
        ispb = p["ispb"]
        if ispb in manual: out[ispb] = {"url": manual[ispb], "metodo": "manual"}; continue
        if ispb in out and out[ispb].get("url"): continue
        q = clean_name(p["nome"]) + " site oficial"
        res = [u for u in ddg(q) if not BLOCK.search(u)]
        out[ispb] = {"url": res[0] if res else None, "query": q, "metodo": "ddg", "alternativas": res[1:4]}
        print(ispb, "|", q, "->", out[ispb]["url"]); sys.stdout.flush()
        time.sleep(1.5)
    (DATA / "sites_descobertos.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("descobertos:", sum(1 for v in out.values() if v.get("url")), "/", len(out))

if __name__ == "__main__": main()
