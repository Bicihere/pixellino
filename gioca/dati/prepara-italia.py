#!/usr/bin/env python3
"""Prepara gioca/italia.json, la carta d'Italia di "Esplora l'Italia" (si usa sul PC di sviluppo, non sul
computer della bambina, che non ha la rete).

    python3 gioca/dati/prepara-italia.py CARTELLA_DATI

Scarica in CARTELLA_DATI i file che mancano, poi scrive gioca/italia.json:
- regioni e province: confini ISTAT al 1° gennaio 2026, nella versione TopoJSON di openpolis
  (github.com/openpolis/geojson-italy, CC BY 4.0). I confini in comune tra due province sono gli stessi
  "archi", così semplificati restano attaccati;
- capoluoghi: OpenStreetMap (nodi con capital=4 o 6), © OpenStreetMap contributors, ODbL;
- laghi (con le isole): OpenStreetMap, come sopra;
- fiumi e paesi vicini: Natural Earth (pubblico dominio).

Le parole (articoli, cose da raccontare, montagne) non sono qui: sono in gioca/luoghi.toml, scritto a mano.
"""

from __future__ import annotations

import json
import math
import sys
import tomllib
import urllib.parse
import urllib.request
from pathlib import Path

QUI = Path(__file__).resolve().parent
USCITA = QUI.parent / "italia.json"
LUOGHI = QUI.parent / "luoghi.toml"

OPENPOLIS = "https://raw.githubusercontent.com/openpolis/geojson-italy/master/topojson/limits_IT_all.topo.json"
NATURAL_EARTH = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
OVERPASS = "https://overpass-api.de/api/interpreter"

PRECISIONE = 10000        # coordinate salvate in decimillesimi di grado (circa 10 metri)
TOLLERANZA = 0.0010       # semplificazione dei confini, in gradi (circa 100 metri)
TOLLERANZA_LAGHI = 0.0005
TOLLERANZA_ESTERO = 0.006
RIQUADRO = (-2.0, 31.0, 28.0, 52.0)  # lon/lat: i paesi vicini si tagliano qui (oltre i bordi dello schermo)
COS = math.cos(math.radians(42))      # per semplificare in modo uguale nelle due direzioni

FIUMI = ["Po", "Tevere", "Adige", "Arno", "Adda", "Ticino", "Oglio", "Mincio", "Tanaro", "Dora Baltea", "Piave",
         "Reno", "Volturno", "Ofanto", "Simeto"]
PAESI_SOLO_FUORI = {"Italia"}
# Nodi di OpenStreetMap segnati per sbaglio come capoluoghi
NON_CAPOLUOGHI = {"Cornalba"}
# Capoluoghi che in OpenStreetMap non hanno il segno capital=4/6 (Roma ha capital=yes): nome, lon, lat, regionale
CAPOLUOGHI_AGGIUNTI = {"Roma": ("Roma", 12.4829, 41.8933, True),
                       "Verbano-Cusio-Ossola": ("Verbania", 8.5516, 45.9214, False)}


# --- scaricare ------------------------------------------------------------------------------------------
def scarica(url: str, file: Path, dati: bytes | None = None) -> Path:
    if not file.exists():
        print(f"scarico {file.name}...", file=sys.stderr)
        richiesta = urllib.request.Request(url, data=dati, headers={"User-Agent": "pixellino-esplora/1"})
        with urllib.request.urlopen(richiesta, timeout=300) as risposta:
            file.write_bytes(risposta.read())
    return file


def overpass(domanda: str, file: Path) -> dict:
    scarica(OVERPASS, file, urllib.parse.urlencode({"data": domanda}).encode())
    return json.loads(file.read_text(encoding="utf-8"))


