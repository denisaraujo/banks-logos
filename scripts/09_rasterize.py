#!/usr/bin/env python3
"""Gera PNGs rasterizados de todos os logos em logos/png-512, logos/png-256 e logos/png-128 (fundo transparente,
logo centralizado e contido no quadrado). SVGs são renderizados pelo Chromium (Playwright) a 512px; PNGs originais
são redimensionados. Os tamanhos menores derivam do 512 por redução (Lanczos)."""
import asyncio, json, io, base64, subprocess, sys, time
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parents[1]; DATA = ROOT / "data"
SIZES = [512, 256, 128]
CHROMIUM = "/opt/pw-browsers/chromium"

def fit(im, size):
    """Encaixa a imagem no quadrado size x size mantendo a proporção (amplia se o original for menor)."""
    im = im.convert("RGBA"); k = min(size / im.width, size / im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im); return canvas

async def render_svgs(paths, size=512):
    """Renderiza cada SVG (dict chave -> caminho) no Chromium num quadrado size x size com fundo transparente."""
    out = {}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=CHROMIUM, args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": size + 100, "height": size + 100}, device_scale_factor=1)
        await page.set_content(f'<html><body style="margin:0;background:transparent"><img id="i" style="width:{size}px;height:{size}px;object-fit:contain;display:block"></body></html>')
        for n, (key, path) in enumerate(sorted(paths.items())):
            b64 = base64.b64encode(Path(path).read_bytes()).decode()
            await page.evaluate("src => new Promise(r => { const i = document.getElementById('i'); i.onload = () => r(true); i.onerror = () => r(false); i.src = src; })",
                                "data:image/svg+xml;base64," + b64)
            shot = await page.locator("#i").screenshot(omit_background=True)
            out[key] = Image.open(io.BytesIO(shot)).convert("RGBA")
            if n % 100 == 0: print("svg", n, "/", len(paths)); sys.stdout.flush()
        await browser.close()
    return out

async def main():
    logos = json.load(open(DATA / "logos.json"))
    for s in SIZES:
        d = ROOT / "logos" / f"png-{s}"; d.mkdir(parents=True, exist_ok=True)
        for f in d.glob("*.png"): f.unlink()
    svgs = {i: ROOT / l["svg"] for i, l in logos.items() if l.get("svg")}
    pngs = {i: l["png"] for i, l in logos.items() if l.get("png")}
    out512 = await render_svgs(svgs, 512)
    ampliados = {}
    for ispb, rel in pngs.items():
        orig = Image.open(ROOT / rel); out512[ispb] = fit(orig, 512)
        if max(orig.size) < 512: ampliados[ispb] = max(orig.size)
    for ispb, im in out512.items():
        for s in SIZES:
            (fit(im, s) if s != 512 else im).save(ROOT / "logos" / f"png-{s}" / f"{ispb}.png", optimize=True)
    for ispb in out512:
        logos[ispb]["raster"] = {str(s): f"logos/png-{s}/{ispb}.png" for s in SIZES}
        if ispb in ampliados:  # PNG original menor que o tamanho gerado: foi ampliado (perde nitidez)
            logos[ispb]["raster"]["originalPx"] = ampliados[ispb]
    (DATA / "logos.json").write_text(json.dumps(logos, ensure_ascii=False, indent=1), encoding="utf-8")
    print("rasterizados:", len(out512), "em", SIZES, "| PNGs ampliados (original < 512px):", len(ampliados),
          "| menores que 128px:", sorted((v, k) for k, v in ampliados.items() if v < 128))

if __name__ == "__main__": asyncio.run(main())
