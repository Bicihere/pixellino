"""La voce di Pixellino: Piper (voce Serena) con un effetto da robottino-bambino, solo con numpy.

Scelta del genitore, 24 dicembre 2026: Piper Serena con l'effetto "robot leggero" (vedi sviluppi-futuri.md,
"La voce di Pixellino"). Prima le stesse prove si facevano con ffmpeg (rubberband, afftfilt, flanger); qui gli
effetti sono rifatti in Python perché sul PC della bambina non c'è ffmpeg, e numpy arriva comunque con Piper.

- tono: Piper parla più lentamente di "tono" volte, poi il suono si accelera dello stesso fattore. Tono e
  formanti salgono insieme (come rubberband con formant=shifted) e la durata torna quella normale.
- robot: la fase dello spettro si azzera, a finestre (come afftfilt real=hypot(re,im) imag=0), e si mescola
  con la voce normale (0 = niente robot, 1 = metà e metà, 2 = robot forte).
- flanger: un'eco cortissima che oscilla piano, il "velo metallico".
- volume uniforme fra le frasi.

Le frasi possono avere pezzi in inglese (gli indovinelli in inglese del guardiano, progetto-avventura.md):
"Ecco un indovinello in inglese! [en] What am I? [it] Scrivi la risposta." Ogni pezzo si dice con la sua voce
(l'inglese con una voce inglese di Piper, se c'è; se no con quella italiana) e i pezzi diventano un suono solo,
con lo stesso effetto: una frase nuova interrompe quella in corso, quindi non si possono mandare separati.
Allo stesso modo "[pausa]" è un silenzio di PAUSA_MARCATA_S: "Premi la lettera [pausa] bi!" (il genitore, 1
gennaio 2027: la lettera detta attaccata alla frase si perdeva).
"""

from __future__ import annotations

import re
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Regolazioni:
    # Valori scelti dal genitore il 24 dicembre 2026 con regola-voce.py, sulle casse del PC fisso
    tono: float = 1.3
    """Quanto più acuta della voce originale (1 = uguale)."""
    robot: float = 1.0
    """Quanto robot mescolare alla voce (0 = niente; 0,7 era il "robot leggero" delle prove)."""
    flanger: bool = True
    velocita: float = 1.1
    """Più di 1: parla più lentamente; meno di 1: più velocemente."""
    lento_inglese: float = 2.0
    """Quanto più lentamente dice i pezzi in inglese (2 = a metà velocità: il genitore, 30 dicembre, perché una
    bambina che lo studia da poco lo capisca)."""
    pausa_parole_inglese: float = 0.08
    """In inglese le parole sono staccate, come in un dettato: ognuna detta da sola, senza il silenzio che Piper ci
    mette intorno, e fra l'una e l'altra questa pausa in secondi (scelta del genitore, sentite le prove; 0 = la
    frase intera, senza staccare)."""


def _passa_basso(x: np.ndarray, taglio: float) -> np.ndarray:
    """Toglie le frequenze sopra 'taglio' (frazione della frequenza di Nyquist, da 0 a 1)."""
    spettro = np.fft.rfft(x)
    spettro[int(len(spettro) * taglio):] = 0
    return np.fft.irfft(spettro, n=len(x))


def alza_tono(x: np.ndarray, fattore: float) -> np.ndarray:
    """Accelera il suono di 'fattore' volte (tono e formanti più alti, durata più corta)."""
    if abs(fattore - 1) < 1e-3:
        return x
    x = _passa_basso(x, 1 / fattore)          # niente frequenze che, accelerate, uscirebbero dal limite
    posizioni = np.arange(0, len(x) - 1, fattore)
    return np.interp(posizioni, np.arange(len(x)), x)


def robotizza(x: np.ndarray, finestra: int = 512, passo: int = 128) -> np.ndarray:
    """Azzera la fase dello spettro a finestre sovrapposte: la voce diventa monotona e metallica."""
    w = np.hanning(finestra)
    x = np.concatenate([np.zeros(finestra), x, np.zeros(finestra)])
    uscita = np.zeros(len(x))
    pesi = np.zeros(len(x))
    for inizio in range(0, len(x) - finestra, passo):
        pezzo = x[inizio:inizio + finestra] * w
        modulo = np.abs(np.fft.rfft(pezzo))
        uscita[inizio:inizio + finestra] += np.fft.irfft(modulo, n=finestra) * w
        pesi[inizio:inizio + finestra] += w * w
    uscita /= np.maximum(pesi, 1e-6)
    return uscita[finestra:-finestra]


def flanger(x: np.ndarray, frequenza: int, ritardo_ms: float = 1.5, profondita_ms: float = 1.5,
            velocita_hz: float = 0.4) -> np.ndarray:
    n = np.arange(len(x))
    ritardo = (ritardo_ms + profondita_ms * (1 + np.sin(2 * np.pi * velocita_hz * n / frequenza)) / 2) / 1000
    return 0.7 * x + 0.5 * np.interp(n - ritardo * frequenza, n, x, left=0)


def normalizza(x: np.ndarray, rms_db: float = -16.0, picco: float = 0.89) -> np.ndarray:
    rms = np.sqrt(np.mean(x * x)) or 1.0
    x = x * (10 ** (rms_db / 20) / rms)
    massimo = np.max(np.abs(x)) or 1.0
    return x * min(1.0, picco / massimo)


def senza_silenzio(x: np.ndarray, frequenza: int, soglia: float = 0.02, margine_s: float = 0.02) -> np.ndarray:
    """Toglie il silenzio all'inizio e alla fine (lasciandone un filo, 'margine_s')."""
    forte = np.flatnonzero(np.abs(x) > soglia)
    if not len(forte):
        return x
    margine = int(margine_s * frequenza)
    return x[max(0, forte[0] - margine):forte[-1] + 1 + margine]


