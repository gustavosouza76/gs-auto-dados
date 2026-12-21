# gs-auto-dados

Dados públicos usados pelo conector GS Auto (modo carro por voz).

## anp/

Preços de combustíveis por posto, do Levantamento de Preços de Combustíveis da ANP
(dados abertos, semana mais recente). Um arquivo por estado (`anp/SP.json`, `anp/RS.json`...)
e um resumo em `anp/meta.json`.

- Fonte: [ANP, últimas semanas pesquisadas](https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/levantamento-de-precos-de-combustiveis-ultimas-semanas-pesquisadas)
- Atualização: GitHub Actions, aos sábados e segundas às 9h (Brasília), arquivo `.github/workflows/anp.yml`.
- A ANP pesquisa uma amostra (cerca de 7 mil postos em 386 cidades). Postos fora da amostra não têm preço aqui.
- Cada posto: `cnpj`, `nome`, `endereco`, `bairro`, `cep`, `municipio`, `bandeira` e `precos`
  (`produto: [preço em R$, data da coleta]`). Produtos: gasolina, gasolina_aditivada, etanol,
  diesel_s10, diesel_s500, gnv, glp (R$ por 13 kg).
