#!/usr/bin/env python3
"""Prepara le foto di "Esplora l'Italia" (sul PC di sviluppo, non sul computer della bambina).

    python3 gioca/dati/prepara-cartoline.py CARTELLA_DATI [cartoline|citta]

Due raccolte di foto vere, da Wikimedia Commons:
  - le cartoline (gioca/cartoline.toml)  ->  gioca/cartoline/CODICE.jpg
  - le città (gioca/citta.toml)          ->  gioca/citta/CODICE.jpg (CODICE: il nome della città, semplificato)

Per ogni foto legge su Commons licenza e autore, la scarica in CARTELLA_DATI (una volta sola), la rimpicciolisce
(e taglia ai lati quelle troppo larghe) e scrive crediti.json nella cartella (autore, licenza e pagina di ogni
foto). Si ferma se una licenza non è libera. Senza il secondo argomento prepara tutte e due le raccolte.
"""

from __future__ import annotations

import json
import re
import sys
import time
import tomllib
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

QUI = Path(__file__).resolve().parent
RACCOLTE = {
    # nome: (elenco, cartella, misura massima, codice dal nome della tabella?)
    "cartoline": (QUI.parent / "cartoline.toml", QUI.parent / "cartoline", (880, 660), False),
    "citta": (QUI.parent / "citta.toml", QUI.parent / "citta", (800, 600), True),
}
LARGA_AL_MASSIMO = 2.0         # larghezza / altezza: le foto più larghe (panorami) si tagliano ai lati
QUALITA = 80
UA = {"User-Agent": "pixellino-cartoline/1 (https://github.com/Bicihere/pixellino)"}
LIBERE = re.compile(r"^(CC BY(-SA)? [0-9.]+( [a-z]+)?|CC0|Public domain|PD.*|Copyrighted free use)$", re.IGNORECASE)


def codice_citta(nome: str) -> str:
    """Il nome del file di una città: "Reggio di Calabria" -> "reggio-di-calabria", "Forlì" -> "forli".
    Lo stesso calcolo è in esplora.py."""
    semplice = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", semplice).strip("-")


def richiesta(url: str) -> bytes:
    for tentativo in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as risposta:
                return risposta.read()
        except urllib.error.HTTPError as errore:
            if errore.code not in (429, 503):
                raise
            attesa = int(errore.headers.get("Retry-After", "0") or 0) + 10 * (tentativo + 1)
            print(f"  Commons chiede di aspettare: {attesa} s", file=sys.stderr)
            time.sleep(attesa)
    raise SystemExit("Commons non risponde")


def informazioni(nome_file: str) -> dict:
    parametri = {"action": "query", "format": "json", "titles": "File:" + nome_file, "prop": "imageinfo",
                 "iiprop": "url|size|extmetadata|user", "iiurlwidth": "1400",
                 "iiextmetadatafilter": "LicenseShortName|Artist"}
    dati = json.loads(richiesta("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(parametri)))
    pagina = next(iter(dati["query"]["pages"].values()))
    if "imageinfo" not in pagina:
        raise SystemExit(f"File non trovato su Commons: {nome_file}")
    return pagina["imageinfo"][0]


def pulito(html: str) -> str:
    testo = re.sub(r"<[^>]+>", "", html)
    testo = re.sub(r"\s+", " ", testo).strip()
    # "No machine-readable author provided. Pytt assumed (based on copyright claims)." -> "Pytt"
    supposto = re.match(r"No machine-readable author provided\. (.+?) assumed", testo)
    if supposto:
        testo = supposto.group(1)
    # "Original uploader was Seval at it.wikipedia. ..." -> "Seval"
    caricato = re.match(r"Original uploader was (.+?) at [a-z.]*wikipedia", testo)
    if caricato:
        testo = caricato.group(1)
    testo = re.sub(r"\s*\(must be credited\)$", "", testo)
    return re.sub(r"~commonswiki$", "", re.sub(r"^User:", "", testo))


def taglia_se_larga(foto: Image.Image) -> Image.Image:
    if foto.width <= foto.height * LARGA_AL_MASSIMO:
        return foto
    larga = int(foto.height * LARGA_AL_MASSIMO)
    sinistra = (foto.width - larga) // 2
    return foto.crop((sinistra, 0, sinistra + larga, foto.height))


def prepara(nome: str, cache: Path) -> None:
    elenco, uscita, misura, codice_dal_nome = RACCOLTE[nome]
    uscita.mkdir(exist_ok=True)
    voci = tomllib.loads(elenco.read_text(encoding="utf-8"))
    crediti = {}
    for chiave, voce in voci.items():
        codice = codice_citta(chiave) if codice_dal_nome else chiave
        info = informazioni(voce["commons"])
        time.sleep(1)
        m = info["extmetadata"]
        licenza = pulito(m.get("LicenseShortName", {}).get("value", ""))
        if not LIBERE.match(licenza):
            raise SystemExit(f"{chiave}: licenza non libera o sconosciuta: {licenza!r}")
        # senza autore scritto, quello che ha caricato la foto
        autore = (voce.get("autore") or pulito(m.get("Artist", {}).get("value", "")) or info.get("user")
                  or "autore sconosciuto")
        autore = re.sub(r"~commonswiki$", "", autore)
        if len(autore) > 40:
            raise SystemExit(f"{chiave}: autore scritto in modo lungo ({autore[:60]}...): mettilo a mano in "
                             f"{elenco.name} (autore = ...)")
        originale = cache / f"{'cartolina' if nome == 'cartoline' else nome}-{codice}.jpg"
        if not originale.exists():
            originale.write_bytes(richiesta(info.get("thumburl") or info["url"]))
            time.sleep(1)
        foto = taglia_se_larga(ImageOps.exif_transpose(Image.open(originale)).convert("RGB"))
        foto.thumbnail(misura, Image.LANCZOS)
        foto.save(uscita / f"{codice}.jpg", quality=QUALITA, optimize=True)
        crediti[codice] = {"autore": autore, "licenza": licenza, "pagina": info["descriptionurl"]}
        print(f"{codice:18} {foto.width}x{foto.height}  {licenza:16} {autore}", file=sys.stderr)
    for vecchia in uscita.glob("*.jpg"):
        if vecchia.stem not in crediti:
            vecchia.unlink()
    (uscita / "crediti.json").write_text(json.dumps(crediti, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    totale = sum(f.stat().st_size for f in uscita.glob("*.jpg"))
    print(f"{nome}: {len(crediti)} foto, {totale // 1024} kB", file=sys.stderr)


def main() -> int:
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] not in RACCOLTE):
        print(__doc__, file=sys.stderr)
        return 2
    cache = Path(sys.argv[1])
    cache.mkdir(parents=True, exist_ok=True)
    for nome in [sys.argv[2]] if len(sys.argv) == 3 else list(RACCOLTE):
        prepara(nome, cache)
    return 0


if __name__ == "__main__":
    sys.exit(main())
