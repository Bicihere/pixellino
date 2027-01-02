"""I regali di Pixellino: sullo schermo ci sono dei pacchi regalo. Si aprono con il **doppio clic** (due clic
veloci con il tasto sinistro); con il **tasto destro** si guarda dentro un pacco senza aprirlo. Serve a imparare
il doppio clic e il tasto destro (progetto-giochi.md, gradino 2 di "usare il computer").

La curva (15 livelli):

- livelli 1-3: si aprono tutti i pacchi, prima uno grande, poi di più; il doppio clic deve essere sempre un po'
  più veloce;
- livelli 4-7: Pixellino cerca un giocattolo (poi due): si guarda dentro con il tasto destro e si apre il pacco
  giusto;
- dal livello 8 arrivano gli **elfetti** (idee del genitore, 27 e 28 dicembre): a ogni giro sbucano da sotto i
  pacchi chiusi, se li caricano in testa e li portano in giro di continuo. Si guarda dentro e si apre mentre il
  pacco si muove: un'abilità in più con il mouse. All'inizio sono lentissimi; poi, livello dopo livello, più
  veloci. Con gli elfetti pacchi ed elfetti sono più piccoli, per avere spazio in cui girare;
- livelli 10-12: che cosa cerca è solo scritto: bisogna leggerlo;
- livelli 13-15: in qualche pacco c'è un altro pacco (come le cartelle del computer): si apre e si guarda dentro
  anche a quello.

Le stelline restano ai livelli 3, 6, 9 e 12 di quando i livelli erano 12 (quella del 9 ora è degli elfetti), più
quella del 15: chi le aveva non le perde.

Non si perde mai: aprire il pacco sbagliato non toglie niente, e dopo tre sbagli il pacco giusto salta. Con
tutte le stelline si apre la **sfida**: i pacchi del livello 15, e aprire un pacco sbagliato costa un cuore; si
contano i regali trovati di fila.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import NamedTuple

import pygame

import comune as c
import musica_giochi

GIOCATTOLI = {
    # nome del disegno ("regalo-..." in grafica/gioca: a pixel piccoli, come i pacchi): (con l'articolo, con "un/una")
    "palla": ("la palla", "una palla"),
    "orsetto": ("l'orsetto", "un orsetto"),
    "macchinina": ("la macchinina", "una macchinina"),
    "aquilone": ("l'aquilone", "un aquilone"),
    "libro": ("il libro", "un libro"),
    "paperella": ("la paperella", "una paperella"),
    "fiore": ("il fiore", "un fiore"),
    "chiave": ("la chiave", "una chiave"),
    "stellina": ("la stellina", "una stellina"),
    "cuore": ("il cuore", "un cuore"),
}
COLORI = ["rosso", "blu", "verde", "giallo"]
SFONDO = (255, 240, 214)

SBIRCIA_S = 1.8            # quanto resta la nuvoletta con quello che c'è dentro
GIRO_FATTO_S = 2.0         # la festa prima del giro dopo
APERTURA_S = 0.45          # il giocattolo che salta fuori
SBAGLI_PER_AIUTO = 3
UN_CLIC_S = 3.0            # "ne servono due!" non più spesso di così
MUOVERSI = 12              # i due clic del doppio clic devono essere così vicini (a 1280 x 800)
LIVELLO_SFIDA = 14

ELFI = {1: 25, 2: 35, 3: 45, 4: 60, 5: 75}
"""La velocità degli elfetti, in punti al secondo a 1280 x 800 (il livello dice quale)."""
SBUCA_S = 0.8              # l'elfetto che sbuca dal pavimento sotto il pacco (e che ci rientra)
PIXEL_CON_GLI_ELFI = 3     # nei livelli con gli elfetti pacchi ed elfetti sono più piccoli



class Livello(NamedTuple):
    pacchi: int            # quanti pacchi
    cerca: int             # 0: si aprono tutti; 1 o 2: i giocattoli da trovare
    scritto: bool          # che cosa si cerca è solo scritto
    dentro: bool           # in qualche pacco c'è un altro pacco
    doppio_s: float        # quanto possono stare lontani i due clic del doppio clic
    giri: int              # quanti giri per finire il livello
    elfi: int = 0          # gli elfetti che spostano i pacchi: 0 nessuno, poi la velocità (ELFI)


LIVELLI = [
    Livello(1, 0, False, False, 0.75, 3),       # un pacco grande
    Livello(3, 0, False, False, 0.65, 2),
    Livello(5, 0, False, False, 0.55, 2),
    Livello(3, 1, False, False, 0.55, 2),       # il tasto destro: guardare dentro
    Livello(4, 1, False, False, 0.5, 2),
    Livello(6, 1, False, False, 0.5, 2),
    Livello(6, 2, False, False, 0.5, 2),        # due giocattoli
    Livello(3, 1, False, False, 0.5, 2, 1),     # gli elfetti, lentissimi
    Livello(4, 1, False, False, 0.5, 2, 2),
    Livello(6, 1, True, False, 0.5, 2, 2),      # solo scritto
    Livello(6, 2, True, False, 0.45, 2, 3),
    Livello(8, 1, True, False, 0.45, 2, 3),
    Livello(4, 1, False, True, 0.45, 2, 3),     # i pacchi nei pacchi
    Livello(6, 1, False, True, 0.45, 2, 4),
    Livello(8, 2, True, True, 0.45, 2, 5),
]
"""Dal livello 4, 2 giri per livello (prima 3: agli elfetti si arrivava dopo molto) (progressione uniformata, 28 dicembre: circa un minuto per livello in tutti i giochi)."""
"""I livelli (contati da 0); dopo il 15 resta come il 15."""
FRASI_DEL_LIVELLO = {3: "regali-tasto-destro", 7: "regali-elfi-nuovo", 9: "regali-leggi-nuovo",
                     12: "regali-pacchi-dentro"}
"""Quello che spiega Pixellino all'inizio di un livello con una cosa nuova (contato da 0)."""


