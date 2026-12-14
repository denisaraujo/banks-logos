# banks-logos

Base de logos (SVG, com fallback PNG) de **todos os participantes ativos do Pix** no Brasil, com os arquivos
nomeados pelo **ISPB** de cada participante.

```
logos/svg/00000000.svg   -> Banco do Brasil
logos/svg/00360305.svg   -> Caixa Econômica Federal
logos/png/<ispb>.png     -> só quando não há SVG disponível
```

- **Fonte da lista**: Banco Central do Brasil, *Relação de participantes do SPI* (`data/bcb/participantes-spi-AAAAMMDD.csv`).
  O BCB publica um arquivo por dia e mantém só o do dia online: `https://www.bcb.gov.br/content/estabilidadefinanceira/spi/participantes-spi-AAAAMMDD.csv`.
- **Chave**: ISPB (8 dígitos, com zeros à esquerda). É único por participante e igual à raiz do CNPJ.
- **Conferência visual**: abra `index.html` (grade com todos os participantes em 128x128, filtros por fonte, tipo e participação direta/indireta; fundo claro ou escuro).

## Arquivos de dados

| Arquivo | Conteúdo |
|---|---|
| `data/participantes.json` | Um registro por ISPB: nome, CNPJ, COMPE (quando existe), tipo de participação, tipo de instituição, sistema cooperativo, marca, site e domínios verificados no BCB. |
| `data/logos.json` | Para cada ISPB com logo: caminho do arquivo, fonte (`openfinance`, `rzmt/...`, `manual`, `marca`, `site/...`), URI de origem, SHA-256 e, para herança de marca, o ISPB de onde o logo foi herdado. |
| `data/sem_logo.json` | Participantes ainda sem logo. |
| `data/candidatos_sites.json` | Candidatos coletados nos sites oficiais (todos, com pontuação), para revisão. |
| `data/manual_logos.json` | Logos escolhidos manualmente (ISPB -> arquivo/URL). |
| `data/brand_anchors.json` | ISPB âncora de cada sistema cooperativo sem logo no Open Finance. |
| `data/site_overrides.json` | (opcional) Para um ISPB, prefixo do SHA-256 do candidato preferido, ou `null` para não usar nenhum candidato de site. |
| `data/bcb/` | Cópias brutas das bases do BCB e do diretório Open Finance usadas na geração. |

## Fontes dos logos, em ordem de prioridade

1. **Open Finance Brasil** (`CustomerFriendlyLogoUri` do diretório de participantes): SVG publicado pela própria instituição.
2. **rzmt/logos-bancos-br** (MIT): só os logos próprios, não os herdados por marca.
3. **Manual** (`data/manual_logos.json`): hoje, arquivos do repositório Tgentil/Bancos-em-SVG.
4. **Herança de marca**: cooperativas filiadas a Sicoob, Sicredi, Cresol, Unicred, Ailos, Credisis, Uniprime, Sulcredi e Sisprime
   (filiação confirmada na base Olinda do BCB) recebem o logo do sistema; empresas do mesmo conglomerado idem.
5. **Site oficial** (marcados com `revisar: true`): imagem/SVG de logo encontrado no cabeçalho do site cadastrado no BCB
   ou localizado por busca; quando o arquivo original não é acessível, screenshot 2x do elemento do logo (PNG).

## Como regenerar

```bash
python3 -I scripts/01_build_participants.py   # participantes.json a partir das bases do BCB
python3 -I scripts/03_scrape_sites.py         # candidatos via HTML estático dos sites
python3    scripts/05_playwright_logos.py     # candidatos via navegador (sites em JavaScript)
python3 -I scripts/02_collect_logos.py        # escolhe/baixa os logos e grava logos/ e data/logos.json
python3 -I scripts/06_build_index.py          # index.html
```

Os scripts 02/03/05 usam um cache local em `/tmp/claude-0/s/.../scratchpad` (ajuste a constante `CACHE` se for rodar em outra máquina).
Os clones de `rzmt/logos-bancos-br` e `Tgentil/Bancos-em-SVG` também são lidos dessa pasta (constantes `RZMT` e `TG`).

## Uso pelos devs

Os arquivos em `logos/` podem ser servidos diretamente de um servidor estático: `https://seu-servidor/logos/svg/<ISPB>.svg`.
Para saber se um ISPB tem SVG, PNG ou nada, consulte `data/logos.json` (ou verifique a existência do arquivo).

## Aviso

Os logos são marcas registradas de seus respectivos titulares e estão aqui apenas para identificação das instituições.
A origem de cada arquivo está registrada em `data/logos.json`.
