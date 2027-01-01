#!/usr/bin/env python3
"""Schermata dei giochi: poche icone grandi a tutto schermo, e nient'altro.

Uso normale (nella sessione della bambina):   schermata.py
Prova in una finestra, senza spegnere nulla:  schermata.py --prova [--tempo MINUTI]
Immagine della schermata, senza finestra:     schermata.py --prova --immagine file.png
"""

from __future__ import annotations

import argparse
import datetime
import getpass
import os
import pwd
import random
import re
import shutil
import signal
import subprocess
import sys
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk  # noqa: E402

import cairo  # noqa: E402

CARTELLA = Path(__file__).resolve().parent
MASSIMO_APP = 8
AVVISI_MINUTI = (10, 5, 1)
RICHIESTA_TEMPO_S = 30
TEMPO_SCADUTO_S = 120
"""Senza notizie da timekpr per questo tempo, il numero non è più affidabile e sparisce."""
AVVIO_FALLITO_S = 5
"""Un gioco che termina con un errore entro questo tempo non si è aperto davvero."""
AVVISO_VISIBILE_S = 10
"""Per quanto resta sopra il gioco l'avviso dei 10 e dei 5 minuti; quello dell'ultimo minuto resta fino alla fine."""
CARTELLA_PIXELLINO = next(
    (c for c in (CARTELLA / "pixellino", CARTELLA.parent / "grafica" / "schermata") if c.is_dir()),
    CARTELLA / "pixellino",
)
"""I fotogrammi di Pixellino (pixellino-ESPRESSIONE.png), disegnati da grafica/pixellino.py: installati accanto
alla schermata, oppure (provando dalla cartella del progetto) in grafica/schermata."""
MINUTI_STANCO = 10
"""Da quanti minuti alla fine Pixellino è stanco (occhi socchiusi). I minuti scritti restano."""
CARTELLA_VOCE = Path("/opt/pixellino-voce")
"""La voce di Pixellino (Piper, voce Serena), installata da sistema/installa.sh: venv/ e parla.py."""
FILE_FRASI = next(
    (f for f in (CARTELLA / "frasi.toml", CARTELLA.parent / "voce" / "frasi.toml") if f.is_file()),
    CARTELLA / "frasi.toml",
)
"""Le frasi di Pixellino (voce/frasi.toml): installate accanto alla schermata, o in voce/ nel progetto."""
ATTESA_NOME_MS = 700
"""Quanto deve restare il mouse su un gioco perché Pixellino ne dica il nome."""
CAMBIA_GIOCATORE = ["pkexec", "/usr/local/sbin/cambia-giocatore"]
"""Fa ripartire i giochi nell'account di un altro bambino ("Chi gioca?"; regola polkit 50-cambia-giocatore)."""
SEGNO_LIVE = Path("/run/pixellino/live")
"""C'è quando Pixellino parte dalla chiavetta live (sistema/pixellino-live): si prova, e si può installare."""
INSTALLA_SUBITO = Path("/run/pixellino/installa-subito")
"""Dalla chiavetta, con la voce "Installa Pixellino" del menu: l'installatore si apre subito."""
INSTALLA = ["pkexec", "/usr/local/sbin/installa-pixellino"]
"""Apre l'installatore (Calamares) dalla chiavetta live (regola polkit scritta da sistema/pixellino-live)."""
TOGLI_SUBITO = Path("/run/pixellino/togli-subito")
"""C'è con la voce «Togli Pixellino dal computer» del menu della chiavetta: si apre subito togli-pixellino."""
TOGLI = ["pkexec", "/usr/local/sbin/togli-pixellino"]
"""Toglie Pixellino dal computer, dalla chiavetta live (versione-43; regola polkit di sistema/pixellino-live)."""
COLORI_BAMBINI = {"bambino": "#C9E4FF", "bambina": "#FFD6E0"}
"""I riquadri di "Chi gioca?": azzurro per i bambini, rosa per le bambine; ognuno si riconosce dal nome."""

# Gli account dei giochi, uno per bambino (sistema/account_giochi.py: installato in /usr/local/lib/pixellino)
sys.path[:0] = ["/usr/local/lib/pixellino", str(CARTELLA.parent / "sistema")]
try:
    import account_giochi
except ImportError:
    account_giochi = None


def bambini_del_computer() -> list[tuple[str, str, str]]:
    """(account, nome, genere) di ogni bambino; vuoto se non si sa (allora niente "Chi gioca?")."""
    if account_giochi is None:
        return []
    try:
        return [(a, account_giochi.nome_da_mostrare(a), account_giochi.genere(a)) for a in account_giochi.elenco()]
    except (OSError, KeyError):
        return []


def account_attuale() -> str:
    try:
        return pwd.getpwuid(os.getuid()).pw_name
    except KeyError:
        return ""


@dataclass(frozen=True)
class App:
    nome: str
    emoji: str
    colore: str
    comando: tuple[str, ...]
    tasto_casa: bool = False
    """Mostra il tasto "Torna ai giochi" mentre il gioco è aperto: per i giochi senza un'uscita evidente."""
    altri: bool = False
    """Sta nella pagina "Altri giochi" invece che nella pagina principale."""

    @property
    def installata(self) -> bool:
        return shutil.which(self.comando[0]) is not None


ALTRI_GIOCHI = App("Altri giochi", "🧸", "#9BD1F5", ("altri-giochi",))
"""Il riquadro della pagina principale che apre la pagina degli altri giochi (c'è se ce ne sono)."""


def nome_bambina() -> str:
    """Il nome vero della bambina, dal "nome completo" del suo account (lo mette la procedura guidata)."""
    try:
        return pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].strip()
    except KeyError:
        return ""


def titolo_giochi(nome: str) -> str:
    return f"Ciao {nome}! A cosa vuoi giocare?" if nome else "A cosa vuoi giocare?"


def leggi_app(percorso: Path) -> list[App]:
    """Legge l'elenco dei giochi; un errore nel file dice quale voce correggere."""
    with percorso.open("rb") as file:
        voci = tomllib.load(file).get("app", [])
    elenco = []
    for numero, voce in enumerate(voci, 1):
        mancanti = {"nome", "emoji", "colore", "comando"} - voce.keys()
        if mancanti:
            raise ValueError(f"{percorso.name}, gioco {numero}: manca {', '.join(sorted(mancanti))}")
        comando = voce["comando"]
        if not isinstance(comando, list) or not comando or not all(isinstance(p, str) for p in comando):
            raise ValueError(f"{percorso.name}, gioco {numero}: comando deve essere un elenco di testi")
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", voce["colore"]):
            raise ValueError(f"{percorso.name}, gioco {numero}: colore deve essere come #FFD166")
        for campo in ("tasto_casa", "altri"):
            if not isinstance(voce.get(campo, False), bool):
                raise ValueError(f"{percorso.name}, gioco {numero}: {campo} deve essere true o false")
        elenco.append(App(voce["nome"], voce["emoji"], voce["colore"], tuple(comando), voce.get("tasto_casa", False),
                          voce.get("altri", False)))
    for altri, pagina in ((False, "nella pagina principale"), (True, "in Altri giochi")):
        quanti = sum(app.altri == altri for app in elenco)
        if quanti > MASSIMO_APP:
            raise ValueError(f"{percorso.name}: al massimo {MASSIMO_APP} giochi {pagina}, ce ne sono {quanti}")
    return elenco


def frase_tempo(secondi: int) -> str:
    """Il tempo residuo in parole. Arrotonda per difetto: non promette minuti che non ci sono."""
    minuti = max(secondi, 0) // 60
    if minuti < 1:
        return "Il tempo è quasi finito"
    ore, resto = divmod(minuti, 60)
    parti = []
    if ore:
        parti.append("1 ora" if ore == 1 else f"{ore} ore")
    if resto:
        parti.append("1 minuto" if resto == 1 else f"{resto} minuti")
    singolare = minuti == 1 or (ore == 1 and not resto)
    return f"{'Ti resta' if singolare else 'Ti restano'} {' e '.join(parti)}"


def avviso_da_dare(prima: int | None, adesso: int) -> int | None:
    """La soglia in minuti appena superata scendendo, se c'è (la più bassa)."""
    if prima is None:
        return None
    superate = [m for m in AVVISI_MINUTI if adesso <= m * 60 < prima]
    return min(superate) if superate else None


FUORI = {
    # perché non si gioca: disegno, Pixellino, prima riga, seconda riga, frase di Pixellino (frasi.toml)
    "finito": ("🌙", "dorme", "Il tempo per giocare è finito.", "Ciao, a domani!", "tempo-finito"),
    "tardi": ("🌙", "dorme", "È tardi: per oggi non si gioca più.", "Ciao, a domani!", "fuori-orario-tardi"),
    "presto": ("⏰", "normale", "Adesso non è l'ora di giocare.", "Potrai giocare dalle {ora}!", "fuori-orario"),
}
"""La pagina quando il tempo è a zero, secondo il perché (richiesta del genitore, 28 dicembre: prima diceva
sempre "il tempo è finito", anche fuori dall'orario permesso)."""


