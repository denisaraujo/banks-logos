#!/usr/bin/env python3
"""Renderiza no navegador todos os candidatos (data/candidatos_sites.json) e os logos manuais, e grava
data/candidatos_validacao.json {sha256: {ok, w, h, alpha, branco, escuro, motivo}}. Usado pelo 02 para descartar
candidatos quebrados, vazios, minúsculos ou brancos sobre transparente."""
import json, asyncio, subprocess, time, sys, html
from urllib.parse import quote
from pathlib import Path
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parents[1]; DATA = ROOT / "data"
CACHE = Path("/tmp/claude-0/s/631731976289/scratchpad/site-cache")
PORT = 8766

async def main():
    cands = json.load(open(DATA / "candidatos_sites.json"))
    files = {}
    for lst in cands.values():
        for c in lst: files[c["sha256"]] = c["arquivo"]
    manual = json.load(open(DATA / "manual_logos.json")) if (DATA / "manual_logos.json").exists() else {}
    # serve a pasta raiz (/) para alcançar caminhos absolutos
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1", "--directory", "/"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    items = [(h, f) for h, f in files.items()] + [("manual:" + k, v["file"]) for k, v in manual.items() if not v["file"].startswith("http")]
    page_html = "<html><body>" + "".join(f'<img data-k="{html.escape(h)}" src="http://127.0.0.1:{PORT}{quote(f)}">' for h, f in items) + "</body></html>"
    tmp = ROOT / "data" / "_validacao.html"; tmp.write_text(page_html)
    try:
        async with async_playwright() as pw:
            b = await pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
            p = await b.new_page()
            await p.goto(f"http://127.0.0.1:{PORT}{tmp}")
            await p.wait_for_timeout(1000)
            res = await p.evaluate("""async ()=>{
              const out={};
              for (const img of document.images) {
                const k=img.dataset.k;
                if(!img.complete) await new Promise(r=>{img.onload=r;img.onerror=r;setTimeout(r,8000)});
                if(!img.naturalWidth){ out[k]={ok:false,motivo:'quebrado'}; continue; }
                const w=img.naturalWidth,h=img.naturalHeight;
                const c=document.createElement('canvas'); c.width=64;c.height=64; const g=c.getContext('2d');
                let alpha=0,branco=0,escuro=0;
                try{ g.drawImage(img,0,0,64,64); const d=g.getImageData(0,0,64,64).data; for(let i=0;i<d.length;i+=4){ if(d[i+3]>20){alpha++; const l=(d[i]+d[i+1]+d[i+2])/3; if(d[i]>225&&d[i+1]>225&&d[i+2]>225)branco++; else if(l<110)escuro++;} } }catch(e){ out[k]={ok:false,motivo:'canvas'}; continue; }
                let motivo=null;
                const opaco = alpha>=4000; if (w<16||h<16) motivo='minusculo'; else if (alpha<60) motivo='vazio'; else if (opaco && branco/alpha>0.985) motivo='vazio'; else if (!opaco && branco/alpha>0.9) motivo='branco'; else if (w/h>8||h/w>8) motivo='proporcao';
                out[k]={ok:!motivo,motivo,w,h,alpha,branco,escuro};
              } return out; }""")
            await b.close()
    finally:
        srv.terminate(); tmp.unlink(missing_ok=True)
    (DATA / "candidatos_validacao.json").write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding="utf-8")
    from collections import Counter
    print("validados:", len(res), Counter(v.get("motivo") or "ok" for v in res.values()))
    for k, v in res.items():
        if k.startswith("manual:") and not v["ok"]: print("manual ruim:", k, v)

if __name__ == "__main__": asyncio.run(main())
