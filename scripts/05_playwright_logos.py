#!/usr/bin/env python3
"""Para participantes ainda sem logo e com site (BCB ou descoberto), abre o site em navegador headless (Playwright),
localiza o logo (imagens/SVG no cabeçalho ou com 'logo' no nome) e salva candidatos: o arquivo SVG/PNG original quando
acessível e, como fallback, um screenshot 2x do elemento do logo. Mescla em data/candidatos_sites.json."""
import json, hashlib, sys, asyncio, re, base64
from pathlib import Path
from urllib.parse import urljoin
ROOT = Path(__file__).resolve().parents[1]; DATA = ROOT / "data"
CACHE = Path("/tmp/claude-0/s/631731976289/scratchpad/site-cache"); CACHE.mkdir(parents=True, exist_ok=True)
from playwright.async_api import async_playwright

JS_FIND = r"""
() => {
  const out = [];
  const rx = /logo|marca|brand/i;
  const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width >= 24 && r.height >= 16 && cs.visibility !== 'hidden' && cs.display !== 'none' && r.bottom > -50 && r.top < 1200; };
  const ctx = el => { let s = ''; let p = el; for (let i = 0; i < 5 && p; i++, p = p.parentElement) { s += ' ' + p.tagName + ' ' + (p.className && p.className.baseVal !== undefined ? p.className.baseVal : p.className || '') + ' ' + (p.id || '') + ' ' + (p.getAttribute && (p.getAttribute('aria-label') || '')) + ' ' + (p.getAttribute && (p.getAttribute('href') || '')); } return s; };
  document.querySelectorAll('img, svg, picture source, [style*="background-image"]').forEach((el, i) => {
    if (!vis(el)) return;
    const r = el.getBoundingClientRect();
    const own = ' ' + (el.getAttribute('src') || '') + ' ' + (el.getAttribute('srcset') || '') + ' ' + (el.getAttribute('alt') || '') + ' ' + (el.getAttribute('title') || '') + ' ' + (el.getAttribute('aria-label') || '') + ' ' + (el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className || '') + ' ' + (el.id || '');
    const c = ctx(el);
    const inHeader = /HEADER|NAV|navbar|topbar|menu/i.test(c);
    const isLogo = rx.test(own) || rx.test(c);
    const nearTop = r.top < 260 && r.width >= 40 && r.height >= 18;
    if (!isLogo && !(inHeader && r.top < 300) && !nearTop) return;
    let score = (isLogo ? 60 : (inHeader ? 30 : 25)) + (inHeader ? 15 : 0) + (r.top < 200 ? 10 : 0) + (rx.test(own) ? 10 : 0) + (r.left < 400 ? 5 : 0);
    if (/footer|rodape|social|whatsapp|instagram|facebook|linkedin|youtube|icon-|hamburger|menu-icon|arrow|seta|selo|ssl|pci|apple|google|parceir|cliente|banner|hero|slide/i.test(own + c)) score -= 35;
    if (r.width * r.height < 600) score -= 20;
    if (r.width > 700 || r.height > 400) score -= 25;
    let src = null, kind = el.tagName.toLowerCase(), data = null;
    if (kind === 'img') { src = el.currentSrc || el.src; }
    else if (kind === 'svg') { data = el.outerHTML; }
    else if (kind === 'source') { src = (el.getAttribute('srcset') || '').split(',')[0].trim().split(' ')[0]; }
    else { const m = /url\(["']?([^"')]+)/.exec(getComputedStyle(el).backgroundImage); if (m) src = m[1]; kind = 'bg'; }
    el.setAttribute('data-bl-idx', String(i));
    out.push({ idx: i, kind, src, data, score, w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), left: Math.round(r.left), ctx: (own + c).slice(0, 200) });
  });
  const links = []; document.querySelectorAll('link[rel*="icon"]').forEach(l => links.push({ rel: l.rel, href: l.href, sizes: l.sizes && l.sizes.value || '' }));
  const og = document.querySelector('meta[property="og:image"]'); if (og) links.push({ rel: 'og:image', href: og.content });
  return { cands: out.sort((a, b) => b.score - a.score).slice(0, 8), links };
}
"""

def is_svg(b): h=b[:800].lstrip().lower(); return h.startswith(b"<svg") or (h.startswith(b"<?xml") and b"<svg" in b[:4000].lower())
def is_png(b): return b[:8] == b"\x89PNG\r\n\x1a\n"
def fmt_of(b):
    if is_svg(b): return "svg"
    if is_png(b): return "png"
    if b[:3] == b"\xff\xd8\xff": return "jpg"
    if b[:4] == b"RIFF": return "webp"
    if b[:4] == b"GIF8": return "gif"
    return None

def save(ispb, b, meta):
    f = fmt_of(b)
    if not f and len(b) > 150:
        try:  # formatos exóticos (avif, bmp, ico...) -> PNG via PIL
            from PIL import Image; import io
            try: import pillow_avif  # noqa
            except Exception: pass
            im = Image.open(io.BytesIO(b)).convert("RGBA"); buf = io.BytesIO(); im.save(buf, "PNG"); b = buf.getvalue(); f = "png"
        except Exception: return None
    if not f or len(b) < 150: return None
    h = hashlib.sha256(b).hexdigest(); path = CACHE / f"{ispb}-{h[:12]}.{f}"; path.write_bytes(b)
    meta.update({"formato": f, "bytes": len(b), "sha256": h, "arquivo": str(path)}); return meta

