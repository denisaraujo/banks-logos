#!/usr/bin/env python3
"""Testa o sanitizador com SVGs maliciosos: cada caso deve ser rejeitado ou ter o trecho perigoso removido."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib; san = importlib.import_module("08_sanitize_svg")

CASOS_REJEITAR = {
 "script":        '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script><rect width="1" height="1"/></svg>',
 "onload":        '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"><rect width="1" height="1"/></svg>',
 "onclick path":  '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0h1" onclick="alert(1)"/></svg>',
 "href externo":  '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"><image xlink:href="https://evil.example/x.png"/></svg>',
 "use externo":   '<svg xmlns="http://www.w3.org/2000/svg"><use href="https://evil.example/a.svg#x"/></svg>',
 "javascript href": '<svg xmlns="http://www.w3.org/2000/svg"><image href="javascript:alert(1)"/></svg>',
 "foreignObject": '<svg xmlns="http://www.w3.org/2000/svg"><foreignObject><body xmlns="http://www.w3.org/1999/xhtml"><b>x</b></body></foreignObject></svg>',
 "a link":        '<svg xmlns="http://www.w3.org/2000/svg"><a href="https://evil.example"><rect width="1" height="1"/></a></svg>',
 "entity":        '<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]><svg xmlns="http://www.w3.org/2000/svg"><title>&b;</title></svg>',
 "css import":    '<svg xmlns="http://www.w3.org/2000/svg"><style>@import url("https://evil.example/x.css");</style></svg>',
 "css url externo": '<svg xmlns="http://www.w3.org/2000/svg"><rect style="fill:url(https://evil.example/p.svg#g)" width="1" height="1"/></svg>',
 "animate":       '<svg xmlns="http://www.w3.org/2000/svg"><rect width="1" height="1"><animate attributeName="x" to="javascript:alert(1)"/></rect></svg>',
 "data svg embutido": '<svg xmlns="http://www.w3.org/2000/svg"><image href="data:image/svg+xml;base64,PHN2Zz48L3N2Zz4="/></svg>',
}
CASOS_ACEITAR = {
 "simples":       '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><path d="M0 0h10v10z" fill="#f00"/></svg>',
 "gradiente+clip": '<svg xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="g"><stop offset="0" stop-color="#fff"/></linearGradient><clipPath id="c"><rect width="1" height="1"/></clipPath></defs><rect fill="url(#g)" clip-path="url(#c)" width="1" height="1"/></svg>',
 "png embutido":  '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"><image xlink:href="data:image/png;base64,iVBORw0KGgo=" width="1" height="1"/></svg>',
 "inkscape lixo": '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" inkscape:version="1.2"><rect inkscape:label="x" width="1" height="1"/></svg>',
}
ok = True
with tempfile.TemporaryDirectory() as d:
    for nome, svg in CASOS_REJEITAR.items():
        p = Path(d, "t.svg"); p.write_text(svg)
        rep, out = san.sanitize(p)
        res = out is None
        print(("ok   " if res else "FALHA"), "rejeitar:", nome, "->", rep["motivoRejeicao"] if res else "ACEITO")
        ok &= res
    for nome, svg in CASOS_ACEITAR.items():
        p = Path(d, "t.svg"); p.write_text(svg)
        rep, out = san.sanitize(p)
        res = out is not None and b"inkscape" not in out and b"onload" not in out
        print(("ok   " if res else "FALHA"), "aceitar:", nome, "->", "aceito" if out is not None else rep["motivoRejeicao"], dict(rep["removidos"] and __import__("collections").Counter(rep["removidos"])))
        ok &= res
print("TODOS OS TESTES PASSARAM" if ok else "HÁ FALHAS"); sys.exit(0 if ok else 1)
