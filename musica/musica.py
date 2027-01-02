#!/usr/bin/env python3
"""La musica di Pixellino, fatta con il codice: suoni da videogioco a 8 bit, come il suo disegno a quadretti.

Tutto è originale (composto qui il 2 gennaio 2027), quindi niente diritti di altri. Il motivo di Pixellino
sono nove note, una per lettera di P-I-X-E-L-L-I-N-O: sta nella sigla dei video e nel tema dei giochi.

    python3 musica/musica.py giochi               # musica/tema-giochi.ogg, la musica di Gioca con Pixellino
    python3 musica/musica.py sigla FILE.wav       # la musica della sigla dei video (SIGLA_S secondi)
    python3 musica/musica.py tema FILE.wav        # il tema dei giochi in WAV, per i video

Serve numpy (e ffmpeg per l'OGG), che il sistema dei giochi non ha: come le immagini di grafica/pixellino.py,
la musica si prepara qui e nel repository c'è il file finito, che i giochi suonano e basta (gioca/musica_giochi.py).
Dopo aver cambiato il tema si rifà tema-giochi.ogg.

Gli strumenti sono quelli delle vecchie console, un po' addolciti per le orecchie dei bambini: l'onda quadra
(la melodia), l'onda triangolare (i bassi), il rumore (i tamburi). Un filtro leggero toglie gli acuti che
pungono.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

FREQUENZA = 44100
NOMI = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(nota: str) -> float:
    """"C4", "F#3", "Bb5" → frequenza (A4 = 440)."""
    nome, resto = nota[0], nota[1:]
    alterazione = 0
    while resto and resto[0] in "#b":
        alterazione += 1 if resto[0] == "#" else -1
        resto = resto[1:]
    semitoni = NOMI[nome] + alterazione + 12 * (int(resto) + 1) - 69
    return 440.0 * 2 ** (semitoni / 12)


# --- gli strumenti -----------------------------------------------------------------------------------------
def inviluppo(n: int, attacco: float, decadimento: float, tenuta: float, rilascio: float) -> np.ndarray:
    """Attacco e decadimento in secondi, tenuta da 0 a 1, rilascio in secondi alla fine della nota."""
    t = np.arange(n) / FREQUENZA
    e = np.where(t < attacco, t / max(attacco, 1e-4),
                 tenuta + (1 - tenuta) * np.exp(-(t - attacco) / max(decadimento, 1e-4)))
    r = int(rilascio * FREQUENZA)
    if r and n > r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def quadra(f: float, durata: float, ciclo: float = 0.25, vibrato: float = 0.0, scivola: float = 0.0) -> np.ndarray:
    """L'onda quadra: la voce delle console. ciclo 0.125 è sottile, 0.5 è piena. scivola: di quanti semitoni
    sale la nota all'inizio (il "bip" dei quadratini che cadono)."""
    n = int(durata * FREQUENZA)
    t = np.arange(n) / FREQUENZA
    frequenze = f * 2 ** ((vibrato * np.sin(2 * np.pi * 5.5 * t) * np.clip(t / 0.15 - 1, 0, 1)) / 12)
    if scivola:
        frequenze = frequenze * 2 ** (-scivola * np.exp(-t / 0.02) / 12)
    fase = np.cumsum(frequenze) / FREQUENZA
    return np.where((fase % 1.0) < ciclo, 1.0, -1.0) - (2 * ciclo - 1)


def triangolo(f: float, durata: float) -> np.ndarray:
    n = int(durata * FREQUENZA)
    fase = np.arange(n) * f / FREQUENZA
    return 4 * np.abs((fase % 1.0) - 0.5) - 1


def rumore(durata: float, seme: int = 0) -> np.ndarray:
    return np.random.default_rng(seme).uniform(-1, 1, int(durata * FREQUENZA))


def cassa(durata: float = 0.18) -> np.ndarray:
    """La grancassa: un tonfo che scende da 150 a 45 Hz."""
    n = int(durata * FREQUENZA)
    t = np.arange(n) / FREQUENZA
    fase = np.cumsum(45 + 105 * np.exp(-t / 0.03)) / FREQUENZA
    return np.sin(2 * np.pi * fase) * np.exp(-t / 0.06)


