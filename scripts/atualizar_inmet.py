"""Baixa os avisos meteorológicos ativos do INMET (Alert-AS) e grava uma versão
compacta em inmet/avisos.json para o GS Auto (sem ícones, polígonos arredondados).
Fonte: https://apiprevmet3.inmet.gov.br/avisos/ativos (INMET, dados públicos; citar a fonte)."""
import ast, json, os, urllib.request

URL = "https://apiprevmet3.inmet.gov.br/avisos/ativos"


def baixar():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def lista(valor):
    """'riscos' e 'instrucoes' vêm como lista, texto de lista ("['a', 'b']") ou misturado."""
    itens = valor if isinstance(valor, (list, tuple)) else [valor]
    saida = []
    for x in itens:
        x = str(x or "").strip()
        if x.startswith("[") and x.endswith("]"):
            try:
                saida.extend(lista(ast.literal_eval(x)))
                continue
            except Exception:
                pass
        if x:
            saida.append(" ".join(x.split()))
    return saida


def aneis(poligono):
    g = json.loads(poligono) if isinstance(poligono, str) else poligono
    if g.get("type") == "Polygon":
        polys = [g["coordinates"]]
    elif g.get("type") == "MultiPolygon":
        polys = g["coordinates"]
    else:
        return []
    # só o anel externo de cada polígono, arredondado a ~100 m
    return [[[round(x, 3), round(y, 3)] for x, y in p[0]] for p in polys if p]


def hora_iso(texto):
    # "2026-12-21 09:03" -> horário de Brasília
    return texto.strip().replace(" ", "T") + ":00-03:00"


def main():
    dados = baixar()
    avisos, vistos = [], set()
    for grupo in ("hoje", "futuro"):
        for a in dados.get(grupo) or []:
            if str(a.get("encerrado")) == "True" or a.get("id") in vistos:
                continue
            vistos.add(a.get("id"))
            try:
                poli = aneis(a["poligono"])
            except Exception:
                continue
            if not poli:
                continue
            avisos.append({
                "id": a.get("id"),
                "descricao": a.get("descricao"),
                "severidade": a.get("severidade"),
                "cor": a.get("aviso_cor"),
                "inicio": hora_iso(a["inicio"]),
                "fim": hora_iso(a["fim"]),
                "estados": a.get("estados"),
                "riscos": lista(a.get("riscos")),
                "instrucoes": lista(a.get("instrucoes")),
                "poligonos": poli,
            })
    avisos.sort(key=lambda x: (x["inicio"], x["id"]))
    os.makedirs("inmet", exist_ok=True)
    with open("inmet/avisos.json", "w", encoding="utf-8") as f:
        json.dump({"fonte": "INMET - Avisos Meteorológicos (alertas2.inmet.gov.br)", "avisos": avisos},
                  f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(avisos)} avisos gravados")


if __name__ == "__main__":
    main()
