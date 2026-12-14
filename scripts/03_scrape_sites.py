#!/usr/bin/env python3
"""Para participantes ainda sem logo, visita o site oficial (Olinda: SITIO_NA_INTERNET / DominiosVerificados)
e coleta candidatos a logo: <img> SVG/PNG com 'logo' no src/alt/class, <svg> inline no header, apple-touch-icon,
og:image, favicon. Salva candidatos em cache e escreve data/candidatos_sites.json (ispb -> lista ordenada).
Não grava nada em logos/: a escolha é feita pelo 02_collect_logos.py via data/manual_logos.json ou
pelo 04_apply_site_candidates.py.
"""
import json, re, hashlib, subprocess, sys, concurrent.futures as cf
from pathlib import Path
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CACHE = Path("/tmp/claude-0/s/631731976289/scratchpad/site-cache"); CACHE.mkdir(parents=True, exist_ok=True)
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

def curl(url, timeout=25):
    key = CACHE / hashlib.md5(url.encode()).hexdigest()
    if key.exists(): return key.read_bytes(), (key.with_suffix(".url").read_text() if key.with_suffix(".url").exists() else url)
    r = subprocess.run(["curl", "-sL", "--max-time", str(timeout), "--compressed", "-A", UA, "-w", "\n%{url_effective}", url], capture_output=True)
    if r.returncode != 0 or not r.stdout: return None, url
    body, _, final = r.stdout.rpartition(b"\n")
    key.write_bytes(body); key.with_suffix(".url").write_text(final.decode(errors="ignore"))
    return body, final.decode(errors="ignore")

def is_svg(b): h=b[:800].lstrip().lower(); return h.startswith(b"<svg") or (h.startswith(b"<?xml") and b"<svg" in b[:4000].lower())
def is_png(b): return b[:8] == b"\x89PNG\r\n\x1a\n"
def is_img(b): return is_svg(b) or is_png(b) or b[:3] == b"\xff\xd8\xff" or b[:4] == b"RIFF" or b[:4] == b"GIF8"

def site_urls(p):
    urls = []
    s = (p.get("site") or "").strip().replace("\\", "/")
    if s:
        if not s.startswith("http"): s = "https://" + s
        urls.append(s)
    for d in p.get("dominios") or []:
        if d: urls.append("https://" + d.lstrip("/"))
    seen, out = set(), []
    for u in urls:
        if u not in seen: seen.add(u); out.append(u)
    return out

LOGO_RX = re.compile(r"logo|marca|brand", re.I)
_CAMEL = ["viewBox", "preserveAspectRatio", "gradientUnits", "gradientTransform", "patternUnits", "patternTransform", "patternContentUnits",
          "clipPathUnits", "maskUnits", "maskContentUnits", "markerWidth", "markerHeight", "markerUnits", "refX", "refY", "spreadMethod",
          "stdDeviation", "baseFrequency", "numOctaves", "surfaceScale", "specularConstant", "specularExponent", "diffuseConstant",
          "kernelMatrix", "kernelUnitLength", "primitiveUnits", "filterUnits", "xlink:href", "textLength", "lengthAdjust", "startOffset",
          "linearGradient", "radialGradient", "clipPath", "textPath", "foreignObject", "feGaussianBlur", "feColorMatrix", "feOffset",
          "feBlend", "feComposite", "feFlood", "feMerge", "feMergeNode", "feMorphology", "feDropShadow", "feTurbulence", "feDisplacementMap",
          "feImage", "feTile", "feFuncA", "feFuncR", "feFuncG", "feFuncB", "feComponentTransfer", "feConvolveMatrix", "feDiffuseLighting",
          "feSpecularLighting", "fePointLight", "feSpotLight", "feDistantLight", "glyphRef", "altGlyph"]
_CAMEL_RX = {re.compile(r"(?<=[<\s/])" + c.lower() + r"(?=[\s=>/])"): c for c in _CAMEL}
def fix_svg_case(s):
    """BeautifulSoup/lxml deixa tudo em minúsculas; SVG é case-sensitive (viewBox etc.)."""
    for rx, c in _CAMEL_RX.items(): s = rx.sub(c, s)
    return s

