#!/usr/bin/env python3
"""Monta data/participantes.json a partir das bases do BCB.

Fontes (todas em data/bcb/):
- participantes-spi-20261214.csv  (lista oficial do SPI/Pix, 1 linha por ISPB)
- pix_participants_enriched.csv   (classificação por tipo e marca, derivada do nome)
- ParticipantesSTR.csv            (código COMPE, quando existe)
- SedesCooperativas.json          (Olinda: filiação de cada cooperativa a uma central)
- SedesBancoComMultCE.json / SedesSociedades.json (Olinda: site oficial)
- DominiosVerificados.json        (Olinda: domínios verificados por CNPJ raiz)
"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BCB = ROOT / "data" / "bcb"

SYSTEMS = [  # (regex sobre o nome da central/filiação ou do próprio nome, marca)
    (r"SICOOB", "Sicoob"), (r"SICREDI", "Sicredi"), (r"CRESOL", "Cresol"),
    (r"UNICRED", "Unicred"), (r"AILOS", "Ailos"), (r"CREDISIS", "Credisis"),
    (r"UNIPRIME", "Uniprime"), (r"SULCREDI", "Sulcredi"), (r"SISPRIME", "Sisprime"),
]

def system_of(text):
    t = (text or "").upper()
    for rx, brand in SYSTEMS:
        if re.search(rx, t):
            return brand
    return None

def main():
    spi = list(csv.DictReader(open(BCB / "participantes-spi-20261214.csv", encoding="utf-8"), delimiter=";"))
    enr = {r["ispb"]: r for r in csv.DictReader(open(BCB / "pix_participants_enriched.csv", encoding="utf-8"), delimiter=";")}
    str_rows = {r["ISPB"].strip(): r for r in csv.DictReader(open(BCB / "ParticipantesSTR.csv", encoding="utf-8-sig"))}
    coops = {r["CNPJ"]: r for r in json.load(open(BCB / "SedesCooperativas.json"))["value"]}
    sites = {}
    for f in ("SedesBancoComMultCE.json", "SedesSociedades.json"):
        for r in json.load(open(BCB / f))["value"]:
            if r.get("SITIO_NA_INTERNET"):
                sites.setdefault(r["CNPJ"], r["SITIO_NA_INTERNET"].strip().lower())
    domains = {}
    for r in json.load(open(BCB / "DominiosVerificados.json"))["value"]:
        domains.setdefault(r["CNPJ"], []).append(r["DOMINIO"].lower())

    out = []
    for r in spi:
        ispb = r["participante"].zfill(8)
        e = enr.get(ispb, {})
        coop = coops.get(ispb)
        brand = e.get("brand") or r["nomeReduzidoParticipante"]
        brand_src = e.get("brand_metodo", "")
        sistema = system_of(r["nomeParticipante"])
        if coop:
            fil = coop.get("FILIACAO") or ""
            s2 = system_of(fil) or system_of(coop.get("NOME_INSTITUICAO"))
            if s2:
                sistema = s2
        if sistema and (brand not in [b for _, b in SYSTEMS]):
            brand, brand_src = sistema, "filiacao-olinda"
        out.append({
            "ispb": ispb,
            "cnpj": r["cnpj"],
            "nome": r["nomeParticipante"].strip(),
            "nomeReduzido": r["nomeReduzidoParticipante"].strip(),
            "compe": (str_rows.get(ispb, {}).get("Número_Código") or "").strip() or None,
            "tipoParticipacaoSpi": {"DRCT": "Direta", "IDRT": "Indireta"}.get(r["tipoParticipanteSpi"], r["tipoParticipanteSpi"]),
            "modalidadePix": {"PDCT": "Provedor de Conta Transacional", "LESP": "Liquidante Especial", "GOVE": "Ente Governamental"}.get(r["modalidadeParticipacaoPix"], r["modalidadeParticipacaoPix"]),
            "inicioOperacaoSpi": r["dataHoraInicioOperacaoSpi"][:10],
            "tipoInstituicao": e.get("tipo_inst") or ("Cooperativa de Crédito" if coop else None),
            "sistemaCooperativo": sistema,
            "filiacao": (coop or {}).get("FILIACAO"),
            "marca": brand,
            "marcaMetodo": brand_src,
            "site": sites.get(ispb),
            "dominios": domains.get(ispb, []),
        })
    out.sort(key=lambda x: x["ispb"])
    (ROOT / "data" / "participantes.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print("participantes:", len(out))
    print("sistemas:", Counter(p["sistemaCooperativo"] for p in out).most_common())
    print("marcas distintas:", len({p["marca"] for p in out}))
    print("com site/dominio:", sum(1 for p in out if p["site"] or p["dominios"]))

if __name__ == "__main__":
    main()