async def one(browser, p, url, sem):
    async with sem:
        ctx = await browser.new_context(viewport={"width": 1366, "height": 900}, device_scale_factor=2, locale="pt-BR",
                                        user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        page = await ctx.new_page(); out = []
        try:
            if not url.startswith("http"): url = "https://" + url.replace("\\", "/").lstrip("/")
            resp = await page.goto(url, wait_until="domcontentloaded", timeout=35000)
            await page.wait_for_timeout(4000)
            try: await page.evaluate("()=>{document.querySelectorAll('[class*=cookie],[id*=cookie],[class*=consent],[id*=consent],[class*=lgpd],[id*=lgpd]').forEach(e=>e.remove())}")
            except Exception: pass
            found = await page.evaluate(JS_FIND)
            for c in found["cands"]:
                meta = {"tipo": f"pw-{c['kind']}", "url": c["src"] or (page.url + "#inline-svg"), "score": c["score"], "ctx": c["ctx"], "dim": f"{c['w']}x{c['h']}"}
                b = None
                if c["kind"] == "svg" and c["data"]:
                    b = c["data"].encode()
                elif c["src"]:
                    s = c["src"]
                    if s.startswith("data:"):
                        try: b = base64.b64decode(s.split(",",1)[1]) if ";base64," in s[:60] else __import__("urllib.parse").parse.unquote(s.split(",",1)[1]).encode()
                        except Exception: b = None
                    else:
                        try:
                            r = await ctx.request.get(urljoin(page.url, s), timeout=20000)
                            if r.ok: b = await r.body()
                        except Exception: b = None
                if b and fmt_of(b):
                    m = save(p["ispb"], b, dict(meta))
                    if m: out.append(m)
                # screenshot do elemento como fallback (PNG 2x)
                try:
                    el = page.locator(f'[data-bl-idx="{c["idx"]}"]').first
                    shot = await el.screenshot(timeout=8000, omit_background=True)
                    m = save(p["ispb"], shot, dict(meta, tipo=f"pw-shot-{c['kind']}", score=c["score"] - 15, url=page.url + "#screenshot"))
                    if m: out.append(m)
                except Exception as e: out.append({"erro": "shot: " + str(e)[:120], "url": page.url})
            for l in found["links"]:
                if not l.get("href"): continue
                sc = 50 if "apple" in l["rel"] else 30 if l["rel"] == "og:image" else 40
                if l["href"].lower().endswith(".svg"): sc += 10
                try:
                    r = await ctx.request.get(l["href"], timeout=15000)
                    if r.ok:
                        m = save(p["ispb"], await r.body(), {"tipo": "pw-" + l["rel"], "url": l["href"], "score": sc})
                        if m: out.append(m)
                except Exception: pass
        except Exception as e:
            out.append({"erro": str(e)[:200], "url": url})
        finally:
            await ctx.close()
        seen, uniq = set(), []
        for c in sorted([c for c in out if "sha256" in c], key=lambda c: -c["score"]):
            if c["sha256"] in seen: continue
            seen.add(c["sha256"]); uniq.append(c)
        err = [c for c in out if "erro" in c]
        print(p["ispb"], p["nomeReduzido"], "->", len(uniq), "candidatos", (err[0]["erro"][:80] if err and not uniq else "")); sys.stdout.flush()
        return p["ispb"], uniq


def alvo():
    parts = json.load(open(DATA / "participantes.json"))
    logos = json.load(open(DATA / "logos.json")) if (DATA / "logos.json").exists() else {}
    return [p for p in parts if p["ispb"] not in logos or logos[p["ispb"]]["fonte"]["tipo"].startswith("site")]

async def main():
    missing = alvo()
    disc = json.load(open(DATA / "sites_descobertos.json")) if (DATA / "sites_descobertos.json").exists() else {}
    disc2 = json.load(open(DATA / "sites_manuais_descobertos.json")) if (DATA / "sites_manuais_descobertos.json").exists() else {}
    cands = json.load(open(DATA / "candidatos_sites.json")) if (DATA / "candidatos_sites.json").exists() else {}
    jobs = []
    for p in missing:
        url = p["site"] or next((d for d in p["dominios"] if d), None) or (disc.get(p["ispb"]) or {}).get("url") or (disc2.get(p["ispb"]) or {}).get("url")
        if url: jobs.append((p, url))
    print("a visitar:", len(jobs))
    sem = asyncio.Semaphore(6)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
        res = await asyncio.gather(*[one(browser, p, u, sem) for p, u in jobs])
        await browser.close()
    for ispb, lst in res:
        if lst:
            keep = [c for c in cands.get(ispb, []) if not c["tipo"].startswith("pw-")]
            seen = {x["sha256"] for x in lst}
            cands[ispb] = lst + [c for c in keep if c["sha256"] not in seen]
    (DATA / "candidatos_sites.json").write_text(json.dumps(cands, ensure_ascii=False, indent=1), encoding="utf-8")
    print("com candidatos:", sum(1 for _, l in res if l), "/", len(jobs))

if __name__ == "__main__": asyncio.run(main())