def perche_non_si_gioca(intervalli: list[tuple[int, int]] | None, adesso: int,
                        restano_oggi: int | None) -> tuple[str, int | None]:
    """Perché il tempo è a zero. intervalli: l'orario permesso di oggi (secondi dalla mezzanotte, come lo manda
    timekpr); restano_oggi: il tempo che resta in tutto oggi, comprese le fasce più avanti (timekpr, LEFTD).
    ("presto", inizio): fuori orario, ma più tardi si gioca ancora; ("tardi", None): l'orario di oggi è
    finito; ("finito", None): sono finiti i minuti (o non si sa)."""
    if not intervalli:
        return "finito", None
    for inizio, fine in sorted(intervalli):
        if inizio <= adesso < fine:
            return "finito", None
        if adesso < inizio:
            return ("presto", inizio) if restano_oggi is None or restano_oggi > 0 else ("finito", None)
    return "tardi", None


def ora_da_secondi(secondi: int) -> str:
    return f"{secondi // 3600}:{secondi % 3600 // 60:02d}"


def espressione_pixellino(secondi: int | None, finito: bool) -> str:
    """Come sta Pixellino: dorme quando il tempo è finito, è stanco negli ultimi minuti, se no è normale."""
    if finito:
        return "dorme"
    if secondi is not None and secondi <= MINUTI_STANCO * 60:
        return "stanco"
    return "normale"


CARTELLA_GENERE = Path("/etc/giochi")
"""Il genere di ogni account dei giochi sta in CARTELLA_GENERE/genere-ACCOUNT ("bambino" o "bambina"; lo scrive
la procedura guidata): un file per account, pronto per più bambini sullo stesso computer. Senza il file,
bambina: è il caso dei computer installati prima della versione-40."""


def file_genere() -> Path:
    """Il file del genere dell'account che sta giocando (per l'account "bambina": genere-bambina)."""
    try:
        account = pwd.getpwuid(os.getuid()).pw_name
    except KeyError:
        account = "bambina"
    return CARTELLA_GENERE / f"genere-{account}"


def gioca_un_bambino() -> bool:
    """True se chi gioca è un bambino: Pixellino usa allora le frasi al maschile (campo 'maschile' di
    frasi.toml). PIXELLINO_GENERE=bambino|bambina, se c'è, vale al posto del file (prove e video)."""
    valore = os.environ.get("PIXELLINO_GENERE")
    if valore is None:
        try:
            valore = file_genere().read_text(encoding="utf-8")
        except OSError:
            valore = ""
    return valore.strip() == "bambino"


def leggi_frasi(percorso: Path = FILE_FRASI, maschile: bool | None = None) -> dict[str, str]:
    """Le frasi di Pixellino per id; per un bambino, il testo 'maschile' delle frasi che lo hanno. Senza il
    file, nessuna frase (Pixellino dice solo i nomi e il tempo)."""
    campo = "maschile" if (gioca_un_bambino() if maschile is None else maschile) else "testo"
    try:
        with percorso.open("rb") as file:
            return {f["id"]: f.get(campo, f["testo"]) for f in tomllib.load(file).get("frase", [])}
    except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError) as errore:
        print(f"Frasi di Pixellino non lette da {percorso}: {errore}", file=sys.stderr)
        return {}


def con_nome(testo: str, nome: str) -> str:
    """Mette il nome al posto di {nome}; senza nome lo toglie, con gli spazi che restavano."""
    testo = testo.replace("{nome}", nome)
    return re.sub(r"\s+([!?.,])", r"\1", re.sub(r"\s{2,}", " ", testo)).strip()


def saluto_per_ora(ora: int) -> str:
    """L'id del saluto secondo l'ora del giorno."""
    if ora < 12:
        return "saluto-mattina"
    return "saluto-pomeriggio" if ora < 18 else "saluto-sera"


class VocePixellino:
    """La voce di Pixellino: un programma a parte (voce/parla.py, con Piper), avviato una volta, a cui si
    mandano le frasi una per riga. Se non c'è, o si ferma più di tre volte, si usa Festival."""

    def __init__(self, cartella: Path = CARTELLA_VOCE):
        self._python = cartella / "venv" / "bin" / "python"
        self._programma = cartella / "parla.py"
        self._processo: subprocess.Popen | None = None
        self._avvii = 0

    def dici(self, testo: str) -> bool:
        if self._processo is None or self._processo.poll() is not None:
            if self._avvii >= 3 or not (self._python.exists() and self._programma.exists()):
                return False
            self._avvii += 1
            try:
                self._processo = subprocess.Popen(
                    [str(self._python), str(self._programma)],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True, encoding="utf-8",
                )
            except OSError as errore:
                print(f"Voce di Pixellino non avviata: {errore}", file=sys.stderr)
                return False
        try:
            self._processo.stdin.write(" ".join(testo.split()) + "\n")
            self._processo.stdin.flush()
            return True
        except (BrokenPipeError, OSError):
            self._processo = None
            return False


VOCE = VocePixellino()

VOCE_FESTIVAL = Path("/usr/share/festival/voices/italian/lp_diphone")
"""La voce femminile italiana di Festival (pacchetto festvox-italp16k)."""


def comando_festival(testo: str) -> list[bytes]:
    """Il comando per Festival. Vuole il testo in Latin-1: in UTF-8 "è" lo blocca e non dice nulla."""
    frase = re.sub(r'["\\]', " ", testo)  # il testo va dentro una stringa di Scheme
    return [b"festival", b"-b", b"(voice_lp_diphone)", f'(SayText "{frase}")'.encode("latin-1", "ignore")]