def livello(numero: int) -> Livello:
    return LIVELLI[min(max(numero, 0), len(LIVELLI) - 1)]


@dataclass
class Pacco:
    rett: pygame.Rect
    colore: str
    contenuto: str                 # il giocattolo
    dentro_un_pacco: bool = False  # il giocattolo è in un altro pacco, dentro questo
    aperto: bool = False
    sbircia: float = 0.0           # secondi della nuvoletta
    apertura: float = 0.0          # secondi del giocattolo che salta fuori
    salta: float = 0.0             # il pacco che salta (aiuto, o il pacco dentro che compare)
    portato: bool = False          # un elfetto lo porta in giro (rett segue l'elfetto)

    def guardato(self) -> str:
        """Che cosa si vede guardando dentro: il giocattolo o un altro pacco."""
        return "pacco" if self.dentro_un_pacco else self.contenuto


@dataclass
class Elfo:
    """Un elfetto: sbuca da sotto il suo pacco, lo porta in giro verso punti a caso, e quando il pacco viene
    aperto lo posa e rientra nel pavimento."""
    x: float
    y: float                       # i piedi
    pacco: int                     # l'indice del pacco che porta
    meta: tuple[float, float] = (0.0, 0.0)
    fase: str = "sbuca"            # sbuca, cammina, rientra
    attesa: float = SBUCA_S
    ripensa: float = 0.0           # dopo aver cambiato strada per non urtare un altro, per un po' non la ricambia
    strada: float = 0.0            # quanto ha camminato (per i passi)

    def verso(self, x: float, y: float, passo: float) -> bool:
        """Cammina verso (x, y) di 'passo' punti; True se è arrivato."""
        dx, dy = x - self.x, y - self.y
        distanza = math.hypot(dx, dy)
        if distanza <= passo:
            self.x, self.y = x, y
            self.strada += distanza
            return True
        self.x += dx / distanza * passo
        self.y += dy / distanza * passo
        self.strada += passo
        return False

    def quanto_fuori(self) -> float:
        """Quanto dell'elfetto è sopra il pavimento: da 0 (sotto) a 1 (tutto fuori)."""
        if self.fase == "sbuca":
            return 1 - self.attesa / SBUCA_S
        if self.fase == "rientra":
            return self.attesa / SBUCA_S
        return 1.0


def zona() -> pygame.Rect:
    """Dove stanno i pacchi (sotto la testata, a destra di Pixellino)."""
    return pygame.Rect(c.z(230), c.z(190), c.LARGO - c.z(460), c.ALTO - c.z(290))


def campo_degli_elfi() -> pygame.Rect:
    """Dove girano gli elfetti con i pacchi in testa: quasi tutto il pavimento, lontano da Pixellino (a sinistra)
    e dalle spiegazioni del mouse (in basso a destra)."""
    return pygame.Rect(c.z(210), c.z(178), c.LARGO - c.z(310), c.ALTO - c.z(178) - c.z(170))


def grandezza_pacchi(quanti: int, elfi: bool = False) -> int:
    """I pacchi sono disegni da 28 x 26 a pixel piccoli; con gli elfetti ancora più piccoli."""
    if elfi:
        return c.pixel(PIXEL_CON_GLI_ELFI)
    return c.pixel(7 if quanti == 1 else 5 if quanti <= 4 else 4)


