"""Baixa o Levantamento de Precos de Combustiveis da ANP (precos por posto revendedor),
da semana mais recente, e grava um JSON por estado em anp/<UF>.json.

Fonte (dados abertos, Decreto 8.777/2016):
https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/levantamento-de-precos-de-combustiveis-ultimas-semanas-pesquisadas
"""
import datetime as dt
import io
import json
import os
import re
import sys
import urllib.request

import openpyxl

PAGINA = "https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/levantamento-de-precos-de-combustiveis-ultimas-semanas-pesquisadas"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SAIDA = os.path.join(os.path.dirname(__file__), "..", "anp")

UF = {
    "ACRE": "AC", "ALAGOAS": "AL", "AMAPA": "AP", "AMAZONAS": "AM", "BAHIA": "BA", "CEARA": "CE",
    "DISTRITO FEDERAL": "DF", "ESPIRITO SANTO": "ES", "GOIAS": "GO", "MARANHAO": "MA",
    "MATO GROSSO": "MT", "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG", "PARA": "PA",
    "PARAIBA": "PB", "PARANA": "PR", "PERNAMBUCO": "PE", "PIAUI": "PI", "RIO DE JANEIRO": "RJ",
    "RIO GRANDE DO NORTE": "RN", "RIO GRANDE DO SUL": "RS", "RONDONIA": "RO", "RORAIMA": "RR",
    "SANTA CATARINA": "SC", "SAO PAULO": "SP", "SERGIPE": "SE", "TOCANTINS": "TO",
}
# nomes curtos dos produtos, usados pelo GS Auto
PRODUTO = {
    "GASOLINA COMUM": "gasolina", "GASOLINA ADITIVADA": "gasolina_aditivada", "ETANOL": "etanol",
    "DIESEL S10": "diesel_s10", "DIESEL S500": "diesel_s500", "GNV": "gnv", "GLP": "glp",
}


def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def achar_planilha():
    html = baixar(PAGINA).decode("utf-8", "replace")
    links = set(re.findall(r'href="([^"]*revendas_lpc_[^"]+\.xlsx)"', html))
    if not links:
        sys.exit("Nao achei o link da planilha por posto na pagina da ANP")

    def chave(u):  # data final da semana no nome do arquivo
        m = re.findall(r"(\d{4})_(\d{2})_(\d{2})", u)
        return m[-1] if m else ("0",)

    url = max(links, key=chave)
    return url if url.startswith("http") else "https://www.gov.br" + url


def data_excel(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.strftime("%Y-%m-%d")
    try:
        return (dt.date(1899, 12, 30) + dt.timedelta(days=int(float(v)))).isoformat()
    except (TypeError, ValueError):
        return str(v or "")


def texto(v):
    return re.sub(r"\s+", " ", str(v)).strip() if v is not None else ""


def converter(conteudo, url):
    wb = openpyxl.load_workbook(io.BytesIO(conteudo), read_only=True, data_only=True)
    ws = wb.worksheets[0]
    cab, periodo, estados = None, "", {}
    for linha in ws.iter_rows(values_only=True):
        cel = [texto(c) for c in linha]
        if cab is None:
            if cel and cel[0].upper().startswith("PER"):
                periodo = cel[0].split(":", 1)[-1].strip()
            if "CNPJ" in cel and "PRODUTO" in cel:
                cab = {nome: i for i, nome in enumerate(cel)}
            continue
        if not any(cel):
            continue
        g = lambda nome: cel[cab[nome]] if nome in cab and cab[nome] < len(cel) else ""
        uf = UF.get(g("ESTADO").upper())
        produto = PRODUTO.get(g("PRODUTO").upper())
        if not uf or not produto:
            continue
        try:
            preco = round(float(g("PREÇO DE REVENDA").replace(",", ".")), 3)
        except ValueError:
            continue
        cnpj = re.sub(r"\D", "", g("CNPJ")).zfill(14)
        postos = estados.setdefault(uf, {})
        p = postos.get(cnpj)
        if p is None:
            end = g("ENDEREÇO") + (", " + g("NÚMERO") if g("NÚMERO") else "")
            p = postos[cnpj] = {
                "cnpj": cnpj, "nome": g("FANTASIA") or g("RAZÃO"), "endereco": end,
                "bairro": g("BAIRRO"), "cep": g("CEP"), "municipio": g("MUNICÍPIO").upper(),
                "bandeira": g("BANDEIRA"), "precos": {},
            }
        p["precos"][produto] = [preco, data_excel(linha[cab["DATA DA COLETA"]])]

    if not estados:
        sys.exit("Planilha sem dados reconhecidos: o formato da ANP pode ter mudado")
    os.makedirs(SAIDA, exist_ok=True)
    resumo = {}
    for uf, postos in sorted(estados.items()):
        lista = sorted(postos.values(), key=lambda p: (p["municipio"], p["nome"]))
        with open(os.path.join(SAIDA, f"{uf}.json"), "w", encoding="utf-8") as f:
            json.dump({"periodo": periodo, "postos": lista}, f, ensure_ascii=False, separators=(",", ":"))
        resumo[uf] = {"postos": len(lista), "municipios": sorted({p["municipio"] for p in lista})}
    meta = {"periodo": periodo, "fonte": url, "gerado_em": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "estados": resumo}
    with open(os.path.join(SAIDA, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, separators=(",", ":"))
    total = sum(v["postos"] for v in resumo.values())
    print(f"{periodo}: {total} postos em {len(resumo)} estados")


if __name__ == "__main__":
    if len(sys.argv) > 1:  # arquivo local, para teste
        converter(open(sys.argv[1], "rb").read(), sys.argv[1])
    else:
        url = achar_planilha()
        print("Planilha:", url)
        converter(baixar(url), url)
