"""Applica correzioni.toml alla traduzione italiana di Calamares (calamares_it_IT.ts) e scrive il file corretto.

    python3 correggi.py USCITA.ts

Lo usa crea-live.sh, poi lrelease lo compila in /usr/share/calamares/lang/calamares_it_IT.qm. Si ferma con un
errore se una correzione non trova la sua frase (contesto e testo inglese esatti) o se cambia i segnaposto.
"""

from __future__ import annotations

import re
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

QUI = Path(__file__).resolve().parent
ORIGINALE = QUI / "calamares_it_IT.ts"
CORREZIONI = QUI / "correzioni.toml"


class Errore(Exception):
    pass


def segnaposto(testo: str) -> list[str]:
    """I segnaposto numerati (%1, %2...), in ordine: %n (il numero delle frasi al plurale) non conta."""
    return sorted(re.findall(r"%\d", testo))


def leggi_correzioni(file: Path = CORREZIONI) -> list[dict]:
    frasi = tomllib.loads(file.read_text(encoding="utf-8"))["frase"]
    for f in frasi:
        italiano = f["italiano"] if isinstance(f["italiano"], list) else [f["italiano"]]
        for testo in italiano:
            if segnaposto(testo) != segnaposto(f["inglese"]):
                raise Errore(f"segnaposto diversi in [{f['contesto']}] {f['inglese']!r}: {testo!r}")
    return frasi


def correggi(albero: ET.ElementTree, frasi: list[dict]) -> int:
    """Mette le traduzioni nuove nell'albero del file .ts; restituisce quante frasi ha cambiato."""
    messaggi: dict[tuple[str, str], list[ET.Element]] = {}
    for contesto in albero.getroot().iter("context"):
        nome = contesto.findtext("name")
        for messaggio in contesto.findall("message"):
            messaggi.setdefault((nome, messaggio.findtext("source")), []).append(messaggio)
    for f in frasi:
        trovati = messaggi.get((f["contesto"], f["inglese"]), [])
        if not trovati:
            raise Errore(f"[{f['contesto']}] {f['inglese']!r}: non c'è")
        for messaggio in trovati:                 # la stessa frase in più punti (per esempio "About"): tutti
            metti(messaggio, f)
    return len(frasi)


def metti(messaggio: ET.Element, f: dict) -> None:
    """La traduzione nuova di una frase, al posto di quella che c'è."""
    traduzione = messaggio.find("translation")
    if traduzione is None:
        traduzione = ET.SubElement(messaggio, "translation")
    traduzione.attrib.pop("type", None)                     # "unfinished": lrelease la salterebbe
    for figlio in list(traduzione):
        traduzione.remove(figlio)
    if messaggio.get("numerus") == "yes":
        if not isinstance(f["italiano"], list) or len(f["italiano"]) != 2:
            raise Errore(f"[{f['contesto']}] {f['inglese']!r}: servono singolare e plurale")
        traduzione.text = None
        for testo in f["italiano"]:
            ET.SubElement(traduzione, "numerusform").text = testo
    else:
        if isinstance(f["italiano"], list):
            raise Errore(f"[{f['contesto']}] {f['inglese']!r}: non ha il plurale, basta un testo")
        traduzione.text = f["italiano"]


def main(argomenti: list[str]) -> int:
    if len(argomenti) != 1:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        albero = ET.parse(ORIGINALE)
        n = correggi(albero, leggi_correzioni())
    except Errore as e:
        print(f"correggi.py: {e}", file=sys.stderr)
        return 1
    albero.write(argomenti[0], encoding="utf-8", xml_declaration=True)
    print(f"correggi.py: {n} frasi corrette in {argomenti[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
