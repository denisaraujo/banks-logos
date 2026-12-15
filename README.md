# banks-logos

Banco de imagens com o **logo de todos os participantes ativos do Pix** no Brasil, em SVG (com fallback em PNG),
nomeados **apenas pelo ISPB** de cada participante.

```
logos/svg/00360305.svg   → Caixa Econômica Federal
logos/svg/00000000.svg   → Banco do Brasil
logos/svg/60701190.svg   → Itaú Unibanco
logos/png/<ispb>.png     → só existe quando não há SVG disponível
logos/png-128/<ispb>.png → TODOS os logos rasterizados em 128x128 (também 256 e 512)
```

Base: lista oficial do Banco Central (**839 participantes em 14/12/2026**). Cobertura atual: **782 com logo**
(645 em SVG, 137 só em PNG) e 57 sem logo. Todos os SVGs passaram por um **sanitizador** (seção 3.1) e todos os
782 logos existem também em PNG rasterizado, em 128, 256 e 512 px, para quem preferir não servir SVG.

---

## 1. Como usar

### Servir os logos a partir de um servidor próprio

A pasta `logos/` é autossuficiente. Copie-a para qualquer servidor de arquivos estáticos (nginx, S3, CDN interna) e
monte a URL pelo ISPB:

```
https://seu-servidor/logos/svg/<ISPB>.svg
https://seu-servidor/logos/png/<ISPB>.png
```

Regras:

- O ISPB tem **8 dígitos, com zeros à esquerda** (`00000000` é o Banco do Brasil). Ele é único por participante e
  coincide com a raiz do CNPJ em 100% dos casos.
- Para cada ISPB existe **no máximo um** arquivo: ou `svg/<ispb>.svg` ou `png/<ispb>.png`, nunca os dois.
- Para saber se um ISPB tem logo, e em que formato, consulte `data/logos.json` (abaixo) ou simplesmente teste a
  existência do arquivo.
- Participantes sem logo estão em `data/sem_logo.json`. Mostre um placeholder (iniciais do nome, por exemplo).
- Se preferir **não servir SVG** no app (ver seção 3.1), use `logos/png-128/`, `logos/png-256/` ou `logos/png-512/`:
  lá existe um PNG para **todos** os 782 ISPBs com logo, quadrado, fundo transparente, logo centralizado.
  É o caminho mais simples: um só formato, um só diretório, sem decisão por arquivo.

Se for servir os SVGs, use estes cabeçalhos HTTP (defesa em profundidade, mesmo com os arquivos já sanitizados):

```
Content-Type: image/svg+xml
X-Content-Type-Options: nosniff
Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src data:
Content-Disposition: inline
```

e exiba-os sempre via `<img src>` (ou `background-image`), nunca por `<svg>` inline nem `<object>`/`<iframe>`:
dentro de `<img>` o navegador não executa script, não carrega recursos externos e não propaga eventos.

### Conferir visualmente

Abra `index.html` no navegador. É uma grade com os 839 participantes em 128x128, com:

- busca por nome, ISPB ou código COMPE;
- filtro por **fonte** do logo (Open Finance, rzmt, manual, herança de marca, site oficial, sem logo);
- filtro por tipo de instituição e por participação direta/indireta no SPI;
- opção **fundo escuro**, para logos brancos sobre transparente;
- opção **máscara redonda**, que recorta cada logo em círculo, como o app vai exibir (seção 3.2);
- para os logos vindos de sites oficiais, as miniaturas dos **candidatos alternativos** encontrados na mesma
  página (pasta `candidatos/`), para você escolher outro se o automático errou.

O `index.html` carrega os arquivos de `logos/` e `candidatos/` por caminho relativo. Se o navegador bloquear
arquivos locais, sirva a pasta com qualquer servidor estático (`python3 -m http.server`, por exemplo).

**Para mandar a alguém** (PO, segurança, design): use o `preview.html`. É a mesma página com os 782 logos
embutidos dentro do próprio arquivo (6 MB), sem as miniaturas dos candidatos. Abre com duplo clique em qualquer
máquina, sem precisar da pasta `logos/` nem do repositório.

---