def disponi(quanti: int, risorse, elfi: bool = False) -> list[pygame.Rect]:
    """I posti dei pacchi: in righe da quattro al massimo, al centro della zona."""
    larghezza, altezza = risorse.griglia("pacco-rosso")
    g = grandezza_pacchi(quanti, elfi)
    w, h = larghezza * g, altezza * g
    colonne = min(quanti, 4)
    righe = -(-quanti // colonne)
    z = zona()
    spazio_x = (z.width - colonne * w) // (colonne + 1)
    spazio_y = (z.height - righe * h) // (righe + 1)
    posti = []
    for i in range(quanti):
        riga, colonna = divmod(i, colonne)
        in_riga = min(colonne, quanti - riga * colonne)
        sinistra = z.left + (z.width - in_riga * w - (in_riga - 1) * spazio_x) // 2
        posti.append(pygame.Rect(sinistra + colonna * (w + spazio_x), z.top + spazio_y + riga * (h + spazio_y), w, h))
    return posti


def prepara_giro(d: Livello, caso: random.Random, risorse) -> tuple[list[Pacco], list[str]]:
    """I pacchi di un giro e i giocattoli da trovare (tutti diversi)."""
    nomi = list(GIOCATTOLI)
    caso.shuffle(nomi)
    contenuti = nomi[:d.pacchi] if d.pacchi <= len(nomi) else [caso.choice(nomi) for _ in range(d.pacchi)]
    cercati = contenuti[:d.cerca]
    caso.shuffle(contenuti)
    posti = disponi(d.pacchi, risorse, d.elfi > 0)
    pacchi = [Pacco(rett, caso.choice(COLORI), cosa) for rett, cosa in zip(posti, contenuti)]
    if d.dentro:
        # circa un pacco su tre ne ha un altro dentro, e almeno uno dei giocattoli cercati è lì
        scelti = {i for i in range(len(pacchi)) if caso.random() < 0.34}
        scelti.add(next(i for i, p in enumerate(pacchi) if p.contenuto == cercati[0]))
        for i in scelti:
            pacchi[i].dentro_un_pacco = True
    return pacchi, cercati


class Regali(c.Scena):
    MUSICA = musica_giochi.PIENA
    GIOCO = "regali"    # la targhetta del livello apre la scelta del livello

    def __init__(self, *argomenti, caso: random.Random | None = None, sfida: bool = False,
                 livello: int | None = None):
        super().__init__(*argomenti)
        self.caso = caso or random.Random()
        self.sfida = c.Sfida(self, "regali") if sfida else None
        self.livello = LIVELLO_SFIDA if self.sfida else (livello or self.progressi.da_dove_ripartire("regali")) - 1
        self.tempo = 0.0
        self.ultimo_un_clic = -10.0
        self.giro = 0
        self.fatica = c.Fatica(2)
        self.piu_facile = False         # alla fine della festa si torna al livello prima
        if self.sfida:
            intro = [self.frasi.testo("sfida-inizio"), self.frasi.testo("regali-sfida")]
        else:
            intro = [self.frasi.testo("regali-inizio")]
            if FRASI_DEL_LIVELLO.get(self.livello):           # ripartendo da una cosa nuova, la spiega subito
                intro.append(self.frasi.testo(FRASI_DEL_LIVELLO[self.livello]))
            elif self.d.elfi:                                  # ripartendo più avanti: gli elfetti ci sono già
                intro.append(self.frasi.testo("regali-elfi-nuovo"))
        self.nuovo_giro(intro)

    # --- i giri --------------------------------------------------------------------------------------
    @property
    def d(self) -> Livello:
        return livello(self.livello)

    def nuovo_giro(self, prima: list[str] | None = None) -> None:
        self.pacchi, self.cercati = prepara_giro(self.d, self.caso, self.risorse)
        self.trovati: set[str] = set()
        self.sbagli = 0
        self.festa = 0.0
        self.primo_clic: tuple[int, float, tuple[int, int]] | None = None   # pacco, quando, dove
        self.elfi: list[Elfo] = []
        if self.d.elfi:                                      # un elfetto sotto ogni pacco
            for indice, pacco in enumerate(self.pacchi):
                elfo = Elfo(float(pacco.rett.centerx), float(pacco.rett.bottom), indice)
                elfo.meta = self.nuova_meta(elfo)
                pacco.portato = True
                self.elfi.append(elfo)
        parti = list(prima or [])
        if self.cercati:
            parti.append(self.frase_cerca())
        self.voce.dici(" ".join(p for p in parti if p))

    def frase_cerca(self) -> str:
        if self.d.scritto:
            return self.frasi.testo("regali-leggi")
        cose = [GIOCATTOLI[n][0] for n in self.cercati]
        if len(cose) == 1:
            return self.frasi.testo("regali-cerca", cosa=cose[0])
        return self.frasi.testo("regali-cerca-due", cosa=cose[0], altra=cose[1])

    def giro_fatto(self) -> None:
        self.festa = GIRO_FATTO_S
        parti = [self.frasi.testo("brava")]
        parti.append(self.frasi.testo("regali-tutti-aperti" if not self.cercati else "regali-giro-fatto"))
        if self.sfida:
            parti.append(self.sfida.punto())
        else:
            self.giro += 1
            faticoso = self.sbagli >= SBAGLI_PER_AIUTO
            if self.giro >= self.d.giri:
                self.fatica.conta(faticoso)
                parti.append(self.premia("regali", self.progressi.livello_completato("regali", self.livello + 1)))
            elif self.fatica.prova(faticoso) and self.livello > 0:
                self.piu_facile = True
        self.voce.dici(" ".join(p for p in parti if p))

    def dopo_la_festa(self) -> None:
        if self.piu_facile:                        # due giri faticosi: il livello prima, poi si risale
            self.piu_facile = False
            self.livello -= 1
            self.giro = 0
            self.nuovo_giro([self.frasi.testo("piu-facile")])
        elif not self.sfida and self.giro >= self.d.giri:
            self.livello += 1
            self.giro = 0
            nuova = FRASI_DEL_LIVELLO.get(self.livello)
            self.nuovo_giro([self.frasi.testo(nuova or "regali-livello-nuovo")])
        else:
            self.nuovo_giro()

    # --- il mouse ------------------------------------------------------------------------------------
    def ordine(self) -> list[int]:
        """I pacchi nell'ordine in cui si disegnano: prima quelli fermi, poi quelli portati, dal più lontano."""
        dove = {e.pacco: e.y for e in self.elfi if e.fase != "rientra"}
        return sorted(range(len(self.pacchi)), key=lambda i: (self.pacchi[i].portato, dove.get(i, 0.0)))

    def pacco_in(self, posizione) -> int | None:
        """Il pacco sotto il mouse (quello disegnato sopra, se sono più d'uno). Un pacco portato si prende anche
        cliccando l'elfetto che lo porta."""
        for i in reversed(self.ordine()):
            pacco = self.pacchi[i]
            if pacco.rett.collidepoint(posizione):
                return i
            elfo = self.elfo_di(i) if pacco.portato else None
            if elfo and self.rett_elfo(elfo).collidepoint(posizione):
                return i
        return None

    def guida_da_ripetere(self) -> str | None:
        """La barra spaziatrice: che cosa si cerca nei pacchi (o, finito il giro, l'ultima frase)."""
        return self.frase_cerca() if self.cercati else super().guida_da_ripetere()

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if self.fine or self.festa > 0 or evento.type != pygame.MOUSEBUTTONDOWN:
            return
        indice = self.pacco_in(evento.pos)
        if evento.button == 3 and indice is not None:              # il tasto destro: guardare dentro
            self.guarda_dentro(indice)
        elif evento.button == 1:
            if indice is None:
                self.primo_clic = None
                return
            primo = self.primo_clic
            # sul pacco che si muove, il mouse che lo segue fra un clic e l'altro va bene
            if primo and primo[0] == indice and self.tempo - primo[1] <= self.d.doppio_s and \
                    (self.pacchi[indice].portato or math.dist(primo[2], evento.pos) <= c.z(MUOVERSI)):
                self.primo_clic = None
                self.apri(indice)
            else:
                self.primo_clic = (indice, self.tempo, evento.pos)

    def guarda_dentro(self, indice: int) -> None:
        pacco = self.pacchi[indice]
        if pacco.aperto and not pacco.dentro_un_pacco:
            return
        for altro in self.pacchi:                  # una nuvoletta alla volta
            altro.sbircia = 0.0
        pacco.sbircia = SBIRCIA_S

    def apri(self, indice: int) -> None:
        pacco = self.pacchi[indice]
        if pacco.aperto:
            return
        pacco.sbircia = 0.0
        if pacco.dentro_un_pacco:                  # dentro c'è un altro pacco: compare, chiuso
            pacco.dentro_un_pacco = False
            pacco.colore = self.caso.choice([k for k in COLORI if k != pacco.colore])
            pacco.salta = 0.6
            self.voce.dici(self.frasi.testo("regali-altro-pacco"))
            return
        self.posa(indice)
        pacco.aperto, pacco.apertura = True, APERTURA_S
        cosa = pacco.contenuto
        if not self.cercati:                       # livelli 1-3: si aprono tutti
            if all(p.aperto for p in self.pacchi):
                self.giro_fatto()
            else:
                self.voce.dici(self.frasi.testo("regali-dentro-c-e", cosa=GIOCATTOLI[cosa][1]))
            return
        if cosa in self.cercati and cosa not in self.trovati:
            self.trovati.add(cosa)
            if len(self.trovati) == len(self.cercati):
                self.giro_fatto()
            else:
                self.voce.dici(self.frasi.testo("regali-trovato", cosa=GIOCATTOLI[cosa][0]))
            return
        self.sbaglia(cosa)

    def sbaglia(self, cosa: str) -> None:
        """Aperto il pacco sbagliato: niente di perso (nella sfida un cuore); dopo tre, il pacco giusto salta."""
        cercato = next(n for n in self.cercati if n not in self.trovati)
        testo = self.frasi.testo("regali-sbagliato", questo=GIOCATTOLI[cosa][0], cosa=GIOCATTOLI[cercato][0])
        if self.sfida:
            if self.sfida.perdi():
                testo += " " + self.sfida.frase_persa()
                self.sfida.ricomincia()
                self.festa = GIRO_FATTO_S              # poi un giro nuovo
            else:
                testo += " " + self.frasi.testo("sfida-cuore")
        else:
            self.sbagli += 1
            if self.sbagli >= SBAGLI_PER_AIUTO:
                testo += " " + self.frasi.testo("regali-aiuto")
        self.voce.dici(testo)

    def pacco_dell_aiuto(self) -> Pacco | None:
        """Dopo tre sbagli, il pacco con il giocattolo che manca (salta finché non si apre)."""
        if self.sfida or self.sbagli < SBAGLI_PER_AIUTO:
            return None
        manca = [n for n in self.cercati if n not in self.trovati]
        return next((p for p in self.pacchi if not p.aperto and p.contenuto in manca), None)

    # --- gli elfetti -----------------------------------------------------------------------------------
    def g(self) -> int:
        return grandezza_pacchi(len(self.pacchi), self.d.elfi > 0)

    def elfo_di(self, indice: int) -> Elfo | None:
        return next((e for e in self.elfi if e.pacco == indice and e.fase != "rientra"), None)

    def rett_elfo(self, elfo: Elfo) -> pygame.Rect:
        larghezza, altezza = self.risorse.griglia("elfo")
        r = pygame.Rect(0, 0, larghezza * self.g(), altezza * self.g())
        r.midbottom = (round(elfo.x), round(elfo.y))
        return r

    def area_degli_elfi(self) -> pygame.Rect:
        """Dove possono stare i piedi degli elfetti perché elfetto e pacco in testa restino nel campo."""
        larghezza, altezza = self.risorse.griglia("pacco-rosso")
        g = self.g()
        su = (self.risorse.griglia("elfo")[1] - 8 + altezza) * g     # dai piedi alla cima del pacco
        campo = campo_degli_elfi()
        return pygame.Rect(campo.left + larghezza * g // 2, campo.top + su, campo.width - larghezza * g,
                           max(1, campo.height - su))

    def nuova_meta(self, elfo: Elfo) -> tuple[float, float]:
        """Fra dodici punti a caso dell'area, il più lontano dagli altri elfetti e da dove stanno andando (così
        non si ammucchiano e i pacchi non si coprono)."""
        area = self.area_degli_elfi()
        altri = [p for e in self.elfi if e is not elfo for p in ((e.x, e.y), e.meta)]
        candidati = [(self.caso.uniform(area.left, area.right), self.caso.uniform(area.top, area.bottom))
                     for _ in range(12)]
        if not altri:
            return candidati[0]
        return max(candidati, key=lambda punto: min(math.dist(punto, a) for a in altri))

    def troppo_vicino(self, elfo: Elfo) -> bool:
        """I pacchi si coprono già, oppure un altro elfetto è vicino e gli si sta andando contro."""
        larghezza, altezza = self.risorse.griglia("pacco-rosso")
        w, h = larghezza * self.g(), altezza * self.g()
        mia = (elfo.meta[0] - elfo.x, elfo.meta[1] - elfo.y)
        for altro in self.elfi:
            if altro is elfo or altro.fase != "cammina":
                continue
            dx, dy = altro.x - elfo.x, altro.y - elfo.y
            if abs(dx) < w * 0.9 and abs(dy) < h * 0.9:
                return True
            if abs(dx) < w * 1.5 and abs(dy) < h * 1.5 and dx * mia[0] + dy * mia[1] > 0:
                return True
        return False

    def posa(self, indice: int) -> None:
        """Il pacco viene aperto: l'elfetto lo posa dov'è e rientra nel pavimento."""
        elfo = self.elfo_di(indice)
        pacco = self.pacchi[indice]
        if elfo is None or not pacco.portato:
            return
        pacco.portato = False
        pacco.rett.midbottom = (round(elfo.x), round(elfo.y))
        elfo.fase, elfo.attesa = "rientra", SBUCA_S

    def muovi_gli_elfi(self, secondi: float) -> None:
        if not self.elfi or self.festa > 0 or self.fine:
            return
        passo = c.z(ELFI[self.d.elfi]) * secondi
        for elfo in self.elfi:
            if elfo.fase in ("sbuca", "rientra"):
                elfo.attesa -= secondi
                if elfo.attesa <= 0:
                    elfo.fase = "cammina" if elfo.fase == "sbuca" else "via"
            elif elfo.fase == "cammina":
                elfo.ripensa = max(0.0, elfo.ripensa - secondi)
                if elfo.verso(*elfo.meta, passo):
                    elfo.meta = self.nuova_meta(elfo)
                elif elfo.ripensa == 0 and self.troppo_vicino(elfo):     # cambia strada per non urtarne uno
                    elfo.meta, elfo.ripensa = self.nuova_meta(elfo), 0.6
            pacco = self.pacchi[elfo.pacco]
            if pacco.portato:
                pacco.rett = self.dove_e_il_pacco(elfo)
        self.elfi = [e for e in self.elfi if e.fase != "via"]

    def dove_e_il_pacco(self, elfo: Elfo) -> pygame.Rect:
        """Il pacco portato: sopra la testa dell'elfetto, sulle sue mani (alla riga 8 del disegno). Mentre
        l'elfetto sbuca, il pacco resta a terra finché le mani non ci arrivano."""
        g = self.g()
        r = self.pacchi[elfo.pacco].rett.copy()
        altezza = self.risorse.griglia("elfo")[1] * g
        mani = elfo.y - altezza * elfo.quanto_fuori() + 8 * g
        r.midbottom = (round(elfo.x), round(min(elfo.y, mani)))
        return r

    # --- il tempo ------------------------------------------------------------------------------------
    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        self.muovi_gli_elfi(secondi)
        for pacco in self.pacchi:
            pacco.sbircia = max(0.0, pacco.sbircia - secondi)
            pacco.apertura = max(0.0, pacco.apertura - secondi)
            pacco.salta = max(0.0, pacco.salta - secondi)
        if self.primo_clic and self.tempo - self.primo_clic[1] > self.d.doppio_s:   # era un clic solo
            self.primo_clic = None
            if self.tempo - self.ultimo_un_clic >= UN_CLIC_S:
                self.ultimo_un_clic = self.tempo
                self.voce.dici(self.frasi.testo("regali-un-clic"))
        if self.festa > 0:
            self.festa = self.scorri(self.festa, secondi)
            if self.festa <= 0:
                self.festa = 0.0
                self.dopo_la_festa()

    # --- il disegno ----------------------------------------------------------------------------------
    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.fill(SFONDO)
        self._pavimento(schermo)
        g = self.g()
        aiuto = self.pacco_dell_aiuto()
        for elfo in self.elfi:                     # quelli che rientrano: dietro i pacchi posati
            if elfo.fase == "rientra":
                self._elfo(schermo, elfo, "elfo")
        for indice in self.ordine():
            pacco = self.pacchi[indice]
            if pacco.portato:                      # l'elfetto, e sopra il suo pacco
                elfo = self.elfo_di(indice)
                if elfo:
                    passo = 1 + int(elfo.strada / c.z(10)) % 2
                    self._elfo(schermo, elfo, f"elfo-porta-{passo}")
                r = pacco.rett.copy()
                if pacco is aiuto or pacco.salta > 0:
                    r.y -= abs(round(math.sin(self.tempo * 9) * c.z(8)))
                schermo.blit(self.risorse.sprite(f"pacco-{pacco.colore}", g), r)
                continue
            r = pacco.rett.copy()
            if pacco is aiuto or pacco.salta > 0:
                r.y -= abs(round(math.sin(self.tempo * 9) * c.z(12)))
            nome = f"pacco-aperto-{pacco.colore}" if pacco.aperto else f"pacco-{pacco.colore}"
            ombra = pygame.Rect(0, 0, round(pacco.rett.width * 0.9), c.z(16))
            ombra.center = (pacco.rett.centerx, pacco.rett.bottom)
            pygame.draw.ellipse(schermo, (230, 210, 180), ombra)
            if pacco.aperto:                       # il giocattolo esce dal pacco
                uscito = 1 - pacco.apertura / APERTURA_S
                giocattolo = self.risorse.sprite(f"regalo-{pacco.contenuto}", max(1, round(g * 0.7)))
                centro = (r.centerx, r.top + round(r.height * 0.45) - round(uscito * r.height * 0.35))
                schermo.blit(giocattolo, giocattolo.get_rect(center=centro))
                if pacco.contenuto in self.trovati:
                    spunta = self.risorse.sprite("spunta", c.pixel(3))
                    schermo.blit(spunta, spunta.get_rect(center=(r.right - c.z(6), r.top + c.z(20))))
            schermo.blit(self.risorse.sprite(nome, g), r)
        for pacco in self.pacchi:                  # le nuvolette sopra a tutto
            if pacco.sbircia > 0:
                self._nuvoletta(schermo, pacco)
        self._pixellino(schermo)
        self._mouse(schermo)
        self._testata(schermo)

    def _elfo(self, schermo: pygame.Surface, elfo: Elfo, nome: str) -> None:
        """Un elfetto; mentre sbuca o rientra se ne vede solo la parte sopra il pavimento (i suoi piedi)."""
        figura = self.risorse.sprite(nome, self.g())
        fuori = elfo.quanto_fuori()
        piedi = (round(elfo.x), round(elfo.y + figura.get_height() * (1 - fuori)))
        if fuori >= 1:
            ombra = pygame.Rect(0, 0, figura.get_width(), c.z(10))
            ombra.center = (round(elfo.x), round(elfo.y))
            pygame.draw.ellipse(schermo, (230, 210, 180), ombra)
        else:
            schermo.set_clip(pygame.Rect(0, 0, c.LARGO, round(elfo.y)))
        schermo.blit(figura, figura.get_rect(midbottom=piedi))
        schermo.set_clip(None)

    def _pavimento(self, schermo: pygame.Surface) -> None:
        """Il pavimento di legno, a doghe, sotto i pacchi."""
        alto = c.z(170)
        schermo.fill((236, 205, 160), (0, alto, c.LARGO, c.ALTO - alto))
        for k, y in enumerate(range(alto, c.ALTO, c.z(48))):
            pygame.draw.line(schermo, (214, 178, 128), (0, y), (c.LARGO, y), max(1, c.z(3)))
            for x in range((k % 2) * c.z(160), c.LARGO, c.z(320)):
                pygame.draw.line(schermo, (214, 178, 128), (x, y), (x, y + c.z(48)), max(1, c.z(3)))

    def _nuvoletta(self, schermo: pygame.Surface, pacco: Pacco) -> None:
        """Quello che c'è dentro, in una nuvoletta sopra il pacco (il tasto destro)."""
        cosa = pacco.guardato()
        nome = f"pacco-{pacco.colore}" if cosa == "pacco" else f"regalo-{cosa}"
        disegno = self.risorse.sprite(nome, c.pixel(2 if cosa == "pacco" else 3))
        nuvola = disegno.get_rect().inflate(c.z(40), c.z(30))
        nuvola.midbottom = (pacco.rett.centerx, pacco.rett.top - c.z(18))
        nuvola.clamp_ip(pygame.Rect(0, c.z(120), c.LARGO, c.ALTO))
        pygame.draw.rect(schermo, c.BIANCO, nuvola, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, nuvola, width=max(2, c.z(3)), border_radius=c.z(24))
        for k, raggio in enumerate((c.z(9), c.z(6))):
            centro = (pacco.rett.centerx, nuvola.bottom + c.z(8) + k * c.z(13))
            pygame.draw.circle(schermo, c.BIANCO, centro, raggio)
            pygame.draw.circle(schermo, c.SCURO, centro, raggio, max(1, c.z(2)))
        schermo.blit(disegno, disegno.get_rect(center=nuvola.center))

    def _pixellino(self, schermo: pygame.Surface) -> None:
        posa = ("salto" if int(self.tempo / 0.3) % 2 else "braccia-su") if self.festa > 0 else "normale"
        figura = self.risorse.sprite(f"pixellino-{posa}", c.pixel(4))
        schermo.blit(figura, figura.get_rect(midbottom=(c.z(115), c.ALTO - c.z(30))))

    def _mouse(self, schermo: pygame.Surface) -> None:
        """Il mouse disegnato in basso a destra: il tasto sinistro "2 clic, apri", il destro "guarda"."""
        corpo = pygame.Rect(0, 0, c.z(86), c.z(130))
        corpo.bottomright = (c.LARGO - c.z(40), c.ALTO - c.z(30))
        pygame.draw.rect(schermo, c.BIANCO, corpo, border_radius=c.z(40))
        meta = corpo.centerx
        sinistro = pygame.Rect(corpo.left, corpo.top, meta - corpo.left, c.z(56))
        destro = pygame.Rect(meta, corpo.top, corpo.right - meta, c.z(56))
        lampeggia = int(self.tempo * 2) % 2 == 0
        pygame.draw.rect(schermo, c.GIALLO if lampeggia else c.BIANCO, sinistro,
                         border_top_left_radius=c.z(40))
        if self.cercati:
            pygame.draw.rect(schermo, c.AZZURRO if not lampeggia else c.BIANCO, destro,
                             border_top_right_radius=c.z(40))
        pygame.draw.rect(schermo, c.SCURO, corpo, width=max(2, c.z(4)), border_radius=c.z(40))
        pygame.draw.line(schermo, c.SCURO, (meta, corpo.top), (meta, corpo.top + c.z(56)), max(2, c.z(3)))
        pygame.draw.line(schermo, c.SCURO, (corpo.left, corpo.top + c.z(56)), (corpo.right - 1, corpo.top + c.z(56)),
                         max(2, c.z(3)))
        # le spiegazioni a sinistra del mouse, con il quadratino del colore del tasto
        righe = [(c.GIALLO, "sinistro, 2 clic: apri")] + ([(c.AZZURRO, "destro: guarda dentro")] if self.cercati else [])
        for k, (colore, testo) in enumerate(righe):
            y = corpo.top + c.z(20) + k * c.z(34)
            larghezza = self.risorse.carattere(20).size(testo)[0]
            destra = corpo.left - c.z(16)
            quadratino = pygame.Rect(0, 0, c.z(20), c.z(20))
            quadratino.midright = (destra - larghezza - c.z(8), y)
            pygame.draw.rect(schermo, colore, quadratino, border_radius=c.z(4))
            pygame.draw.rect(schermo, c.SCURO, quadratino, width=max(1, c.z(2)), border_radius=c.z(4))
            c.scrivi(schermo, self.risorse, testo, 20, c.SCURO, (destra - larghezza // 2, y), bordo=SFONDO)

    def cartello(self) -> tuple[pygame.Rect, int]:
        """Il cartellino in alto e la grandezza delle scritte. Si allarga quanto serve per "Cerco:" con i
        giocattoli e i loro disegni, fra la casetta (o i cuori della sfida) e la targhetta; se non basta, le
        scritte si rimpiccioliscono (con due giocattoli e i disegni non ci stava: genitore, 28 dicembre)."""
        sinistra, destra = (c.z(380) if self.sfida else c.z(140)), c.rett_targhetta().left - c.z(16)
        centro = (sinistra + destra) // 2
        dimensione = 30
        while dimensione > 18 and self.larghezza_cerco(dimensione) > destra - sinistra - c.z(40):
            dimensione -= 2
        larghezza = min(destra - sinistra, max(c.z(640), self.larghezza_cerco(dimensione) + c.z(40)))
        cartellino = pygame.Rect(0, 0, larghezza, c.z(96))
        cartellino.midtop = (centro, c.z(20))
        return cartellino, dimensione

    def pezzi_cerco(self, dimensione: int) -> list[tuple[str, pygame.Surface | None, int]]:
        """I giocattoli cercati: nome, disegno (non nei livelli da leggere), larghezza del nome."""
        carattere = self.risorse.carattere(dimensione)
        return [(nome, None if self.d.scritto else self.risorse.sprite(f"regalo-{nome}", c.pixel(2)),
                 carattere.size(GIOCATTOLI[nome][0])[0]) for nome in self.cercati]

    def larghezza_cerco(self, dimensione: int) -> int:
        carattere = self.risorse.carattere(dimensione)
        if not self.cercati:
            return carattere.size("Apri i pacchi con il doppio clic!")[0]
        spazio = round(c.z(40) * dimensione / 30)
        pezzi = self.pezzi_cerco(dimensione)
        return carattere.size("Cerco:")[0] + sum(spazio + (d.get_width() + c.z(10) if d else 0) + w
                                                 for _n, d, w in pezzi)

    def _testata(self, schermo: pygame.Surface) -> None:
        self.casa.disegna(schermo, self.risorse)
        if self.sfida:
            self.sfida.disegna(schermo, self.risorse, (c.z(150), c.z(24)))
        cartellino, dimensione = self.cartello()
        pygame.draw.rect(schermo, c.CREMA, cartellino, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, cartellino, width=max(2, c.z(4)), border_radius=c.z(24))
        if not self.cercati:
            c.scrivi(schermo, self.risorse, "Apri i pacchi con il doppio clic!", dimensione, c.SCURO, cartellino.center)
        else:
            # "Cerco:" e i giocattoli (con il disegno, se non è un livello da leggere), spuntati quando trovati
            carattere = self.risorse.carattere(dimensione)
            spazio = round(c.z(40) * dimensione / 30)
            x = cartellino.centerx - self.larghezza_cerco(dimensione) // 2
            largo = carattere.size("Cerco:")[0]
            c.scrivi(schermo, self.risorse, "Cerco:", dimensione, c.SCURO, (x + largo // 2, cartellino.centery))
            x += largo
            for nome, disegno, w in self.pezzi_cerco(dimensione):
                x += spazio
                if disegno:
                    schermo.blit(disegno, disegno.get_rect(midleft=(x, cartellino.centery)))
                    x += disegno.get_width() + c.z(10)
                colore = (120, 160, 120) if nome in self.trovati else c.SCURO
                rett = c.scrivi(schermo, self.risorse, GIOCATTOLI[nome][0], dimensione, colore,
                                (x + w // 2, cartellino.centery))
                if nome in self.trovati:
                    pygame.draw.line(schermo, colore, rett.midleft, rett.midright, max(2, c.z(4)))
                x += w
        self.targhetta(schermo, "Sfida" if self.sfida else f"Livello {self.livello + 1}")