SEGNO_LINGUA = re.compile(r"\[(it|en|pausa)\]")
PAUSA_FRA_LINGUE_S = 0.15
PAUSA_MARCATA_S = 0.3
"""Il silenzio di "[pausa]"."""

# Parole inglesi che si usano in italiano: la voce italiana le leggerebbe all'italiana ("file" come "fìle",
# osservazione del genitore, 1 gennaio 2027); qui si scrivono come si dicono. Vale per i giochi e per i video.
PRONUNCE = {"file": "fail"}
PAROLE_DA_PRONUNCIARE = re.compile(r"\b(" + "|".join(PRONUNCE) + r")\b", re.IGNORECASE)


def pronuncia(testo: str) -> str:
    """Il testo italiano come lo deve leggere la voce: "il file nuovo" → "il fail nuovo" (anche "File")."""
    def giusta(m: re.Match) -> str:
        detta = PRONUNCE[m.group(1).lower()]
        return detta.capitalize() if m.group(1)[0].isupper() else detta
    return PAROLE_DA_PRONUNCIARE.sub(giusta, testo)


def pezzi_per_lingua(testo: str) -> list[tuple[str, str]]:
    """I pezzi della frase con la loro lingua: "Ciao [en] hello [it] ciao" → it "Ciao", en "hello", it "ciao".
    "[pausa]" diventa il pezzo ("pausa", "") e la lingua resta quella di prima."""
    pezzi, lingua = [], "it"
    for k, parte in enumerate(SEGNO_LINGUA.split(testo)):
        if k % 2 and parte == "pausa":
            pezzi.append(("pausa", ""))
        elif k % 2:
            lingua = parte
        elif parte.strip():
            pezzi.append((lingua, parte.strip()))
    return pezzi


class VocePixellino:
    """Carica la voce una volta (circa 1 secondo sul PC fisso), poi ogni frase richiede pochi decimi. La voce
    inglese (facoltativa) si carica la prima volta che serve."""

    def __init__(self, modello: Path, regolazioni: Regolazioni | None = None, modello_inglese: Path | None = None):
        from piper_tts import PiperVoice  # pesante: solo quando serve
        self._voce = PiperVoice.load(str(modello))
        self._modello_inglese = modello_inglese if modello_inglese and Path(modello_inglese).is_file() else None
        self._inglese = None
        self.regolazioni = regolazioni or Regolazioni()

    def _voce_per(self, lingua: str):
        if lingua == "en" and self._modello_inglese:
            if self._inglese is None:
                from piper_tts import PiperVoice
                self._inglese = PiperVoice.load(str(self._modello_inglese))
            return self._inglese
        return self._voce

    def _sintesi(self, lingua: str, testo: str, config) -> tuple[np.ndarray, int] | None:
        audio = list(self._voce_per(lingua).synthesize(testo, syn_config=config))
        if not audio:
            return None
        return np.concatenate([a.audio_float_array for a in audio]).astype(np.float64), audio[0].sample_rate

    def _pezzo_inglese(self, pezzo: str, config) -> tuple[np.ndarray, int] | None:
        """Un pezzo in inglese: le parole staccate (pausa_parole_inglese), o la frase intera se la pausa è 0."""
        r = self.regolazioni
        if r.pausa_parole_inglese <= 0:
            return self._sintesi("en", pezzo, config)
        parti, frequenza = [], None
        for parola in pezzo.split():
            fatto = self._sintesi("en", parola, config)
            if fatto is None:
                continue
            y, frequenza = fatto
            if parti:            # la pausa prima dell'accelerazione del tono: dopo dura pausa_parole_inglese
                parti.append(np.zeros(int(frequenza * r.pausa_parole_inglese * r.tono)))
            parti.append(senza_silenzio(y, frequenza))
        return (np.concatenate(parti), frequenza) if parti else None

    def suono(self, testo: str) -> tuple[np.ndarray, int]:
        """La frase con l'effetto: campioni (float, da -1 a 1) e frequenza di campionamento."""
        from piper_tts import SynthesisConfig
        r = self.regolazioni
        config = SynthesisConfig(length_scale=r.tono * r.velocita)
        lento = SynthesisConfig(length_scale=r.tono * r.velocita * r.lento_inglese)
        frequenza, parti = None, []
        pausa = False
        for lingua, pezzo in pezzi_per_lingua(testo) or [("it", testo)]:
            if lingua == "pausa":
                pausa = True
                continue
            fatto = self._pezzo_inglese(pezzo, lento) if lingua == "en" else self._sintesi(lingua, pronuncia(pezzo), config)
            if fatto is None:
                continue
            y, sua = fatto
            if frequenza is None:
                frequenza = sua
            elif sua != frequenza:                 # voci con frequenze diverse: tutto alla prima
                y = np.interp(np.arange(0, len(y), sua / frequenza), np.arange(len(y)), y)
            if parti:
                parti.append(np.zeros(int(frequenza * (PAUSA_MARCATA_S if pausa else PAUSA_FRA_LINGUE_S))))
            pausa = False
            parti.append(y)
        x = np.concatenate(parti)
        x = alza_tono(x, r.tono)
        if r.robot > 0:
            x = x + r.robot * robotizza(x)
        if r.flanger:
            x = flanger(x, frequenza)
        return normalizza(x), frequenza

    def salva(self, testo: str, percorso: Path) -> None:
        x, frequenza = self.suono(testo)
        with wave.open(str(percorso), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(frequenza)
            f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
