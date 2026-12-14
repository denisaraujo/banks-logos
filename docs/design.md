# Decisões de projeto

- **Um arquivo por ISPB**, mesmo quando várias instituições compartilham a marca (ex.: 300 cooperativas Sicoob):
  simplifica o consumo (`/logos/svg/<ISPB>.svg`) e custa pouco (SVGs pequenos). `data/logos.json` registra de quem o logo foi herdado.
- **SVG como formato principal; PNG só quando não há vetor.** Não vetorizamos PNG automaticamente (gera marca alterada e qualidade ruim).
- **Proveniência por arquivo** (URI, SHA-256, fonte) para permitir auditoria e atualização.
- **Lista oficial do BCB (SPI) como universo**, não a BrasilAPI (defasada meses) nem listas de terceiros.
- **Herança de marca via filiação** (Olinda `SedesCooperativas.FILIACAO`), não só pelo nome: pega cooperativas cujo nome não cita o sistema.
- **Candidatos de site marcados para revisão humana**: a página `index.html` mostra o escolhido e as alternativas.
