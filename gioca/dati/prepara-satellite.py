#!/usr/bin/env python3
"""Prepara la carta satellitare di "Esplora l'Italia" (sul PC di sviluppo, non sul computer della bambina).

    python3 gioca/dati/prepara-satellite.py

Per l'Italia intera e per ogni regione scarica una foto dal satellite (EOxCloudless 2025 di EOX, fatta con
le foto dei satelliti Copernicus Sentinel-2, senza nuvole) e la salva in gioca/satellite/CODICE.jpg; in
gioca/satellite/viste.json scrive il riquadro (lon0, lat0, lon1, lat1) di ogni foto.

Le foto sono in "plate carrée" (EPSG:4326): lon e lat vanno dritte sui pixel, come nella carta del gioco, che
così le ritaglia e le ingrandisce senza deformarle. Ogni foto copre tutto lo schermo della sua vista anche su
schermi larghi (16:9) o quasi quadrati (4:3), con un po' di margine.

Licenza delle foto: CC BY-NC-SA 4.0 (uso non commerciale, citando la fonte: il gioco la scrive sulla carta).
"""

from __future__ import annotations

import json
import math
import re
import sys
import time
import tomllib
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

QUI = Path(__file__).resolve().parent
FILE_CARTA = QUI.parent / "italia.json"
USCITA = QUI.parent / "satellite"
WMS = "https://tiles.maps.eox.at/wms"
STRATO = "s2cloudless-2025"
FONTE = ("Immagini satellitari: EOxCloudless 2025 di EOX (dati Copernicus Sentinel 2025), "
         "CC BY-NC-SA 4.0")
UA = {"User-Agent": "pixellino-satellite/1 (https://github.com/Bicihere/pixellino)"}

# Le misure come in esplora.py (a 1280 x 800): il rettangolo della carta e il riquadro dell'Italia intera
CARTA_RETT = (300, 124, 720, 664)
ITALIA = (6.55, 36.6, 18.55, 47.1)
# La parte di schermo (a 1280 x 800) da coprire: fino a 1540 di larghezza (16:9 e oltre) e 1000 di altezza
# (4:3), con 40 di margine
SCHERMO = (-40, -40, 1540, 1000)
DENSITA = 1.35          # pixel della foto per pixel a 1280 x 800: nitida fino a 1920 x 1080
QUALITA = 80


def codice(nome: str) -> str:
    """Come codice_citta in prepara-cartoline.py e in esplora.py: "Valle d'Aosta" -> "valle-d-aosta"."""
    semplice = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", semplice).strip("-")


def decodifica(codice_arco: list[int], precisione: int) -> list[tuple[float, float]]:
    punti, x, y = [], 0, 0
    for i in range(0, len(codice_arco), 2):
        x, y = x + codice_arco[i], y + codice_arco[i + 1]
        punti.append((x / precisione, y / precisione))
    return punti


def area(anello) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anello, anello[1:] + anello[:1]))) / 2


def riquadri_regioni() -> dict[str, tuple[float, float, float, float]]:
    """Il riquadro di ogni regione senza le isolette lontane, come Luogo.riquadro_principale in esplora.py."""
    dati = json.loads(FILE_CARTA.read_text(encoding="utf-8"))
    archi = [decodifica(a, dati["precisione"]) for a in dati["archi"]]

    def anello(indici):
        punti: list = []
        for i in indici:
            arco = archi[i] if i >= 0 else archi[~i][::-1]
            punti += arco[1:] if punti else arco
        return punti

    riquadri = {}
    for regione in dati["regioni"]:
        esterni = [anello(poligono[0]) for poligono in regione["poligoni"]]
        aree = [area(e) for e in esterni]
        grandi = [e for e, a in zip(esterni, aree) if a >= max(aree) * 0.01]
        xs, ys = zip(*(p for e in grandi for p in e))
        riquadri[regione["nome"]] = (min(xs), min(ys), max(xs), max(ys))
    return riquadri


def riquadro_schermo(riquadro, margine: bool) -> tuple[float, float, float, float]:
    """Il riquadro geografico di tutto lo SCHERMO quando la vista mostra 'riquadro' (come Esplora.vista)."""
    x0, y0, x1, y1 = riquadro
    if margine:      # le regioni hanno un po' di margine intorno (Esplora.riquadro_vista)
        mx, my = (x1 - x0) * 0.06 + 0.05, (y1 - y0) * 0.06 + 0.05
        x0, y0, x1, y1 = x0 - mx, y0 - my, x1 + mx, y1 + my
    rx, ry, rw, rh = CARTA_RETT
    k = math.cos(math.radians((y0 + y1) / 2))
    s = min(rw / ((x1 - x0) * k), rh / (y1 - y0))
    lon_c, lat_c, x_c, y_c = (x0 + x1) / 2, (y0 + y1) / 2, rx + rw / 2, ry + rh / 2
    a, b, c, d = SCHERMO
    return (lon_c + (a - x_c) / (s * k), lat_c - (d - y_c) / s, lon_c + (c - x_c) / (s * k), lat_c - (b - y_c) / s)


def scarica(riquadro, larghezza: int, altezza: int) -> bytes:
    parametri = {"service": "WMS", "request": "GetMap", "version": "1.1.1", "layers": STRATO, "styles": "",
                 "srs": "EPSG:4326", "bbox": ",".join(f"{v:.5f}" for v in riquadro), "width": larghezza,
                 "height": altezza, "format": "image/jpeg"}
    url = WMS + "?" + urllib.parse.urlencode(parametri)
    for tentativo in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as risposta:
                dati = risposta.read()
                if not dati.startswith(b"\xff\xd8"):
                    raise SystemExit(f"Il server non ha mandato una foto: {dati[:200]!r}")
                return dati
        except (urllib.error.URLError, TimeoutError) as errore:
            print(f"  riprovo ({errore})", file=sys.stderr)
            time.sleep(10 * (tentativo + 1))
    raise SystemExit("Il server delle foto satellitari non risponde")


def main() -> int:
    from io import BytesIO

    from PIL import Image

    USCITA.mkdir(exist_ok=True)
    viste = {"italia": riquadro_schermo(ITALIA, margine=False)}
    for nome, riquadro in riquadri_regioni().items():
        viste[codice(nome)] = riquadro_schermo(riquadro, margine=True)
    a, b, c, d = SCHERMO
    larghezza, altezza = round((c - a) * DENSITA), round((d - b) * DENSITA)
    for nome, riquadro in viste.items():
        foto = Image.open(BytesIO(scarica(riquadro, larghezza, altezza))).convert("RGB")
        foto.save(USCITA / f"{nome}.jpg", quality=QUALITA, optimize=True)
        print(f"{nome:24} {foto.width}x{foto.height}  {(USCITA / f'{nome}.jpg').stat().st_size // 1024} kB",
              file=sys.stderr)
        time.sleep(1)
    (USCITA / "viste.json").write_text(json.dumps(
        {"fonte": FONTE, "viste": {k: [round(v, 5) for v in r] for k, r in viste.items()}},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    totale = sum(f.stat().st_size for f in USCITA.glob("*.jpg"))
    print(f"{len(viste)} foto, {totale // 1024} kB", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