# --- geometria ---------------------------------------------------------------------------------------
def semplifica(punti: list, tolleranza: float) -> list:
    """Douglas-Peucker (senza ricorsione): tiene il primo e l'ultimo punto."""
    if len(punti) < 3:
        return punti
    tieni = [False] * len(punti)
    tieni[0] = tieni[-1] = True
    pila = [(0, len(punti) - 1)]
    while pila:
        a, b = pila.pop()
        ax, ay = punti[a][0] * COS, punti[a][1]
        bx, by = punti[b][0] * COS, punti[b][1]
        dx, dy = bx - ax, by - ay
        lung = math.hypot(dx, dy)
        peggiore, indice = 0.0, None
        for i in range(a + 1, b):
            px, py = punti[i][0] * COS, punti[i][1]
            if lung == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                d = abs(dy * px - dx * py + bx * ay - by * ax) / lung
            if d > peggiore:
                peggiore, indice = d, i
        if indice is not None and peggiore > tolleranza:
            tieni[indice] = True
            pila += [(a, indice), (indice, b)]
    return [p for p, t in zip(punti, tieni) if t]


def semplifica_anello(anello: list, tolleranza: float) -> list | None:
    """Un anello chiuso semplificato (diviso in due metà, perché inizio e fine coincidono)."""
    if len(anello) < 8:
        return anello
    meta = len(anello) // 2
    nuovo = semplifica(anello[: meta + 1], tolleranza)[:-1] + semplifica(anello[meta:], tolleranza)
    return nuovo if len(nuovo) >= 4 else None


def codifica(punti: list) -> list[int]:
    """Punti in interi, ognuno come differenza dal precedente: [x0, y0, dx1, dy1, ...]."""
    uscita, px, py = [], 0, 0
    for lon, lat in punti:
        x, y = round(lon * PRECISIONE), round(lat * PRECISIONE)
        if uscita and x == px and y == py:
            continue
        uscita += [x - px, y - py]
        px, py = x, y
    return uscita


def dentro(punto, anelli) -> bool:
    """Il punto sta nel poligono (anelli: il primo esterno, gli altri buchi; regola pari-dispari)."""
    x, y = punto
    risultato = False
    for anello in anelli:
        for (x1, y1), (x2, y2) in zip(anello, anello[1:] + anello[:1]):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                risultato = not risultato
    return risultato


def area(anello) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anello, anello[1:] + anello[:1]))) / 2


def distanza_bordo(punto, anello) -> float:
    """Distanza (in gradi di latitudine) dal punto al bordo più vicino dell'anello."""
    px, py = punto[0] * COS, punto[1]
    migliore = float("inf")
    for (x1, y1), (x2, y2) in zip(anello, anello[1:] + anello[:1]):
        ax, ay, bx, by = x1 * COS, y1, x2 * COS, y2
        dx, dy = bx - ax, by - ay
        lung2 = dx * dx + dy * dy
        f = 0.0 if lung2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / lung2))
        migliore = min(migliore, math.hypot(px - ax - f * dx, py - ay - f * dy))
    return migliore


def punto_etichetta(poligoni) -> list[float]:
    """Dove scrivere il nome: il punto del pezzo più grande più lontano dal bordo (cercato su una griglia,
    poi più fine attorno al migliore). Il centro di regioni come la Liguria cadrebbe fuori."""
    poligono = max(poligoni, key=lambda pol: area(pol[0]))
    esterno = semplifica_anello(poligono[0] + poligono[:1][0][:1], TOLLERANZA * 4) or poligono[0]
    xs, ys = [p[0] for p in esterno], [p[1] for p in esterno]
    centro, passo = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2), max(max(xs) - min(xs), max(ys) - min(ys))
    migliore, valore = centro, -1.0
    for _ in range(3):
        for i in range(-10, 11):
            for j in range(-10, 11):
                q = (centro[0] + i * passo / 20, centro[1] + j * passo / 20)
                if dentro(q, [esterno]):
                    d = distanza_bordo(q, esterno)
                    if d > valore:
                        migliore, valore = q, d
        centro, passo = migliore, passo / 6
    return [round(migliore[0], 4), round(migliore[1], 4)]