def parla(testo: str) -> None:
    """Legge una frase ad alta voce con la voce di Pixellino (Piper, voce Serena). Se non c'è, con la voce
    femminile di Festival; mai con voci maschili (spd-say, espeak): Pixellino ha sempre la stessa voce
    (richiesta del genitore, 24 dicembre). Senza nessuna delle due, non dice nulla."""
    if not testo or VOCE.dici(testo):
        return
    if shutil.which("festival") and VOCE_FESTIVAL.is_dir():
        subprocess.Popen(comando_festival(testo), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def discendenti(pid: int) -> list[int]:
    """I processi avviati da pid, e quelli avviati da loro (letti da /proc)."""
    figli: dict[int, list[int]] = {}
    for voce in Path("/proc").iterdir():
        if not voce.name.isdigit():
            continue
        try:
            stato = (voce / "stat").read_text()
        except OSError:  # processo appena terminato
            continue
        genitore = int(stato.rsplit(")", 1)[1].split()[1])
        figli.setdefault(genitore, []).append(int(voce.name))
    trovati, da_vedere = [], [pid]
    while da_vedere:
        for figlio in figli.get(da_vedere.pop(), []):
            trovati.append(figlio)
            da_vedere.append(figlio)
    return trovati


def termina(pid: int, forza: bool = False) -> None:
    """Chiede a un gioco di chiudersi, insieme ai processi che ha avviato (forza: lo chiude d'autorità)."""
    for processo in [pid, *discendenti(pid)]:
        try:
            os.kill(processo, signal.SIGKILL if forza else signal.SIGTERM)
        except ProcessLookupError:
            pass


class SopraIlGioco(Gtk.Window):
    """Una piccola finestra sempre sopra il gioco, che non prende la tastiera."""

    MARGINE = 24

    def __init__(self, titolo: str, contenuto: Gtk.Widget, sopra_tutto: bool = False):
        # Una finestra "dock" sta sopra le finestre normali, ma non sopra un gioco a tutto schermo:
        # per quello serve una "popup", che openbox non gestisce e non può mettere sotto.
        super().__init__(title=titolo, type=Gtk.WindowType.POPUP if sopra_tutto else Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_keep_above(True)
        self.set_accept_focus(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_border_width(4)
        self.get_style_context().add_class("cornice")
        self.add(contenuto)

    def mostra(self, in_basso: bool) -> None:
        schermo = Gdk.Display.get_default()
        area = (schermo.get_primary_monitor() or schermo.get_monitor(0)).get_geometry()
        # La misura vera si conosce solo dopo aver preparato la finestra con il suo stile:
        # openbox non rispetta la "gravità" per questo tipo di finestra, quindi la si calcola qui.
        self.show_all()
        larghezza, altezza = self.get_size()
        if in_basso:  # a sinistra
            self.move(area.x + self.MARGINE, area.y + area.height - altezza - self.MARGINE)
        else:  # in alto al centro
            self.move(area.x + (area.width - larghezza) // 2, area.y + self.MARGINE)


class TastoCasa(SopraIlGioco):
    """Il tasto "Torna ai giochi", in basso a sinistra, per i giochi senza un'uscita evidente.

    A sinistra perché in KGeography lì c'è il pannello dei pulsanti, vuoto in basso, mentre in basso a
    destra, sulle carte d'Italia, c'erano la Calabria e la Sicilia, che coperte non si potevano cliccare.
    """

    def __init__(self, azione):
        tasto = pulsante("🏠 Torna ai giochi", azione, forte=True)
        tasto.get_style_context().add_class("casa")
        tasto.get_accessible().set_name("Torna ai giochi")
        super().__init__("Torna ai giochi", tasto)

    def mostra(self) -> None:
        super().mostra(in_basso=True)


class AvvisoTempo(SopraIlGioco):
    """L'avviso del tempo che resta, in alto al centro, visibile anche sopra un gioco a tutto schermo."""

    def __init__(self):
        self._testo = etichetta("", "avviso")
        super().__init__("Avviso", self._testo, sopra_tutto=True)
        self._timer = 0
        GLib.timeout_add_seconds(1, self._in_cima)

    def _in_cima(self) -> bool:
        """Se un gioco si è messo sopra (per esempio passando a tutto schermo), l'avviso torna in cima."""
        if self.get_visible() and self.get_window():
            self.get_window().raise_()
        return True

    def cambia_testo(self, testo: str) -> None:
        self._testo.set_text(f"⏰ {testo}")

    def avvisa(self, testo: str, secondi: int | None) -> None:
        """Mostra il testo; dopo secondi lo nasconde, con None resta visibile."""
        self.cambia_testo(testo)
        self.mostra(in_basso=False)
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0
        if secondi is not None:
            self._timer = GLib.timeout_add_seconds(secondi, self._scadenza)

    def _scadenza(self) -> bool:
        self._timer = 0
        self.hide()
        return False

    def nascondi(self) -> None:
        if self._timer:
            GLib.source_remove(self._timer)
        self._scadenza()


OROLOGIO_LATO = 76
"""Il diametro dell'orologio sopra i giochi su uno schermo 1280 x 800 (cresce con lo schermo, come i giochi)."""
OROLOGIO_MARGINE = 8
"""Dall'angolo in alto a destra. I giochi di "Gioca con Pixellino" lasciano libero questo angolo."""


def scala_schermo(larghezza: int, altezza: int) -> float:
    """La stessa scala dei giochi di Gioca con Pixellino (disegnati per 1280 x 800)."""
    return min(larghezza / 1280, altezza / 800)


def colore_orologio(secondi: int) -> tuple[float, float, float]:
    """Lo spicchio: verde, arancione negli ultimi 10 minuti, rosso negli ultimi 5."""
    if secondi > 10 * 60:
        return (0.024, 0.839, 0.627)
    if secondi > 5 * 60:
        return (1.0, 0.718, 0.012)
    return (0.937, 0.278, 0.435)


def disegna_orologio(cr, lato: float, secondi: int) -> None:
    """L'orologio da 60 minuti, come i timer da cucina: il quadrante bianco con le tacche ogni 5 minuti, lo
    spicchio colorato del tempo che resta (dalle 12 in senso orario, si restringe man mano) e la lancetta sul
    suo bordo. Oltre un'ora lo spicchio è pieno e c'è scritto "+1 h" (richiesta del genitore, 28 dicembre)."""
    import math
    r = lato / 2
    bordo = max(2.0, lato * 0.05)
    secondi = max(0, secondi)
    frazione = min(1.0, secondi / 3600)
    cr.new_path()                                     # niente righe lasciate a metà da chi disegnava prima
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.arc(r, r, r - bordo / 2, 0, 2 * math.pi)
    cr.set_source_rgb(1, 1, 1)
    cr.fill_preserve()
    cr.set_source_rgb(0.2, 0.19, 0.17)
    cr.set_line_width(bordo)
    cr.stroke()
    alto = -math.pi / 2
    if frazione > 0:
        cr.move_to(r, r)
        cr.arc(r, r, r - bordo, alto, alto + 2 * math.pi * frazione)
        cr.close_path()
        cr.set_source_rgb(*colore_orologio(secondi))
        cr.fill()
    cr.set_source_rgb(0.2, 0.19, 0.17)
    for k in range(12):                               # le tacche: più lunghe a 0, 15, 30 e 45 minuti
        angolo = alto + k * math.pi / 6
        dentro = r - bordo - lato * (0.12 if k % 3 == 0 else 0.07)
        fuori = r - bordo * 1.4
        cr.set_line_width(max(1.0, lato * (0.035 if k % 3 == 0 else 0.022)))
        cr.move_to(r + dentro * math.cos(angolo), r + dentro * math.sin(angolo))
        cr.line_to(r + fuori * math.cos(angolo), r + fuori * math.sin(angolo))
        cr.stroke()
    angolo = alto + 2 * math.pi * frazione            # la lancetta, sul bordo dello spicchio
    lunga = r - bordo * 2.2
    cr.set_line_width(max(2.0, lato * 0.06))
    cr.move_to(r, r)
    cr.line_to(r + lunga * math.cos(angolo), r + lunga * math.sin(angolo))
    cr.stroke()
    cr.arc(r, r, max(2.0, lato * 0.07), 0, 2 * math.pi)
    cr.fill()
    if secondi > 3600:
        testo = f"+{secondi // 3600} h"
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(lato * 0.22)
        estensione = cr.text_extents(testo)
        x, y = r - estensione.width / 2 - estensione.x_bearing, r + lato * 0.3
        cr.set_source_rgb(1, 1, 1)
        cr.rectangle(x - lato * 0.04, y + estensione.y_bearing - lato * 0.03,
                     estensione.width + lato * 0.08, estensione.height + lato * 0.06)
        cr.fill()
        cr.set_source_rgb(0.2, 0.19, 0.17)
        cr.move_to(x, y)
        cr.show_text(testo)


class OrologioTempo(SopraIlGioco):
    """L'orologio del tempo che resta, piccolo, in alto a destra sopra qualunque gioco (anche a tutto schermo),
    finché un gioco è aperto: la bambina tiene d'occhio il tempo mentre gioca. È rotondo e lascia passare i
    clic: se copre un pezzetto del gioco, lì si clicca lo stesso. Fra un aggiornamento di timekpr (ogni
    RICHIESTA_TEMPO_S secondi) e l'altro la lancetta scorre da sola, un secondo alla volta."""

    def __init__(self):
        self._area = Gtk.DrawingArea()
        super().__init__("Tempo", self._area, sopra_tutto=True)
        self.set_border_width(0)
        self.get_style_context().remove_class("cornice")
        self._secondi = 0
        self._quando = time.monotonic()
        self._area.connect("draw", lambda _area, cr: disegna_orologio(cr, self._lato(), self.secondi_adesso()))
        GLib.timeout_add_seconds(1, self._ogni_secondo)

    @staticmethod
    def _geometria() -> Gdk.Rectangle:
        schermo = Gdk.Display.get_default()
        return (schermo.get_primary_monitor() or schermo.get_monitor(0)).get_geometry()

    def _lato(self) -> int:
        area = self._geometria()
        return max(40, round(OROLOGIO_LATO * scala_schermo(area.width, area.height)))

    def imposta(self, secondi: int) -> None:
        self._secondi, self._quando = secondi, time.monotonic()
        self._area.queue_draw()

    def secondi_adesso(self) -> int:
        return max(0, self._secondi - int(time.monotonic() - self._quando))

    def _ogni_secondo(self) -> bool:
        if self.get_visible():
            self._area.queue_draw()
            if self.get_window():                       # se il gioco si è messo sopra, l'orologio torna in cima
                self.get_window().raise_()
        return True

    def mostra(self, in_basso: bool = False) -> None:
        area = self._geometria()
        lato = self._lato()
        margine = round(OROLOGIO_MARGINE * scala_schermo(area.width, area.height))
        self._area.set_size_request(lato, lato)
        self.resize(lato, lato)
        self.show_all()
        self.move(area.x + area.width - lato - margine, area.y + margine)
        # rotondo (forma della finestra: X non ha bisogno di un compositore) e trasparente ai clic
        maschera = cairo.ImageSurface(cairo.FORMAT_ARGB32, lato, lato)
        cr = cairo.Context(maschera)
        cr.arc(lato / 2, lato / 2, lato / 2, 0, 6.2832)
        cr.fill()
        self.shape_combine_region(Gdk.cairo_region_create_from_surface(maschera))
        self.input_shape_combine_region(cairo.Region())


class TempoTimekpr:
    """Ascolta il tempo residuo che timekpr-next comunica all'utente della sessione."""

    NOME = "com.timekpr.server"
    INTERFACCIA = "com.timekpr.server.user.limits"

    def __init__(self, quando_cambia, bus: Gio.DBusConnection | None = None, utente: str | None = None,
                 quando_orario=None, quando_oggi=None):
        self._quando_cambia = quando_cambia
        self._quando_orario = quando_orario        # l'orario permesso di ogni giorno (fuori orario)
        self._quando_oggi = quando_oggi            # il tempo che resta in tutto oggi
        self._utente = utente or getpass.getuser()
        self._ultimo = 0.0
        try:
            self._bus = bus or Gio.bus_get_sync(Gio.BusType.SYSTEM)
        except GLib.Error as errore:
            print(f"Tempo residuo non disponibile: {errore.message}", file=sys.stderr)
            return
        self._bus.signal_subscribe(
            self.NOME, self.INTERFACCIA, "timeLeft", percorso_utente(self._utente), None,
            Gio.DBusSignalFlags.NONE, self._ricevuto,
        )
        if self._quando_orario:
            self._bus.signal_subscribe(
                self.NOME, self.INTERFACCIA, "timeLimits", percorso_utente(self._utente), None,
                Gio.DBusSignalFlags.NONE, self._orario,
            )
        self._chiedi()
        GLib.timeout_add_seconds(RICHIESTA_TEMPO_S, self._chiedi)

    def _chiedi(self) -> bool:
        if self._ultimo and time.monotonic() - self._ultimo > TEMPO_SCADUTO_S:
            self._ultimo = 0.0
            self._quando_cambia(None)
        if self._quando_orario:                    # prima l'orario, così il perché è già noto
            self._bus.call(
                self.NOME, "/com/timekpr/server", self.INTERFACCIA, "requestTimeLimits",
                GLib.Variant("(s)", (self._utente,)), None, Gio.DBusCallFlags.NO_AUTO_START, 3000, None,
                self._risposta,
            )
        self._bus.call(
            self.NOME, "/com/timekpr/server", self.INTERFACCIA, "requestTimeLeft",
            GLib.Variant("(s)", (self._utente,)), None, Gio.DBusCallFlags.NO_AUTO_START, 3000, None,
            self._risposta,
        )
        return True

    @staticmethod
    def _risposta(bus, risultato) -> None:
        try:
            bus.call_finish(risultato)
        except GLib.Error as errore:
            print(f"timekpr non risponde: {errore.message}", file=sys.stderr)

    def _ricevuto(self, _bus, _mittente, _percorso, _interfaccia, _segnale, parametri) -> None:
        _priorita, valori = parametri.unpack()
        self._ultimo = time.monotonic()
        senza_limiti = valori.get("TNL", 0) > 0
        if self._quando_oggi:
            self._quando_oggi(valori.get("LEFTD"))
        self._quando_cambia(None if senza_limiti else valori.get("LEFT"))

    def _orario(self, _bus, _mittente, _percorso, _interfaccia, _segnale, parametri) -> None:
        _priorita, limiti = parametri.unpack()
        self._quando_orario(orario_da_timekpr(limiti))


def orario_da_timekpr(limiti: dict) -> dict[int, list[tuple[int, int]]]:
    """Dal segnale timeLimits di timekpr: per ogni giorno (1 lunedì ... 7 domenica) le fasce permesse, in
    secondi dalla mezzanotte ({"1": {"LIMITD": ..., "INTERVALS": [[inizio, fine, non_contato], ...]}, ...})."""
    orario = {}
    for giorno, valori in limiti.items():
        if str(giorno).isdigit() and isinstance(valori, dict):
            try:
                orario[int(giorno)] = [(int(f[0]), int(f[1])) for f in valori.get("INTERVALS", [])]
            except (TypeError, ValueError, IndexError):
                continue
    return orario


def percorso_utente(utente: str) -> str:
    """Come lo costruisce timekpr-next: il nome utente senza punti e trattini."""
    return "/com/timekpr/server/user/" + utente.replace(".", "").replace("-", "")


class Pixellino(Gtk.Image):
    """La mascotte, animata con pochi fotogrammi: sbatte le palpebre ogni tanto, saluta muovendo il braccio,
    è stanca o dorme secondo il tempo rimasto. Senza i fotogrammi non si vede (e la schermata va lo stesso)."""

    FOTOGRAMMI = ("normale", "chiusi", "stanco", "dorme", "braccio-giu")

    def __init__(self, cartella: Path = CARTELLA_PIXELLINO, espressione: str = "normale"):
        super().__init__()
        self._immagini: dict[str, GdkPixbuf.Pixbuf] = {}
        for nome in self.FOTOGRAMMI:
            try:
                self._immagini[nome] = GdkPixbuf.Pixbuf.new_from_file(str(cartella / f"pixellino-{nome}.png"))
            except GLib.Error:
                pass
        self.espressione = espressione
        self._occhi_chiusi = False
        self._braccio_giu = False
        self._saluti = 0
        self.set_no_show_all(not self._immagini)
        self._ridisegna()
        if self._immagini and espressione != "dorme":
            self._prossimo_battito()

    def fotogramma(self) -> str:
        if self.espressione == "dorme":
            return "dorme"
        if self._occhi_chiusi:
            return "chiusi"
        if self._braccio_giu:
            return "braccio-giu"
        return self.espressione

    def _ridisegna(self) -> None:
        immagine = self._immagini.get(self.fotogramma()) or self._immagini.get("normale")
        if immagine:
            self.set_from_pixbuf(immagine)

    def imposta(self, espressione: str) -> None:
        if espressione != self.espressione:
            self.espressione = espressione
            self._ridisegna()

    def saluta(self, volte: int = 3) -> None:
        """Abbassa e rialza il braccio alcune volte."""
        if self._saluti == 0 and self._immagini:
            self._saluti = volte * 2
            GLib.timeout_add(300, self._passo_saluto)

    def _passo_saluto(self) -> bool:
        self._saluti -= 1
        self._braccio_giu = self._saluti % 2 == 1
        self._ridisegna()
        return self._saluti > 0

    def _prossimo_battito(self) -> bool:
        GLib.timeout_add(random.randint(3000, 7000), self._battito)
        return False

    def _battito(self) -> bool:
        self._occhi_chiusi = True
        self._ridisegna()
        GLib.timeout_add(160, self._riapri)
        return False

    def _riapri(self) -> bool:
        self._occhi_chiusi = False
        self._ridisegna()
        self._prossimo_battito()
        return False


class PixellinoAnimato(Gtk.DrawingArea):
    """Pixellino che vive sul prato in fondo alla schermata dei giochi: cammina avanti e indietro, si ferma,
    muove le braccia, sbatte le palpebre, fa qualche saltello; salta quando lo si clicca (e chiama
    quando_cliccato) e quando la bambina torna da un gioco. Stanco: fermo con le braccia giù; dorme: fermo.
    Un passo ogni PASSO_MS; in pausa (gioco aperto) non fa nulla. Senza fotogrammi non si vede."""

    FOTOGRAMMI = ("normale", "chiusi", "braccio-giu", "chiusi-giu", "braccia-su", "destra", "stanco", "dorme",
                  "piegato", "salto", "passo-1", "passo-2")
    PASSO_MS = 125
    PIXEL_PER_PASSO = 8

    def __init__(self, cartella: Path = CARTELLA_PIXELLINO, quando_cliccato=None, caso: random.Random | None = None):
        super().__init__()
        self._immagini: dict[str, GdkPixbuf.Pixbuf] = {}
        for nome in self.FOTOGRAMMI:
            try:
                self._immagini[nome] = GdkPixbuf.Pixbuf.new_from_file(str(cartella / f"pixellino-{nome}.png"))
            except GLib.Error:
                pass
        self._specchiate: dict[str, GdkPixbuf.Pixbuf] = {}
        self._caso = caso or random.Random()
        self._quando_cliccato = quando_cliccato
        self.espressione = "normale"
        self.stato = "fermo"                 # fermo, cammina
        self.posa = "normale"                # le braccia quando è fermo
        self._durata_posa = 0
        self._sequenza: list[str] = []       # fotogrammi da mostrare uno per passo (salto, saluto)
        self._occhi_chiusi = 0
        self._attesa = 16
        self._meta = 0.0
        self.x = 0.0
        self.verso = 1                       # 1 verso destra, -1 verso sinistra (disegno specchiato)
        self._passo = 0
        self.in_pausa = False
        self._ultimo: tuple | None = None
        primo = self._immagini.get("normale")
        self.larghezza_disegno = primo.get_width() if primo else 0
        self.set_size_request(-1, primo.get_height() if primo else 0)
        self.set_no_show_all(not self._immagini)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.connect("draw", self._disegna)
        self.connect("button-press-event", self._clic)
        if self._immagini:
            GLib.timeout_add(self.PASSO_MS, self._tick)

    # --- comandi dalla schermata
    def imposta(self, espressione: str) -> None:
        if espressione != self.espressione:
            self.espressione = espressione
            if espressione != "normale":
                self.stato = "fermo"
            self.queue_draw()

    def saluta(self, volte: int = 3) -> None:
        self._sequenza = ["braccio-giu", "braccio-giu", "normale", "normale"] * volte

    def salta(self) -> None:
        self._sequenza = ["piegato", "piegato", "salto", "salto", "salto", "piegato", "piegato"]

    def pausa(self, in_pausa: bool) -> None:
        self.in_pausa = in_pausa

    # --- ogni passo
    def _limite(self) -> float:
        return max(0.0, self.get_allocated_width() - self.larghezza_disegno)

    def _tick(self) -> bool:
        if not self.in_pausa and self.get_mapped():
            self.avanza()
        return True

    def avanza(self) -> None:
        """Un passo dell'animazione (separato dal timer, per le prove)."""
        if self._sequenza:
            self._sequenza.pop(0)
        elif self.espressione != "normale":
            self._fermo(stanco=True)
        elif self.stato == "cammina":
            distanza = self._meta - self.x
            if abs(distanza) <= self.PIXEL_PER_PASSO:
                self.x = self._meta
                self.stato = "fermo"
                self._attesa = self._caso.randint(12, 40)
            else:
                self.verso = 1 if distanza > 0 else -1
                self.x += self.verso * self.PIXEL_PER_PASSO
                self._passo += 1
        else:
            self._fermo(stanco=False)
        corrente = (self.fotogramma(), round(self.x), self.verso)
        if corrente != self._ultimo:
            self._ultimo = corrente
            self.queue_draw()

    def _fermo(self, stanco: bool) -> None:
        if self._occhi_chiusi:
            self._occhi_chiusi -= 1
        elif self._caso.random() < 0.03:
            self._occhi_chiusi = 1                          # battito di palpebre
        if stanco:
            return
        if self._durata_posa:
            self._durata_posa -= 1
            if not self._durata_posa:
                self.posa = "normale"
        elif self._caso.random() < 0.02:
            self.posa = self._caso.choice(["destra", "braccia-su", "braccio-giu"])
            self._durata_posa = self._caso.randint(8, 20)
        self._attesa -= 1
        if self._attesa <= 0:
            scelta = self._caso.random()
            if scelta < 0.6 and self._limite() > 0:
                # una passeggiata vera: almeno un terzo del prato, se c'è spazio
                limite = int(self._limite())
                lontane = [m for m in (self._caso.randint(0, limite) for _ in range(5))
                           if abs(m - self.x) >= limite / 3] or [self._caso.randint(0, limite)]
                self._meta = float(lontane[0])
                self.stato = "cammina"
            elif scelta < 0.85:
                self.salta()
            else:
                self.saluta(volte=2)
            self.posa, self._durata_posa = "normale", 0
            self._attesa = self._caso.randint(16, 48)

    def fotogramma(self) -> str:
        if self._sequenza:
            return self._sequenza[0]
        if self.espressione == "dorme":
            return "dorme"
        base = "stanco" if self.espressione == "stanco" else self.posa
        if self.stato == "cammina" and self.espressione == "normale":
            return "passo-1" if (self._passo // 2) % 2 == 0 else "passo-2"
        if self._occhi_chiusi and base in ("normale", "braccio-giu", "stanco"):
            return "chiusi" if base == "normale" else "chiusi-giu"
        return base

    # --- disegno e clic
    def _immagine(self, nome: str) -> GdkPixbuf.Pixbuf | None:
        immagine = self._immagini.get(nome) or self._immagini.get("normale")
        if immagine is None or self.verso > 0:
            return immagine
        if nome not in self._specchiate:
            self._specchiate[nome] = immagine.flip(True)
        return self._specchiate[nome]

    def _disegna(self, _area, contesto) -> bool:
        immagine = self._immagine(self.fotogramma())
        if immagine is not None:
            self.x = min(self.x, self._limite())
            Gdk.cairo_set_source_pixbuf(contesto, immagine, self.x,
                                        self.get_allocated_height() - immagine.get_height())
            contesto.paint()
        return False

    def _clic(self, _area, evento) -> bool:
        if self.x <= evento.x <= self.x + self.larghezza_disegno:
            self.salta()
            if self._quando_cliccato:
                self._quando_cliccato()
            return True
        return False


class Schermata(Gtk.Stack):
    """Le pagine: giochi (con le due facce: principali e altri giochi), attesa, finito, errore, spegnimento.
    Chiuso un gioco si torna alla faccia da cui era partito."""

    def __init__(self, elenco: list[App], prova: bool, larghezza: int, altezza: int | None = None,
                 bambini: list[tuple[str, str, str]] | None = None, account: str | None = None,
                 live: bool | None = None):
        """bambini: (account, nome, genere) dei bambini del computer (con più di uno, "Chi gioca?");
        None: quelli veri (nessuno con --prova). live: si prova dalla chiavetta (pulsante "Installa Pixellino");
        None: lo dice SEGNO_LIVE."""
        super().__init__(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.bambini = ([] if prova else bambini_del_computer()) if bambini is None else bambini
        self._account = account_attuale() if account is None else account
        appena = (account_giochi is not None and not prova
                  and account_giochi.appena_scelto(self._account, time.time()))
        self.chi_gioca = len(self.bambini) > 1 and not appena
        """All'inizio si chiede "Chi gioca?" (più bambini, e non è appena stato scelto questo)."""
        self.live = (SEGNO_LIVE.exists() and not prova) if live is None else live
        self.get_style_context().add_class("schermata")
        self._prova = prova
        self._secondi: int | None = None
        self.avviata: App | None = None
        self._pid: int | None = None
        self._chiusura_chiesta = False
        self._tasto_casa: TastoCasa | None = None
        self._avviso: AvvisoTempo | None = None
        self._orologio: OrologioTempo | None = None
        self._orario: dict[int, list[tuple[int, int]]] | None = None   # l'orario permesso (da timekpr)
        self._restano_oggi: int | None = None
        self.perche = "finito"                     # perché il tempo è a zero: finito, tardi, presto
        self._inizio: int | None = None            # con "presto": l'ora da cui si gioca
        self._scadenza: int | None = None
        """Il conto alla rovescia degli ultimi secondi: la buonanotte arriva alla scadenza esatta, senza
        aspettare la prossima risposta di timekpr (che arriva ogni RICHIESTA_TEMPO_S secondi)."""
        self.finito = False
        """Il tempo è finito: al posto dei giochi c'è il saluto, finché il genitore non aggiunge tempo."""
        self._tempo = etichetta("", "tempo")
        self._tempo.set_no_show_all(True)
        self.frasi = leggi_frasi()
        self._nome = nome_bambina()
        self._sopra: int | None = None
        """Il timer del mouse fermo su un gioco (per dirne il nome)."""
        self.pixellino = PixellinoAnimato(quando_cliccato=lambda: self.dici("solletico"))
        self.pixellino.saluta()  # ciao!
        self.dici("chi-gioca" if self.chi_gioca else saluto_per_ora(time.localtime().tm_hour))
        self._attesa = etichetta("", "messaggio")

        mostrate = elenco if prova else [app for app in elenco if app.installata]
        self.add_named(self._pagina_giochi(mostrate, larghezza, altezza), "giochi")
        self.add_named(colonna(etichetta("⏳", "disegno"), self._attesa), "attesa")
        # Tempo finito: la schermata resta qui (timekpr non chiude più la sessione), con il tasto per spegnere.
        # Il genitore entra con Ctrl+Alt+G.
        self._fuori_disegno = etichetta("🌙", "disegno")
        self._fuori_dorme = Pixellino(espressione="dorme")
        self._fuori_sveglio = Pixellino()
        for pixellino in (self._fuori_dorme, self._fuori_sveglio):    # li mostra _aggiorna_fuori, non show_all
            pixellino.set_no_show_all(True)
        self._fuori_dorme.set_visible(bool(self._fuori_dorme._immagini))
        self._fuori_righe = (etichetta("", "messaggio"), etichetta("", "messaggio"))
        pulsanti_fuori = [pulsante("Spegni il computer", self._chiedi_spegni, forte=True)]
        if len(self.bambini) > 1:                  # finito il tempo di uno, può giocare un altro
            pulsanti_fuori.append(pulsante("👥 Chi gioca?", self.mostra_chi))
        self.add_named(
            colonna(
                riga(self._fuori_disegno, self._fuori_dorme, self._fuori_sveglio),
                *self._fuori_righe,
                riga(*pulsanti_fuori),
            ),
            "finito",
        )
        if len(self.bambini) > 1:
            self.add_named(self._pagina_chi(), "chi")
            if self.chi_gioca:
                GLib.idle_add(self._chi_all_inizio)
        if self.live:
            self._installa_errore = etichetta("", "messaggio")
            self._installa_errore.set_no_show_all(True)
            spiegazione = etichetta("Vuoi installarlo sul computer? L'installazione chiede dove metterlo e una "
                                    "password per il genitore. Meglio farla con un adulto.", "spiegazione")
            spiegazione.set_line_wrap(True)
            spiegazione.set_max_width_chars(60)
            spiegazione.set_justify(Gtk.Justification.CENTER)
            self.add_named(
                colonna(
                    etichetta("💾", "disegno"),
                    etichetta("Stai provando Pixellino dalla chiavetta: niente viene salvato.", "messaggio"),
                    spiegazione,
                    self._installa_errore,
                    riga(pulsante("Sì, installa", self._apri_installatore, forte=True),
                         pulsante("No, gioco ancora", self.torna)),
                ),
                "installa",
            )
            if INSTALLA_SUBITO.exists():
                GLib.idle_add(lambda: self._apri_installatore() and False)
            elif TOGLI_SUBITO.exists():
                GLib.idle_add(lambda: self._apri_togli() and False)
        self.add_named(
            colonna(
                etichetta("🙈", "disegno"),
                etichetta("Questo gioco non si apre. Chiama un adulto.", "messaggio"),
                riga(pulsante("Torna ai giochi", self.torna, forte=True)),
            ),
            "errore",
        )
        self.add_named(
            colonna(
                etichetta("🌙", "disegno"),
                etichetta("Vuoi spegnere il computer?", "messaggio"),
                riga(pulsante("No, gioco ancora", self._non_spegnere, forte=True), pulsante("Sì, spegni", self._spegni)),
            ),
            "spegni",
        )

    # --- "Chi gioca?" (più bambini sullo stesso computer) ---

    def _pagina_chi(self) -> Gtk.Widget:
        """I bambini come riquadri grandi, al centro; se sono tanti vanno a capo (4 per riga) e più piccoli."""
        per_riga = 4 if len(self.bambini) > 4 else len(self.bambini)
        caselle = Gtk.Grid(column_spacing=28, row_spacing=28, halign=Gtk.Align.CENTER)
        lato = 300 if len(self.bambini) <= 3 else 240 if len(self.bambini) <= 8 else 180
        for indice, (account, nome, genere) in enumerate(self.bambini):
            scritta = etichetta(nome, "nome")
            scritta.set_line_wrap(True)
            scritta.set_justify(Gtk.Justification.CENTER)
            tasto = Gtk.Button()
            tasto.add(colonna(etichetta("👦" if genere == "bambino" else "👧", "disegno"), scritta, spazio=8))
            tasto.set_size_request(lato, int(lato * 0.75))
            tasto.get_style_context().add_class("riquadro")
            if len(self.bambini) <= 3:
                tasto.get_style_context().add_class("grande")
            colora(tasto, COLORI_BAMBINI.get(genere, COLORI_BAMBINI["bambina"]))
            tasto.get_accessible().set_name(nome)
            tasto.connect("clicked", lambda _t, a=account: self.scegli(a))
            caselle.attach(tasto, indice % per_riga, indice // per_riga, 1, 1)
        self._chi_errore = etichetta("", "messaggio")
        self._chi_errore.set_no_show_all(True)
        return colonna(Pixellino(), etichetta("Chi gioca?", "messaggio"), caselle, self._chi_errore)

    def _chi_all_inizio(self) -> bool:
        self.set_visible_child_name("chi")
        return False

    def mostra_chi(self) -> None:
        if self.avviata:
            return
        self._chi_errore.hide()
        self.set_visible_child_name("chi")
        self.dici("chi-gioca")

    def scegli(self, account: str) -> None:
        """Un bambino ha toccato il suo nome. Se è questo account si gioca qui; se no si riparte nel suo."""
        if account == self._account:
            self.torna()
            if self.finito:
                self.dici(FUORI[self.perche][4], ora=ora_da_secondi(self._inizio) if self._inizio is not None else "")
            else:
                self.dici(saluto_per_ora(time.localtime().tm_hour))
            return
        if self._prova:
            print(f"Prova: qui si ripartirebbe nell'account {account}.")
            return
        self._attesa.set_text("Un momento…")
        self.set_visible_child_name("attesa")
        try:
            processo = Gio.Subprocess.new(CAMBIA_GIOCATORE + [account], Gio.SubprocessFlags.STDERR_PIPE)
        except GLib.Error as errore:
            self._non_cambiato(errore.message)
            return

        def fatto(processo, risultato) -> None:
            try:
                _ok, _uscita, errori = processo.communicate_utf8_finish(risultato)
            except GLib.Error as errore:
                self._non_cambiato(errore.message)
                return
            if processo.get_exit_status() != 0:
                self._non_cambiato(errori or "")
            # se è andato, la sessione si chiude e riparte nell'altro account
        processo.communicate_utf8_async(None, None, fatto)

    # --- Dalla chiavetta live: installare Pixellino sul computer ---

    def chiedi_installa(self) -> None:
        if self.avviata:
            return
        self._installa_errore.hide()
        self.set_visible_child_name("installa")

    def _apri_installatore(self) -> None:
        """Apre Calamares, sopra la schermata. Intanto la pagina dice di aspettare: i controlli prima di Calamares
        durano qualche secondo, e tornando subito ai giochi sembrava che non avesse funzionato (seconda prova sul
        portatile, 31 dicembre). Si torna ai giochi quando l'installatore si chiude."""
        self._attesa.set_text("Preparo l'installazione: un momento…")
        self.set_visible_child_name("attesa")
        if self._prova:
            print("Prova: qui si aprirebbe l'installatore.")
            GLib.timeout_add_seconds(2, lambda: self.torna() and False)
            return
        try:
            processo = Gio.Subprocess.new(INSTALLA, Gio.SubprocessFlags.STDERR_PIPE)
        except GLib.Error as errore:
            self._installatore_fallito(errore.message)
            return

        def fatto(processo, risultato) -> None:
            try:
                _ok, _uscita, errori = processo.communicate_utf8_finish(risultato)
            except GLib.Error as errore:
                self._installatore_fallito(errore.message)
                return
            # 126: la richiesta di pkexec chiusa; 3: installa-pixellino ha già spiegato con una finestra perché
            # non si installa (o si è risposto "No" a "Pixellino è già installato")
            if processo.get_exit_status() in (0, 3, 126):
                self.torna()
            else:
                self._installatore_fallito(errori or "")
        processo.communicate_utf8_async(None, None, fatto)

    def _apri_togli(self) -> None:
        """Apre togli-pixellino (le sue finestre stanno sopra la schermata, che intanto dice di aspettare). Chiuse
        le finestre si torna ai giochi: quello che è successo l'hanno già detto loro."""
        self._attesa.set_text("Togli Pixellino dal computer: un momento…")
        self.set_visible_child_name("attesa")
        if self._prova:
            print("Prova: qui si aprirebbe togli-pixellino.")
            GLib.timeout_add_seconds(2, lambda: self.torna() and False)
            return
        try:
            processo = Gio.Subprocess.new(TOGLI, Gio.SubprocessFlags.STDERR_PIPE)
        except GLib.Error as errore:
            print(f"Togli Pixellino: non si apre: {errore.message}", file=sys.stderr)
            self.torna()
            return

        def fatto(processo, risultato) -> None:
            try:
                _ok, _uscita, errori = processo.communicate_utf8_finish(risultato)
            except GLib.Error as errore:
                errori = errore.message
            if processo.get_exit_status() not in (0, 3, 126):
                print(f"Togli Pixellino: {(errori or '').strip()}", file=sys.stderr)
            self.torna()
        processo.communicate_utf8_async(None, None, fatto)

    def _installatore_fallito(self, errore: str) -> None:
        print(f"Installa Pixellino: l'installatore non si apre: {errore.strip()}", file=sys.stderr)
        self._installa_errore.set_text("L'installazione non si apre. Riavvia dalla chiavetta e scegli "
                                       "«Installa Pixellino».")
        self._installa_errore.show()
        self.set_visible_child_name("installa")

    def _non_cambiato(self, errore: str) -> None:
        print(f"Chi gioca?: non riesco a cambiare account: {errore.strip()}", file=sys.stderr)
        self._chi_errore.set_text("Non riesco a cambiare. Chiama un adulto.")
        self._chi_errore.show()
        self.set_visible_child_name("chi")

    def dici(self, id_frase: str, prima: str = "", **valori: str) -> None:
        """Pixellino dice la frase id_frase (da frasi.toml), con il nome della bambina e i 'valori' ({ora});
        'prima' la precede."""
        testo = self.frasi.get(id_frase, "")
        for chiave, valore in valori.items():
            testo = testo.replace("{" + chiave + "}", valore)
        testo = con_nome(testo, self._nome)
        parla(" ".join(t for t in (prima, testo) if t))

    def _pagina_giochi(self, elenco: list[App], larghezza: int, altezza: int | None = None) -> Gtk.Widget:
        """La pagina dei giochi. Ha due facce (self.facce): la principale, con i giochi senza 'altri' e il
        riquadro "Altri giochi", e quella degli altri giochi, con il tasto Indietro. La testata (con il tempo) e
        il prato di Pixellino sono gli stessi per tutte e due."""
        pagina = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20, margin=32)
        testata = Gtk.Box(spacing=20)
        self.indietro = pulsante("◀ Indietro", self.mostra_principali, forte=True)
        self.indietro.set_no_show_all(True)
        testata.pack_start(self.indietro, False, False, 0)
        self._titolo = etichetta(titolo_giochi(self._nome), "titolo")
        testata.pack_start(self._titolo, False, False, 0)
        testata.pack_end(self._tempo, False, False, 0)
        if len(self.bambini) > 1:                  # si torna a "Chi gioca?"
            testata.pack_end(pulsante("👥 Chi gioca?", self.mostra_chi), False, False, 0)
        if self.live:                              # dalla chiavetta: si prova, e si può installare
            testata.pack_end(pulsante("💾 Installa Pixellino", self.chiedi_installa, forte=True), False, False, 0)
        pagina.pack_start(testata, False, False, 0)

        principali = [app for app in elenco if not app.altri]
        altri = [app for app in elenco if app.altri]
        self.facce = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        riquadri = principali + ([ALTRI_GIOCHI] if altri else [])
        self.facce.add_named(self._griglia(riquadri, larghezza, altezza), "principali")
        self.facce.add_named(self._griglia(altri, larghezza, altezza), "altri")
        pagina.pack_start(self.facce, True, True, 0)

        fondo = Gtk.Box(spacing=20)
        fondo.get_style_context().add_class("prato")
        fondo.pack_start(self.pixellino, True, True, 0)         # il prato dove vive Pixellino
        spegni = pulsante("Spegni", self._chiedi_spegni)
        spegni.set_valign(Gtk.Align.END)
        fondo.pack_end(spegni, False, False, 0)
        pagina.pack_end(fondo, False, False, 0)
        return pagina

    def _griglia(self, elenco: list[App], larghezza: int, altezza: int | None) -> Gtk.Widget:
        if not elenco:
            return etichetta("Non ci sono giochi. Chiama un adulto.", "messaggio")
        colonne = min(len(elenco), 3 if len(elenco) <= 6 else 4)
        grandi = len(elenco) <= 2           # due soli riquadri (la pagina principale): più grandi
        lato = min(440 if grandi else 340, (larghezza - 64) // colonne - 28)
        if altezza:
            # In altezza: margini, titolo e il prato di Pixellino in fondo
            righe = -(-len(elenco) // colonne)
            spazio = altezza - 64 - 60 - 2 * 20 - self.pixellino.get_size_request()[1]
            lato = max(120, min(lato, int((spazio - 28 * (righe - 1)) / righe / 0.68)))
        griglia = Gtk.Grid(
            row_spacing=28, column_spacing=48 if grandi else 28, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER
        )
        for indice, app in enumerate(elenco):
            griglia.attach(self._riquadro(app, lato, grandi), indice % colonne, indice // colonne, 1, 1)
        return griglia

    def _riquadro(self, app: App, lato: int, grande: bool = False) -> Gtk.Button:
        nome = etichetta(app.nome, "nome")
        nome.set_line_wrap(True)
        nome.set_justify(Gtk.Justification.CENTER)
        tasto = Gtk.Button()
        tasto.add(colonna(etichetta(app.emoji, "disegno"), nome, spazio=8))
        tasto.set_size_request(lato, int(lato * 0.68))
        tasto.get_style_context().add_class("riquadro")
        if grande:
            tasto.get_style_context().add_class("grande")
        colora(tasto, app.colore)
        tasto.get_accessible().set_name(app.nome)
        tasto.connect("clicked", lambda _tasto: self.mostra_altri() if app is ALTRI_GIOCHI else self.apri(app))
        tasto.connect("enter-notify-event", lambda *_: self._mouse_sopra(app))
        tasto.connect("leave-notify-event", lambda *_: self._mouse_via())
        return tasto

    def _mouse_sopra(self, app: App) -> None:
        self._mouse_via()
        self._sopra = GLib.timeout_add(ATTESA_NOME_MS, self._dici_nome, app)

    def _mouse_via(self) -> None:
        if self._sopra is not None:
            GLib.source_remove(self._sopra)
            self._sopra = None

    def _dici_nome(self, app: App) -> bool:
        self._sopra = None
        if not self.avviata and self.get_visible_child_name() == "giochi":
            parla(f"{app.nome}!")
        return False

    def mostra_altri(self) -> None:
        """Il riquadro "Altri giochi": la faccia con gli altri giochi e il tasto Indietro."""
        if self.avviata or self.finito:
            return
        self._mouse_via()
        self.facce.set_visible_child_name("altri")
        self._titolo.set_text(ALTRI_GIOCHI.nome)
        self.indietro.show()
        self.dici("altri-giochi")

    def mostra_principali(self) -> None:
        self._mouse_via()
        self.facce.set_visible_child_name("principali")
        self._titolo.set_text(titolo_giochi(self._nome))
        self.indietro.hide()

    def apri(self, app: App) -> None:
        if self.avviata or self.finito:  # un doppio clic non apre due volte; a tempo finito niente giochi
            return
        self._mouse_via()
        self._attesa.set_text(f"Apro: {app.nome}")
        self.set_visible_child_name("attesa")
        ambiente = {**os.environ, "LANG": "it_IT.UTF-8", "LANGUAGE": "it"}
        ambiente.pop("LC_ALL", None)
        inizio = time.monotonic()
        try:
            pid, *_ = GLib.spawn_async(
                list(app.comando),
                envp=[f"{nome}={valore}" for nome, valore in ambiente.items()],
                flags=GLib.SpawnFlags.SEARCH_PATH | GLib.SpawnFlags.DO_NOT_REAP_CHILD,
            )
        except GLib.Error as errore:
            print(f"{app.nome}: {errore.message}", file=sys.stderr)
            self.set_visible_child_name("errore")
            self.dici("gioco-non-si-apre")
            return
        self.avviata, self._pid, self._chiusura_chiesta = app, pid, False
        self.pixellino.pausa(True)
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, pid, self._chiusa, inizio)
        if app.tasto_casa:
            self._tasto_casa = self._tasto_casa or TastoCasa(self.chiudi_gioco)
            self._tasto_casa.mostra()
        self.mostra_orologio()
        parla(app.nome)
        # Dalla chiavetta (o su un computer lento) un gioco può metterci mezzo minuto: dopo qualche secondo
        # la pagina dice di aspettare, così non sembra bloccato (prove sul portatile, 30 dicembre)
        GLib.timeout_add_seconds(6, self._apre_ancora, app, pid)

    def _apre_ancora(self, app: App, pid: int) -> bool:
        if self.avviata is app and self._pid == pid and self.get_visible_child_name() == "attesa":
            self._attesa.set_text(f"Apro: {app.nome}\nCi vuole un momento, aspetta…")
        return False

    def _scaduto(self) -> bool:
        self._scadenza = None
        self.aggiorna_tempo(0)
        return False

    def chiudi_gioco(self, forzando_dopo_s: int | None = None) -> None:
        """Il tasto "Torna ai giochi" (e il tempo finito): chiude il gioco aperto; al resto pensa _chiusa.
        forzando_dopo_s: se dopo tanti secondi il gioco è ancora aperto, lo si chiude d'autorità (SIGKILL)."""
        if self._pid is not None and not self._chiusura_chiesta:
            self._chiusura_chiesta = True
            pid = self._pid
            termina(pid)
            if forzando_dopo_s is not None:
                GLib.timeout_add_seconds(forzando_dopo_s, self._forza_chiusura, pid)

    def _forza_chiusura(self, pid: int) -> bool:
        if self._pid == pid:
            termina(pid, forza=True)
        return False

    def _chiusa(self, _pid: int, stato: int, inizio: float) -> None:
        app, self.avviata, self._pid = self.avviata, None, None
        self.pixellino.pausa(False)
        if self._tasto_casa:
            self._tasto_casa.hide()
        self.mostra_orologio()
        codice = os.waitstatus_to_exitcode(stato)
        fallita = (
            codice != 0 and time.monotonic() - inizio < AVVIO_FALLITO_S and not self._chiusura_chiesta
        )
        if fallita:
            print(f"{app.nome}: terminato subito con codice {codice}", file=sys.stderr)
        if fallita:
            self.set_visible_child_name("errore")
            self.dici("gioco-non-si-apre")
        else:
            self.torna()
            if not self.finito:
                self.dici("bentornata")

    def torna(self) -> None:
        self.set_visible_child_name("finito" if self.finito else "giochi")
        if not self.finito:
            self.pixellino.salta()  # bentornata!

    def _chiedi_spegni(self) -> None:
        self.set_visible_child_name("spegni")
        self.dici("spegni-domanda")

    def _non_spegnere(self) -> None:
        self.torna()
        if not self.finito:                    # a tempo finito si torna alla buonanotte, senza "evviva"
            self.dici("spegni-no")

    def _spegni(self) -> None:
        self.dici("spegni-ciao")
        if self._prova:
            print("Prova: qui il computer si spegnerebbe.")
            self.torna()
            return
        # Il tempo di salutare, poi si spegne
        GLib.timeout_add(2500, lambda: subprocess.Popen(["systemctl", "poweroff"]) and False)

    def imposta_orario(self, orario: dict[int, list[tuple[int, int]]] | None) -> None:
        """L'orario permesso di ogni giorno, da timekpr: serve a dire perché non si gioca."""
        self._orario = orario
        if self.finito:
            self._aggiorna_fuori()

    def imposta_restano_oggi(self, secondi: int | None) -> None:
        self._restano_oggi = secondi

    def _aggiorna_fuori(self) -> None:
        """I testi della pagina quando il tempo è a zero, secondo il perché."""
        adesso = datetime.datetime.now()
        oggi = None if self._orario is None else self._orario.get(adesso.isoweekday(), [])
        self.perche, self._inizio = perche_non_si_gioca(oggi, adesso.hour * 3600 + adesso.minute * 60 + adesso.second,
                                                        self._restano_oggi)
        disegno, pixellino, prima, dopo, _frase = FUORI[self.perche]
        ora = ora_da_secondi(self._inizio) if self._inizio is not None else ""
        self._fuori_disegno.set_text(disegno)
        self._fuori_dorme.set_visible(pixellino == "dorme" and bool(self._fuori_dorme._immagini))
        self._fuori_sveglio.set_visible(pixellino != "dorme" and bool(self._fuori_sveglio._immagini))
        self._fuori_righe[0].set_text(prima)
        self._fuori_righe[1].set_text(dopo.replace("{ora}", ora))

    def mostra_orologio(self) -> None:
        """L'orologio sopra il gioco: c'è finché un gioco è aperto e c'è un limite di tempo."""
        c_e = self.avviata is not None and self._secondi is not None and self._secondi > 0 and not self.finito
        if c_e:
            self._orologio = self._orologio or OrologioTempo()
            self._orologio.imposta(self._secondi)
            if not self._orologio.get_visible():
                self._orologio.mostra()
        elif self._orologio:
            self._orologio.hide()

    def aggiorna_tempo(self, secondi: int | None) -> None:
        """None nasconde il tempo: nessun limite, oppure timekpr non risponde."""
        if self._scadenza is not None:
            GLib.source_remove(self._scadenza)
            self._scadenza = None
        if secondi is not None and 0 < secondi <= RICHIESTA_TEMPO_S:
            self._scadenza = GLib.timeout_add_seconds(secondi, self._scaduto)
        prima, self._secondi = self._secondi, secondi
        self._tempo.set_visible(secondi is not None)
        self.mostra_orologio()
        finito = secondi is not None and secondi <= 0
        self.pixellino.imposta(espressione_pixellino(secondi, finito))
        if finito != self.finito:
            self.finito = finito
            if finito:
                self._aggiorna_fuori()
                frase = FUORI[self.perche][4]
                if self.get_visible_child_name() != "chi":   # la dirà dopo la scelta, se tocca a questo account
                    self.dici(frase, ora=ora_da_secondi(self._inizio) if self._inizio is not None else "")
                self.chiudi_gioco(forzando_dopo_s=5)  # il gioco aperto si chiude: resta la buonanotte
            if self.get_visible_child_name() in ("giochi", "finito"):
                self.torna()
        elif finito:
            self._aggiorna_fuori()                     # per esempio: finiti i minuti, poi passata l'ora
        if secondi is None or secondi > min(AVVISI_MINUTI) * 60 or finito:
            if self._avviso:  # tempo aggiunto dal genitore, nessun limite, o al suo posto c'è il saluto
                self._avviso.nascondi()
        if secondi is None:
            return
        self._tempo.set_text(frase_tempo(secondi))
        stile = self._tempo.get_style_context()
        (stile.add_class if secondi <= max(AVVISI_MINUTI) * 60 else stile.remove_class)("poco")
        if self._avviso and self._avviso.get_visible() and secondi < min(AVVISI_MINUTI) * 60:
            self._avviso.cambia_testo(frase_tempo(secondi))  # nell'ultimo minuto: "quasi finito"
        soglia = avviso_da_dare(prima, secondi)
        if soglia is not None and not finito and self.get_visible_child_name() != "chi":
            # Si annuncia la soglia: il tempo arriva ogni 30 secondi, e "5 minuti" detto a 4:50
            # sarebbe arrotondato a "4 minuti", che non è l'avviso che la bambina si aspetta.
            frase = frase_tempo(soglia * 60)
            if soglia == MINUTI_STANCO:
                self.dici("stanco", prima=frase + ".")  # e Pixellino diventa stanco
            else:
                parla(frase)
            self._avviso = self._avviso or AvvisoTempo()
            ultimo = soglia == min(AVVISI_MINUTI)
            self._avviso.avvisa(frase, None if ultimo else AVVISO_VISIBILE_S)


def etichetta(testo: str, classe: str) -> Gtk.Label:
    risultato = Gtk.Label(label=testo)
    risultato.get_style_context().add_class(classe)
    return risultato


def pulsante(testo: str, azione, forte: bool = False) -> Gtk.Button:
    risultato = Gtk.Button(label=testo)
    risultato.get_style_context().add_class("comando")
    if forte:
        risultato.get_style_context().add_class("forte")
    risultato.connect("clicked", lambda _tasto: azione())
    return risultato


def colonna(*elementi: Gtk.Widget, spazio: int = 24) -> Gtk.Box:
    risultato = Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL, spacing=spazio, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER
    )
    for elemento in elementi:
        risultato.pack_start(elemento, False, False, 0)
    return risultato


def riga(*elementi: Gtk.Widget) -> Gtk.Box:
    risultato = Gtk.Box(spacing=24, halign=Gtk.Align.CENTER)
    for elemento in elementi:
        risultato.pack_start(elemento, False, False, 0)
    return risultato


def colora(elemento: Gtk.Widget, colore: str) -> None:
    css = Gtk.CssProvider()
    css.load_from_data(f"button {{ background-color: {colore}; }}".encode())
    elemento.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_USER)


def carica_stile() -> None:
    css = Gtk.CssProvider()
    css.load_from_path(str(CARTELLA / "stile.css"))
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )


def salva_immagine(schermata: Schermata, percorso: str, larghezza: int, altezza: int) -> None:
    finestra = Gtk.OffscreenWindow()
    finestra.set_default_size(larghezza, altezza)
    schermata.set_transition_type(Gtk.StackTransitionType.NONE)
    schermata.set_size_request(larghezza, altezza)
    finestra.add(schermata)
    finestra.show_all()
    while Gtk.events_pending():
        Gtk.main_iteration()
    finestra.get_pixbuf().savev(percorso, "png", [], [])


def main() -> int:
    opzioni = argparse.ArgumentParser(description="Schermata dei giochi per bambini")
    opzioni.add_argument("--prova", action="store_true", help="finestra normale: si chiude e non spegne il computer")
    opzioni.add_argument("--tempo", type=int, metavar="MINUTI", help="con --prova, finge questo tempo residuo")
    opzioni.add_argument("--immagine", metavar="FILE", help="con --prova, salva la schermata in un file PNG ed esce")
    opzioni.add_argument("--dimensione", default="1280x800", metavar="LxA", help="con --prova, misura della finestra")
    opzioni.add_argument("--app", type=Path, default=CARTELLA / "app.toml", help="elenco dei giochi")
    opzioni.add_argument("--orario", metavar="HH:MM-HH:MM", help="con --prova, finge l'orario permesso di oggi")
    scelte = opzioni.parse_args()
    if not scelte.prova and (scelte.tempo is not None or scelte.immagine):
        opzioni.error("--tempo e --immagine funzionano solo con --prova")

    elenco = leggi_app(scelte.app)
    carica_stile()
    if scelte.prova:
        larghezza, altezza = (int(numero) for numero in scelte.dimensione.split("x"))
    else:
        schermo = Gdk.Display.get_default()
        area = (schermo.get_primary_monitor() or schermo.get_monitor(0)).get_geometry()
        larghezza, altezza = area.width, area.height

    schermata = Schermata(elenco, scelte.prova, larghezza, altezza)
    if scelte.prova:
        if scelte.orario:
            inizio, fine = ((int(o) * 3600 + int(m) * 60) for o, m in (t.split(":") for t in scelte.orario.split("-")))
            schermata.imposta_orario({datetime.date.today().isoweekday(): [(inizio, fine)]})
        schermata.aggiorna_tempo(None if scelte.tempo is None else scelte.tempo * 60)
    if scelte.immagine:
        salva_immagine(schermata, scelte.immagine, larghezza, altezza)
        return 0

    finestra = Gtk.Window(title="Giochi")
    finestra.set_default_size(larghezza, altezza)
    finestra.add(schermata)
    if scelte.prova:
        finestra.connect("destroy", Gtk.main_quit)
    else:
        finestra.connect("delete-event", lambda *_: True)  # Alt+F4 non la chiude
        finestra.set_decorated(False)
        # Come lo sfondo del desktop: resta sempre sotto i giochi, anche se si clicca fuori
        # da un gioco in finestra (altrimenti lo coprirebbe e non si tornerebbe più al gioco).
        finestra.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
        finestra.fullscreen()
    finestra.show_all()
    if not scelte.prova:
        schermata.tempo = TempoTimekpr(schermata.aggiorna_tempo, quando_orario=schermata.imposta_orario,
                                       quando_oggi=schermata.imposta_restano_oggi)
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
