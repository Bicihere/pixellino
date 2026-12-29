"""La voce di Pixellino come programma sempre acceso: la schermata dei giochi lo avvia una volta e gli
manda le frasi da dire, una per riga, sullo standard input.

    /opt/pixellino-voce/venv/bin/python /opt/pixellino-voce/parla.py

Carica la voce all'avvio (circa 1 secondo sul PC fisso), poi ogni frase richiede pochi decimi di secondo.
Una frase nuova interrompe quella che sta dicendo: se la bambina passa veloce da un gioco all'altro, sente
solo l'ultimo nome. Si chiude quando la schermata chiude lo standard input.

Appena parte scrive una riga "ascolto" sullo standard output; poi, per ogni frase ricevuta, una riga "fatto"
quando ha finito di dirla (o l'ha saltata o interrotta per una più nuova): così i giochi sanno quando Pixellino
ha finito di parlare e non cambiano livello mentre parla (Arcobaleno, 26 dicembre: la frase dell'arrivo veniva
tagliata). "ascolto" dice ai giochi che questo parla.py risponde: con uno vecchio non aspettano.
"""

import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
from voce_pixellino import VocePixellino  # noqa: E402

MODELLO = QUI / "it_IT-serena-medium.onnx"
MODELLO_INGLESE = QUI / "en_GB-cori-medium.onnx"
"""Per i pezzi di frase in inglese ("[en] ..."): se manca, li dice la voce italiana."""


def lettore() -> list[str] | None:
    for comando in (["pw-play"], ["aplay", "-q"]):
        if shutil.which(comando[0]):
            return comando
    return None


def audio_pronto(attesa: float = 10.0) -> bool:
    """Aspetta (al massimo 'attesa' secondi) che PipeWire abbia un'uscita audio pronta. All'inizio della
    sessione può non esserci ancora: la prima frase, il saluto, andrebbe persa senza errori (PC fisso,
    24 dicembre: il saluto non si sentiva mai)."""
    if not shutil.which("wpctl"):
        return True
    inizio = time.monotonic()
    while True:
        controllo = subprocess.run(["wpctl", "inspect", "@DEFAULT_AUDIO_SINK@"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        attesi = time.monotonic() - inizio
        if controllo.returncode == 0:
            if attesi > 0.1:
                print(f"parla.py: audio pronto dopo {attesi:.1f} s", file=sys.stderr)
            return True
        if attesi >= attesa:
            print(f"parla.py: dopo {attesa:.0f} s ancora nessuna uscita audio", file=sys.stderr)
            return False
        time.sleep(0.5)


def avvia_lettore(suona: list[str], percorso: Path, frasi: "queue.Queue[str | None]") -> subprocess.Popen:
    """Avvia il programma che suona. Se si ferma subito con un errore (per esempio, all'inizio della sessione,
    quando l'audio non è ancora pronto) riprova, fino a 5 volte a un secondo l'una dall'altra, a meno che
    nel frattempo sia arrivata un'altra frase."""
    for tentativo in range(6):
        processo = subprocess.Popen(suona + [str(percorso)], stdout=subprocess.DEVNULL)
        try:
            if processo.wait(timeout=0.5) == 0:
                return processo  # frase cortissima, già finita
        except subprocess.TimeoutExpired:
            return processo      # sta suonando
        if tentativo == 5 or not frasi.empty():
            return processo
        print(f"parla.py: {suona[0]} non è partito, riprovo", file=sys.stderr)
        time.sleep(1)
    return processo


def rispondi(parola: str) -> None:
    """"ascolto" o "fatto" (vedi sopra). Chi non legge le risposte le butta (stdout su /dev/null)."""
    try:
        print(parola, flush=True)
    except (BrokenPipeError, OSError, ValueError):
        pass


def fatto() -> None:
    rispondi("fatto")


def main() -> int:
    suona = lettore()
    if suona is None:
        print("parla.py: non trovo pw-play né aplay", file=sys.stderr)
        return 1
    rispondi("ascolto")
    voce = VocePixellino(MODELLO, modello_inglese=MODELLO_INGLESE)
    frasi: queue.Queue[str | None] = queue.Queue()

    def leggi() -> None:
        for riga in sys.stdin:
            frasi.put(riga.strip())
        frasi.put(None)  # la schermata si è chiusa

    threading.Thread(target=leggi, daemon=True).start()
    cartella = Path(tempfile.mkdtemp(prefix="pixellino-voce-", dir=os.environ.get("XDG_RUNTIME_DIR")))
    in_corso: subprocess.Popen | None = None
    da_segnare = False  # la frase che suona non ha ancora avuto il suo "fatto"
    numero = 0
    pronto = False
    try:
        while True:
            try:
                testo = frasi.get(timeout=0.05 if da_segnare else None)
            except queue.Empty:  # nessuna frase nuova: quella che suona è finita?
                if in_corso is None or in_corso.poll() is not None:
                    fatto()
                    da_segnare = False
                continue
            while testo is not None and not frasi.empty():  # se ne sono arrivate altre, conta l'ultima
                fatto()
                testo = frasi.get()
            if testo is None:
                break
            if da_segnare:  # la frase nuova interrompe quella che suona
                if in_corso and in_corso.poll() is None:
                    in_corso.terminate()
                fatto()
                da_segnare = False
            if not testo:
                fatto()
                continue
            numero += 1
            percorso = cartella / f"frase-{numero % 2}.wav"  # due file: uno può essere ancora aperto
            try:
                voce.salva(testo, percorso)
            except Exception as errore:  # una frase strana non deve fermare la voce
                print(f"parla.py: non riesco a dire {testo!r}: {errore}", file=sys.stderr)
                fatto()
                continue
            if not pronto:
                pronto = audio_pronto()
            in_corso = avvia_lettore(suona, percorso, frasi)
            da_segnare = True
    finally:
        if in_corso and in_corso.poll() is None:
            in_corso.wait(timeout=10)
        shutil.rmtree(cartella, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
