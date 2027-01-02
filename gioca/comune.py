"""Parti comuni di "Gioca con Pixellino": schermo, immagini, scritte, voce, frasi, tasto casa."""

from __future__ import annotations

import os
import pwd
import re
import subprocess
import sys
import threading
import tomllib
from pathlib import Path

import pygame

import musica_giochi
import progressi

LARGO, ALTO = 1280, 800
"""La misura dello schermo vero (la imposta imposta_schermo all'avvio). I giochi sono disegnati pensando a
1280 x 800: misure e posizioni passano da z(), che le adatta allo schermo; i disegni a pixel si ingrandiscono
di un numero intero di volte (pixel netti)."""
SCALA = 1.0


def imposta_schermo(larghezza: int, altezza: int) -> None:
    global LARGO, ALTO, SCALA
    LARGO, ALTO = larghezza, altezza
    SCALA = min(larghezza / 1280, altezza / 800)


def z(valore: float) -> int:
    """Una misura del disegno (pensato a 1280 x 800) sullo schermo vero."""
    return int(round(valore * SCALA))


def pixel(grandezza: float) -> int:
    """Grandezza intera dei pixel per un disegno che a 1280 x 800 ha pixel da 'grandezza'."""
    return max(1, int(round(grandezza * SCALA)))

QUI = Path(__file__).resolve().parent
CARTELLA_GRAFICA = next((c for c in (QUI / "grafica", QUI.parent / "grafica" / "gioca") if c.is_dir()),
                        QUI / "grafica")
"""Le immagini (grafica/gioca, disegnate da grafica/pixellino.py): installate accanto, o nel progetto."""
FILE_FRASI = next((f for f in (Path("/opt/schermata/frasi.toml"), QUI.parent / "voce" / "frasi.toml")
                   if f.is_file()), QUI.parent / "voce" / "frasi.toml")
CARTELLA_VOCE = Path("/opt/pixellino-voce")
CARATTERE = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")

SCURO = (43, 45, 66)
CREMA = (242, 232, 207)
BIANCO = (255, 255, 255)
GIALLO = (255, 209, 102)
ROSA = (255, 143, 171)
VERDE = (6, 214, 160)
AZZURRO = (142, 227, 239)
LILLA = (205, 180, 219)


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


def nome_bambina() -> str:
    """Il nome completo dell'account (lo mette la procedura guidata), senza le altre parti del campo."""
    try:
        return pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0].strip()
    except KeyError:
        return ""


def con_nome(testo: str, nome: str) -> str:
    testo = testo.replace("{nome}", nome)
    return re.sub(r"\s+([!?.,])", r"\1", re.sub(r"\s{2,}", " ", testo)).strip()


class Frasi:
    """Le frasi di Pixellino (voce/frasi.toml), con {nome} e gli altri segnaposto; per un bambino, il testo
    'maschile' delle frasi che lo hanno."""

    def __init__(self, percorso: Path = FILE_FRASI, nome: str | None = None, maschile: bool | None = None):
        self.maschile = gioca_un_bambino() if maschile is None else maschile
        campo = "maschile" if self.maschile else "testo"
        try:
            with percorso.open("rb") as file:
                self._testi = {f["id"]: f.get(campo, f["testo"]) for f in tomllib.load(file).get("frase", [])}
        except (OSError, tomllib.TOMLDecodeError, KeyError, TypeError) as errore:
            print(f"Frasi non lette da {percorso}: {errore}", file=sys.stderr)
            self._testi = {}
        self.nome = nome_bambina() if nome is None else nome

    def testo(self, id_frase: str, **valori: str) -> str:
        testo = self._testi.get(id_frase, "")
        for chiave, valore in valori.items():
            testo = testo.replace("{" + chiave + "}", valore)
        return con_nome(testo, self.nome)