def passa_basso(x: np.ndarray, taglio: float) -> np.ndarray:
    """Un filtro semplice (un polo): addolcisce gli spigoli dell'onda quadra."""
    a = np.exp(-2 * np.pi * taglio / FREQUENZA)
    y = np.empty_like(x)
    precedente = 0.0
    # a pezzi con numpy sarebbe più veloce, ma la musica è corta: va bene così
    for i, v in enumerate(x):
        precedente = (1 - a) * v + a * precedente
        y[i] = precedente
    return y


class Pista:
    """Una pista in secondi: ogni suono si somma al suo posto."""

    def __init__(self, durata: float):
        self.campioni = np.zeros(int(durata * FREQUENZA) + 1)

    def metti(self, inizio: float, suono: np.ndarray, volume: float = 1.0) -> None:
        a = int(inizio * FREQUENZA)
        b = min(len(self.campioni), a + len(suono))
        if b > a:
            self.campioni[a:b] += suono[:b - a] * volume

    def nota(self, inizio: float, nota: str, durata: float, volume: float = 0.2, ciclo: float = 0.25,
             vibrato: float = 0.0, scivola: float = 0.0, tenuta: float = 0.55, rilascio: float = 0.04) -> None:
        suono = quadra(hz(nota), durata, ciclo, vibrato, scivola)
        self.metti(inizio, suono * inviluppo(len(suono), 0.005, 0.08, tenuta, rilascio), volume)

    def basso(self, inizio: float, nota: str, durata: float, volume: float = 0.35) -> None:
        suono = triangolo(hz(nota), durata)
        self.metti(inizio, suono * inviluppo(len(suono), 0.005, 0.25, 0.7, 0.05), volume)

    def tappeto(self, inizio: float, note: list[str], durata: float, volume: float = 0.07) -> None:
        """Un accordo morbido (onde triangolari), sotto la melodia."""
        for nota in note:
            suono = triangolo(hz(nota), durata)
            self.metti(inizio, suono * inviluppo(len(suono), 0.03, 0.4, 0.6, 0.2), volume)

    def piatto(self, inizio: float, durata: float = 0.05, volume: float = 0.06, seme: int = 1) -> None:
        suono = rumore(durata, seme)
        self.metti(inizio, suono * inviluppo(len(suono), 0.001, durata / 4, 0.0, 0.0), volume)

    def rullante(self, inizio: float, volume: float = 0.12, seme: int = 2) -> None:
        suono = rumore(0.12, seme) * 0.8 + triangolo(190, 0.12) * 0.4
        self.metti(inizio, suono * inviluppo(len(suono), 0.001, 0.035, 0.0, 0.0), volume)

    def crash(self, inizio: float, volume: float = 0.1) -> None:
        suono = passa_basso(rumore(0.9, 7), 6000)
        self.metti(inizio, suono * inviluppo(len(suono), 0.002, 0.3, 0.0, 0.1), volume)

    def tonfo(self, inizio: float, volume: float = 0.5) -> None:
        self.metti(inizio, cassa(), volume)

    def finisci(self, taglio: float = 7000, massimo: float = 0.8) -> np.ndarray:
        x = passa_basso(self.campioni, taglio)
        picco = np.max(np.abs(x)) or 1.0
        return x * (massimo / picco)


# --- il motivo di Pixellino --------------------------------------------------------------------------------
MOTIVO = ["G5", "A5", "G5", "E5", "C5", "D5", "E5", "G5", "C6"]
"""Una nota per lettera: P-I-X-E-L-L-I-N-O. Sale, scende, risale e finisce in alto, contento."""

# I tempi della sigla, in secondi: sigla.py li usa per l'animazione, così immagine e musica vanno insieme.
PASSO = 0.1                 # una semicroma a 150 battiti al minuto
MONTAGGIO_FINE = 1.6        # fino a qui i quadratini cadono e montano Pixellino (con gli arpeggi)
TADA = 1.8                  # Pixellino è completo: l'accordo "ta-dà"
LETTERE = 2.1               # la prima lettera della scritta
PASSO_LETTERE = 0.15        # una lettera ogni 0,15 secondi
ULTIMA_LETTERA = LETTERE + PASSO_LETTERE * (len(MOTIVO) - 1)
SIGLA_S = 4.6               # la musica della sigla, coda compresa


