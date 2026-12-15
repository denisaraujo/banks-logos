#!/usr/bin/env python3
"""Estende o fundo dos logos retangulares para o quadrado inteiro.

Muitos logos são um retângulo largo (ou alto) de cor sólida: exibidos numa máscara redonda ou num quadrado,
sobram faixas vazias acima e abaixo. Este script detecta esses casos renderizando cada logo em 512x512 e
checando se (a) o conteúdo não é quadrado, (b) o retângulo é preenchido e (c) as duas bordas que serão
estendidas (topo/base para logos largos, esquerda/direita para altos) são opacas e de uma única cor.
Quando é o caso, grava o logo com a cor estendida ao quadrado:
  - SVG: envolve o original num novo <svg> quadrado com um <rect> de fundo e o original centralizado;
  - PNG: nova imagem quadrada preenchida com a cor, com o original centralizado.
Registra em data/logos.json: fundoEstendido = "#rrggbb". Overrides em data/fundo_overrides.json:
  {"<ispb>": "#rrggbb"} força a cor, {"<ispb>": null} impede a extensão.
Deve rodar ANTES do 08 (sanitização) e do 09 (rasterização)."""
import asyncio, json, sys, importlib
from pathlib import Path
import numpy as np
from PIL import Image
from lxml import etree
sys.path.insert(0, str(Path(__file__).resolve().parent))
render_svgs = importlib.import_module("09_rasterize").render_svgs
fit = importlib.import_module("09_rasterize").fit
ROOT = Path(__file__).resolve().parents[1]; DATA = ROOT / "data"
SVG_NS = "http://www.w3.org/2000/svg"
TOL = 10  # tolerância de cor por canal

def detect(im):
    """Retorna "#rrggbb" se o logo é um retângulo preenchido com bordas uniformes, senão None e o motivo."""
    a = np.array(im.convert("RGBA")); al = a[..., 3]; S = a.shape[0]
    ys, xs = np.where(al > 8)
    if len(xs) == 0: return None, "vazio"
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); w, h = x1 - x0 + 1, y1 - y0 + 1
    ratio = w / h
    if 0.87 <= ratio <= 1.15: return None, "já é quadrado"
    if max(w, h) < 0.5 * S: return None, "conteúdo pequeno"
    if (al[y0:y1 + 1, x0:x1 + 1] > 250).mean() < 0.9: return None, "retângulo não preenchido"
    k = 2
    if ratio > 1:  # largo: estende acima e abaixo -> bordas topo e base
        m = int(min(0.5 * h, 0.3 * w)); e1 = a[y0 + k, x0 + m:x1 - m + 1]; e2 = a[y1 - k, x0 + m:x1 - m + 1]
    else:          # alto: estende dos lados -> bordas esquerda e direita
        m = int(min(0.5 * w, 0.3 * h)); e1 = a[y0 + m:y1 - m + 1, x0 + k]; e2 = a[y0 + m:y1 - m + 1, x1 - k]
    meds = []
    for e in (e1, e2):
        if (e[..., 3] > 250).mean() < 0.98: return None, "borda não opaca"
        med = np.median(e[..., :3], axis=0)
        if (np.abs(e[..., :3] - med).max(axis=1) <= TOL).mean() < 0.9: return None, "borda não uniforme"
        meds.append(med)
    if np.abs(meds[0] - meds[1]).max() > TOL: return None, "bordas de cores diferentes"
    c = (meds[0] + meds[1]) / 2
    return "#%02x%02x%02x" % tuple(int(round(v)) for v in c), "ok"

def square_svg(path, color):
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, remove_comments=True, huge_tree=False)
    tree = etree.parse(str(path), parser); root = tree.getroot()
    if etree.QName(root).localname != "svg": raise ValueError("raiz não é <svg>")
    vb = root.get("viewBox")
    if vb:
        vx, vy, vw, vh = [float(v) for v in vb.replace(",", " ").split()]
    else:
        def num(s):
            s = (s or "").strip().rstrip("px"); return float(s) if s else None
        vw, vh = num(root.get("width")), num(root.get("height"))
        if not vw or not vh: raise ValueError("sem viewBox nem width/height")
        vx = vy = 0.0; root.set("viewBox", f"0 0 {vw:g} {vh:g}")
    S = max(vw, vh)
    new = etree.Element(f"{{{SVG_NS}}}svg", nsmap={None: SVG_NS})
    new.set("viewBox", f"0 0 {S:g} {S:g}"); new.set("width", f"{S:g}"); new.set("height", f"{S:g}")
    rect = etree.SubElement(new, f"{{{SVG_NS}}}rect"); rect.set("width", f"{S:g}"); rect.set("height", f"{S:g}"); rect.set("fill", color)
    for attr in ("width", "height", "x", "y", "style", "preserveAspectRatio"): root.attrib.pop(attr, None)
    root.set("x", f"{(S - vw) / 2:g}"); root.set("y", f"{(S - vh) / 2:g}"); root.set("width", f"{vw:g}"); root.set("height", f"{vh:g}")
    new.append(root)
    path.write_bytes(etree.tostring(new, xml_declaration=True, encoding="utf-8"))

def square_png(path, color):
    im = Image.open(path).convert("RGBA"); S = max(im.size)
    rgb = tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))
    out = Image.new("RGBA", (S, S), rgb + (255,)); out.paste(im, ((S - im.width) // 2, (S - im.height) // 2), im)
    out.save(path, optimize=True)

async def main():
    logos = json.load(open(DATA / "logos.json"))
    overrides = json.load(open(DATA / "fundo_overrides.json")) if (DATA / "fundo_overrides.json").exists() else {}
    # 1. remove extensões anteriores? Não: o 02 regrava os arquivos a partir das fontes; este script é idempotente
    #    porque um logo já quadrado cai em "já é quadrado".
    svgs = {i: ROOT / l["svg"] for i, l in logos.items() if l.get("svg")}
    renders = await render_svgs(svgs, 512)
    for i, l in logos.items():
        if l.get("png"): renders[i] = fit(Image.open(ROOT / l["png"]), 512)
    aplicados, motivos = {}, {}
    for ispb, im in sorted(renders.items()):
        color, motivo = detect(im)
        if ispb in overrides:
            color = overrides[ispb]; motivo = "override"
        l = logos[ispb]
        if l.get("fundoEstendido") and motivo == "já é quadrado":  # já processado numa rodada anterior
            aplicados[ispb] = l["fundoEstendido"]; motivos[ispb] = "já estendido"; continue
        motivos[ispb] = motivo
        if not color: continue
        if l.get("svg"): square_svg(ROOT / l["svg"], color)
        else: square_png(ROOT / l["png"], color)
        l["fundoEstendido"] = color; aplicados[ispb] = color
    for ispb, l in logos.items():
        if ispb not in aplicados: l.pop("fundoEstendido", None)
    (DATA / "logos.json").write_text(json.dumps(logos, ensure_ascii=False, indent=1), encoding="utf-8")
    (DATA / "fundo_estendido.json").write_text(json.dumps({"aplicados": aplicados, "motivos": motivos}, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print("fundo estendido em", len(aplicados), "logos;", dict(Counter(motivos.values())))

if __name__ == "__main__": asyncio.run(main())