class Voce:
    """La voce di Pixellino (voce/parla.py, avviato una volta); senza, i giochi restano muti.

    parla.py risponde "fatto" a ogni frase finita (o saltata, o interrotta): sta_parlando() dice se ce n'è
    ancora qualcuna da finire, per non cambiare livello mentre Pixellino parla. Solo se all'avvio ha detto
    "ascolto": un parla.py vecchio (se l'installazione della voce non è riuscita) non risponde, e i giochi
    aspetterebbero ogni volta fino a VOCE_AL_MASSIMO_S."""

    def __init__(self, cartella: Path = CARTELLA_VOCE):
        self._comando = [str(cartella / "venv" / "bin" / "python"), str(cartella / "parla.py")]
        self._processo: subprocess.Popen | None = None
        self._provato = False
        self._da_finire = 0
        self._risponde = False
        self._blocco = threading.Lock()

    def dici(self, testo: str) -> None:
        if not testo:
            return
        if self._processo is None and not self._provato:
            self._provato = True
            if Path(self._comando[0]).exists() and Path(self._comando[1]).exists():
                try:
                    self._processo = subprocess.Popen(self._comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                      text=True, encoding="utf-8")
                    threading.Thread(target=self._ascolta, args=(self._processo,), daemon=True).start()
                except OSError as errore:
                    print(f"Voce non avviata: {errore}", file=sys.stderr)
        if self._processo is None:
            return
        try:
            with self._blocco:
                self._da_finire += 1
            self._processo.stdin.write(" ".join(testo.split()) + "\n")
            self._processo.stdin.flush()
        except (BrokenPipeError, OSError):
            self._processo = None
            with self._blocco:
                self._da_finire = 0

    def _ascolta(self, processo: subprocess.Popen) -> None:
        for riga in processo.stdout:
            if riga.strip() == "ascolto":
                self._risponde = True
            elif riga.strip() == "fatto":
                with self._blocco:
                    self._da_finire = max(0, self._da_finire - 1)
        with self._blocco:             # la voce si è fermata: non parla più nessuno
            self._da_finire = 0

    def sta_parlando(self) -> bool:
        return self._risponde and self._da_finire > 0

    def chiudi(self) -> None:
        if self._processo is not None:
            try:
                self._processo.stdin.close()
            except OSError:
                pass