## 2. Dados

| Arquivo | O que é |
|---|---|
| `data/participantes.json` | Um registro por ISPB (839): nome, nome reduzido, CNPJ, COMPE (quando existe), tipo de participação no SPI (direta/indireta), modalidade Pix, data de início, tipo de instituição, sistema cooperativo, filiação (central), marca, site e domínios verificados no BCB. |
| `data/logos.json` | Para cada ISPB com logo (782): caminho do arquivo e **proveniência**: `fonte.tipo`, URI de origem, SHA-256 e, no caso de herança de marca, o ISPB de onde o logo foi copiado (`herdadoDe`). Logos de site trazem `revisar: true`. SVGs trazem `sanitizado: true` e `sha256Arquivo`; todos trazem `raster` com os caminhos dos PNGs em 512/256/128. |
| `data/fundo_estendido.json` | Quais logos tiveram o fundo estendido ao quadrado (seção 3.2), com a cor, e o motivo da decisão para cada um dos 782. |
| `data/fundo_overrides.json` | Decisões manuais da seção 3.2: `"<ispb>": "#rrggbb"` força a cor; `null` impede a extensão. |
| `data/svg_sanitizacao.json` | Relatório do sanitizador (seção 3.1): por SVG, o que foi removido, tamanho antes/depois e SHA-256. |
| `data/sem_logo.json` | Os 57 participantes ainda sem logo, com os mesmos campos de `participantes.json`. |
| `data/manual_logos.json` | Escolhas manuais: ISPB → arquivo (ou URL) e nota. Entradas com `"forcar": true` passam na frente de todas as outras fontes (é o caso do logo oficial da Caixa, em `data/manual/00360305.svg`). |
| `data/brand_anchors.json` | Para sistemas cooperativos sem logo no Open Finance, o ISPB "âncora" de onde as filiadas herdam o logo (Credisis, Uniprime, Sulcredi). |
| `data/site_overrides.json` | Para logos vindos de sites: ISPB → prefixo do SHA-256 do candidato preferido, ou `null` para não usar nenhum candidato daquele site. |
| `data/candidatos_sites.json` | Todos os candidatos coletados nos sites oficiais, com pontuação, formato, tamanho e caminho no cache. |
| `data/candidatos_validacao.json` | Resultado da validação visual de cada candidato (renderiza? está vazio? é todo branco? é minúsculo?). |
| `data/sites_manuais.json`, `data/sites_descobertos.json`, `data/sites_manuais_descobertos.json` | Sites oficiais informados à mão ou localizados por busca para participantes sem site cadastrado no BCB. |
| `data/bcb/` | Cópias brutas das bases usadas na geração (ver seção 4). Permitem regerar tudo sem rede. |
| `data/manual/` | Logos fornecidos diretamente pela instituição, também nomeados só pelo ISPB. |

Exemplo de registro em `data/logos.json`:

```json
"00360305": {
  "svg": "logos/svg/00360305.svg",
  "png": null,
  "fonte": {
    "tipo": "manual",
    "uri": "data/manual/00360305.svg",
    "sha256": "f0e79d79…",
    "nota": "Fornecido pela Caixa (light icon.svg), substitui o logo do Open Finance"
  }
}
```

Valores de `fonte.tipo`:

| `fonte.tipo` | Quantidade | Significado |
|---|---|---|
| `marca` | 511 | Logo herdado de outro ISPB da mesma marca (ver seção 3). |
| `site/...` | 144 | Capturado no site oficial da instituição. O sufixo diz como: `img` (imagem com "logo" no nome), `svg-inline` ou `pw-svg` (SVG embutido na página), `pw-shot-*` (screenshot 2x do elemento do logo, PNG), `apple-touch-icon`, `icon`, `og:image`. **Marcados para revisão.** |
| `openfinance` | 67 | SVG publicado pela própria instituição no diretório do Open Finance Brasil. |
| `rzmt/...` | 51 | Copiado do repositório [rzmt/logos-bancos-br](https://github.com/rzmt/logos-bancos-br) (MIT), apenas logos próprios da instituição. |
| `manual` | 9 | Escolhido à mão: o logo da Caixa e arquivos do repositório [Tgentil/Bancos-em-SVG](https://github.com/Tgentil/Bancos-em-SVG). |

---

## 3. De onde vieram os logos

Ordem de prioridade do pipeline (a primeira fonte que tiver o logo vence):

0. **Manual forçado** (`"forcar": true` em `manual_logos.json`): logo oficial fornecido pela própria instituição.
1. **Open Finance Brasil**: campo `CustomerFriendlyLogoUri` do diretório público de participantes
   (`https://data.directory.openbankingbrasil.org.br/participants`), indexado pela raiz do CNPJ, que é o ISPB.
   É a melhor fonte: SVG publicado pela própria instituição para ser exibido por terceiros.
2. **rzmt/logos-bancos-br**: coleção aberta já nomeada por ISPB. Só aproveitamos os logos próprios, não os que
   o projeto herda por marca (fazemos nossa própria herança, mais completa).
3. **Manual**: arquivos escolhidos à mão, hoje do repositório Tgentil/Bancos-em-SVG (Credisis, Uniprime, Sulcredi,
   Banco Topázio, Banco Industrial do Brasil, Bees, Conta Simples, UzziPay).
4. **Herança de marca**: 539 dos 839 participantes são cooperativas de crédito, e 516 delas pertencem a sistemas
   com marca única. A filiação foi confirmada na base Olinda do BCB (`SedesCooperativas.FILIACAO`), não só pelo nome,
   o que pega cooperativas cujo nome não cita o sistema. Cada filiada recebe uma cópia do logo do sistema:

   | Sistema | Participantes |
   |---|---|
   | Sicoob | 302 |
   | Sicredi | 97 |
   | Cresol | 53 |
   | Unicred | 25 |
   | Ailos | 14 |
   | Credisis | 12 |
   | Uniprime | 9 |
   | Sulcredi | 3 |
   | Sisprime | 1 |

   A mesma regra vale para empresas do mesmo conglomerado com a mesma marca (ex.: Banco Pan e Pan Financeira).
5. **Site oficial**: para o que sobrou, o pipeline visita o site cadastrado no BCB (ou localizado por busca),
   primeiro com HTML estático e depois com navegador (Playwright) para sites em JavaScript. Coleta imagens e SVGs
   com "logo" no nome ou posicionados no cabeçalho, ícones (`apple-touch-icon`, `favicon`) e `og:image`; quando o
   arquivo original não é acessível, tira um screenshot 2x do elemento. Cada candidato é renderizado e validado
   (descarta quebrado, vazio, minúsculo ou branco sobre transparente), recebe bônus se o nome da marca aparece na
   URL e penalidade se parece marca de terceiro (Visa, Elo, WhatsApp, Instagram, etc.). O melhor é escolhido,
   mas **é a fonte menos confiável**: confira na página e corrija com `site_overrides.json`.

### Por que 57 ficaram sem logo

São instituições de pagamento, SCDs e cooperativas pequenas cujo site não existe, está fora do ar, bloqueia acesso
automatizado (Cloudflare, CloudFront) ou não tem nenhuma imagem de logo (só texto). A lista completa, com o site
conhecido de cada uma, está em `data/sem_logo.json`. Para adicionar um logo a qualquer delas, use
`data/manual_logos.json` (seção 5).

---

### 3.1 Segurança dos SVGs (sanitização)

SVG é XML e, em tese, pode carregar `<script>`, eventos `onload`, `<foreignObject>` com HTML, referências a URLs
externas (`<image href="https://...">`, `<use>`, `@import` em CSS) e entidades XML que explodem o parser.
Nada disso é executado quando o SVG é exibido via `<img>`, mas como estes arquivos vão para o app de um banco,
o repositório **não confia na origem**: todo SVG passa por `scripts/08_sanitize_svg.py`, que reconstrói o arquivo
só com o que está numa **lista de permissão** (allowlist) e **falha** em qualquer item proibido.

O que o sanitizador faz:

| Regra | Resultado |
|---|---|
| Elementos fora da allowlist de desenho (`svg path g rect circle ellipse line polyline polygon text tspan defs use symbol clipPath mask linearGradient radialGradient stop pattern image title desc style filter fe*`...) | **removidos** |
| `<script>`, `<a>`, `<foreignObject>`, `<iframe>`, `<object>`, `<embed>`, `<set>`, `<animate*>` | arquivo **rejeitado** |
| Qualquer atributo `on*` (`onload`, `onclick`...) | arquivo **rejeitado** |
| `href`/`xlink:href` que não seja `#id` interno ou `data:image/png|jpeg|gif|webp;base64,...` (inclui `javascript:`, `http(s):`, `data:image/svg+xml`) | arquivo **rejeitado** |
| CSS com `@import`, `expression(`, `behavior:`, `-moz-binding` ou `url(` que não aponte para `#id` interno | arquivo **rejeitado** |
| `<!ENTITY>` no DOCTYPE (billion laughs / XXE) | arquivo **rejeitado** |
| Comentários, processing instructions, `<metadata>`, elementos e atributos de outros namespaces (Inkscape, Sodipodi, Adobe, RDF) e atributos desconhecidos | **removidos** |
| Parser XML com `resolve_entities=False`, `no_network=True`, `load_dtd=False` | nunca busca nada na rede |

Resultado na base atual: **645 arquivos sanitizados, 0 rejeitados**, 45 com algo removido (só lixo de editor:
atributos Inkscape/Sodipodi, `data-name`, `enable-background`, `<metadata>` RDF). O relatório por arquivo está em
`data/svg_sanitizacao.json` (o que foi removido, bytes antes/depois, SHA-256 do arquivo final), e cada entrada de
`data/logos.json` ganhou `sanitizado: true` e `sha256Arquivo` (hash do arquivo que está em `logos/svg/`, para o
app verificar integridade se quiser). Os únicos `<image>` restantes são 8 PNGs embutidos em base64, inspecionados
individualmente. Antes e depois da sanitização, os 645 SVGs foram renderizados a 128 px no Chromium e comparados
pixel a pixel: **zero diferenças**.

`scripts/test_sanitize.py` exercita o sanitizador com 13 SVGs maliciosos (script, `onload`, href externo,
`javascript:`, `foreignObject`, link, entidade XML, `@import`, `url()` externo, `animate`, SVG embutido em data URI)
e 4 benignos; todos os maliciosos têm de ser rejeitados.

Nos PNGs rasterizados, os 137 logos que só existiam em PNG foram redimensionados para o quadrado; 130 deles
tinham original menor que 512 px e foram **ampliados** (`raster.originalPx` em `data/logos.json` guarda o tamanho
original). Oito têm original menor que 128 px e ficam visivelmente borrados (o pior é 11703662, Travelex, com um
ícone de 16 px); para esses vale buscar um arquivo melhor com a instituição.

Mesmo assim, a recomendação para o app é a mais conservadora: **sirva os PNGs rasterizados** de `logos/png-128/`
(ou 256/512), gerados a partir dos SVGs já sanitizados por `scripts/09_rasterize.py`. PNG é um bitmap, não tem
superfície de ataque de script, e dispensa a discussão com a segurança. O SVG fica disponível para quem precisar
de escala arbitrária.

---

### 3.2 Logos retangulares: fundo estendido ao quadrado

Muitos logos são um retângulo largo de cor sólida (fundo preto, azul, verde, branco) com a marca dentro. Encaixado
num quadrado ou numa máscara redonda, esse retângulo fica centralizado com duas faixas vazias, acima e abaixo.
O `scripts/10_square_background.py` resolve isso **estendendo a cor do retângulo ao quadrado inteiro**:

- renderiza cada logo em 512x512 e mede a caixa do conteúdo;
- considera candidato quem não é quadrado (proporção fora de 0,87 a 1,15), tem a caixa preenchida (≥ 90% opaca)
  e tem as duas bordas que serão estendidas (topo e base, para logos largos; esquerda e direita, para altos)
  opacas e de uma única cor (cantos arredondados são tolerados);
- SVG: envolve o original num novo `<svg>` quadrado com um `<rect>` da cor e o original centralizado. O desenho
  original não é tocado;
- PNG: nova imagem quadrada preenchida com a cor, com o original centralizado;
- grava `fundoEstendido: "#rrggbb"` na entrada do ISPB em `data/logos.json`.

A regra automática é conservadora: quando o texto encosta na borda ou a cor varia um pouco, ela recusa. Para esses
casos existe `data/fundo_overrides.json`, onde a cor é informada à mão (`null` proíbe a extensão, útil para logos
com gradiente ou duas cores de fundo, como Poupex, Villela e Alfa). Hoje são **98 logos com fundo estendido**
(59 pela regra, 39 por override). O relatório completo, com o motivo da decisão para cada um dos 782, fica em
`data/fundo_estendido.json`. Confira o efeito com a opção **máscara redonda** do `index.html`.

Logos que são uma marca solta sobre fundo transparente (a maioria) não são alterados: não há cor a estender.
Para eles o app deve desenhar o próprio fundo (branco ou a cor que quiser) sob a máscara.

---

## 4. A lista de participantes

Fonte: Banco Central do Brasil, **Relação de participantes do SPI** (Sistema de Pagamentos Instantâneos).

- URL: `https://www.bcb.gov.br/content/estabilidadefinanceira/spi/participantes-spi-AAAAMMDD.csv`
  (o BCB publica um arquivo por dia e mantém online **só o do dia**; a cópia usada está em
  `data/bcb/participantes-spi-20261214.csv`).
- Colunas: `participante` (ISPB), `cnpj`, `nomeParticipante`, `nomeReduzidoParticipante`,
  `modalidadeParticipacaoPix`, `tipoParticipanteSpi`, `dataHoraInicioOperacaoSpi`.
- 839 linhas, 839 ISPBs distintos; 214 participantes diretos e 625 indiretos.
- A lista **não traz o código COMPE** (3 dígitos). Ele foi cruzado com a lista do STR
  (`data/bcb/ParticipantesSTR.csv`): só 241 dos 839 têm COMPE, por isso o ISPB é a chave.
- A lista encolheu ao longo de 2026 (eram 926 no fim de 2025), principalmente por fusões de cooperativas.
  A BrasilAPI (`/api/pix/v1/participants`) está meses defasada e por isso não foi usada.

Outras bases em `data/bcb/`: `lista-participantes-instituicoes-em-adesao-pix-20261214.csv` (segunda lista do
BCB, com tipo de instituição), `SedesCooperativas.json` (filiação das cooperativas), `SedesBancoComMultCE.json` e
`SedesSociedades.json` (site oficial), `DominiosVerificados.json` (domínios verificados por CNPJ), todos da API
Olinda do BCB, e `openfinance-participants-20261214.json` (diretório do Open Finance).

---

## 5. Manutenção

### Trocar o logo de um ISPB

1. Salve o arquivo como `data/manual/<ISPB>.svg` (ou `.png`).
2. Em `data/manual_logos.json`, adicione:
   ```json
   "<ISPB>": {"file": "data/manual/<ISPB>.svg", "nota": "de onde veio", "forcar": true}
   ```
   Sem `forcar`, a entrada só é usada se nenhuma fonte anterior (Open Finance, rzmt) tiver o logo.
3. Rode `python3 -I scripts/02_collect_logos.py` e `python3 -I scripts/06_build_index.py`.

### Escolher outro candidato de site

Na página, passe o mouse nas miniaturas do card para ver tipo, formato e pontuação, e clique para abrir o original.
Em `data/site_overrides.json`, coloque o ISPB e os primeiros caracteres do SHA-256 do candidato (o nome do arquivo em
`candidatos/` é `<ispb>-<sha12>.<ext>`), ou `null` para descartar todos. Depois rode os scripts 02 e 06.

### Atualizar quando o BCB mudar a lista

```bash
# 1. baixe a lista do dia e as bases Olinda para data/bcb/ (ajuste a data no nome do arquivo)
curl -o data/bcb/participantes-spi-AAAAMMDD.csv \
  https://www.bcb.gov.br/content/estabilidadefinanceira/spi/participantes-spi-AAAAMMDD.csv
curl -o data/bcb/ParticipantesSTR.csv https://www.bcb.gov.br/content/estabilidadefinanceira/str1/ParticipantesSTR.csv
curl -o data/bcb/openfinance-participants-AAAAMMDD.json https://data.directory.openbankingbrasil.org.br/participants
# SedesCooperativas, SedesBancoComMultCE, SedesSociedades, DominiosVerificados:
#   https://olinda.bcb.gov.br/olinda/servico/Instituicoes_em_funcionamento/versao/v1/odata/<Entidade>?$top=10000&$format=json

# 2. rode o pipeline
python3 -I scripts/01_build_participants.py   # participantes.json
python3 -I scripts/03_scrape_sites.py         # candidatos por HTML estático
python3    scripts/05_playwright_logos.py     # candidatos por navegador (precisa de playwright + chromium)
python3    scripts/07_validate_candidates.py  # valida os candidatos renderizando-os
python3 -I scripts/02_collect_logos.py        # escolhe e grava logos/ e data/logos.json
python3    scripts/10_square_background.py    # estende o fundo dos logos retangulares ao quadrado (playwright + chromium)
python3 -I scripts/08_sanitize_svg.py         # sanitiza logos/svg/ in loco; sai com erro se algum for rejeitado
python3    scripts/09_rasterize.py            # PNGs em logos/png-512, png-256 e png-128 (playwright + chromium)
python3 -I scripts/06_build_index.py          # index.html, preview.html e candidatos/
python3 -I scripts/test_sanitize.py           # (opcional) testes do sanitizador
```

O passo 08 é obrigatório antes de publicar: um arquivo rejeitado vai para `data/rejeitados/` e o script termina
com código 1. O passo 02 regrava os SVGs a partir das fontes originais (não sanitizadas), por isso 10 e 08 vêm
depois dele, e 08 por último entre os que alteram SVG.

Os scripts 01 e 02 apontam para os nomes de arquivo com a data `20261214`; troque a data neles ao atualizar.
Os scripts 02, 03, 05 e 07 usam um cache local (constante `CACHE`) e os clones de `rzmt/logos-bancos-br` e
`Tgentil/Bancos-em-SVG` (constantes `RZMT` e `TG`); ajuste os caminhos para a sua máquina.
O `pix_participants_enriched.csv` em `data/bcb/` (classificação por tipo e marca derivada dos nomes) foi gerado
uma vez e é lido pelo script 01; ao atualizar a lista, as novas instituições entram com tipo inferido pela base
de cooperativas e marca igual ao nome reduzido.

Dependências: Python 3.11+, `beautifulsoup4`, `lxml`, `pillow`, `playwright` (e um Chromium para o script 05/07).

---

## 6. Estrutura do repositório

```
logos/svg/<ispb>.svg        645 logos em SVG                      ← o produto
logos/png/<ispb>.png        137 logos só em PNG                   ← o produto
logos/png-128/<ispb>.png    782 logos rasterizados 128x128        ← alternativa sem SVG
logos/png-256/<ispb>.png    782 logos rasterizados 256x256
logos/png-512/<ispb>.png    782 logos rasterizados 512x512
data/participantes.json     os 839 participantes
data/logos.json             índice ISPB → arquivo + proveniência + sha256 + caminhos dos PNGs
data/svg_sanitizacao.json   relatório da sanitização, por arquivo
data/fundo_estendido.json   logos com fundo estendido ao quadrado e motivos
data/fundo_overrides.json   decisões manuais do fundo estendido
data/sem_logo.json          os 57 sem logo
data/manual/<ispb>.svg      logos fornecidos pela instituição
data/manual_logos.json      escolhas manuais
data/brand_anchors.json     âncoras de marca dos sistemas cooperativos
data/site_overrides.json    correções dos logos vindos de sites
data/candidatos_*.json      candidatos coletados e validação
data/sites_*.json           sites localizados para quem não tinha
data/bcb/                   bases brutas do BCB e do Open Finance (14/12/2026)
candidatos/                 miniaturas alternativas, só para a página de conferência
index.html                  página de conferência (128x128)
preview.html                a mesma página em arquivo único, com os logos embutidos (para enviar)
scripts/                    pipeline de geração (tabela abaixo)
docs/design.md              decisões de projeto
```

### Scripts

| Script | O que faz | Lê | Grava | No pipeline? |
|---|---|---|---|---|
| `01_build_participants.py` | Junta a lista SPI, a lista STR (COMPE), as bases Olinda e o Open Finance num registro por ISPB; classifica tipo, sistema cooperativo e marca. | `data/bcb/*` | `data/participantes.json` | sim, 1º |
| `03_scrape_sites.py` | Baixa o HTML estático do site de cada participante sem logo e extrai candidatos (`<img>`, `<svg>`, ícones, `og:image`). | `participantes.json`, `sites_*.json` | `data/candidatos_sites.json`, cache local | sim, 2º |
| `04_discover_sites.py` | Tentativa de descobrir o site de quem não tinha via busca web. **Não é usado**: o buscador bloqueou as consultas; os sites foram localizados à mão em `data/sites_manuais*.json`. | `participantes.json` | `data/sites_descobertos.json` | não |
| `05_playwright_logos.py` | Abre os mesmos sites num Chromium (páginas que montam o logo via JavaScript), captura imagens e SVGs do cabeçalho e screenshots dos elementos. | `participantes.json`, `sites_*.json` | `data/candidatos_sites.json` (entradas `pw-*`) | sim, 3º |
| `07_validate_candidates.py` | Renderiza cada candidato e classifica: ok, quebrado, vazio, branco (logo branco sobre transparente), minúsculo. | `candidatos_sites.json` | `data/candidatos_validacao.json` | sim, 4º |
| `02_collect_logos.py` | Escolhe o logo final de cada ISPB na ordem de prioridade (manual forçado, Open Finance, rzmt, manual, herança de marca, site) e grava os arquivos. | tudo acima, `manual_logos.json`, `brand_anchors.json`, `site_overrides.json`, clones rzmt/Tgentil | `logos/svg/`, `logos/png/`, `data/logos.json`, `data/sem_logo.json` | sim, 5º |
| `10_square_background.py` | Detecta logos retangulares de fundo sólido e estende a cor ao quadrado (seção 3.2). | `logos/svg/`, `logos/png/`, `fundo_overrides.json` | `logos/svg/` e `logos/png/` (in loco), `data/fundo_estendido.json`, `logos.json` (`fundoEstendido`) | sim, 6º |
| `08_sanitize_svg.py` | Sanitiza todos os SVGs por allowlist (seção 3.1); rejeita o que tiver item proibido e sai com erro. | `logos/svg/` | `logos/svg/` (in loco), `data/svg_sanitizacao.json`, `data/rejeitados/`, `logos.json` (`sanitizado`, `sha256Arquivo`) | sim, 7º |
| `09_rasterize.py` | Renderiza cada logo no Chromium e gera os PNGs quadrados em 512, 256 e 128 px. | `logos/svg/`, `logos/png/` | `logos/png-512/`, `png-256/`, `png-128/`, `logos.json` (`raster`) | sim, 8º |
| `06_build_index.py` | Gera a página de conferência e copia as miniaturas dos candidatos alternativos. | `participantes.json`, `logos.json`, `candidatos_sites.json` | `index.html`, `preview.html`, `candidatos/` | sim, 9º |
| `test_sanitize.py` | Testa o sanitizador com SVGs maliciosos e benignos. | — | — | opcional |

A numeração dos scripts reflete a ordem em que foram escritos, não a de execução; siga a coluna "No pipeline?".

---

## 7. Aviso

Os logos são marcas registradas de seus respectivos titulares e estão aqui unicamente para identificação das
instituições participantes do Pix. A origem de cada arquivo está registrada em `data/logos.json`. Os logos não
foram alterados visualmente, com uma exceção declarada: nos 98 logos retangulares da seção 3.2 a cor de fundo foi
estendida ao quadrado, sem tocar no desenho. A sanitização remove apenas metadados, comentários e atributos de
editor (seção 3.1), e quando o original era PNG ele foi mantido como PNG, sem vetorização. Os PNGs de `png-128/256/512` são
renderizações fiéis dos arquivos originais.
