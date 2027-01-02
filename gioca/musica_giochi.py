"""La musica di Gioca con Pixellino (richiesta del genitore, 2 gennaio 2027): il tema di Pixellino, in giro, sotto
i giochi. Lo stesso motivo della sigla dei video, più lento e morbido (musica/musica.py, che prepara il file
musica/tema-giochi.ogg: qui si suona soltanto, numpy non serve).

Quanto forte, lo dice la schermata (Scena.MUSICA):
- PIENA nei menu e nei giochi di movimento e di clic (acchiappa, labirinto, arcobaleno, i pacchi, la mappa);
- BASSA nei giochi in cui ci si concentra (le parole, i numeri, le lettere, l'Italia, le cartelle, le frecce, gli
  indovinelli del guardiano), e in quelli nuovi finché non si decide;
- SPENTA dove la musica non c'entra.
Quando Pixellino parla la musica si abbassa ancora (SOTTO_LA_VOCE), così la sua voce si sente sempre; quando ha
finito risale piano.

Il genitore la spegne o ne sceglie il volume da 1 a 10 nella finestra "Musica dei giochi" (sistema/musica-giochi),
che scrive /etc/giochi/musica (leggi_musica, testo_musica). Senza scheda audio o senza il file, i giochi restano
senza musica.
"""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

VOLUME_MASSIMO = 10
VOLUME_INIZIALE = 5
"""Il genitore accende o spegne la musica e ne sceglie il volume da 1 a 10 (spegnendola e riaccendendola torna
quello di prima); senza una scelta, accesa a 5."""
FILE_SCELTA = Path("/etc/giochi/musica")
"""La scelta del genitore: "accesa = true" e "volume = N", una per tutto il computer (tutti i bambini). La scrive
la finestra "Musica dei giochi" (sistema/musica-giochi): il file è del gruppo sudo, che lo cambia senza password;
i bambini lo leggono soltanto."""


def scelta_valida(valori: dict) -> tuple[bool, int]:
    """(accesa, volume da 1 a VOLUME_MASSIMO) da un dizionario con "accesa" e "volume"; i valori che non vanno
    bene diventano quelli iniziali."""
    accesa = valori.get("accesa", True)
    volume = valori.get("volume", VOLUME_INIZIALE)
    if isinstance(volume, bool) or not isinstance(volume, int):
        volume = VOLUME_INIZIALE
    return (accesa if isinstance(accesa, bool) else True), min(max(volume, 1), VOLUME_MASSIMO)


def leggi_musica(testo: str) -> tuple[bool, int]:
    """(accesa, volume) dal testo di /etc/giochi/musica; quelli iniziali se non si capisce."""
    try:
        return scelta_valida(tomllib.loads(testo))
    except tomllib.TOMLDecodeError:
        return True, VOLUME_INIZIALE


def testo_musica(accesa: bool, volume: int) -> str:
    """Il contenuto di /etc/giochi/musica."""
    accesa, volume = scelta_valida({"accesa": accesa, "volume": volume})
    return f"accesa = {'true' if accesa else 'false'}\nvolume = {volume}\n"


def scelta(file: Path = FILE_SCELTA) -> tuple[bool, int]:
    """(accesa, volume) scelti dal genitore; senza il file, quelli iniziali."""
    try:
        return leggi_musica(file.read_text(encoding="utf-8"))
    except OSError:
        return True, VOLUME_INIZIALE


def volume_musica(file: Path = FILE_SCELTA) -> int:
    """Il volume da suonare: 0 se è spenta."""
    accesa, volume = scelta(file)
    return volume if accesa else 0


PIENA = 1.0
BASSA = 0.45
SPENTA = 0.0
SOTTO_LA_VOCE = 0.35
"""Quando Pixellino parla, la musica scende a questa parte del suo volume."""
MASSIMO = 0.6
"""Il volume del canale con il volume 10 del genitore, in una schermata PIENA: la voce resta più forte."""
SCENDE_S = 0.25
SALE_S = 1.2
"""In quanto tempo la musica si abbassa (quando Pixellino comincia a parlare) e risale (quando ha finito)."""
MARGINE_AUDIO = 2048
"""Quanti campioni prepara l'audio in anticipo (gioca.py, pygame.mixer.pre_init): 46 millesimi a 44100 Hz.
Con i 512 soliti, su un PC lento o occupato ad aprire un gioco, la musica faceva dei piccoli buchi."""
PARTE_S = 2.0
"""All'inizio la musica entra piano, in due secondi."""

QUI = Path(__file__).resolve().parent
FILE = next((f for f in (QUI / "musica" / "tema-giochi.ogg", QUI.parent / "musica" / "tema-giochi.ogg")
             if f.is_file()), QUI / "musica" / "tema-giochi.ogg")
"""Installato accanto ai giochi (/opt/pixellino-gioca/musica), o nel progetto."""


def volume_voluto(genitore: int, schermata: float, parla: bool) -> float:
    """Il volume del canale (da 0 a 1): il volume scelto dal genitore (da 0, spenta, a 10), quello della
    schermata (PIENA, BASSA, SPENTA) e, mentre Pixellino parla, SOTTO_LA_VOCE."""
    genitore = min(max(genitore, 0), VOLUME_MASSIMO)
    volume = MASSIMO * genitore / VOLUME_MASSIMO * schermata
    return volume * SOTTO_LA_VOCE if parla else volume


def avvicina(attuale: float, voluto: float, secondi: float) -> float:
    """Un passo verso il volume voluto: giù in SCENDE_S, su in SALE_S (in proporzione al massimo)."""
    durata = SCENDE_S if voluto < attuale else SALE_S
    passo = MASSIMO * secondi / durata
    return min(voluto, attuale + passo) if voluto > attuale else max(voluto, attuale - passo)


class Musica:
    """Il tema in giro su un canale tutto suo (il canale 0, riservato: la voce e gli altri suoni usano gli
    altri). passo() a ogni fotogramma gli porta il volume giusto."""

    def __init__(self, genitore: int | None = None, file: Path = FILE):
        self.genitore = volume_musica() if genitore is None else genitore
        self.file = file
        self.volume = 0.0
        self._canale = None                         # pygame.mixer.Channel
        self._provata = False
        self._entrata = 0.0

    def _parti(self) -> None:
        import pygame                              # qui: la finestra del genitore usa questo modulo senza pygame
        self._provata = True
        if not self.file.is_file():
            print(f"Musica: manca {self.file}", file=sys.stderr)
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.set_reserved(1)
            suono = pygame.mixer.Sound(str(self.file))
            self._canale = pygame.mixer.Channel(0)
            self._canale.set_volume(0.0)
            self._canale.play(suono, loops=-1)
        except (pygame.error, OSError) as errore:     # niente scheda audio: i giochi vanno avanti senza
            print(f"Musica: non parte ({errore})", file=sys.stderr)
            self._canale = None

    def passo(self, schermata: float, parla: bool, secondi: float) -> None:
        """Il volume della schermata in cima (Scena.MUSICA) e se Pixellino sta parlando."""
        voluto = volume_voluto(self.genitore, schermata, parla)
        if self._canale is None and not self._provata and voluto > 0:
            self._parti()                          # la prima volta che serve: se è spenta, il file non si apre
        if self._canale is None:
            return
        self._entrata = min(1.0, self._entrata + secondi / PARTE_S)
        self.volume = avvicina(self.volume, voluto, secondi)
        self._canale.set_volume(self.volume * self._entrata)

    def chiudi(self) -> None:
        if self._canale is not None:
            self._canale.stop()
            self._canale = None
