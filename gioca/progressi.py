"""I progressi della bambina nei giochi di Pixellino: le tappe raggiunte, le stelline e i talenti (il sistema
"stile RPG" di progetto-giochi.md, fase 1).

- Ogni gioco ha le sue **tappe**: i punti in cui diventa davvero più difficile o insegna una cosa nuova. Una
  tappa vale una **stellina**, solo la prima volta che si raggiunge.
- Ogni gioco allena un **talento** di Pixellino; le stelline di un talento sono quelle dei suoi giochi.
- Si salvano solo le tappe raggiunte e l'ultimo livello completato di ogni gioco (per ripartire da lì): le
  stelline si contano dalle tappe, così se si aggiungono tappe (le curve più lunghe) tutto si ricalcola.

Il file è ~/.local/share/pixellino/progressi.json. Le prove usano un file temporaneo (FILE, condivisi).
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

FILE = Path.home() / ".local/share/pixellino/progressi.json"

TALENTI = {
    "computer": "Mani svelte",
    "logica": "Testa fina",
    "matematica": "Conti chiari",
    "italiano": "Parole belle",
    "mondo": "Occhi curiosi",
}
"""I talenti di Pixellino: le quattro aree del progetto, più la scoperta del mondo (Esplora l'Italia)."""


@dataclass(frozen=True)
class Tappa:
    id: str                  # "livello-3" per i giochi a livelli: il livello 3 completato
    descrizione: str


def tappe_ai_livelli(*livelli_e_descrizioni) -> tuple[Tappa, ...]:
    return tuple(Tappa(f"livello-{n}", d) for n, d in livelli_e_descrizioni)


GIOCHI: dict[str, tuple[str, tuple[Tappa, ...]]] = {
    "acchiappa": ("computer", tappe_ai_livelli(
        (3, "Pixellino più piccolo"),
        (6, "Pixellino velocissimo"),
        (9, "clicca solo Pixellino, non i suoi amici"),
        (12, "Pixellino che cammina"),
        (15, "gli amici che camminano"))),
    "lettere": ("computer", tappe_ai_livelli(
        (3, "le prime consonanti"),
        (5, "tutto l'alfabeto"),
        (8, "le sillabe"),
        (10, "le parole"),
        (13, "accenti e apostrofi"),
        (15, "due parole con lo spazio"))),
    "labirinto": ("computer", tappe_ai_livelli(
        (3, "un labirinto più grande"),
        (6, "il labirinto più grande"),
        (7, "la chiave e la porta"),
        (10, "due chiavi e due porte"),
        (13, "la nuvola che si sposta"),
        (15, "il labirinto più difficile"))),
    "arcobaleno": ("computer", tappe_ai_livelli(
        (2, "il primo fiume con il ponte"),
        (5, "la prima visita all'amica"),
        (6, "due fiumi"),
        (10, "la seconda visita all'amica"),
        (11, "la chiave e il cancello"),
        (14, "i fiori"),
        (15, "la terza visita all'amica"),
        (20, "la quarta visita all'amica"))),
    "regali": ("computer", tappe_ai_livelli(       # 3, 6, 9 e 12 come quando i livelli erano 12
        (3, "il doppio clic"),
        (6, "guardare dentro con il tasto destro"),
        (9, "gli elfetti che spostano i pacchi"),
        (12, "leggere che cosa cercare"),
        (15, "i pacchi nei pacchi"))),
    "cartelle": ("computer", tappe_ai_livelli(
        (2, "mettere ogni cosa nella sua scatola"),
        (4, "aprire le cartelle e tornare indietro"),
        (6, "le cartelle dentro le cartelle"),
        (8, "copia, taglia e incolla"),
        (10, "il cestino e tanti file insieme"),
        (11, "Ctrl+C, Ctrl+X e Ctrl+V"),
        (13, "la cartella nuova e Rinomina"))),
    "programma": ("logica", tappe_ai_livelli(
        (3, "le curve"),
        (6, "gli ostacoli"),
        (9, "le stelline da raccogliere"),
        (12, "i numeri nel programma"),
        (15, "Ripeti"))),
    "colonnina": ("matematica", tappe_ai_livelli(
        (2, "le decine e le unità fino a 100"),
        (4, "aggiungere con il cambio"),
        (6, "togliere con il cambio"),
        (8, "scrivere quanto aggiungere"),
        (10, "scrivere quanto togliere"),
        (12, "i problemi"))),
    "suoni": ("italiano", tappe_ai_livelli(
        (2, "le doppie"),
        (4, "GN e NI"),
        (6, "GLI e LI"),
        (8, "SC e SCI"),
        (10, "CHI, CHE, GHI e GHE"),
        (12, "QU, CU e CQU"))),
    "esplora": ("mondo", tuple(Tappa(f"regione:{nome}", f"le domande {su}") for nome, su in (
        ("Piemonte", "sul Piemonte"), ("Valle d'Aosta", "sulla Valle d'Aosta"), ("Liguria", "sulla Liguria"),
        ("Lombardia", "sulla Lombardia"), ("Trentino-Alto Adige", "sul Trentino-Alto Adige"),
        ("Veneto", "sul Veneto"), ("Friuli-Venezia Giulia", "sul Friuli-Venezia Giulia"),
        ("Emilia-Romagna", "sull'Emilia-Romagna"), ("Marche", "sulle Marche"), ("Toscana", "sulla Toscana"),
        ("Umbria", "sull'Umbria"), ("Lazio", "sul Lazio"), ("Campania", "sulla Campania"),
        ("Abruzzo", "sull'Abruzzo"), ("Molise", "sul Molise"), ("Puglia", "sulla Puglia"),
        ("Basilicata", "sulla Basilicata"), ("Calabria", "sulla Calabria"), ("Sicilia", "sulla Sicilia"),
        ("Sardegna", "sulla Sardegna")))),
}
"""Per ogni gioco (il nome usato in gioca.py): il talento e le tappe, dalle prime alle ultime. Le tappe dei
giochi di oggi sono dove la loro difficoltà cresce (progetto-giochi.md); in Esplora l'Italia, una stellina
per regione rispondendo bene alle sue domande (idea del genitore, 26 dicembre: vedi esplora.py)."""


SFIDE: dict[str, tuple[str, tuple[int, ...]]] = {
    "acchiappa": ("prese", (10, 25, 50)),
    "lettere": ("parole", (5, 15, 30)),
    "labirinto": ("labirinti", (2, 5, 10)),
    "arcobaleno": ("prati", (2, 5, 10)),
    "esplora": ("risposte", (10, 25, 50)),
    "regali": ("regali", (5, 15, 30)),
    "cartelle": ("cose", (5, 15, 30)),
    "colonnina": ("conti", (5, 15, 30)),
    "programma": ("programmi", (3, 8, 15)),
    "suoni": ("parole", (5, 15, 30)),
}
"""La sfida di ogni gioco (si apre con la medaglia, cioè con tutte le stelline): che cosa si conta di fila
prima di perdere i tre cuori, e quante ne servono per ogni stella d'oro. Il record è il conto più alto."""


def tappe_della_sfida(gioco: str) -> tuple[Tappa, ...]:
    unita, soglie = SFIDE.get(gioco, ("", ()))
    return tuple(Tappa(f"oro-{n}", f"{n} {unita} di fila nella sfida") for n in soglie)


def ultimo_livello(gioco: str) -> int:
    """L'ultimo livello (da 1) di un gioco, quello dell'ultima tappa "livello-N" (0 se non ha livelli)."""
    numeri = [int(t.id.split("-")[1]) for t in GIOCHI.get(gioco, ("", ()))[1] if t.id.startswith("livello-")]
    return max(numeri, default=0)


STELLE_AVVENTURA = 3
"""Le stelle dell'avventura: ogni volta che la si finisce, con la stella nuova, i giochi sono più difficili."""


def avventura_vuota() -> dict:
    return {"mondo": 1, "caselle": 0, "torri": 0, "guardiani": [], "stelle": 0, "stella": 1}


class Progressi:
    """I progressi letti dal file e salvati a ogni cambiamento."""

    def __init__(self, file: Path | None = None):
        self.file = file if file is not None else FILE
        self.giochi: dict[str, dict] = {}
        self.avventura = avventura_vuota()
        """La modalità avventura (progetto-avventura.md): il mondo, quante sue caselle sono superate, quante torri
        del suo guardiano sono accese, i mondi il cui guardiano è stato aiutato, quante stelle dell'avventura sono
        conquistate e quale stella si sta giocando (da 1). Separata dai giochi scelti liberamente (le caselle non
        cambiano i loro livelli né le stelline)."""
        try:
            dati = json.loads(self.file.read_text(encoding="utf-8"))
            avventura = dati.get("avventura", {})
            if isinstance(avventura, dict):
                self.avventura = {"mondo": max(1, int(avventura.get("mondo", 1))),
                                  "caselle": max(0, int(avventura.get("caselle", 0))),
                                  "torri": max(0, int(avventura.get("torri", 0))),
                                  "guardiani": sorted({int(m) for m in avventura.get("guardiani", [])
                                                       if isinstance(m, int)}),
                                  "stelle": min(STELLE_AVVENTURA, max(0, int(avventura.get("stelle", 0))))}
                if "stelle" not in avventura and self.avventura["guardiani"]:
                    self.avventura["stelle"] = 1     # finita prima che ci fossero le stelle: la prima è sua
                self.avventura["stella"] = min(max(1, int(avventura.get("stella", 1))),
                                               self.avventura["stelle"] + 1, STELLE_AVVENTURA)
            for nome, gioco in dati.get("giochi", {}).items():
                if isinstance(gioco, dict):
                    self.giochi[nome] = {
                        "livello": int(gioco.get("livello", 0)),
                        "tappe": [str(t) for t in gioco.get("tappe", []) if isinstance(t, str)],
                        "oro": [str(t) for t in gioco.get("oro", []) if isinstance(t, str)],
                        "record": int(gioco.get("record", 0)),
                    }
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, AttributeError) as errore:
            # un file rovinato non deve fermare i giochi: si riparte da zero (il vecchio resta da parte)
            print(f"Progressi illeggibili ({errore}): riparto da zero", file=sys.stderr)
            try:
                self.file.replace(self.file.with_suffix(".rovinato"))
            except OSError:
                pass

    # --- lettura ---------------------------------------------------------------------------------------
    def _gioco(self, gioco: str) -> dict:
        return self.giochi.setdefault(gioco, {"livello": 0, "tappe": [], "oro": [], "record": 0})

    def livello(self, gioco: str) -> int:
        """L'ultimo livello completato (0 se non ha ancora giocato)."""
        return self.giochi.get(gioco, {}).get("livello", 0)

    def da_dove_ripartire(self, gioco: str) -> int:
        """Il livello da cui riprendere il gioco (1 la prima volta)."""
        return self.livello(gioco) + 1

    def raggiunte(self, gioco: str) -> list[Tappa]:
        """Le tappe raggiunte, nell'ordine del gioco (solo quelle che esistono ancora)."""
        fatte = set(self.giochi.get(gioco, {}).get("tappe", []))
        return [t for t in GIOCHI.get(gioco, ("", ()))[1] if t.id in fatte]

    def stelline(self, gioco: str) -> tuple[int, int]:
        """Le stelline di un gioco: (prese, quante ce ne sono)."""
        return len(self.raggiunte(gioco)), len(GIOCHI.get(gioco, ("", ()))[1])

    def completato(self, gioco: str) -> bool:
        """Tutte le tappe del gioco raggiunte: la medaglia, e si apre la sfida."""
        prese, tutte = self.stelline(gioco)
        return tutte > 0 and prese == tutte

    def oro(self, gioco: str) -> tuple[int, int]:
        """Le stelle d'oro della sfida: (prese, quante ce ne sono)."""
        fatte = set(self.giochi.get(gioco, {}).get("oro", []))
        tutte = tappe_della_sfida(gioco)
        return len([t for t in tutte if t.id in fatte]), len(tutte)

    def medaglia_oro(self, gioco: str) -> bool:
        prese, tutte = self.oro(gioco)
        return tutte > 0 and prese == tutte

    def record(self, gioco: str) -> int:
        """Il conto più alto fatto di fila nella sfida."""
        return self.giochi.get(gioco, {}).get("record", 0)

    def talenti(self) -> dict[str, int]:
        """Le stelline di ogni talento (le stelle d'oro contano come le altre)."""
        conti = {t: 0 for t in TALENTI}
        for gioco, (talento, _tappe) in GIOCHI.items():
            conti[talento] += self.stelline(gioco)[0] + self.oro(gioco)[0]
        return conti

    def totale(self) -> int:
        return sum(self.talenti().values())

    # --- scrittura -------------------------------------------------------------------------------------
    def livello_completato(self, gioco: str, livello: int) -> list[Tappa]:
        """Il livello 'livello' del gioco è finito: lo ricorda e restituisce le tappe nuove (per le stelline).
        Vale anche per i livelli prima di quello completato (se un giorno si riparte più avanti)."""
        dati = self._gioco(gioco)
        nuove = [t for t in GIOCHI.get(gioco, ("", ()))[1]
                 if t.id.startswith("livello-") and int(t.id.split("-")[1]) <= livello and t.id not in dati["tappe"]]
        cambiato = bool(nuove) or livello > dati["livello"]
        dati["livello"] = max(dati["livello"], livello)
        dati["tappe"] += [t.id for t in nuove]
        if cambiato:
            self.salva()
        return nuove

    def segna(self, gioco: str, *ids: str) -> list[Tappa]:
        """Le tappe con questi nomi sono raggiunte (per i giochi senza livelli): restituisce quelle nuove."""
        dati = self._gioco(gioco)
        nuove = [t for t in GIOCHI.get(gioco, ("", ()))[1] if t.id in ids and t.id not in dati["tappe"]]
        if nuove:
            dati["tappe"] += [t.id for t in nuove]
            self.salva()
        return nuove

    def punti_sfida(self, gioco: str, punti: int) -> list[Tappa]:
        """Nella sfida il conto di fila è arrivato a 'punti': aggiorna il record e restituisce le stelle d'oro
        nuove."""
        dati = self._gioco(gioco)
        nuove = [t for t in tappe_della_sfida(gioco)
                 if int(t.id.split("-")[1]) <= punti and t.id not in dati["oro"]]
        cambiato = bool(nuove) or punti > dati["record"]
        dati["record"] = max(dati["record"], punti)
        dati["oro"] += [t.id for t in nuove]
        if cambiato:
            self.salva()
        return nuove

    # --- la modalità avventura ---------------------------------------------------------------------------
    def punto_avventura(self) -> tuple[int, int]:
        """Il mondo a cui è arrivata (da 1) e quante sue caselle ha già superato."""
        return self.avventura["mondo"], self.avventura["caselle"]

    def casella_superata(self, mondo: int, casella: int) -> bool:
        """La casella 'casella' (contata da 0) del mondo è superata: si va avanti se era quella da fare (una
        casella già superata, rifatta, non cambia niente). True se si è andati avanti."""
        if (mondo, casella) != self.punto_avventura():
            return False
        self.avventura["caselle"] += 1
        self.salva()
        return True

    def torri_accese(self, mondo: int) -> int:
        """Quante torri del guardiano del mondo sono accese (si riparte dalla torre dopo)."""
        return self.avventura["torri"] if mondo == self.avventura["mondo"] else 0

    def torre_accesa(self, mondo: int) -> None:
        if mondo == self.avventura["mondo"]:
            self.avventura["torri"] += 1
            self.salva()

    def guardiano_aiutato(self, mondo: int) -> bool:
        return mondo in self.avventura["guardiani"]

    def guardiano_superato(self, mondo: int) -> None:
        """Il guardiano del mondo è stato aiutato: il mondo è completato (sulla mappa, il castello illuminato e
        l'arcobaleno). Il mondo dopo, quando ci sarà, lo apre avventura.py con mondo_nuovo."""
        if mondo not in self.avventura["guardiani"]:
            self.avventura["guardiani"] = sorted(self.avventura["guardiani"] + [mondo])
        self.avventura["torri"] = 0
        self.salva()

    def ricomincia_avventura(self) -> None:
        """L'avventura da capo: il mondo 1, la prima casella, nessuna torre, nessun guardiano e nessuna stella (la
        finestra "Progressi dei giochi" del genitore). I giochi scelti liberamente non cambiano."""
        self.avventura = avventura_vuota()
        self.salva()

    def avventura_iniziata(self) -> bool:
        return self.avventura != avventura_vuota()

    # --- le stelle dell'avventura (richiesta del genitore, 28 dicembre) ---
    def stelle(self) -> int:
        """Quante stelle dell'avventura sono conquistate (0-3)."""
        return self.avventura["stelle"]

    def stella(self) -> int:
        """La stella che si sta giocando (da 1): decide i livelli dei giochi nelle caselle."""
        return self.avventura["stella"]

    def stella_conquistata(self) -> bool:
        """L'avventura è finita giocando la stella attuale: se era quella nuova, è conquistata (True)."""
        if self.avventura["stella"] != self.avventura["stelle"] + 1:
            return False                                 # una stella già conquistata, rigiocata
        self.avventura["stelle"] += 1
        self.salva()
        return True

    def gioca_stella(self, stella: int) -> None:
        """Si riparte dal villaggio per la stella 'stella': una già conquistata o la prossima. Le stelle
        conquistate restano."""
        stella = min(max(1, stella), self.avventura["stelle"] + 1, STELLE_AVVENTURA)
        self.avventura.update(mondo=1, caselle=0, torri=0, guardiani=[], stella=stella)
        self.salva()

    def mondo_nuovo(self, mondo: int) -> None:
        """Si comincia il mondo 'mondo' (da 1), dalla prima casella."""
        self.avventura.update(mondo=mondo, caselle=0, torri=0)
        self.salva()

    def salva(self) -> None:
        """Scrive il file per intero accanto e poi lo sostituisce: un'interruzione non lo lascia a metà."""
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            contenuto = json.dumps({"versione": 1, "giochi": self.giochi, "avventura": self.avventura},
                                   ensure_ascii=False, indent=1)
            descrittore, provvisorio = tempfile.mkstemp(dir=self.file.parent, prefix=".progressi-")
            with os.fdopen(descrittore, "w", encoding="utf-8") as f:
                f.write(contenuto + "\n")
            os.replace(provvisorio, self.file)
        except OSError as errore:
            print(f"Progressi non salvati: {errore}", file=sys.stderr)


_condivisi: Progressi | None = None


def condivisi(nuovi: bool = False) -> Progressi:
    """I progressi usati da tutti i giochi della stessa sessione (letti una volta). nuovi=True li rilegge
    (le prove, dopo aver cambiato FILE)."""
    global _condivisi
    if _condivisi is None or nuovi:
        _condivisi = Progressi()
    return _condivisi


def talento_di(gioco: str) -> str:
    """Il nome del talento che il gioco allena ("Mani svelte")."""
    return TALENTI[GIOCHI[gioco][0]]