def sigla() -> np.ndarray:
    p = Pista(SIGLA_S)
    # 1. I quadratini cadono: arpeggi che salgono, un bip per nota (do, fa, sol, sol più in alto)
    arpeggi = ["C4", "E4", "G4", "C5", "F4", "A4", "C5", "F5", "G4", "B4", "D5", "G5", "B4", "D5", "G5", "B5"]
    for i, nota in enumerate(arpeggi):
        p.nota(i * PASSO, nota, PASSO * 0.9, volume=0.12 + 0.05 * i / 16, ciclo=0.125, scivola=5, tenuta=0.3)
    for i, nota in enumerate(["C3", "F2", "G2", "G2"]):
        p.basso(i * 0.4, nota, 0.38)
    for i in range(8):
        p.piatto(i * 0.2, volume=0.04)
    # 2. Il rullo di tamburo, poi "ta-dà"
    for i in range(4):
        p.rullante(MONTAGGIO_FINE + i * 0.05, volume=0.06 + 0.03 * i, seme=10 + i)
    for nota in ("C5", "E5", "G5"):
        p.nota(TADA, nota, 0.32, volume=0.11, ciclo=0.5, tenuta=0.4, rilascio=0.1)
    p.basso(TADA, "C3", 0.3)
    p.tonfo(TADA)
    p.crash(TADA, volume=0.08)
    # 3. Le lettere: il motivo, una nota per lettera; sotto, do - fa - sol - do
    for i, nota in enumerate(MOTIVO):
        ultima = i == len(MOTIVO) - 1
        p.nota(LETTERE + i * PASSO_LETTERE, nota, 1.1 if ultima else PASSO_LETTERE * 0.92,
               volume=0.2, ciclo=0.25, vibrato=0.25 if ultima else 0.0, tenuta=0.6 if ultima else 0.5,
               rilascio=0.35 if ultima else 0.03)
    accordi = [(LETTERE, "C3", ["C4", "E4", "G4"], 0.6), (LETTERE + 0.6, "F2", ["F4", "A4", "C5"], 0.3),
               (LETTERE + 0.9, "G2", ["G4", "B4", "D5"], 0.3), (ULTIMA_LETTERA, "C3", ["C4", "E4", "G4"], 1.2)]
    for inizio, basso, tappeto, durata in accordi:
        p.basso(inizio, basso, durata)
        p.tappeto(inizio, tappeto, durata)
    for i in range(0, 8, 2):
        p.tonfo(LETTERE + i * PASSO_LETTERE, volume=0.3)
    for i in range(1, 8, 2):
        p.rullante(LETTERE + i * PASSO_LETTERE, volume=0.07, seme=20 + i)
    # 4. Il finale: l'ultima nota tiene, sopra un luccichio
    p.tonfo(ULTIMA_LETTERA)
    p.crash(ULTIMA_LETTERA, volume=0.07)
    for i, nota in enumerate(["C6", "E6", "G6", "C7", "G6", "C7"]):
        p.nota(ULTIMA_LETTERA + 0.2 + i * 0.07, nota, 0.08, volume=0.05, ciclo=0.125, tenuta=0.2)
    return p.finisci()


# --- il tema dei giochi ------------------------------------------------------------------------------------
BATTITO = 60 / 112          # più calmo della sigla: sta sotto i giochi e non deve stancare