def taglia(anello, riquadro):
    """Sutherland-Hodgman: l'anello tagliato dentro il rettangolo."""
    x0, y0, x1, y1 = riquadro
    lati = [(lambda p: p[0] >= x0, lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0]))),
            (lambda p: p[0] <= x1, lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0]))),
            (lambda p: p[1] >= y0, lambda a, b: (a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0)),
            (lambda p: p[1] <= y1, lambda a, b: (a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1))]
    punti = [tuple(p) for p in anello]
    for interno, incrocio in lati:
        if not punti:
            break
        nuovi = []
        for i, p in enumerate(punti):
            q = punti[i - 1]
            if interno(p):
                if not interno(q):
                    nuovi.append(incrocio(q, p))
                nuovi.append(p)
            elif interno(q):
                nuovi.append(incrocio(q, p))
        punti = nuovi
    return [list(p) for p in punti]


# --- TopoJSON ----------------------------------------------------------------------------------------
def italiano(nome: str) -> str:
    """Il nome in italiano: ISTAT scrive anche quello nell'altra lingua ("Bolzano/Bozen")."""
    return nome.split("/")[0].strip()


def leggi_topologia(file: Path):
    topo = json.loads(file.read_text(encoding="utf-8"))
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    archi = []
    for arco in topo["arcs"]:
        x = y = 0
        punti = []
        for dx, dy in arco:
            x, y = x + dx, y + dy
            punti.append((x * sx + tx, y * sy + ty))
        archi.append(punti)
    return topo, archi


def anelli_di(geometria) -> list[list[list[int]]]:
    """Poligoni come liste di anelli, ogni anello come lista di archi (~i = arco i al contrario)."""
    if geometria["type"] == "Polygon":
        return [geometria["arcs"]]
    if geometria["type"] == "MultiPolygon":
        return geometria["arcs"]
    return []


def punti_anello(archi, anello) -> list:
    punti = []
    for i in anello:
        arco = archi[i] if i >= 0 else archi[~i][::-1]
        punti += arco[1:] if punti else arco
    return punti


# --- OpenStreetMap: multipoligoni ----------------------------------------------------------------------
def unisci_vie(pezzi: list[list]) -> list[list]:
    anelli = []
    pezzi = [list(p) for p in pezzi if len(p) > 1]
    while pezzi:
        anello = pezzi.pop()
        while anello[0] != anello[-1]:
            for i, p in enumerate(pezzi):
                if p[0] == anello[-1]:
                    anello += p[1:]
                elif p[-1] == anello[-1]:
                    anello += p[::-1][1:]
                elif p[-1] == anello[0]:
                    anello = p + anello[1:]
                elif p[0] == anello[0]:
                    anello = p[::-1] + anello[1:]
                else:
                    continue
                pezzi.pop(i)
                break
            else:
                break
        anelli.append(anello)
    return anelli


def lago_osm(elemento) -> tuple[list, list]:
    if elemento["type"] == "way":
        return [[(p["lon"], p["lat"]) for p in elemento["geometry"]]], []
    vie = {"outer": [], "inner": []}
    for m in elemento["members"]:
        if m["type"] == "way" and m.get("geometry") and m.get("role", "outer") in vie:
            vie[m.get("role") or "outer"].append([(p["lon"], p["lat"]) for p in m["geometry"]])
    return unisci_vie(vie["outer"]), unisci_vie(vie["inner"])