def scrape(p):
    cands = []
    for base in site_urls(p):
        html, final = curl(base)
        if not html or len(html) < 200: continue
        try: soup = BeautifulSoup(html, "lxml")
        except Exception: continue
        # 1. <img> com logo
        for img in soup.find_all("img"):
            src = img.get("src") or img.get("data-src") or ""
            if src.startswith("data:"): 
                if "svg" in src[:30]: cands.append({"tipo": "img-inline-data", "url": src[:60]+"...", "data": src, "score": 70})
                continue
            meta = " ".join([src, img.get("alt") or "", " ".join(img.get("class") or []), img.get("id") or ""])
            if LOGO_RX.search(meta):
                u = urljoin(final, src); ext = urlparse(u).path.lower()
                score = 90 if ext.endswith(".svg") else 60 if ext.endswith((".png", ".webp")) else 40
                if re.search(r"footer|rodape|branc|white|negativ|parceir|selo|apple|google|ssl|pci", meta, re.I): score -= 25
                cands.append({"tipo": "img", "url": u, "score": score})
        # 2. <svg> inline em header/nav/a[logo]
        for svg in soup.find_all("svg"):
            par_meta = ""
            par = svg
            for _ in range(3):
                par = par.parent
                if par is None: break
                par_meta += " " + " ".join([par.name or "", " ".join(par.get("class") or []), par.get("id") or "", par.get("aria-label") or "", par.get("href") or ""])
            own = " ".join([" ".join(svg.get("class") or []), svg.get("id") or "", svg.get("aria-label") or ""])
            s = fix_svg_case(str(svg))
            if svg.get("aria-hidden") == "true" or "<use" in s[:2000]: continue
            if (LOGO_RX.search(par_meta + own) or re.search(r"header|navbar", par_meta, re.I)) and len(s) > 400:
                score = 85 if LOGO_RX.search(own) else 65
                if re.search(r"footer|rodape|icon-|social|menu|hamburger|arrow|seta|whatsapp|instagram|facebook|linkedin|youtube", par_meta + own, re.I): score -= 30
                if not svg.get("viewbox") and not svg.get("viewBox"): score -= 5
                cands.append({"tipo": "svg-inline", "url": final + "#svg-inline", "data": s, "score": score})
        # 3. link icons
        for link in soup.find_all("link"):
            rel = " ".join(link.get("rel") or []).lower(); href = link.get("href") or ""
            if not href: continue
            u = urljoin(final, href)
            if "apple-touch-icon" in rel: cands.append({"tipo": "apple-touch-icon", "url": u, "score": 50})
            elif "icon" in rel:
                t = (link.get("type") or "").lower(); sz = link.get("sizes") or ""
                score = 55 if ("svg" in t or u.lower().endswith(".svg")) else 35 if u.lower().endswith(".png") else 15
                if re.search(r"(1\d\d|2\d\d|512)x", sz): score += 10
                cands.append({"tipo": "icon", "url": u, "score": score})
        og = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "og:image"})
        if og and og.get("content"): cands.append({"tipo": "og:image", "url": urljoin(final, og["content"]), "score": 30})
        if cands: break
    # baixa e valida
    out, seen = [], set()
    for c in sorted(cands, key=lambda c: -c["score"]):
        if c["url"] in seen: continue
        seen.add(c["url"])
        if "data" in c and c["tipo"] == "svg-inline":
            b = c.pop("data").encode()
        elif "data" in c:
            import base64
            d = c.pop("data"); 
            try:
                b = base64.b64decode(d.split(",",1)[1]) if ";base64," in d[:60] else __import__("urllib.parse").parse.unquote(d.split(",",1)[1]).encode()
            except Exception: continue
        else:
            b, _ = curl(c["url"])
        if not b or not is_img(b) or len(b) < 150: continue
        fmt = "svg" if is_svg(b) else "png" if is_png(b) else "jpg" if b[:3] == b"\xff\xd8\xff" else "webp" if b[:4] == b"RIFF" else "gif"
        h = hashlib.sha256(b).hexdigest()
        (CACHE / f"{p['ispb']}-{h[:12]}.{fmt}").write_bytes(b)
        c.update({"formato": fmt, "bytes": len(b), "sha256": h, "arquivo": str(CACHE / f"{p['ispb']}-{h[:12]}.{fmt}")})
        out.append(c)
        if len(out) >= 6: break
    return p["ispb"], out


def alvo():
    parts = json.load(open(DATA / "participantes.json"))
    logos = json.load(open(DATA / "logos.json")) if (DATA / "logos.json").exists() else {}
    return [p for p in parts if p["ispb"] not in logos or logos[p["ispb"]]["fonte"]["tipo"].startswith("site")]

def main():
    missing = alvo()
    todo = [p for p in missing if site_urls(p)]
    print("alvo:", len(missing), "com site para visitar:", len(todo))
    res = json.load(open(DATA / "candidatos_sites.json")) if (DATA / "candidatos_sites.json").exists() else {}
    with cf.ThreadPoolExecutor(16) as ex:
        for ispb, cands in ex.map(scrape, todo):
            keep = [c for c in res.get(ispb, []) if c["tipo"].startswith("pw-")]
            seen = {c["sha256"] for c in keep}
            res[ispb] = keep + [c for c in cands if c["sha256"] not in seen]
    (DATA / "candidatos_sites.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = {k: v for k, v in res.items() if v}
    svg = sum(1 for v in ok.values() if any(c["formato"] == "svg" for c in v))
    print(f"sites com algum candidato: {len(ok)}/{len(todo)}; com candidato SVG: {svg}")

if __name__ == "__main__":
    main()
