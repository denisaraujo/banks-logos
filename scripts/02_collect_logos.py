#!/usr/bin/env python3
"""Coleta os logos por ISPB e grava em logos/svg/{ispb}.svg (ou logos/png/{ispb}.png).

Ordem de prioridade por participante:
 1. openfinance : Open Finance Brasil (CustomerFriendlyLogoUri), baixado hoje, SVG publicado pela própria instituição
 2. rzmt        : repositório rzmt/logos-bancos-br (apenas logos próprios, não os herdados por marca)
 3. manual      : data/manual_logos.json  -> {ispb: {"file": caminho local ou URL, "nota": ...}}
 4. marca       : herança de marca (cooperativas do mesmo sistema / mesmo conglomerado) a partir de um ISPB âncora
 5. site        : melhor candidato coletado no site oficial (data/candidatos_sites.json), marcado para revisão
Grava data/logos.json com a proveniência de cada arquivo.
"""
import hashlib, json, re, shutil, subprocess, sys
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
DATA, BCB = ROOT / "data", ROOT / "data" / "bcb"
SVG_DIR, PNG_DIR = ROOT / "logos" / "svg", ROOT / "logos" / "png"
CACHE = Path("/tmp/claude-0/s/631731976289/scratchpad/logo-cache"); CACHE.mkdir(parents=True, exist_ok=True)
RZMT = Path("/tmp/claude-0/s/631731976289/scratchpad/clones/logos-bancos-br")


import re, unicodedata
_STOP = set("banco bco ltda ltda. s.a s.a. s/a sa ip scd scfi sep dtvm ctvm cctvm scmepp ape pagamento pagamentos instituicao instituição coop cooperativa credito crédito financeira sociedade direto brasil brasileira digital bank cc ccla ccm cecm coopcentral central servicos serviços financeiros solucoes soluções em de do da dos das e - .".split())
_TERCEIROS = re.compile(r"\b(elo|visa|mastercard|master|amex|hipercard|diners|shopify|whatsapp|instagram|facebook|linkedin|youtube|twitter|tiktok|telegram|adidas|nike|apple|appstore|app-store|googleplay|google|microsoft|aws|amazon|bitcoin|btc|ethereum|eth|usdt|tether|solana|cardano|ada|doge|kpmg|pwc|deloitte|ey|pci|ssl|reclame|selo|parceir|partner|cliente|client|flag|bandeira|avatar|user|badge|netflix|spotify|uber|ifood|nubank|itau|bradesco|santander|caixa|sicoob|sicredi|b3|cvm|bacen|bcb|anbima|febraban|abecs|abipag|abfintechs|open-?finance|pix|info|share|menu|search|close|arrow|phone|mail|email|chat|social|play|pause|check|star|heart|cart|lock|calendar|clock|download|upload|globe|map|pin|location|hamburger|burger|seta|lupa|fechar|telefone|whats|zap)\b", re.I)
def _norm(t): return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
def brand_tokens(p):
    toks = set()
    for src in (p.get("marca") or "", p.get("nomeReduzido") or ""):
        for w in re.split(r"[^a-z0-9]+", _norm(src)):
            if len(w) >= 4 and w not in _STOP: toks.add(w)
    return toks
def rescore(p, c):
    """Ajusta a pontuação do candidato: bônus se o nome da marca aparece na URL/contexto; penalidade para marcas de terceiros."""
    from urllib.parse import urlparse
    u = c.get("url") or ""
    path = urlparse(u).path + " " + (urlparse(u).fragment or "") if u.startswith("http") else u[:80]
    text = _norm(path + " " + (c.get("ctx") or ""))
    toks = brand_tokens(p)
    hit = any(t in text for t in toks)
    score = c["score"] + (40 if hit else 0)
    if _TERCEIROS.search(text) and not hit: score -= 60
    if c["tipo"] in ("og:image", "pw-og:image"): score -= 10
    return score

def sha(b): return hashlib.sha256(b).hexdigest()

def is_svg(b):
    head = b[:600].lstrip().lower()
    return head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in b[:3000].lower()) or head.startswith(b"<!doctype svg")

def is_png(b): return b[:8] == b"\x89PNG\r\n\x1a\n"