# --- tutto --------------------------------------------------------------------------------------------
def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    cartella = Path(sys.argv[1])
    cartella.mkdir(parents=True, exist_ok=True)
    luoghi = tomllib.loads(LUOGHI.read_text(encoding="utf-8"))

    topo, archi = leggi_topologia(scarica(OPENPOLIS, cartella / "limits_IT_all.topo.json"))
    regioni_topo = topo["objects"]["regions"]["geometries"]
    province_topo = topo["objects"]["provinces"]["geometries"]

    # Gli archi usati da regioni e province, semplificati una volta sola
    usati = sorted({i if i >= 0 else ~i for g in regioni_topo + province_topo
                    for poligono in anelli_di(g) for anello in poligono for i in anello})
    nuovo_indice = {vecchio: nuovo for nuovo, vecchio in enumerate(usati)}
    archi_semplici = [semplifica(archi[i], TOLLERANZA) for i in usati]

    def rinumera(geometria):
        return [[[nuovo_indice[i] if i >= 0 else ~nuovo_indice[~i] for i in anello] for anello in poligono]
                for poligono in anelli_di(geometria)]

    def poligoni_veri(geometria):
        return [[punti_anello(archi, anello) for anello in poligono] for poligono in anelli_di(geometria)]

    # Capoluoghi da OpenStreetMap, assegnati alla provincia che li contiene
    domanda = ('[out:json][timeout:120];area["ISO3166-1"="IT"][admin_level=2]->.it;'
               'node(area.it)["place"~"^(city|town|village)$"]["capital"~"^(2|4|6)$"];out;')
    nodi = [n for n in overpass(domanda, cartella / "capoluoghi-osm.json")["elements"]
            if n["tags"].get("name") not in NON_CAPOLUOGHI]

    regioni_testi = luoghi["regione"]
    regioni = []
    for g in regioni_topo:
        nome = italiano(g["properties"]["reg_name"])
        testi = regioni_testi.get(nome)
        if testi is None:
            raise SystemExit(f"luoghi.toml: manca la regione {nome}")
        regioni.append({"nome": nome, "codice": g["properties"]["reg_istat_code_num"],
                        "etichetta": punto_etichetta(poligoni_veri(g)), "poligoni": rinumera(g)})

    province = []
    for g in province_topo:
        p = g["properties"]
        veri = poligoni_veri(g)
        capoluoghi = []
        for n in nodi:
            punto = (n["lon"], n["lat"])
            if any(dentro(punto, pol) for pol in veri):
                nome = n["tags"].get("name:it") or n["tags"]["name"]
                capoluoghi.append({"nome": nome, "lon": round(n["lon"], 4), "lat": round(n["lat"], 4),
                                   "regionale": n["tags"]["capital"] in ("2", "4"),
                                   "abitanti": int(n["tags"].get("population", "0").replace(".", "") or 0)})
        if not capoluoghi and italiano(p["prov_name"]) in CAPOLUOGHI_AGGIUNTI:
            nome, lon, lat, regionale = CAPOLUOGHI_AGGIUNTI[italiano(p["prov_name"])]
            capoluoghi.append({"nome": nome, "lon": lon, "lat": lat, "regionale": regionale, "abitanti": 0})
        if not capoluoghi:
            print(f"attenzione: nessun capoluogo per {p['prov_name']}", file=sys.stderr)
        capoluoghi.sort(key=lambda c: -c["abitanti"])
        province.append({"nome": italiano(p["prov_name"]), "sigla": p["prov_acr"], "regione": italiano(p["reg_name"]),
                         "tipo": p["prov_tipo_uts"], "etichetta": punto_etichetta(veri), "poligoni": rinumera(g),
                         "capoluoghi": [{k: v for k, v in c.items() if k != "abitanti"} for c in capoluoghi]})

    # In quale regione sta un punto (per laghi e fiumi)
    regioni_vere = {italiano(g["properties"]["reg_name"]): poligoni_veri(g) for g in regioni_topo}

    def regioni_del_punto(punti) -> list[str]:
        trovate = []
        for nome, poligoni in regioni_vere.items():
            if any(dentro(p, pol) for p in punti for pol in poligoni):
                trovate.append(nome)
        return trovate

    # Laghi
    nomi_laghi = "|".join(luoghi["lago"])
    domanda = (f'[out:json][timeout:180];(relation["natural"="water"]["name"~"^({nomi_laghi})$"](35,6,47.2,19);'
               f'way["natural"="water"]["name"~"^({nomi_laghi})$"](35,6,47.2,19););out geom;')
    elementi = overpass(domanda, cartella / "laghi-italia-osm.json")["elements"]
    con_relazione = {e["tags"]["name"] for e in elementi if e["type"] == "relation"}
    laghi = []
    for e in elementi:
        nome = e["tags"]["name"]
        if e["type"] == "way" and nome in con_relazione:
            continue        # pezzi d'acqua con lo stesso nome del lago intero
        esterni, isole = lago_osm(e)
        esterni = [a for a in (semplifica_anello(a, TOLLERANZA_LAGHI) for a in esterni) if a]
        isole = [a for a in (semplifica_anello(a, TOLLERANZA_LAGHI) for a in isole) if a]
        if not esterni:
            continue
        campione = [p for a in esterni for p in a[:: max(1, len(a) // 40)]]
        laghi.append({"nome": nome, "regioni": regioni_del_punto(campione),
                      "esterni": [codifica(a) for a in esterni], "isole": [codifica(a) for a in isole]})
    mancanti = set(luoghi["lago"]) - {l["nome"] for l in laghi}
    if mancanti:
        print(f"attenzione: laghi non trovati: {sorted(mancanti)}", file=sys.stderr)

    # Fiumi (Natural Earth): tutti i pezzi con quel nome che passano dall'Italia
    fiumi: dict[str, list] = {}
    for nome_file in ("ne_10m_rivers_lake_centerlines", "ne_10m_rivers_europe"):
        dati = json.loads(scarica(NATURAL_EARTH + nome_file + ".geojson", cartella / f"{nome_file}.geojson")
                          .read_text(encoding="utf-8"))
        for f in dati["features"]:
            nome = f["properties"].get("name")
            g = f["geometry"]
            if nome not in FIUMI or not g:
                continue
            linee = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
            for linea in linee:
                if any(6.6 < x < 18.6 and 36.6 < y < 47.1 for x, y in linea):
                    fiumi.setdefault(nome, []).append(codifica(semplifica(linea, TOLLERANZA_LAGHI)))

    # Paesi vicini (Natural Earth), tagliati attorno all'Italia
    dati = json.loads(scarica(NATURAL_EARTH + "ne_10m_admin_0_countries.geojson",
                              cartella / "ne_10m_admin_0_countries.geojson").read_text(encoding="utf-8"))
    paesi = []
    for f in dati["features"]:
        nome = f["properties"]["NAME_IT"]
        if nome in PAESI_SOLO_FUORI:
            continue
        g = f["geometry"]
        poligoni = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        anelli = []
        for poligono in poligoni:
            esterno = taglia(poligono[0], RIQUADRO)
            if len(esterno) >= 3:
                semplice = semplifica_anello(esterno + esterno[:1], TOLLERANZA_ESTERO)
                if semplice:
                    anelli.append(codifica(semplice))
        if anelli:
            paesi.append({"nome": nome, "anelli": anelli})

    risultato = {
        "fonti": [
            "Confini di regioni e province: ISTAT, 1 gennaio 2026 (openpolis/geojson-italy), CC BY 4.0",
            "Capoluoghi e laghi: © OpenStreetMap contributors, ODbL",
            "Fiumi e paesi vicini: Natural Earth, pubblico dominio",
        ],
        "precisione": PRECISIONE,
        "archi": [codifica(a) for a in archi_semplici],
        "regioni": regioni,
        "province": province,
        "laghi": laghi,
        "fiumi": [{"nome": n, "linee": l} for n, l in fiumi.items()],
        "paesi": paesi,
    }
    USCITA.write_text(json.dumps(risultato, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    punti = sum(len(a) for a in risultato["archi"]) // 2
    print(f"{USCITA}: {USCITA.stat().st_size // 1024} kB, {len(regioni)} regioni, {len(province)} province, "
          f"{len(laghi)} laghi, {len(fiumi)} fiumi, {len(paesi)} paesi, {punti} punti di confine", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
