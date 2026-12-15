#!/usr/bin/env python3
"""Sanitiza todos os SVGs em logos/svg (in place) com lista permitida de elementos e atributos.

Remove: DOCTYPE, comentários, instruções de processamento, <metadata>, elementos e atributos de outros namespaces
(inkscape, sodipodi, adobe, rdf...), atributos desconhecidos.
Rejeita (o arquivo é movido para fora de logos/svg e o ISPB fica sem logo): <script>, atributos on*, javascript:,
<foreignObject>, <a>, <iframe>/<object>/<embed>, animações, <!ENTITY>, qualquer href/url() que não aponte para
um id interno (#...) ou para uma imagem PNG/JPEG embutida em data:, CSS com @import/expression()/behavior.
Grava data/svg_sanitizacao.json com o relatório por arquivo. Sai com código 1 se algum arquivo foi rejeitado.
"""
import json, re, sys, hashlib, shutil
from pathlib import Path
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
SVG_DIR = ROOT / "logos" / "svg"
REJECTED_DIR = ROOT / "data" / "rejeitados"
SVG_NS = "http://www.w3.org/2000/svg"; XLINK_NS = "http://www.w3.org/1999/xlink"; XML_NS = "http://www.w3.org/XML/1998/namespace"

ALLOWED_ELEMENTS = {
    "svg", "g", "defs", "symbol", "use", "title", "desc", "style", "switch",
    "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "image", "text", "tspan", "textPath",
    "linearGradient", "radialGradient", "stop", "pattern", "clipPath", "mask", "marker",
    "filter", "feBlend", "feColorMatrix", "feComponentTransfer", "feComposite", "feConvolveMatrix", "feDiffuseLighting",
    "feDisplacementMap", "feDistantLight", "feDropShadow", "feFlood", "feFuncA", "feFuncB", "feFuncG", "feFuncR",
    "feGaussianBlur", "feImage", "feMerge", "feMergeNode", "feMorphology", "feOffset", "fePointLight",
    "feSpecularLighting", "feSpotLight", "feTile", "feTurbulence",
}
FORBIDDEN_ELEMENTS = {"script", "foreignObject", "a", "iframe", "object", "embed", "set", "animate", "animateMotion",
                      "animateTransform", "animateColor", "handler", "listener", "audio", "video"}
ALLOWED_ATTRS = {
    "id", "class", "style", "transform", "d", "points", "x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "fx", "fy", "fr",
    "width", "height", "viewBox", "preserveAspectRatio", "version", "overflow", "display", "visibility", "opacity", "color",
    "fill", "fill-opacity", "fill-rule", "stroke", "stroke-width", "stroke-opacity", "stroke-linecap", "stroke-linejoin",
    "stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset", "paint-order", "vector-effect", "shape-rendering",
    "mix-blend-mode", "isolation", "clip-path", "clip-rule", "mask", "filter", "marker-start", "marker-mid", "marker-end",
    "gradientUnits", "gradientTransform", "spreadMethod", "offset", "stop-color", "stop-opacity", "href",
    "patternUnits", "patternContentUnits", "patternTransform", "clipPathUnits", "maskUnits", "maskContentUnits",
    "refX", "refY", "markerWidth", "markerHeight", "markerUnits", "orient",
    "font-family", "font-size", "font-weight", "font-style", "font-variant", "font-stretch", "letter-spacing", "word-spacing",
    "text-anchor", "dominant-baseline", "alignment-baseline", "baseline-shift", "text-decoration", "dx", "dy", "rotate",
    "textLength", "lengthAdjust", "startOffset", "method", "spacing",
    "filterUnits", "primitiveUnits", "color-interpolation", "color-interpolation-filters", "in", "in2", "result", "mode",
    "operator", "k1", "k2", "k3", "k4", "stdDeviation", "edgeMode", "flood-color", "flood-opacity", "type", "values",
    "tableValues", "slope", "intercept", "amplitude", "exponent", "scale", "xChannelSelector", "yChannelSelector",
    "baseFrequency", "numOctaves", "seed", "stitchTiles", "radius", "order", "kernelMatrix", "divisor", "bias",
    "targetX", "targetY", "kernelUnitLength", "surfaceScale", "diffuseConstant", "specularConstant", "specularExponent",
    "lighting-color", "azimuth", "elevation", "pointsAtX", "pointsAtY", "pointsAtZ", "limitingConeAngle",
    "role", "aria-label", "aria-hidden", "focusable",
}
ALLOWED_NS_ATTRS = {(XLINK_NS, "href"), (XML_NS, "space")}
HREF_OK = re.compile(r"^\s*(#[\w:.\-]+|data:image/(png|jpeg|jpg|gif|webp);base64,[A-Za-z0-9+/=\s]+)\s*$", re.I)
CSS_BAD = re.compile(r"(@import|expression\s*\(|behavior\s*:|-moz-binding|javascript:|vbscript:|url\s*\(\s*['\"]?\s*(?!#)[^)]*\))", re.I)
RAW_BAD = re.compile(r"<!ENTITY", re.I)

def check_css(text):
    return CSS_BAD.search(text or "") is None