def fetch(url):
    key = CACHE / (hashlib.md5(url.encode()).hexdigest())
    if key.exists():
        return key.read_bytes()
    r = subprocess.run(["curl", "-sSL", "--max-time", "40", "-A", "Mozilla/5.0 (X11; Linux x86_64) banks-logos/1.0", url],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    key.write_bytes(r.stdout)
    return r.stdout

def aplicar_manual(ispb, m, logos, fetch, write_logo):
    src = m["file"]
    if not src.startswith("http") and not src.startswith("/"): src = str(ROOT / src)
    b = fetch(src) if src.startswith("http") else Path(src).read_bytes()
    if not b: print("manual falhou", ispb, src); return False
    kind = "svg" if is_svg(b) else "png" if is_png(b) else None
    if not kind: print("manual formato desconhecido", ispb, src); return False
    write_logo(ispb, b, kind)
    logos[ispb] = {"svg": f"logos/svg/{ispb}.svg" if kind == "svg" else None, "png": f"logos/png/{ispb}.png" if kind == "png" else None,
                   "fonte": {"tipo": "manual", "uri": m["file"], "sha256": sha(b), "nota": m.get("nota")}}
    return True

def write_logo(ispb, data, kind):
    (SVG_DIR if kind == "svg" else PNG_DIR).joinpath(f"{ispb}.{kind}").write_bytes(data)

def main():
    parts = json.load(open(DATA / "participantes.json"))
    by_ispb = {p["ispb"]: p for p in parts}
    manual = json.load(open(DATA / "manual_logos.json")) if (DATA / "manual_logos.json").exists() else {}
    for d in (SVG_DIR, PNG_DIR):
        for f in d.glob("*"): f.unlink()
    logos = {}

    # 0. manuais forçados (ex.: logo oficial fornecido pela própria instituição)
    for ispb, m in manual.items():
        if m.get("forcar") and ispb in by_ispb: aplicar_manual(ispb, m, logos, fetch, write_logo)
    print("manual forçado:", len(logos))

    # 1. Open Finance
    of = json.load(open(BCB / "openfinance-participants-20261214.json"))
    of_uris = defaultdict(list)
    for org in of:
        rid = (org.get("RegistrationId") or (org.get("RegistrationNumber") or "")[:8]).zfill(8)
        for a in org.get("AuthorisationServers") or []:
            u = a.get("CustomerFriendlyLogoUri")
            if u and u not in of_uris[rid]:
                of_uris[rid].append(u)
    for ispb in by_ispb:
        if ispb in logos: continue
        for u in of_uris.get(ispb, []):
            b = fetch(u)
            if b and is_svg(b):
                write_logo(ispb, b, "svg")
                logos[ispb] = {"svg": f"logos/svg/{ispb}.svg", "png": None, "fonte": {"tipo": "openfinance", "uri": u, "sha256": sha(b)}}
                break
            if b and is_png(b):
                write_logo(ispb, b, "png")
                logos[ispb] = {"svg": None, "png": f"logos/png/{ispb}.png", "fonte": {"tipo": "openfinance", "uri": u, "sha256": sha(b)}}
                break
    print("openfinance:", len(logos))

    # 2. rzmt (apenas logos próprios)
    rz = {}
    for f, k in (("bancos.json", "banks"), ("instituicoes-pix.json", "institutions")):
        for it in json.load(open(RZMT / "data" / f))[k]:
            rz[it["ispb"]] = it
    n = 0
    for ispb, p in by_ispb.items():
        if ispb in logos: continue
        it = rz.get(ispb)
        lg = (it or {}).get("logo")
        if not lg or lg["source"]["type"] == "brand": continue
        src = lg["source"]
        if lg.get("svg"):
            b = (RZMT / lg["svg"]).read_bytes(); write_logo(ispb, b, "svg")
            logos[ispb] = {"svg": f"logos/svg/{ispb}.svg", "png": None, "fonte": {"tipo": "rzmt/" + src["type"], "uri": src.get("uri"), "sha256": sha(b)}}
        elif lg.get("png"):
            b = (RZMT / lg["png"]).read_bytes(); write_logo(ispb, b, "png")
            logos[ispb] = {"svg": None, "png": f"logos/png/{ispb}.png", "fonte": {"tipo": "rzmt/" + src["type"], "uri": src.get("uri"), "sha256": sha(b)}}
        n += 1
    print("rzmt próprios:", n)

    # 3. manual (entradas com "forcar": true já foram aplicadas antes do Open Finance)
    n = 0
    for ispb, m in manual.items():
        if ispb not in by_ispb or ispb in logos: continue
        if aplicar_manual(ispb, m, logos, fetch, write_logo): n += 1
    print("manual:", n)

    # 4. herança de marca
    anchors = json.load(open(DATA / "brand_anchors.json")) if (DATA / "brand_anchors.json").exists() else {}
    brand_owner = {}
    for ispb, p in by_ispb.items():
        if ispb in logos and p["marca"] not in brand_owner:
            brand_owner[p["marca"]] = ispb
    brand_owner.update({k: v for k, v in anchors.items() if v in logos})
    n = 0
    for ispb, p in by_ispb.items():
        if ispb in logos: continue
        key = p["sistemaCooperativo"] or p["marca"]
        owner = brand_owner.get(key)
        if not owner: continue
        o = logos[owner]
        kind = "svg" if o["svg"] else "png"
        shutil.copyfile(ROOT / o[kind], (SVG_DIR if kind == "svg" else PNG_DIR) / f"{ispb}.{kind}")
        logos[ispb] = {"svg": f"logos/svg/{ispb}.svg" if kind == "svg" else None, "png": f"logos/png/{ispb}.png" if kind == "png" else None,
                       "fonte": {"tipo": "marca", "marca": key, "herdadoDe": owner, "sha256": o["fonte"]["sha256"]}}
        n += 1
    print("herança de marca:", n)


    # 5. candidatos coletados nos sites oficiais (03_scrape_sites.py); escolha automática do melhor
    cands = json.load(open(DATA / "candidatos_sites.json")) if (DATA / "candidatos_sites.json").exists() else {}
    overrides = json.load(open(DATA / "site_overrides.json")) if (DATA / "site_overrides.json").exists() else {}
    validacao = json.load(open(DATA / "candidatos_validacao.json")) if (DATA / "candidatos_validacao.json").exists() else {}
    n = 0
    for ispb, lst in cands.items():
        if ispb not in by_ispb or ispb in logos or not lst: continue
        if ispb in overrides:
            if overrides[ispb] is None: continue
            lst = [c for c in lst if c["sha256"].startswith(overrides[ispb])] or lst
        val = validacao
        lst = sorted(lst, key=lambda c: -rescore(by_ispb[ispb], c))
        oks = [c for c in lst if val.get(c["sha256"], {}).get("ok")]
        brancos = [c for c in lst if val.get(c["sha256"], {}).get("motivo") == "branco"]
        pool = oks or brancos
        if not pool: continue
        best = max(pool, key=lambda c: rescore(by_ispb[ispb], c) + (15 if c["formato"] == "svg" else 0))
        fundo_escuro = not oks
        b = Path(best["arquivo"]).read_bytes()
        if best["formato"] == "svg":
            write_logo(ispb, b, "svg"); kind = "svg"
        else:
            from PIL import Image; import io
            im = Image.open(io.BytesIO(b)).convert("RGBA")
            if max(im.size) > 512: im.thumbnail((512, 512))
            buf = io.BytesIO(); im.save(buf, "PNG"); write_logo(ispb, buf.getvalue(), "png"); kind = "png"
        logos[ispb] = {"svg": f"logos/svg/{ispb}.svg" if kind == "svg" else None, "png": f"logos/png/{ispb}.png" if kind == "png" else None,
                       "fonte": {"tipo": "site/" + best["tipo"], "uri": best["url"], "sha256": best["sha256"], "revisar": True,
                                 **({"fundoEscuro": True} if fundo_escuro else {})}}
        n += 1
    print("sites oficiais:", n)

    (DATA / "logos.json").write_text(json.dumps(dict(sorted(logos.items())), ensure_ascii=False, indent=1), encoding="utf-8")
    missing = [p for p in parts if p["ispb"] not in logos]
    (DATA / "sem_logo.json").write_text(json.dumps(missing, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"TOTAL com logo: {len(logos)}/{len(parts)}  svg={sum(1 for l in logos.values() if l['svg'])} png={sum(1 for l in logos.values() if l['png'])}  sem logo: {len(missing)}")

if __name__ == "__main__":
    main()