class Risorse:
    """Immagini (a grandezza 1, ingrandite di numeri interi) e caratteri, preparati una volta."""

    def __init__(self, cartella: Path = CARTELLA_GRAFICA):
        self._cartella = cartella
        self._immagini: dict[tuple, pygame.Surface] = {}
        self._caratteri: dict[int, pygame.font.Font] = {}

    def _base(self, nome: str) -> pygame.Surface:
        chiave = (nome, 1, False)
        if chiave not in self._immagini:
            try:
                superficie = pygame.image.load(str(self._cartella / f"{nome}-1.png"))
                self._immagini[chiave] = superficie.convert_alpha() if pygame.display.get_surface() else superficie
            except (pygame.error, FileNotFoundError) as errore:
                print(f"Immagine mancante {nome}: {errore}", file=sys.stderr)
                self._immagini[chiave] = pygame.Surface((8, 8), pygame.SRCALPHA)
        return self._immagini[chiave]

    def sprite(self, nome: str, grandezza: int, specchiata: bool = False) -> pygame.Surface:
        """Il disegno 'nome' con pixel da 'grandezza' (intero): sempre netto."""
        grandezza = max(1, int(grandezza))
        chiave = (nome, grandezza, specchiata)
        if chiave not in self._immagini:
            base = self._base(nome)
            grande = pygame.transform.scale(base, (base.get_width() * grandezza, base.get_height() * grandezza))
            self._immagini[chiave] = pygame.transform.flip(grande, True, False) if specchiata else grande
        return self._immagini[chiave]

    def griglia(self, nome: str) -> tuple[int, int]:
        """Larghezza e altezza del disegno in pixel del disegno."""
        return self._base(nome).get_size()

    def sfondo(self, nome: str) -> pygame.Surface:
        """Lo sfondo a tutto schermo: ingrandito di un numero intero di volte fino a coprire, ritagliato al centro."""
        chiave = (nome, "sfondo", LARGO, ALTO)
        if chiave not in self._immagini:
            base = self._base(nome)
            volte = max(1, -(-LARGO // base.get_width()), -(-ALTO // base.get_height()))
            grande = pygame.transform.scale(base, (base.get_width() * volte, base.get_height() * volte))
            ritaglio = pygame.Rect(0, 0, LARGO, ALTO)
            ritaglio.center = grande.get_rect().center
            self._immagini[chiave] = grande.subsurface(ritaglio.clip(grande.get_rect())).copy()
        return self._immagini[chiave]

    def carattere(self, dimensione: int) -> pygame.font.Font:
        """Un carattere che a 1280 x 800 sarebbe alto 'dimensione' (adattato allo schermo)."""
        vera = max(8, z(dimensione))
        if vera not in self._caratteri:
            percorso = str(CARATTERE) if CARATTERE.is_file() else None
            self._caratteri[vera] = pygame.font.Font(percorso, vera)
        return self._caratteri[vera]


def scrivi(schermo: pygame.Surface, risorse: Risorse, testo: str, dimensione: int, colore, centro,
           bordo=None) -> pygame.Rect:
    """Una scritta centrata in 'centro'; con 'bordo' ha un contorno di quel colore (si legge sul cielo)."""
    carattere = risorse.carattere(dimensione)
    superficie = carattere.render(testo, True, colore)
    rett = superficie.get_rect(center=centro)
    if bordo is not None:
        ombra = carattere.render(testo, True, bordo)
        d = max(1, z(2))
        for dx, dy in ((-d, 0), (d, 0), (0, -d), (0, d), (-d, -d), (d, d), (-d, d), (d, -d)):
            schermo.blit(ombra, rett.move(dx, dy))
    schermo.blit(superficie, rett)
    return rett


def dimensione_che_entra(risorse: Risorse, testo: str, dimensione: int, larghezza: int) -> int:
    """La dimensione del carattere per 'testo': quella voluta, o un po' più piccola se il testo non sta in
    'larghezza' (fino a poco più di metà: oltre, meglio che esca un po' che diventi illeggibile)."""
    minima = max(8, dimensione * 3 // 5)
    while dimensione > minima and risorse.carattere(dimensione).size(testo)[0] > larghezza:
        dimensione -= 2
    return dimensione


def scrivi_dentro(schermo: pygame.Surface, risorse: Risorse, testo: str, dimensione: int, colore,
                  rett: pygame.Rect, margine: int | None = None) -> pygame.Rect:
    """Una scritta centrata in un riquadro, rimpicciolita se serve perché non ne esca."""
    margine = z(20) if margine is None else margine
    adatta = dimensione_che_entra(risorse, testo, dimensione, rett.width - 2 * margine)
    return scrivi(schermo, risorse, testo, adatta, colore, rett.center)


class TastoCasa:
    """Il tasto con la casetta in alto a sinistra: torna al menu (o, dal menu, esce)."""

    @staticmethod
    def rett() -> pygame.Rect:
        return pygame.Rect(z(24), z(20), z(96), z(96))

    def disegna(self, schermo: pygame.Surface, risorse: Risorse) -> None:
        r = self.rett()
        pygame.draw.rect(schermo, BIANCO, r, border_radius=z(24))
        pygame.draw.rect(schermo, SCURO, r, width=max(2, z(4)), border_radius=z(24))
        casetta = risorse.sprite("casetta", pixel(4))
        schermo.blit(casetta, casetta.get_rect(center=r.center))

    def premuto(self, evento: pygame.event.Event) -> bool:
        return evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 and self.rett().collidepoint(evento.pos)


ANGOLO_OROLOGIO = 90
"""L'angolo in alto a destra (90 x 90 a 1280 x 800) lo lascia libero ogni gioco: lì la schermata dei giochi
mette l'orologio del tempo che resta (schermata.py, OrologioTempo)."""


def rett_targhetta() -> pygame.Rect:
    """La targhetta del livello in alto a destra (a sinistra dell'orologio), uguale in tutti i giochi."""
    return pygame.Rect(LARGO - z(ANGOLO_OROLOGIO) - z(190), z(36), z(160), z(60))


def disegna_targhetta(schermo: pygame.Surface, risorse: Risorse, testo: str, si_sceglie: bool = False) -> None:
    """La targhetta con "Livello N" (o "Sfida"). Se si può scegliere un altro livello ha un triangolino in
    giù, come un menu: toccandola si apre SceltaLivello."""
    r = rett_targhetta()
    pygame.draw.rect(schermo, GIALLO, r, border_radius=z(20))
    pygame.draw.rect(schermo, SCURO, r, width=max(2, z(3)), border_radius=z(20))
    if not si_sceglie:
        scrivi_dentro(schermo, risorse, testo, 22, SCURO, r, margine=z(12))
        return
    # la scritta nello spazio a sinistra del triangolino ("Livello 15" lo toccava)
    spazio = pygame.Rect(r.left + z(10), r.top, r.width - z(10) - z(38), r.height)
    scrivi_dentro(schermo, risorse, testo, 22, SCURO, spazio, margine=0)
    x, y, d = r.right - z(26), r.centery, z(8)
    pygame.draw.polygon(schermo, SCURO, [(x - d, y - d // 2), (x + d, y - d // 2), (x, y + d // 2 + z(2))])


class Premio:
    """Le feste: una stellina o una stella d'oro nuova, la medaglia, un record. Una striscia in alto, sopra il
    titolo del gioco, per qualche secondo (non copre il campo di gioco); se ne arrivano più insieme, una dopo
    l'altra. La disegna gioca.py sopra la scena."""

    DURATA_S = 3.2

    def __init__(self):
        self.coda: list[tuple[str, str, str]] = []      # (titolo, sotto, disegno)
        self.tempo = 0.0

    def mostra(self, titolo: str, sotto: str, disegno: str = "stellina") -> None:
        self.coda.append((titolo, sotto, disegno))

    def aggiorna(self, secondi: float) -> None:
        if self.coda:
            self.tempo += secondi
            if self.tempo >= self.DURATA_S:
                self.coda.pop(0)
                self.tempo = 0.0

    def rett(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, z(660), z(112))
        r.midtop = (LARGO // 2, z(10))
        return r

    def disegna(self, schermo: pygame.Surface, risorse: Risorse) -> None:
        if not self.coda:
            return
        titolo, sotto, disegno = self.coda[0]
        r = self.rett()
        pygame.draw.rect(schermo, GIALLO, r, border_radius=z(28))
        pygame.draw.rect(schermo, SCURO, r, width=max(2, z(4)), border_radius=z(28))
        # il disegno salta un po' all'inizio
        salto = z(10) if self.tempo < 0.6 and int(self.tempo / 0.15) % 2 else 0
        figura = risorse.sprite(disegno, pixel(7 if disegno in ("stellina", "stella-oro") else 5))
        schermo.blit(figura, figura.get_rect(center=(r.left + z(70), r.centery - salto)))
        # le scritte nello spazio a destra del disegno, rimpicciolite se non ci stanno
        spazio = self.spazio_scritte()
        for testo, dimensione, alto in ((titolo, 30, z(38)), (sotto, 22, z(78))):
            adatta = dimensione_che_entra(risorse, testo, dimensione, spazio.width)
            scrivi(schermo, risorse, testo, adatta, SCURO, (spazio.centerx, r.top + alto))

    def spazio_scritte(self) -> pygame.Rect:
        """Fra il disegno (a sinistra) e il bordo destro della striscia."""
        r = self.rett()
        return pygame.Rect(r.left + z(118), r.top, r.width - z(118) - z(22), r.height)


class Sfida:
    """La sfida di un gioco (si apre con la medaglia): tre cuori, il conto di quello che si fa di fila, il
    record e le stelle d'oro (progressi.SFIDE). Ogni gioco decide quando si guadagna un punto e quando si
    perde un cuore; finiti i cuori si ricomincia subito da capo, senza perdere niente di già guadagnato."""

    CUORI = 3

    def __init__(self, scena: "Scena", gioco: str):
        self.scena, self.gioco = scena, gioco
        self.unita = progressi.SFIDE[gioco][0]
        self.ricomincia()

    def ricomincia(self) -> None:
        self.cuori = self.CUORI
        self.punti = 0
        self.record_prima = self.scena.progressi.record(self.gioco)

    def punto(self) -> str:
        """Un punto in più: salva il record, le stelle d'oro nuove; la frase da aggiungere ("" se niente)."""
        self.punti += 1
        parti = [self.scena.premia_oro(self.gioco, self.scena.progressi.punti_sfida(self.gioco, self.punti))]
        if self.record_prima and self.punti == self.record_prima + 1:      # superato il record: una volta
            self.scena.premio.mostra(f"Nuovo record: {self.punti}!", f"{self.punti} {self.unita} di fila",
                                     "medaglia-oro")
            parti.append(self.scena.frasi.testo("sfida-record"))
        return " ".join(t for t in parti if t)

    def perdi(self) -> bool:
        """Un cuore in meno: True se erano finiti (la partita ricomincia)."""
        self.cuori -= 1
        return self.cuori <= 0

    def frase_persa(self) -> str:
        """Quando i cuori finiscono: quanto ha fatto, poi si ricomincia."""
        return self.scena.frasi.testo("sfida-finita", punti=str(self.punti), unita=self.unita)

    def disegna(self, schermo: pygame.Surface, risorse: Risorse, alto_a_sinistra: tuple[int, int],
                colore=SCURO) -> None:
        """I cuori (pieni e vuoti), il conto e il record (scritti in 'colore': bianco sul buio)."""
        x, y = alto_a_sinistra
        cuore = risorse.sprite("cuore", pixel(5))
        vuoto = cuore.copy()
        vuoto.set_alpha(60)
        for i in range(self.CUORI):
            schermo.blit(cuore if i < self.cuori else vuoto, (x + i * (cuore.get_width() + z(8)), y))
        testo = f"{self.punti} {self.unita}   record {max(self.record_prima, self.punti)}"
        carattere = risorse.carattere(22)
        superficie = carattere.render(testo, True, colore)
        schermo.blit(superficie, (x, y + cuore.get_height() + z(6)))


class Fatica:
    """La difficoltà che scende quando la bambina fa fatica (progetto-giochi.md: "dopo qualche errore torna più
    facile, senza dirlo come un voto"; fatto il 28 dicembre). Il gioco segna ogni prova (un giro, una parola,
    una presa) come faticosa o no; dopo 'quante' prove faticose di fila prova() dice di tornare al livello prima.
    Una prova riuscita senza fatica azzera il conto. Il livello salvato e le stelline non cambiano: finito il
    livello più facile si risale. Mai nella sfida, mai sotto il primo livello (ci pensa il gioco)."""

    def __init__(self, quante: int = 2):
        self.quante = quante
        self.di_fila = 0

    def prova(self, faticosa: bool) -> bool:
        self.conta(faticosa)
        if self.di_fila >= self.quante:
            self.di_fila = 0
            return True
        return False

    def conta(self, faticosa: bool) -> None:
        """Solo il conto, senza scendere: la prova che completa un livello (il livello è superato, ma se era
        faticosa e lo è anche la prima del livello dopo, si torna a quello appena finito)."""
        self.di_fila = self.di_fila + 1 if faticosa else 0


USCITA_CASELLA_S = 1.5
"""Dopo una casella dell'avventura superata, quanto resta il gioco fermo sulla festa (e finché Pixellino non ha
finito di dire "casella superata") prima di tornare alla mappa."""


class VoceMuta:
    """La voce di un gioco che ha finito la sua casella: le sue frasi non si dicono più (quella del livello
    nuovo, per esempio), ma si sa ancora se Pixellino sta parlando."""

    def __init__(self, vera):
        self._vera = vera

    def dici(self, *_argomenti, **_valori) -> None:
        pass

    def sta_parlando(self) -> bool:
        return self._vera.sta_parlando()

    def chiudi(self) -> None:
        pass


class VoceCheRicorda:
    """La voce vista da una schermata: come quella vera, ma ricorda l'ultima frase detta (per la barra
    spaziatrice, Scena.guida_da_ripetere)."""

    def __init__(self, vera):
        self._vera = vera
        self.ultima = ""

    def dici(self, testo: str) -> None:
        if testo:
            self.ultima = testo
        self._vera.dici(testo)

    def __getattr__(self, nome):
        return getattr(self._vera, nome)


class ProgressiCasella:
    """I progressi visti da un gioco partito da una casella dell'avventura: si leggono quelli veri, ma niente
    si scrive (la modalità avventura è separata da "Scegli il gioco", deciso con il genitore il 28 dicembre). Un
    livello finito vuol dire casella superata: lo dice 'quando_finito'."""

    def __init__(self, veri, quando_finito):
        self._veri, self._quando_finito = veri, quando_finito

    def __getattr__(self, nome):
        return getattr(self._veri, nome)

    def livello_completato(self, gioco: str, livello: int) -> list:
        self._quando_finito()
        return []

    def segna(self, gioco: str, *ids: str) -> list:
        return []

    def punti_sfida(self, gioco: str, punti: int) -> list:
        return []

    def salva(self) -> None:
        pass


VOCE_AL_MASSIMO_S = 12.0
"""Per quanto, al massimo, una pausa aspetta che Pixellino finisca di parlare (Scena.scorri)."""


class Scena:
    """Una schermata dei giochi (menu o gioco). 'fine' diventa True quando si torna indietro."""

    def __init__(self, risorse: Risorse, voce: Voce, frasi: Frasi):
        self.risorse, self.voce, self.frasi = risorse, VoceCheRicorda(voce), frasi
        self.fine = False
        self.casa = TastoCasa()
        self.premio = Premio()
        self.progressi = progressi.condivisi()
        self.prossima = None          # se diventa una funzione, gioca.py passa alla scena che restituisce
        self._trattenuta = 0.0

    GIOCO: str | None = None
    """Nei giochi a livelli, il loro nome in progressi.py: la targhetta del livello apre SceltaLivello."""

    FPS = 30
    """Quanti fotogrammi al secondo (gioca.py): 30 bastano per i giochi; la mappa dell'avventura, che scorre a
    tutto schermo seguendo Pixellino, ne vuole di più."""

    MUSICA = musica_giochi.BASSA
    """Quanto forte la musica (musica_giochi.py): PIENA nei menu e nei giochi di movimento e di clic, BASSA in
    quelli in cui ci si concentra (e nei giochi nuovi, finché non si decide), SPENTA dove non c'entra."""

    RADICE = False
    """Le schermate da cui si parte e a cui si torna (l'inizio, il menu, la mappa dell'avventura): quella che
    aprono va sopra di loro. Le altre (la scelta del livello, la scelta della sfida) lasciano il posto al gioco."""

    casella_avventura: int | None = None
    """Nella modalità avventura (avventura.py), il numero della casella da cui il gioco è partito (non
    'casella': Labirinto e Programma la usano per dove sta Pixellino)."""
    casella_superata = False
    _uscita = 0.0

    def in_casella(self, numero: int) -> None:
        """Il gioco parte da una casella dell'avventura: la targhetta dice "Casella N" e non apre la scelta del
        livello, e i progressi dei giochi scelti liberamente non cambiano. Quando il gioco finirebbe un livello,
        la casella è superata: la festa, e poi si torna alla mappa (gioca.py, con aggiorna_casella)."""
        self.casella_avventura = numero
        self.progressi = ProgressiCasella(self.progressi, self._casella_finita)

    def _casella_finita(self) -> None:
        """Il livello è finito: la casella è superata. Il gioco si ferma lì (gioca.py non lo fa più andare
        avanti) e non dice più niente: niente frase del livello nuovo, che non comincerà (il genitore, 28
        dicembre: il livello dopo partiva e veniva interrotto). Pixellino dice che la casella è superata."""
        if not self.casella_superata:
            self.casella_superata = True
            self._uscita = USCITA_CASELLA_S
            self.premio.mostra("Casella superata!", "Si torna alla mappa", "stellina")
            vera = self.voce
            vera.dici(self.frasi.testo("casella-superata"))
            self.voce = VoceMuta(vera)

    def aggiorna_casella(self, secondi: float) -> None:
        """Dopo la casella superata, il tempo della festa (e di finire la frase); poi il gioco si chiude."""
        if self.casella_superata and not self.fine:
            self._uscita = self.scorri(self._uscita, secondi)
            if self._uscita <= 0:
                self.fine = True

    def bentornata(self, finita: "Scena") -> None:
        """Si torna a questa schermata dopo 'finita' (le schermate RADICE)."""

    def si_sceglie_il_livello(self) -> bool:
        """Toccando la targhetta si può rifare un livello già finito (non nella sfida, non nell'avventura, e solo
        se ce n'è uno)."""
        return (self.GIOCO is not None and not getattr(self, "sfida", None) and self.casella_avventura is None
                and self.progressi.da_dove_ripartire(self.GIOCO) > 1)

    def targhetta(self, schermo: pygame.Surface, testo: str) -> None:
        if self.casella_avventura is not None:
            testo = f"Casella {self.casella_avventura}"
        disegna_targhetta(schermo, self.risorse, testo, self.si_sceglie_il_livello())

    def tocca_targhetta(self, evento: pygame.event.Event) -> bool:
        """Un clic sulla targhetta del livello: gioca.py passa a SceltaLivello e il gioco non vede il clic
        (non deve diventare l'inizio di un arcobaleno o una risposta). True se era quello."""
        if not (evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1
                and rett_targhetta().collidepoint(evento.pos) and self.si_sceglie_il_livello()):
            return False
        gioco = self
        self.prossima = lambda: SceltaLivello(gioco.risorse, gioco.voce, gioco.frasi, gioco=gioco)
        return True

    def scorri(self, attesa: float, secondi: float) -> float:
        """Il conto alla rovescia di una pausa dopo cui Pixellino dirà una frase nuova (la festa prima del
        livello o del giro dopo): finché Pixellino sta ancora parlando la pausa resta appena sopra lo zero,
        così la frase nuova non taglia la sua. Al massimo VOCE_AL_MASSIMO_S in più, se la voce si incanta."""
        attesa -= secondi
        if attesa <= 0 and self._trattenuta < VOCE_AL_MASSIMO_S and self.voce.sta_parlando():
            self._trattenuta += secondi
            return 1e-3
        self._trattenuta = 0.0
        return attesa

    def premia(self, gioco: str, tappe: list) -> str:
        """Le tappe appena raggiunte: la festa della stellina per ognuna (e della medaglia, se erano le
        ultime) e la frase che Pixellino aggiunge a quella che sta dicendo (una frase nuova interromperebbe
        la sua). "" se non ce ne sono."""
        if not tappe:
            return ""
        talento = progressi.talento_di(gioco)
        for tappa in tappe:
            self.premio.mostra(f"Una stellina per {talento}!", tappa.descrizione)
        if len(tappe) == 1:
            frase = self.frasi.testo("stellina-nuova", talento=talento)
        else:
            frase = self.frasi.testo("stelline-nuove", talento=talento, quante=str(len(tappe)))
        if self.progressi.completato(gioco):         # erano le ultime: la medaglia, e si apre la sfida
            self.premio.mostra("La medaglia!", "e adesso c'è la sfida", "medaglia")
            frase += " " + self.frasi.testo("medaglia")
        return frase

    def premia_oro(self, gioco: str, tappe: list) -> str:
        """Le stelle d'oro nuove della sfida (e la medaglia d'oro, se erano le ultime)."""
        if not tappe:
            return ""
        talento = progressi.talento_di(gioco)
        for tappa in tappe:
            self.premio.mostra(f"Una stella d'oro per {talento}!", tappa.descrizione, "stella-oro")
        frase = self.frasi.testo("stella-oro", talento=talento)
        if self.progressi.medaglia_oro(gioco):
            self.premio.mostra("La medaglia d'oro!", "hai finito tutta la sfida", "medaglia-oro")
            frase += " " + self.frasi.testo("medaglia-oro")
        return frase

    def gestisci(self, evento: pygame.event.Event) -> None:
        if self.casa.premuto(evento) or (evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE):
            self.fine = True

    def guida_da_ripetere(self) -> str | None:
        """Che cosa ridice Pixellino con la barra spaziatrice: la guida di quello che si sta facendo. I giochi
        che sanno dirla meglio (che cosa cercare, la domanda, il passo da fare) la cambiano; qui è l'ultima frase
        detta in questa schermata."""
        return getattr(self.voce, "ultima", "") or None

    def spazio(self) -> bool:
        """La barra spaziatrice, in tutti i giochi (il genitore, 1 gennaio 2027): Pixellino ripete la sua guida.
        Mentre parla non ricomincia (premendola tante volte non ripartirebbe di continuo). True se lo spazio è
        servito a questo; i giochi in cui lo spazio serve ad altro (per scrivere, o perché ripetono già a modo
        loro) restituiscono False e il tasto arriva a gestisci()."""
        if not self.voce.sta_parlando():
            testo = self.guida_da_ripetere()
            if testo:
                self.voce.dici(testo)
        return True

    def aggiorna(self, secondi: float) -> None:
        pass

    def disegna(self, schermo: pygame.Surface) -> None:
        pass


class SceltaLivello(Scena):
    """Toccando la targhetta "Livello N" di un gioco: i suoi livelli, per rifarne uno già finito. Quelli
    finiti si toccano (verdi; giallo quello a cui era arrivata), quelli ancora da raggiungere (fino all'ultima
    stellina) sono grigi e non si toccano; una stellina sui livelli che ne danno una. La casetta (o Esc) torna al gioco com'era."""

    MUSICA = musica_giochi.PIENA

    PER_RIGA = 10

    def __init__(self, risorse: Risorse, voce: Voce, frasi: Frasi, gioco: Scena):
        super().__init__(risorse, voce, frasi)
        self.gioco = gioco
        self.nome = gioco.GIOCO
        self.aperti = self.progressi.da_dove_ripartire(self.nome)
        ultimi = [int(t.id.split("-")[1]) for t in progressi.GIOCHI[self.nome][1] if t.id.startswith("livello-")]
        self.tappe = {int(t.id.split("-")[1]): t for t in progressi.GIOCHI[self.nome][1]
                      if t.id.startswith("livello-")}
        self.quanti = max([self.aperti] + ultimi)
        self.attuale = gioco.livello + 1
        self.sopra: int | None = None
        self.riquadri = self._disponi()
        self.voce.dici(self.frasi.testo("livelli-scegli"))

    def _disponi(self) -> list[pygame.Rect]:
        colonne = min(self.PER_RIGA, self.quanti)
        righe = -(-self.quanti // colonne)
        spazio = z(18)
        lato = min(z(92), (ALTO - z(260) - (righe - 1) * spazio) // righe)
        sinistra = LARGO // 2 - (colonne * lato + (colonne - 1) * spazio) // 2
        alto = z(200) + (ALTO - z(260) - righe * lato - (righe - 1) * spazio) // 2
        return [pygame.Rect(sinistra + (i % colonne) * (lato + spazio), alto + (i // colonne) * (lato + spazio),
                            lato, lato) for i in range(self.quanti)]

    def livello_in(self, posizione) -> int | None:
        """Il livello (da 1) del riquadro in quel punto, solo se si può scegliere."""
        for i, r in enumerate(self.riquadri):
            if r.collidepoint(posizione) and i + 1 <= self.aperti:
                return i + 1
        return None

    def scegli(self, livello: int) -> None:
        if livello == self.attuale:            # lo stesso livello: si torna al gioco com'era
            self.torna()
            return
        classe, scena = type(self.gioco), self
        self.prossima = lambda: classe(scena.risorse, scena.voce, scena.frasi, livello=livello)

    def torna(self) -> None:
        gioco = self.gioco
        self.prossima = lambda: gioco

    def gestisci(self, evento: pygame.event.Event) -> None:
        if self.casa.premuto(evento) or (evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE):
            self.torna()
        elif evento.type == pygame.MOUSEMOTION:
            self.sopra = self.livello_in(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            livello = self.livello_in(evento.pos)
            if livello is not None:
                self.scegli(livello)

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.risorse.sfondo("sfondo"), (0, 0))
        self.casa.disegna(schermo, self.risorse)
        nome = self.frasi.testo(f"gioco-{self.nome}").rstrip("!")
        scrivi(schermo, self.risorse, nome, 40, SCURO, (LARGO // 2, z(68)), bordo=BIANCO)
        scrivi(schermo, self.risorse, "Quale livello vuoi fare?", 52, SCURO, (LARGO // 2, z(140)), bordo=BIANCO)
        prese = {t.id for t in self.progressi.raggiunte(self.nome)}
        for i, r in enumerate(self.riquadri):
            livello = i + 1
            aperto = livello <= self.aperti
            colore = (VERDE if livello < self.aperti else GIALLO) if aperto else (220, 220, 226)
            pygame.draw.rect(schermo, colore, r, border_radius=z(18))
            spesso = 7 if livello == self.attuale or livello == self.sopra else 3
            pygame.draw.rect(schermo, SCURO if aperto else (170, 170, 180), r, width=max(2, z(spesso)),
                             border_radius=z(18))
            scrivi(schermo, self.risorse, str(livello), max(18, round(40 * r.height / z(92))),
                   SCURO if aperto else (170, 170, 180), r.center)
            tappa = self.tappe.get(livello)
            if tappa is not None:
                stellina = self.risorse.sprite("stellina", pixel(3))
                if tappa.id not in prese:
                    stellina = stellina.copy()
                    stellina.set_alpha(80)
                schermo.blit(stellina, stellina.get_rect(center=(r.right - z(8), r.top + z(8))))

