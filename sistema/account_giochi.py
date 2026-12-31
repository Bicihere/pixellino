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
ACCESSO_AUTOMATICO = Path("/etc/lightdm/lightdm.conf.d/60-chi-gioca.conf")
"""Quale account dei giochi parte all'accensione: vale al posto di autologin-user=bambina del file 50-bambina.conf
(LightDM legge i file in ordine). Lo scrivono "Chi gioca?" (cambia-giocatore) e account-giochi."""
SCELTO = Path("/run/pixellino/scelto")
"""L'account appena scelto con "Chi gioca?" e quando: "ACCOUNT SECONDI". La sessione che parte subito dopo
non mostra di nuovo "Chi gioca?". In /run: sparisce a ogni spegnimento."""
SCELTO_VALE_S = 90
ELENCO_ACCESSO = Path("/etc/lightdm/users.conf")
"""Chi compare nella schermata di accesso (senza accountsservice LightDM legge l'elenco da qui). La schermata
mostra l'elenco degli utenti (greeter-hide-users=false, in 50-bambina.conf) con il genitore già scelto: gli
account dei giochi vanno nascosti, e la riga hidden-users si riscrive quando se ne crea o toglie uno."""
NASCOSTI_SEMPRE = ["nobody", "nobody4", "noaccess"]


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


def nome_da_mostrare(account: str) -> str:
    """Il nome per "Chi gioca?" e per le finestre del genitore; senza nome, "Bambina" o "Bambino"."""
    return nome(account) or genere(account).capitalize()


def accesso_automatico() -> str:
    """L'account che parte all'accensione (quello di "Chi gioca?", o il primo)."""
    try:
        for riga in ACCESSO_AUTOMATICO.read_text(encoding="utf-8").splitlines():
            if riga.startswith("autologin-user="):
                return riga.split("=", 1)[1].strip()
    except OSError:
        pass
    return PRIMO


def scrivi_accesso_automatico(account: str) -> None:
    """Fa partire 'account' all'accensione e dopo "Torna ai giochi" (come root)."""
    ACCESSO_AUTOMATICO.parent.mkdir(parents=True, exist_ok=True)
    nuovo = ACCESSO_AUTOMATICO.with_name(ACCESSO_AUTOMATICO.name + ".nuovo")
    nuovo.write_text("# Scritto da Pixellino (\"Chi gioca?\", account-giochi): l'account dei giochi che parte.\n"
                     f"[Seat:*]\nautologin-user={account}\n", encoding="utf-8")
    nuovo.chmod(0o644)
    nuovo.replace(ACCESSO_AUTOMATICO)


def testo_elenco_accesso(testo: str, nascosti: list[str]) -> str:
    """Il contenuto di users.conf con hidden-users = gli utenti di sistema più 'nascosti' (gli account dei
    giochi); il resto del file resta com'è. Senza la sezione [UserList] (file vuoto o mancante) la aggiunge."""
    riga = "hidden-users=" + " ".join(NASCOSTI_SEMPRE + [a for a in nascosti if a not in NASCOSTI_SEMPRE])
    righe = testo.splitlines()
    sezione, fatto = "", False
    for i, r in enumerate(righe):
        pulita = r.strip()
        if pulita.startswith("["):
            if sezione == "UserList" and not fatto:   # sezione senza hidden-users: la si aggiunge in fondo
                righe.insert(i, riga)
                fatto = True
                break
            sezione = pulita.strip("[]")
        elif sezione == "UserList" and pulita.replace(" ", "").startswith("hidden-users="):
            righe[i] = riga
            fatto = True
    if not fatto:
        if sezione == "UserList":
            righe.append(riga)
        else:
            righe += ["[UserList]", riga]
    return "\n".join(righe) + "\n"


def nascondi_all_accesso() -> None:
    """Nasconde gli account dei giochi nella schermata di accesso, dove resta solo il genitore (come root)."""
    try:
        testo = ELENCO_ACCESSO.read_text(encoding="utf-8")
    except FileNotFoundError:
        testo = ""
    nuovo_testo = testo_elenco_accesso(testo, elenco())
    if nuovo_testo == testo:
        return
    nuovo = ELENCO_ACCESSO.with_name(ELENCO_ACCESSO.name + ".nuovo")
    nuovo.write_text(nuovo_testo, encoding="utf-8")
    nuovo.chmod(0o644)
    nuovo.replace(ELENCO_ACCESSO)


def appena_scelto(account: str, adesso: float) -> bool:
    """True se 'account' è stato scelto con "Chi gioca?" da meno di SCELTO_VALE_S secondi."""
    try:
        chi, quando = SCELTO.read_text(encoding="utf-8").split()
        return chi == account and 0 <= adesso - float(quando) < SCELTO_VALE_S
    except (OSError, ValueError):
        return False


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["nascondi-all-accesso"]:      # da installa.sh, come root
        nascondi_all_accesso()
    else:
        sys.exit("Uso: python3 account_giochi.py nascondi-all-accesso")
