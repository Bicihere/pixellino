"""Gli account dei giochi: uno per ogni bambino che usa Pixellino (progetto-multi-account.md).

Sono i membri del gruppo "giochi", in ordine di creazione (uid): il primo è "bambina", creato
dall'installazione. Sui computer installati prima del gruppo (fino alla versione-40) l'elenco è solo
"bambina", se c'è: installa.sh poi crea il gruppo e ce la mette.

Per ogni account: il nome vero (il "nome completo" dell'account, che mette la procedura guidata) e il
genere, in /etc/giochi/genere-ACCOUNT ("bambino" o "bambina"; senza il file, bambina).

Lo usano i programmi di sistema (codice-recupero e, più avanti, le finestre del genitore): installato in
/usr/local/lib/pixellino/ da installa.sh.
"""

from __future__ import annotations

import grp
import pwd
from pathlib import Path

GRUPPO = "giochi"
PRIMO = "bambina"
CARTELLA = Path("/etc/giochi")


def elenco() -> list[str]:
    """Gli account dei giochi che esistono, in ordine di creazione."""
    try:
        membri = set(grp.getgrnam(GRUPPO).gr_mem)
    except KeyError:
        membri = set()
    if not membri:
        membri = {PRIMO}                       # prima del gruppo: solo l'account di sempre
    esistenti = []
    for account in membri:
        try:
            esistenti.append(pwd.getpwnam(account))
        except KeyError:
            pass                               # tolto, ma ancora nel gruppo
    return [voce.pw_name for voce in sorted(esistenti, key=lambda voce: voce.pw_uid)]


def nome(account: str) -> str:
    """Il nome vero di chi usa l'account (vuoto se non c'è)."""
    try:
        return pwd.getpwnam(account).pw_gecos.split(",")[0].strip()
    except KeyError:
        return ""


def file_genere(account: str) -> Path:
    return CARTELLA / f"genere-{account}"


def genere(account: str) -> str:
    """"bambino" o "bambina" (senza il file, o con un valore strano: bambina)."""
    try:
        valore = file_genere(account).read_text(encoding="utf-8").strip()
    except OSError:
        valore = ""
    return "bambino" if valore == "bambino" else "bambina"
