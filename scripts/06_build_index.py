#!/usr/bin/env python3
"""Gera index.html: grade com todos os participantes do Pix, logo em 128x128, filtros por fonte/tipo/status,
e para logos vindos de sites oficiais mostra os candidatos alternativos (clique para ver o original)."""
import json, html
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; DATA = ROOT / "data"

def main():
    parts = json.load(open(DATA / "participantes.json"))
    logos = json.load(open(DATA / "logos.json"))
    cands = json.load(open(DATA / "candidatos_sites.json")) if (DATA / "candidatos_sites.json").exists() else {}
    rows = []
    for p in parts:
        l = logos.get(p["ispb"])
        fonte = l["fonte"]["tipo"] if l else "sem-logo"
        grupo = fonte.split("/")[0]
        rows.append({"ispb": p["ispb"], "nome": p["nomeReduzido"], "nomeCompleto": p["nome"], "compe": p["compe"], "tipo": p["tipoInstituicao"] or "",
                     "sistema": p["sistemaCooperativo"] or "", "marca": p["marca"], "participacao": p["tipoParticipacaoSpi"],
                     "svg": (l or {}).get("svg"), "png": (l or {}).get("png"), "fonte": fonte, "grupo": grupo,
                     "uri": (l or {}).get("fonte", {}).get("uri"), "herdadoDe": (l or {}).get("fonte", {}).get("herdadoDe"),
                     "revisar": bool((l or {}).get("fonte", {}).get("revisar")), "site": p["site"] or (p["dominios"][0] if p["dominios"] else None),
                     "candidatos": [{"arquivo": c["arquivo"].split("/")[-1], "tipo": c["tipo"], "formato": c["formato"], "score": c["score"], "url": c["url"]} for c in cands.get(p["ispb"], [])]})
    data_js = json.dumps(rows, ensure_ascii=False)
    total = len(rows); com = sum(1 for r in rows if r["svg"] or r["png"]); svg = sum(1 for r in rows if r["svg"])
    page = f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>banks-logos · participantes do Pix</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{{--bg:#f4f5f7;--card:#fff;--ink:#1a1d23;--mute:#6b7280;--line:#e5e7eb;--ok:#15803d;--warn:#b45309;--bad:#b91c1c}}
*{{box-sizing:border-box}}body{{margin:0;font:14px/1.4 system-ui,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}}
header{{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid var(--line);padding:12px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}}
h1{{font-size:18px;margin:0 16px 0 0}}header input,header select{{padding:6px 8px;border:1px solid var(--line);border-radius:6px;font:inherit}}
#stats{{color:var(--mute)}}#stats b{{color:var(--ink)}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(176px,1fr));gap:12px;padding:16px 20px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px;display:flex;flex-direction:column;align-items:center;gap:6px;min-height:230px}}
.logo{{width:128px;height:128px;display:flex;align-items:center;justify-content:center;background:
 repeating-conic-gradient(#f3f4f6 0 25%,#fff 0 50%) 0 0/16px 16px;border:1px dashed var(--line);border-radius:8px;overflow:hidden}}
.logo img{{max-width:120px;max-height:120px;width:auto;height:auto}}
.logo.dark{{background:#111827}}
.logo.round{{border-radius:50%;border-style:solid}} .logo.round img{{max-width:128px;max-height:128px}}
.ph{{width:128px;height:128px;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:28px;color:#fff;background:#9ca3af;border-radius:8px}}
.nm{{font-weight:600;text-align:center;font-size:12.5px;line-height:1.25;max-height:3.8em;overflow:hidden}}
.ispb{{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:var(--mute)}}
.tag{{font-size:10.5px;padding:1px 6px;border-radius:999px;background:#eef2ff;color:#3730a3}}
.tag.marca{{background:#ecfdf5;color:#065f46}}.tag.site{{background:#fff7ed;color:var(--warn)}}.tag.sem-logo{{background:#fef2f2;color:var(--bad)}}.tag.rzmt{{background:#f0f9ff;color:#075985}}.tag.manual{{background:#faf5ff;color:#6b21a8}}
.meta{{font-size:11px;color:var(--mute);text-align:center}}
.alts{{display:flex;gap:4px;flex-wrap:wrap;justify-content:center}}.alts a img{{width:28px;height:28px;object-fit:contain;border:1px solid var(--line);border-radius:4px;background:#fff}}
a{{color:#2563eb;text-decoration:none}}a:hover{{text-decoration:underline}}
.toggle{{margin-left:auto;display:flex;gap:8px;align-items:center;color:var(--mute)}}
</style></head><body>
<header><h1>banks-logos</h1>
<span id="stats"><b>{com}</b> de <b>{total}</b> participantes com logo · <b>{svg}</b> em SVG · <span id="shown"></span></span>
<input id="q" placeholder="buscar nome, ISPB, COMPE…" size="28">
<select id="fonte"><option value="">todas as fontes</option><option value="openfinance">Open Finance</option><option value="rzmt">rzmt/logos-bancos-br</option><option value="manual">manual</option><option value="marca">herança de marca</option><option value="site">site oficial (revisar)</option><option value="sem-logo">sem logo</option></select>
<select id="tipo"><option value="">todos os tipos</option></select>
<select id="part"><option value="">direta + indireta</option><option value="Direta">só participantes diretos</option><option value="Indireta">só indiretos</option></select>
<label class="toggle"><input type="checkbox" id="dark"> fundo escuro</label>
<label class="toggle"><input type="checkbox" id="round"> máscara redonda</label>
</header>
<main id="grid"></main>
<script>
const DATA={data_js};
const tipos=[...new Set(DATA.map(r=>r.tipo).filter(Boolean))].sort();const selT=document.getElementById('tipo');
for(const t of tipos){{const o=document.createElement('option');o.value=t;o.textContent=t;selT.appendChild(o);}}
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));
function initials(n){{return n.replace(/[^A-Za-zÀ-ú0-9 ]/g,' ').split(/\\s+/).filter(w=>w.length>1&&!/^(de|do|da|dos|das|e|s|a|sa|ltda|ip|scd|bco|coop|cc|ccla)$/i.test(w)).slice(0,2).map(w=>w[0].toUpperCase()).join('')||n.slice(0,2);}}
function render(){{
 const q=document.getElementById('q').value.trim().toLowerCase(),f=document.getElementById('fonte').value,t=selT.value,pt=document.getElementById('part').value,dark=document.getElementById('dark').checked,round=document.getElementById('round').checked;
 const rows=DATA.filter(r=>(!q||(r.nome+' '+r.nomeCompleto+' '+r.ispb+' '+(r.compe||'')+' '+r.marca).toLowerCase().includes(q))&&(!f||r.grupo===f)&&(!t||r.tipo===t)&&(!pt||r.participacao===pt));
 document.getElementById('shown').textContent=rows.length+' exibidos';
 document.getElementById('grid').innerHTML=rows.map(r=>{{
  const src=r.svg||r.png;
  const img=src?`<div class="logo ${{dark?'dark':''}} ${{round?'round':''}}"><img loading="lazy" src="${{src}}" alt=""></div>`:`<div class="ph">${{esc(initials(r.nome))}}</div>`;
  const alts=r.grupo==='site'&&r.candidatos.length>1?`<div class="alts">`+r.candidatos.map(c=>`<a href="${{esc(c.url)}}" target="_blank" title="${{esc(c.tipo+' · '+c.formato+' · score '+c.score)}}"><img src="candidatos/${{esc(c.arquivo)}}" alt=""></a>`).join('')+`</div>`:'';
  const fonte=r.grupo==='marca'?`herdado de ${{r.herdadoDe}}`:r.fonte;
  return `<div class="card">${{img}}<div class="nm" title="${{esc(r.nomeCompleto)}}">${{esc(r.nome)}}</div>
  <div class="ispb">${{r.ispb}}${{r.compe?' · COMPE '+r.compe:''}}</div>
  <span class="tag ${{r.grupo}}">${{esc(fonte)}}</span>
  <div class="meta">${{esc(r.tipo)}}${{r.sistema?' · '+esc(r.sistema):''}}${{r.site?' · <a href="'+esc(/^https?:/.test(r.site)?r.site:'https://'+r.site)+'" target="_blank">site</a>':''}}${{r.uri?' · <a href="'+esc(r.uri)+'" target="_blank">origem</a>':''}}</div>${{alts}}</div>`;}}).join('');
}}
for(const id of ['q','fonte','tipo','part','dark','round'])document.getElementById(id).addEventListener('input',render);render();
</script></body></html>"""
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    # copia os candidatos para a pasta candidatos/ (só os referenciados)
    cdir = ROOT / "candidatos"; cdir.mkdir(exist_ok=True)
    for f in cdir.glob("*"): f.unlink()
    import shutil
    for ispb, lst in cands.items():
        if logos.get(ispb, {}).get("fonte", {}).get("tipo", "").startswith("site") and len(lst) > 1:
            for c in lst:
                if Path(c["arquivo"]).exists() and c["bytes"] <= 400_000:  # screenshots de página inteira ficam de fora
                    shutil.copyfile(c["arquivo"], cdir / Path(c["arquivo"]).name)
    print(f"index.html gerado: {com}/{total} com logo, {svg} svg; candidatos copiados: {len(list(cdir.glob('*')))}")


    # preview.html: cópia do index.html com os logos embutidos em base64 e sem os candidatos.
    # É um arquivo único, abre em qualquer navegador sem a pasta logos/ ao lado (bom para mandar por e-mail).
    import re, base64
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    def uri(m):
        path = m.group(2); mime = "image/svg+xml" if path.endswith(".svg") else "image/png"
        return f'"{m.group(1)}": "data:{mime};base64,{base64.b64encode((ROOT / path).read_bytes()).decode()}"'
    html = re.sub(r'"(svg|png)":\s*"(logos/(?:svg|png)/\d{8}\.(?:svg|png))"', uri, html)
    html = re.sub(r'"candidatos":\s*\[[^\]]*\]', '"candidatos": []', html)
    (ROOT / "preview.html").write_text(html, encoding="utf-8")
    print(f"preview.html gerado: {len(html)/1e6:.1f} MB, arquivo único")

if __name__ == "__main__": main()