def tema() -> np.ndarray:
    """Otto battute da ripetere in giro (l'ultima torna alla prima): il motivo, una risposta, il motivo
    variato, la chiusa. Melodia morbida (onda quadra larga, poco volume), bassi che camminano."""
    b = BATTITO
    croma = b / 2
    # (nota o "-" per la pausa, durata in crome)
    melodia = [
        # 1-2: il motivo, più lento
        ("G5", 1), ("A5", 1), ("G5", 1), ("E5", 1), ("C5", 1), ("D5", 1), ("E5", 1), ("G5", 1),
        ("C6", 3), ("-", 1), ("B5", 1), ("A5", 1), ("G5", 2),
        # 3-4: la risposta
        ("A5", 1), ("G5", 1), ("F5", 1), ("E5", 1), ("D5", 2), ("E5", 1), ("F5", 1),
        ("E5", 3), ("-", 1), ("D5", 1), ("C5", 1), ("D5", 2),
        # 5-6: il motivo di nuovo, che sale più in alto
        ("G5", 1), ("A5", 1), ("G5", 1), ("E5", 1), ("C5", 1), ("D5", 1), ("E5", 1), ("G5", 1),
        ("A5", 2), ("C6", 2), ("D6", 2), ("E6", 2),
        # 7-8: la chiusa, che scende e torna a casa (e al giro dopo)
        ("D6", 1), ("C6", 1), ("A5", 1), ("G5", 1), ("E5", 1), ("G5", 1), ("D5", 2),
        ("C5", 4), ("-", 2), ("G4", 1), ("B4", 1),
    ]
    accordi = ["C", "C", "F", "C", "C", "F", "G", "C"]
    radici = {"C": ("C3", "G2", ["C4", "E4", "G4"]), "F": ("F2", "C3", ["F4", "A4", "C5"]),
              "G": ("G2", "D3", ["G4", "B4", "D5"])}
    durata = 8 * 4 * b
    p = Pista(durata + 1.0)
    t = 0.0
    for nota, crome in melodia:
        if nota != "-":
            p.nota(t, nota, crome * croma * 0.9, volume=0.13, ciclo=0.5, vibrato=0.15 if crome >= 3 else 0.0,
                   tenuta=0.5, rilascio=0.06)
        t += crome * croma
    for battuta, accordo in enumerate(accordi):
        inizio = battuta * 4 * b
        radice, quinta, tappeto = radici[accordo]
        for i, nota in enumerate([radice, quinta, radice, quinta]):
            p.basso(inizio + i * b, nota, b * 0.85, volume=0.3)
        p.tappeto(inizio, tappeto, 4 * b, volume=0.05)
        for i in range(4):
            p.tonfo(inizio + i * b, volume=0.18 if i % 2 == 0 else 0.0)
            p.piatto(inizio + i * b + croma, volume=0.03, seme=30 + i)
            if i % 2:
                p.rullante(inizio + i * b, volume=0.05, seme=40 + i)
    # quello che sfora dopo l'ultima battuta (code delle note) si somma all'inizio: il giro non ha scatti
    campioni = p.campioni
    n = int(durata * FREQUENZA)
    giro = campioni[:n].copy()
    giro[:len(campioni) - n] += campioni[n:]
    p.campioni = giro
    return p.finisci(taglio=5000, massimo=0.6)


def salva(campioni: np.ndarray, percorso: Path) -> None:
    """In WAV, mono a 16 bit."""
    dati = (np.clip(campioni, -1, 1) * 32767).astype("<i2")
    with wave.open(str(percorso), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(FREQUENZA)
        f.writeframes(dati.tobytes())


FILE_GIOCHI = Path(__file__).resolve().parent / "tema-giochi.ogg"


def salva_ogg(campioni: np.ndarray, percorso: Path) -> None:
    """In OGG (Vorbis, mono): circa 10 volte più piccolo del WAV. Vorbis non aggiunge silenzio né all'inizio né
    alla fine, così il giro ricomincia senza scatti (controllato rileggendolo con pygame)."""
    with tempfile.TemporaryDirectory() as cartella:
        wav = Path(cartella) / "tema.wav"
        salva(campioni, wav)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "libvorbis", "-q:a", "4",
                        "-map_metadata", "-1", str(percorso)], check=True)


if __name__ == "__main__":
    cosa = sys.argv[1] if len(sys.argv) > 1 else ""
    if cosa == "giochi":
        salva_ogg(tema(), FILE_GIOCHI)
        print(FILE_GIOCHI)
    elif cosa in ("sigla", "tema") and len(sys.argv) == 3:
        salva(sigla() if cosa == "sigla" else tema(), Path(sys.argv[2]))
        print(sys.argv[2])
    else:
        sys.exit(__doc__)