def sanitize(path):
    raw = path.read_bytes()
    rep = {"removidos": [], "motivoRejeicao": None, "bytesAntes": len(raw)}
    if RAW_BAD.search(raw.decode("utf-8", "replace")):
        rep["motivoRejeicao"] = "<!ENTITY> no DOCTYPE"; return rep, None
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False, dtd_validation=False,
                             remove_comments=True, remove_pis=True, huge_tree=False, recover=False)
    try:
        root = etree.fromstring(raw, parser)
    except etree.XMLSyntaxError as e:
        rep["motivoRejeicao"] = f"XML inválido: {str(e)[:120]}"; return rep, None
    if etree.QName(root).namespace != SVG_NS or etree.QName(root).localname != "svg":
        rep["motivoRejeicao"] = "raiz não é <svg>"; return rep, None
    for el in list(root.iter()):
        if not isinstance(el.tag, str): continue  # comentários já removidos
        q = etree.QName(el)
        if q.namespace != SVG_NS or q.localname not in ALLOWED_ELEMENTS:
            if q.namespace == SVG_NS and q.localname in FORBIDDEN_ELEMENTS:
                rep["motivoRejeicao"] = f"elemento proibido <{q.localname}>"; return rep, None
            rep["removidos"].append(f"<{q.localname}>" + (f" ({q.namespace})" if q.namespace != SVG_NS else ""))
            parent = el.getparent()
            if parent is not None:
                if el.tail: 
                    prev = el.getprevious()
                    if prev is not None: prev.tail = (prev.tail or "") + el.tail
                    else: parent.text = (parent.text or "") + el.tail
                parent.remove(el)
            continue
        for name in list(el.attrib):
            qa = etree.QName(name); val = el.attrib[name]
            if qa.localname.lower().startswith("on"):
                rep["motivoRejeicao"] = f"atributo de evento {qa.localname}"; return rep, None
            if qa.namespace and (qa.namespace, qa.localname) not in ALLOWED_NS_ATTRS:
                rep["removidos"].append(f"@{qa.localname} ({qa.namespace})"); del el.attrib[name]; continue
            if not qa.namespace and qa.localname not in ALLOWED_ATTRS:
                rep["removidos"].append(f"@{qa.localname}"); del el.attrib[name]; continue
            if qa.localname == "href":
                if not HREF_OK.match(val):
                    rep["motivoRejeicao"] = f"href não permitido: {val[:80]}"; return rep, None
            if qa.localname == "style" and not check_css(val):
                rep["motivoRejeicao"] = f"CSS inline não permitido: {val[:80]}"; return rep, None
            if "javascript:" in val.lower() or "<" in val:
                rep["motivoRejeicao"] = f"valor suspeito em @{qa.localname}"; return rep, None
        if q.localname == "style" and not check_css(el.text or ""):
            rep["motivoRejeicao"] = "CSS em <style> não permitido"; return rep, None
        if q.localname in ("use", "image", "textPath", "pattern", "linearGradient", "radialGradient", "filter", "feImage"):
            href = el.get("href") or el.get(f"{{{XLINK_NS}}}href")
            if href is not None and not HREF_OK.match(href):
                rep["motivoRejeicao"] = f"href externo em <{q.localname}>"; return rep, None
    # limpa declarações de namespace não usadas
    etree.cleanup_namespaces(root)
    out = etree.tostring(root, encoding="utf-8", xml_declaration=False)
    rep["bytesDepois"] = len(out)
    return rep, out

def main():
    relatorio = {}; rejeitados = []
    for f in sorted(SVG_DIR.glob("*.svg")):
        rep, out = sanitize(f)
        if out is None:
            rejeitados.append(f.name); REJECTED_DIR.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), REJECTED_DIR / f.name)
        else:
            f.write_bytes(out); rep["sha256"] = hashlib.sha256(out).hexdigest()
        from collections import Counter
        rep["removidos"] = dict(Counter(rep["removidos"]))
        relatorio[f.stem] = rep
    (ROOT / "data" / "svg_sanitizacao.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=1), encoding="utf-8")
    # atualiza logos.json: remove rejeitados e registra o hash do arquivo sanitizado
    lj = ROOT / "data" / "logos.json"; logos = json.loads(lj.read_text())
    for ispb, rep in relatorio.items():
        if ispb in logos and rep.get("sha256"): logos[ispb]["sha256Arquivo"] = rep["sha256"]; logos[ispb]["sanitizado"] = True
    for name in rejeitados:
        logos.pop(name[:8], None)
    lj.write_text(json.dumps(logos, ensure_ascii=False, indent=1), encoding="utf-8")
    antes = sum(r["bytesAntes"] for r in relatorio.values()); depois = sum(r.get("bytesDepois", 0) for r in relatorio.values())
    alterados = sum(1 for r in relatorio.values() if r["removidos"])
    print(f"sanitizados: {len(relatorio) - len(rejeitados)}  com remoções: {alterados}  rejeitados: {len(rejeitados)}  tamanho: {antes/1e6:.2f} MB -> {depois/1e6:.2f} MB")
    from collections import Counter
    tot = Counter()
    for r in relatorio.values(): tot.update(r["removidos"])
    for k, v in tot.most_common(15): print(f"  {v:5d}  {k}")
    for n in rejeitados: print("  REJEITADO", n, relatorio[n[:8]]["motivoRejeicao"])
    sys.exit(1 if rejeitados else 0)

if __name__ == "__main__": main()
