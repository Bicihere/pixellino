"""L'arcobaleno: un prato visto dall'alto, con Pixellino da una parte e l'arrivo dall'altra. La bambina tiene
premuto il tasto del mouse e disegna un arcobaleno da Pixellino fino all'arrivo, senza toccare montagne, alberi,
laghetti e l'acqua dei fiumi (i fiumi si passano solo sui ponti). Poi Pixellino ci cammina sopra, girandosi dove
va: di faccia, di schiena, di lato.

L'arrivo, di solito, è la colonnina per ricaricarsi: Pixellino ha la batteria quasi scarica (la pila sopra la
testa), e quando arriva si attacca al filo e la pila si riempie. Ogni cinque livelli invece c'è la sua amica, che
lo saluta: quando arriva saltano insieme e volano i cuoricini (come i "boss" dei videogiochi, ma in positivo).

Serve a usare il mouse con precisione: trascinare, cioè muovere tenendo premuto. Con la spunta "Senza
tenere premuto" (più facile) basta un clic su Pixellino e poi muovere il mouse: un altro clic ferma
l'arcobaleno. La scelta si ricorda in ~/.local/share/pixellino/arcobaleno.json.

Non si perde mai: se l'arcobaleno tocca qualcosa si rompe, Pixellino dice che cosa ha toccato e si
ricomincia; se ci si ferma, si continua dalla punta che brilla. Dopo tre rotture Pixellino mostra una strada
con le stelline.

Livello dopo livello: prima solo montagne e alberi, poi un fiume con i ponti, poi due fiumi, laghetti e ponti
sempre più stretti. Dal livello 11 la colonnina sta in un recinto: l'arcobaleno deve toccare prima la chiave,
che apre il cancello (idea del genitore); dal 14 deve toccare anche tre fiori; dal 16 le nuvole si spostano
(toccarle rompe l'arcobaleno), un ponte levatoio si alza e si abbassa e le paperelle nuotano; fino al 20,
mescolando tutto. Ogni prato è nuovo e ha sempre una strada (la cerca genera(), come il gioco).

Con tutte le stelline si apre la **sfida** (comune.Sfida): il prato del livello 20, sempre con la colonnina,
senza le stelline dell'aiuto e con poco colore (una barra che si consuma). Toccare qualcosa o finire il colore
costa un cuore; si contano i prati di fila.
"""

from __future__ import annotations

import json
import math
import random
import sys
from collections import deque
from dataclasses import dataclass, field, replace
from pathlib import Path

import cairo
import pygame

import comune as c
import musica_giochi
from esplora import in_pygame

COLORI = [(239, 71, 111), (247, 140, 107), (255, 209, 102), (6, 214, 160), (76, 201, 240), (67, 97, 238),
          (155, 93, 229)]
"""Le strisce dell'arcobaleno, da un bordo all'altro."""
PRATO = (151, 214, 128)
PRATO_CHIARO = (163, 222, 139)
PRATO_CHIAZZA = (141, 206, 118)
PRATO_SCURO = (118, 186, 97)       # i ciuffi d'erba
OMBRA = (106, 168, 88)             # le ombre degli ostacoli sul prato
ERBA_RIVA = (104, 172, 92)         # l'erba scura lungo l'acqua
SABBIA = (238, 218, 160)
SABBIA_SCURA = (214, 190, 128)
ACQUA = (110, 198, 240)
ACQUA_CHIARA = (160, 222, 248)
RIVA = (61, 143, 196)
SCINTILLA = (232, 248, 255)
LEGNO = (192, 138, 79)
LEGNO_CHIARO = (214, 162, 98)
LEGNO_SCURO = (122, 82, 44)
CANNA = (66, 140, 76)
NINFEA = (92, 176, 88)

# Misure a 1280 x 800 (con c.z diventano quelle dello schermo vero)
LARGO_ARCOBALENO = 36          # quanto è largo l'arcobaleno disegnato
RAGGIO_TOCCO = 8               # l'arcobaleno si rompe se il suo centro arriva così vicino a un ostacolo
PASSO = 4                      # i punti dell'arcobaleno, almeno a questa distanza
VICINO_A_PIXELLINO = 75        # per cominciare si preme qui intorno a Pixellino
VICINO_ALLA_PUNTA = 55         # per continuare si preme qui intorno alla punta
ARRIVO = 62                    # l'arrivo si raggiunge entrando in questo cerchio
OGNI_AMICA = 5                 # ogni quanti livelli c'è l'amica invece della colonnina
VELOCITA = 260                 # pixel al secondo di Pixellino che cammina
CELLA = 16                     # la griglia con cui genera() controlla che ci sia una strada

ROTTO_S = 1.0
FESTA_S = 2.8
FESTA_AMICA_S = 4.0
CARICA_S = 0.35                # ogni quanto si accende una tacca della pila, alla colonnina
AIUTO_S = 6.0
PRATI_PER_LIVELLO = 2
"""Prima uno: si saliva di livello molto più in fretta che negli altri giochi (progressione uniformata, 28 dicembre: circa un minuto per livello in tutti i giochi)."""
ROTTURE_PER_AIUTO = 3
ROTTURE_PER_PIU_FACILE = 6
"""Rotto ancora, con l'aiuto: un prato del livello prima (finito quello, si torna a questo livello)."""
PASSO_S = 0.16                 # ogni quanto cambia il piede, camminando
PRENDI = 42                    # la chiave e i fiori si toccano passando così vicino
LARGO_CANCELLO = 130           # quanto è alto il varco del cancello nella staccionata
PONTE_GIU_S = 3.5              # il ponte levatoio resta giù...
PONTE_SU_S = 2.0               # ...e poi alzato
GRANDEZZA_NUVOLA = 9           # pixel del disegno delle nuvole
COLORE_IN_PIU = 1.5            # sfida: il colore è la strada di genera() per questo, più un pezzetto
LIVELLO_SFIDA = 19
"""La sfida è il prato del livello 20 (contato da 0), con tutto: chiave, fiori e nuvole."""

FILE_IMPOSTAZIONI = Path.home() / ".local/share/pixellino/arcobaleno.json"

# Che cosa si è toccato: il colore (rosso) nella carta degli ostacoli
TIPI = {1: "acqua", 2: "montagna", 3: "albero", 4: "lago", 5: "staccionata"}
# Quello che si muove (il cancello, il ponte levatoio, le nuvole) non è nella carta: lo controlla la scena.


@dataclass
class Fiume:
    x0: float
    ampiezza: float
    frequenza: float
    fase: float
    largo: float
    ponti: list = field(default_factory=list)       # (y del centro, altezza del ponte)

    def x(self, y: float) -> float:
        return self.x0 + self.ampiezza * math.sin(y * self.frequenza + self.fase)

    def rive(self, alto: int) -> list[tuple[float, float]]:
        """Il contorno dell'acqua, da cima a fondo dello schermo."""
        passi = list(range(-20, alto + 21, 10))
        sinistra = [(self.x(y) - self.largo / 2, y) for y in passi]
        destra = [(self.x(y) + self.largo / 2, y) for y in reversed(passi)]
        return sinistra + destra

    def rett_ponte(self, y: float, altezza: float) -> pygame.Rect:
        """Il ponte: un rettangolo che attraversa il fiume, largo quanto serve anche dove il fiume curva."""
        xs = [self.x(y + d) for d in (-altezza / 2, 0, altezza / 2)]
        sinistra, destra = min(xs) - self.largo / 2 - c.z(16), max(xs) + self.largo / 2 + c.z(16)
        return pygame.Rect(round(sinistra), round(y - altezza / 2), round(destra - sinistra), round(altezza))


@dataclass
class Ostacolo:
    tipo: str                    # montagna, albero, lago
    rett: pygame.Rect
    disegno: str = ""            # per montagne e alberi: il disegno (vedi DISEGNI)
    forma: list = field(default_factory=list)      # per i laghi: il contorno dell'acqua
    papera: bool = False         # per i laghi: c'è una paperella

    def sprite(self, risorse) -> pygame.Surface:
        return risorse.sprite(self.disegno or self.tipo, c.pixel(GRANDEZZA_OSTACOLI))


@dataclass
class Recinto:
    """La staccionata che attraversa tutto il prato (da cima a fondo), con il varco del cancello."""
    x: int                       # il centro della staccionata (sulla griglia dei pixel del prato)
    cancello: pygame.Rect        # il varco: chiuso finché l'arcobaleno non tocca la chiave

    def rett(self) -> pygame.Rect:
        p = c.pixel(GRANDEZZA_OSTACOLI)
        return pygame.Rect(self.x - 3 * p, 0, 6 * p, c.ALTO)


@dataclass
class Nuvola:
    """Una nuvola che va su e giù per il prato, sempre alla stessa x."""
    x: int
    fase: float
    periodo: float

    def centro(self, tempo: float) -> tuple[float, float]:
        z = zona()
        ampiezza = z.height / 2 - c.z(50)
        return self.x, z.centery + ampiezza * math.sin(2 * math.pi * tempo / self.periodo + self.fase)


@dataclass
class Prato:
    partenza: tuple[int, int]    # i piedi di Pixellino
    arrivo: tuple[int, int]      # il centro dell'arrivo (la colonnina o l'amica)
    fiumi: list[Fiume]
    ostacoli: list[Ostacolo]
    strada: list[tuple[int, int]]   # una strada possibile (per l'aiuto)
    recinto: Recinto | None = None
    chiave: tuple[int, int] | None = None
    fiori: list[tuple[int, int]] = field(default_factory=list)
    levatoio: bool = False       # il primo ponte del primo fiume è un ponte levatoio
    nuvole: list[Nuvola] = field(default_factory=list)
    nuotano: bool = False        # le paperelle nuotano nei laghetti

    def ponte_levatoio(self) -> tuple[Fiume, pygame.Rect] | None:
        if not self.levatoio:
            return None
        fiume = self.fiumi[0]
        return fiume, fiume.rett_ponte(*fiume.ponti[0])


NOVITA = {
    10: dict(chiave=True, fiumi=0, ostacoli=3, laghi=0),           # la chiave e il cancello (al posto dei fiumi)
    11: dict(chiave=True, fiumi=0, ostacoli=4, laghi=1),
    12: dict(chiave=True, fiumi=0, ostacoli=5, laghi=0),
    13: dict(fiori=3, fiumi=1, ponti=1, ponte=80, ostacoli=4, laghi=0),     # i tre fiori
    14: dict(fiori=3, fiumi=1, ponti=1, ponte=70, ostacoli=4, laghi=1),
    15: dict(nuvole=1, fiumi=1, ponti=1, ponte=80, ostacoli=4, laghi=1),    # la nuvola
    16: dict(levatoio=True, fiumi=1, ponti=1, ponte=90, ostacoli=4, laghi=1),   # il ponte levatoio
    17: dict(chiave=True, nuvole=1, fiumi=0, ostacoli=4, laghi=1),
    18: dict(fiori=3, levatoio=True, fiumi=1, ponti=1, ponte=80, ostacoli=4, laghi=1),
    19: dict(chiave=True, fiori=3, nuvole=2, fiumi=0, ostacoli=4, laghi=1),     # tutto insieme
}
"""Le cose nuove dal livello 11 (contato da 0: 10) al 20; dopo resta come il 20 (progetto-giochi.md)."""


def difficolta(livello: int) -> dict:
    """Quanti fiumi, ostacoli e laghetti, quanto sono alti i ponti (a 1280 x 800), e dal livello 11 la chiave
    con il cancello, i fiori, le nuvole, il ponte levatoio e le paperelle che nuotano."""
    base = dict(fiumi=0, ostacoli=1, laghi=0, ponti=0, ponte=0, chiave=False, fiori=0, nuvole=0,
                levatoio=False, nuotano=livello >= 15)
    if livello >= min(NOVITA):
        return base | NOVITA[min(livello, max(NOVITA))]
    return base | _difficolta_fiumi(livello)


def _difficolta_fiumi(livello: int) -> dict:
    tabella = [
        dict(fiumi=0, ostacoli=1, laghi=0, ponti=0, ponte=0),          # una montagna in mezzo
        dict(fiumi=0, ostacoli=3, laghi=0, ponti=0, ponte=0),
        dict(fiumi=1, ostacoli=1, laghi=0, ponti=2, ponte=130),        # il primo fiume, con due ponti larghi
        dict(fiumi=1, ostacoli=3, laghi=0, ponti=1, ponte=115),
        dict(fiumi=1, ostacoli=3, laghi=1, ponti=1, ponte=100),
        dict(fiumi=2, ostacoli=3, laghi=0, ponti=1, ponte=90),
    ]
    if livello < len(tabella):
        return tabella[livello]
    oltre = livello - len(tabella) + 1
    return dict(fiumi=2, ostacoli=min(3 + oltre, 7), laghi=1 if oltre % 2 else 0, ponti=1,
                ponte=max(58, 90 - 8 * oltre))


def zona() -> pygame.Rect:
    """Dove sta il prato da giocare (sotto la barra con la casetta)."""
    return pygame.Rect(c.z(24), c.z(128), c.LARGO - c.z(48), c.ALTO - c.z(146))


def misura_sprite(risorse, nome: str, grandezza: int) -> tuple[int, int]:
    larghezza, altezza = risorse.griglia(nome)
    return larghezza * grandezza, altezza * grandezza


GRANDEZZA_OSTACOLI = 4          # pixel dei disegni (e del prato), a 1280 x 800
DISEGNI = {"montagna": ("montagna", "montagne"), "albero": ("albero", "albero", "pino", "bosco")}
"""I disegni di ogni tipo di ostacolo (in grafica/gioca, da grafica/pixellino.py)."""


def forma_lago(rett: pygame.Rect, caso: random.Random) -> list[tuple[float, float]]:
    """Il contorno di un laghetto: un ovale bitorzoluto che sta dentro 'rett'."""
    a, b = caso.uniform(0, 2 * math.pi), caso.uniform(0, 2 * math.pi)
    punti = []
    for k in range(40):
        t = 2 * math.pi * k / 40
        r = (1 + 0.10 * math.sin(2 * t + a) + 0.07 * math.sin(3 * t + b)) / 1.17
        punti.append((rett.centerx + rett.width / 2 * r * math.cos(t), rett.centery + rett.height / 2 * r * math.sin(t)))
    return punti


def carta_ostacoli(prato: Prato, risorse) -> pygame.Surface:
    """Una carta grande come lo schermo dove ogni ostacolo è colorato (il rosso dice il tipo, vedi TIPI) e il
    resto è trasparente. Da questa vengono la maschera dei tocchi e il nome di quello che si è toccato."""
    carta = pygame.Surface((c.LARGO, c.ALTO), pygame.SRCALPHA)
    codice = {v: k for k, v in TIPI.items()}
    for fiume in prato.fiumi:
        pygame.draw.polygon(carta, (codice["acqua"], 0, 0, 255), fiume.rive(c.ALTO))
        for y, altezza in fiume.ponti:
            carta.fill((0, 0, 0, 0), fiume.rett_ponte(y, altezza))
    if prato.recinto:                     # la staccionata, tranne il varco (il cancello lo controlla la scena)
        carta.fill((codice["staccionata"], 0, 0, 255), prato.recinto.rett())
        carta.fill((0, 0, 0, 0), prato.recinto.cancello)
    for ostacolo in prato.ostacoli:
        colore = (codice[ostacolo.tipo], 0, 0, 255)
        if ostacolo.tipo == "lago":
            if ostacolo.forma:
                pygame.draw.polygon(carta, colore, ostacolo.forma)
            else:
                pygame.draw.ellipse(carta, colore, ostacolo.rett)
        else:
            sprite = ostacolo.sprite(risorse)
            sagoma = pygame.mask.from_surface(sprite).to_surface(setcolor=colore, unsetcolor=(0, 0, 0, 0))
            carta.blit(sagoma, ostacolo.rett.topleft)
    return carta


def cerchio(raggio: int) -> pygame.mask.Mask:
    superficie = pygame.Surface((2 * raggio + 1, 2 * raggio + 1), pygame.SRCALPHA)
    pygame.draw.circle(superficie, (255, 255, 255, 255), (raggio, raggio), raggio)
    return pygame.mask.from_surface(superficie)


def cerca_strada(maschera: pygame.mask.Mask, partenza, arrivo, raggio: int) -> list[tuple[int, int]]:
    """Una strada dalla partenza all'arrivo dove un cerchio di 'raggio' non tocca niente (griglia di CELLA),
    o [] se non c'è."""
    passo = max(4, c.z(CELLA))
    pennello = cerchio(raggio)
    colonne, righe = c.LARGO // passo, c.ALTO // passo
    alto = zona().top // passo

    def libera(cx: int, cy: int) -> bool:
        x, y = cx * passo + passo // 2, cy * passo + passo // 2
        if not (raggio <= x < c.LARGO - raggio and raggio <= y < c.ALTO - raggio):
            return False
        return maschera.overlap(pennello, (x - raggio, y - raggio)) is None

    inizio = (partenza[0] // passo, partenza[1] // passo)
    fine = (arrivo[0] // passo, arrivo[1] // passo)
    da, coda = {inizio: None}, deque([inizio])
    while coda:
        cella = coda.popleft()
        if abs(cella[0] - fine[0]) + abs(cella[1] - fine[1]) <= 1:
            strada = [cella]
            while da[strada[-1]] is not None:
                strada.append(da[strada[-1]])
            return [(x * passo + passo // 2, y * passo + passo // 2) for x, y in reversed(strada)]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            vicina = (cella[0] + dx, cella[1] + dy)
            if vicina not in da and 0 <= vicina[0] < colonne and alto <= vicina[1] < righe and libera(*vicina):
                da[vicina] = cella
                coda.append(vicina)
    return []


def genera(livello: int, caso: random.Random, risorse) -> Prato:
    """Un prato nuovo per il livello, sempre con una strada (se non c'è, si rifà)."""
    d = difficolta(livello)
    z = zona()
    raggio = c.z(RAGGIO_TOCCO) + c.z(6)
    for _tentativo in range(80):
        partenza = (c.z(110), caso.randint(z.top + c.z(140), z.bottom - c.z(40)))
        arrivo = (c.LARGO - c.z(110), caso.randint(z.top + c.z(80), z.bottom - c.z(70)))
        liberi = [pygame.Rect(0, 0, c.z(240), c.z(240)), pygame.Rect(0, 0, c.z(220), c.z(220))]
        liberi[0].midbottom = (partenza[0], partenza[1] + c.z(60))
        liberi[1].center = arrivo
        liberi.append(pygame.Rect(0, 0, c.z(150), c.z(200)))       # dove si ferma Pixellino, accanto all'amica
        liberi[2].midright = (arrivo[0] - c.z(40), arrivo[1] + c.z(20))
        fiumi: list[Fiume] = []
        spazio = (partenza[0] + c.z(230), arrivo[0] - c.z(230))
        p = c.pixel(GRANDEZZA_OSTACOLI)
        recinto = None
        if d["chiave"]:                              # la staccionata, fra Pixellino e l'arrivo
            x = caso.randint(arrivo[0] - c.z(330), arrivo[0] - c.z(260))
            alto = c.z(LARGO_CANCELLO)
            y = caso.randint(z.top + alto // 2 + c.z(30), z.bottom - alto // 2 - c.z(30))
            cancello = pygame.Rect(0, 0, 6 * p, alto - alto % p)
            cancello.center = (x - x % p, y)
            cancello.y -= cancello.y % p
            recinto = Recinto(x - x % p, cancello)
            spazio = (spazio[0], recinto.x - c.z(200))
        if d["fiumi"]:
            parti = d["fiumi"]
            larghezza = (spazio[1] - spazio[0]) / parti
            for i in range(parti):
                x0 = spazio[0] + larghezza * (i + 0.5) + caso.uniform(-0.15, 0.15) * larghezza
                fiume = Fiume(x0, caso.uniform(c.z(18), c.z(45)), caso.uniform(0.006, 0.012) / max(c.SCALA, 0.1),
                              caso.uniform(0, 2 * math.pi), caso.uniform(c.z(70), c.z(95)))
                altezza = c.z(d["ponte"])
                ys: list[int] = []
                for _ in range(200):
                    if len(ys) == d["ponti"]:
                        break
                    y = caso.randint(z.top + altezza // 2 + c.z(20), z.bottom - altezza // 2 - c.z(20))
                    if all(abs(y - altro) > altezza + c.z(150) for altro in ys):
                        ys.append(y)
                fiume.ponti = [(y, altezza) for y in ys]
                fiumi.append(fiume)
        # dove non si mettono gli ostacoli: intorno a Pixellino e all'arrivo, sui fiumi e davanti ai ponti
        vietati = list(liberi)
        for fiume in fiumi:
            for y in range(z.top - c.z(40), z.bottom + c.z(40), c.z(40)):
                riquadro = pygame.Rect(0, 0, round(fiume.largo + c.z(50)), c.z(48))
                riquadro.center = (round(fiume.x(y)), y)
                vietati.append(riquadro)
            for y, altezza in fiume.ponti:
                vietati.append(fiume.rett_ponte(y, altezza).inflate(c.z(220), c.z(50)))
        chiave = None
        if recinto:
            vietati += [recinto.rett().inflate(c.z(70), 0), recinto.cancello.inflate(c.z(230), c.z(40))]
            # la chiave dall'altra parte del prato rispetto al cancello, così bisogna fare il giro
            sopra = recinto.cancello.centery > z.centery
            for _ in range(200):
                punto = (caso.randint(partenza[0] + c.z(220), recinto.x - c.z(130)),
                         caso.randint(z.top + c.z(50), z.centery - c.z(40)) if sopra else
                         caso.randint(z.centery + c.z(40), z.bottom - c.z(50)))
                riquadro = pygame.Rect(0, 0, c.z(110), c.z(90))
                riquadro.center = punto
                if math.dist(punto, partenza) > c.z(260) and riquadro.collidelist(vietati) == -1:
                    chiave = punto
                    vietati.append(riquadro.inflate(c.z(20), c.z(20)))
                    break
            if chiave is None:
                continue
        fiori: list[tuple[int, int]] = []
        for _ in range(d["fiori"]):
            for _ in range(200):
                punto = (caso.randint(partenza[0] + c.z(220), arrivo[0] - c.z(170)),
                         caso.randint(z.top + c.z(50), z.bottom - c.z(50)))
                riquadro = pygame.Rect(0, 0, c.z(90), c.z(90))
                riquadro.center = punto
                if riquadro.collidelist(vietati) == -1 and all(math.dist(punto, f) > c.z(240) for f in fiori):
                    fiori.append(punto)
                    vietati.append(riquadro.inflate(c.z(20), c.z(20)))
                    break
        if len(fiori) < d["fiori"]:
            continue
        ostacoli: list[Ostacolo] = []
        tipi = ["lago"] * d["laghi"] + [caso.choice(["montagna", "albero"]) for _ in range(d["ostacoli"])]
        if livello == 0:
            tipi = ["montagna"]                      # la prima volta: una montagna grande proprio in mezzo
        for i, tipo in enumerate(tipi):
            disegno = ""
            if tipo == "lago":
                misura = (caso.randint(c.z(150), c.z(230)), caso.randint(c.z(90), c.z(140)))
            else:
                # la prima montagna è quella grande, con due cime
                disegno = "montagne" if livello == 0 else caso.choice(DISEGNI[tipo])
                misura = misura_sprite(risorse, disegno, p)
            for _ in range(200):
                rett = pygame.Rect((0, 0), misura)
                if livello == 0 and i == 0:
                    # la prima montagna sta proprio fra Pixellino e l'arrivo: bisogna girarle intorno
                    rett.center = ((partenza[0] + arrivo[0]) // 2, (partenza[1] + arrivo[1]) // 2 - c.z(20))
                else:
                    rett.topleft = (caso.randint(z.left, z.right - misura[0]), caso.randint(z.top, z.bottom - misura[1]))
                rett.topleft = (rett.x - rett.x % p, rett.y - rett.y % p)     # sulla griglia dei pixel del prato
                if rett.collidelist(vietati) == -1 and rett.inflate(c.z(30), c.z(30)).collidelist(
                        [o.rett for o in ostacoli]) == -1 and z.contains(rett):
                    ostacolo = Ostacolo(tipo, rett, disegno)
                    if tipo == "lago":
                        ostacolo.forma = forma_lago(rett, caso)
                        ostacolo.papera = caso.random() < 0.6
                    ostacoli.append(ostacolo)
                    break
        if len(ostacoli) < len(tipi) or any(len(f.ponti) < d["ponti"] for f in fiumi):
            continue
        prato = Prato(partenza, arrivo, fiumi, ostacoli, [], recinto, chiave, fiori, d["levatoio"],
                      nuotano=d["nuotano"])
        prato.strada = strada_a_pezzi(prato, pygame.mask.from_surface(carta_ostacoli(prato, risorse)), raggio)
        if not prato.strada:
            continue
        for k in range(d["nuvole"]):                 # le nuvole attraversano la strada, in punti diversi
            x = prato.strada[len(prato.strada) * (k + 1) // (d["nuvole"] + 1)][0]
            x = min(max(x, partenza[0] + c.z(260)), arrivo[0] - c.z(260))
            prato.nuvole.append(Nuvola(x, caso.uniform(0, 2 * math.pi), caso.uniform(7.0, 9.0)))
        return prato
    raise RuntimeError("Arcobaleno: nessun prato con una strada")      # non succede: i test lo provano


def strada_a_pezzi(prato: Prato, maschera: pygame.mask.Mask, raggio: int) -> list[tuple[int, int]]:
    """Una strada che tocca prima la chiave (con il cancello ancora chiuso), poi i fiori (il più vicino ogni
    volta) e infine l'arrivo; [] se un pezzo non c'è."""
    da = (prato.partenza[0] + c.z(40), prato.partenza[1] - c.z(30))      # dove comincia l'arcobaleno
    strada: list[tuple[int, int]] = []
    if prato.chiave:
        chiusa = maschera.copy()
        chiusa.draw(pygame.mask.Mask(prato.recinto.cancello.size, fill=True), prato.recinto.cancello.topleft)
        pezzo = cerca_strada(chiusa, da, prato.chiave, raggio)
        if not pezzo:
            return []
        strada, da = pezzo, prato.chiave
    rimasti = list(prato.fiori)
    while rimasti:
        fiore = min(rimasti, key=lambda f: math.dist(da, f))
        rimasti.remove(fiore)
        pezzo = cerca_strada(maschera, da, fiore, raggio)
        if not pezzo:
            return []
        strada, da = strada + pezzo, fiore
    pezzo = cerca_strada(maschera, da, prato.arrivo, raggio)
    return strada + pezzo if pezzo else []


def lunghezza(punti: list) -> float:
    return sum(math.dist(a, b) for a, b in zip(punti, punti[1:]))


PAPERA = [
    "...KKK...",
    "..KYYYK..",
    "..KYKYOO.",
    "K.KYYYK..",
    "KYKKYYK..",
    "KYYYYYYK.",
    ".KYYWYYK.",
    "..KKKKK..",
]
"""La paperella dei laghetti, a pixel del prato."""
COLORI_PAPERA = {"K": c.SCURO, "Y": (255, 209, 102), "O": (247, 140, 107), "W": (255, 236, 170)}


def con_amica(livello: int) -> bool:
    """In questo livello l'arrivo è l'amica di Pixellino (livello 5, 10, 15... per la bambina)."""
    return (livello + 1) % OGNI_AMICA == 0


def verso(dx: float, dy: float) -> str:
    """Da che parte cammina Pixellino: destra, sinistra, su (di schiena), giu (di faccia)."""
    if abs(dx) >= abs(dy) * 0.9:
        return "destra" if dx >= 0 else "sinistra"
    return "su" if dy < 0 else "giu"


def liscia(punti: list, volte: int = 2) -> list:
    """La linea più morbida (Chaikin), per disegnare l'arcobaleno senza spigoli."""
    for _ in range(volte):
        if len(punti) < 3:
            return punti
        nuovi = [punti[0]]
        for (x0, y0), (x1, y1) in zip(punti, punti[1:]):
            nuovi += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        nuovi.append(punti[-1])
        punti = nuovi
    return punti


def parallela(punti: list, distanza: float) -> list:
    """La linea spostata di lato di 'distanza' (le strisce dell'arcobaleno)."""
    risultato = []
    for i, (x, y) in enumerate(punti):
        ax, ay = punti[max(0, i - 2)]
        bx, by = punti[min(len(punti) - 1, i + 2)]
        dx, dy = bx - ax, by - ay
        lungo = math.hypot(dx, dy) or 1.0
        risultato.append((x - dy / lungo * distanza, y + dx / lungo * distanza))
    return risultato


FRASI_DEL_LIVELLO = {10: "arcobaleno-chiave", 13: "arcobaleno-fiori", 15: "arcobaleno-nuvole",
                     16: "arcobaleno-levatoio-nuovo"}
"""Quello che dice Pixellino al primo prato con una cosa nuova (livello contato da 0)."""
NUMERI = {1: "un", 2: "due", 3: "tre"}


class Arcobaleno(c.Scena):
    MUSICA = musica_giochi.PIENA
    GIOCO = "arcobaleno"    # la targhetta del livello apre la scelta del livello

    def __init__(self, *argomenti, caso: random.Random | None = None, impostazioni: Path = FILE_IMPOSTAZIONI,
                 sfida: bool = False, livello: int | None = None):
        super().__init__(*argomenti)
        self.caso = caso or random.Random()
        self.file_impostazioni = impostazioni
        self.senza_premere = leggi_senza_premere(impostazioni)
        self.sfida = c.Sfida(self, "arcobaleno") if sfida else None
        if self.sfida:
            self.livello = LIVELLO_SFIDA
        else:
            self.livello = (livello or self.progressi.da_dove_ripartire("arcobaleno")) - 1    # riparte da dove era arrivata
        self.prati_fatti = 0                   # i prati finiti nel livello (ne servono PRATI_PER_LIVELLO)
        self.tempo = 0.0
        self.ultimo_suggerimento = -10.0
        self.nuovo_livello(annuncia=False)
        if self.sfida:
            self.voce.dici(self.frasi.testo("sfida-inizio") + " " + self.frasi.testo("arcobaleno-sfida"))
        else:            # ripartendo proprio dal livello di una cosa nuova, Pixellino la spiega subito
            novita = FRASI_DEL_LIVELLO.get(self.livello)
            self.voce.dici(" ".join(self.frasi.testo(f) for f in (self.frase("arcobaleno-inizio"), novita) if f))

    # --- il prato --------------------------------------------------------------------------------------
    def nuovo_livello(self, annuncia: bool = True) -> None:
        self.prato = genera(self.livello, self.caso, self.risorse)
        self.amica = con_amica(self.livello) and not self.sfida     # nella sfida sempre la colonnina
        self.carta = carta_ostacoli(self.prato, self.risorse)
        self.maschera = pygame.mask.from_surface(self.carta)
        self.pennello = cerchio(c.z(RAGGIO_TOCCO))
        self.punti: list[tuple[int, int]] = []
        self.disegnando = False
        self.stato = "disegna"        # disegna, rotto, cammina, festa
        self.attesa = 0.0
        self.rotture = 0
        self.aiuto = 0.0
        self.detto_continua = False
        self.rotto_in: tuple[int, int] | None = None
        self.stelle: list[list[float]] = []
        self.cuori: list[list[float]] = []      # x, y, vita, dondolio
        self.pixellino = (float(self.prato.partenza[0]), float(self.prato.partenza[1]))
        self.direzione = "giu"
        self.camminato = 0.0
        self._sfondo: pygame.Surface | None = None
        self._ombra: pygame.Surface | None = None
        self._arcobaleno: tuple[int, pygame.Surface] | None = None
        self._toppa: tuple[pygame.Surface, tuple[int, int]] | None = None    # l'acqua sotto il ponte levatoio
        self._papera: tuple[pygame.Surface, pygame.Surface] | None = None
        self._ombra_nuvola: pygame.Surface | None = None
        self.chiave_presa = False
        self.fiori_toccati: set[int] = set()
        self.tempo_ponte = 0.0
        self.rifare = False                    # sfida: finiti i cuori, dopo la rottura un prato nuovo
        self.colore_massimo = lunghezza(self.prato.strada) * COLORE_IN_PIU + c.z(200)
        if annuncia:
            primo_fiume = difficolta(self.livello)["fiumi"] and not difficolta(max(0, self.livello - 1))["fiumi"]
            frase = FRASI_DEL_LIVELLO.get(self.livello) if not self.sfida else None
            frase = frase or ("arcobaleno-amica" if self.amica else "arcobaleno-ponte" if primo_fiume
                              else "arcobaleno-nuovo")
            self.voce.dici(self.frasi.testo(frase))

    def centro_pixellino(self) -> tuple[float, float]:
        larghezza, altezza = misura_sprite(self.risorse, "pixellino-normale", c.pixel(3))
        return self.pixellino[0], self.pixellino[1] - altezza / 2

    def inizio_arcobaleno(self) -> tuple[int, int]:
        """Dove comincia l'arcobaleno: davanti ai piedi di Pixellino."""
        return self.prato.partenza[0] + c.z(40), self.prato.partenza[1] - c.z(30)

    def da_capo(self) -> None:
        """Un arcobaleno nuovo da Pixellino: la chiave torna al suo posto e i fiori sono da toccare di nuovo."""
        self.punti = [self.inizio_arcobaleno()]
        self._arcobaleno = None
        self.chiave_presa = False
        self.fiori_toccati = set()

    # --- quello che si muove: il cancello, il ponte levatoio, le nuvole ---------------------------------
    def ponte_alzato(self) -> bool:
        return self.prato.levatoio and self.tempo_ponte % (PONTE_GIU_S + PONTE_SU_S) >= PONTE_GIU_S

    def ponte_tenuto(self) -> bool:
        """L'arcobaleno che passa sul ponte levatoio lo tiene giù (e così anche Pixellino che ci cammina)."""
        levatoio = self.prato.ponte_levatoio()
        if levatoio is None or self.ponte_alzato():
            return False
        return self.stato in ("cammina", "festa") or any(levatoio[1].clipline(a, b)
                                                          for a, b in zip(self.punti, self.punti[1:]))

    def misura_nuvola(self) -> tuple[int, int]:
        return misura_sprite(self.risorse, "nuvola", c.pixel(GRANDEZZA_NUVOLA))

    def sotto_una_nuvola(self, punto) -> bool:
        larghezza, altezza = self.misura_nuvola()
        rx, ry = larghezza * 0.5, altezza * 0.45
        for nuvola in self.prato.nuvole:
            cx, cy = nuvola.centro(self.tempo)
            if ((punto[0] - cx) / rx) ** 2 + ((punto[1] - cy) / ry) ** 2 <= 1:
                return True
        return False

    def ostacolo_mobile(self, punto) -> str | None:
        """Che cosa di quello che si muove tocca l'arcobaleno in 'punto' (None se niente)."""
        x, y = punto
        r = c.z(RAGGIO_TOCCO)
        recinto = self.prato.recinto
        if recinto and not self.chiave_presa and recinto.cancello.inflate(2 * r, 2 * r).collidepoint(x, y):
            return "cancello"
        if self.ponte_alzato():
            fiume, ponte = self.prato.ponte_levatoio()
            if ponte.collidepoint(x, y) and abs(x - fiume.x(y)) <= fiume.largo / 2 + r:
                return "levatoio"
        if self.sotto_una_nuvola(punto):
            return "nuvola"
        return None

    def fiori_mancanti(self) -> int:
        return len(self.prato.fiori) - len(self.fiori_toccati)

    def colore_rimasto(self) -> float:
        """Sfida: quanto colore resta (da 0 a 1)."""
        return max(0.0, 1 - lunghezza(self.punti) / self.colore_massimo)

    # --- il disegno con il mouse ------------------------------------------------------------------------
    def frase(self, id_frase: str) -> str:
        """Le frasi che spiegano come si disegna hanno la versione "senza tenere premuto" (id-facile)."""
        return id_frase + "-facile" if self.senza_premere else id_frase

    def rett_spunta(self) -> pygame.Rect:
        """La spunta "Senza tenere premuto" con la sua scritta (si clicca tutta), sotto la frase in alto."""
        larghezza = c.z(34) + c.z(12) + self.risorse.carattere(20).size("Senza tenere premuto")[0]
        rett = pygame.Rect(0, 0, larghezza, c.z(34))
        rett.center = (c.LARGO // 2, c.z(106))
        return rett

    def cambia_spunta(self) -> None:
        self.senza_premere = not self.senza_premere
        self.disegnando = False
        scrivi_senza_premere(self.file_impostazioni, self.senza_premere)
        self.voce.dici(self.frasi.testo("arcobaleno-facile-si" if self.senza_premere else "arcobaleno-facile-no"))

    def guida_da_ripetere(self) -> str:
        """La barra spaziatrice: come si disegna l'arcobaleno, e la cosa nuova del livello se c'è."""
        if self.sfida:
            return self.frasi.testo("arcobaleno-sfida")
        nuova = FRASI_DEL_LIVELLO.get(self.livello)
        return " ".join(self.frasi.testo(f) for f in (self.frase("arcobaleno-inizio"), nuova) if f)

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if self.fine:
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 and self.rett_spunta().collidepoint(evento.pos):
            self.cambia_spunta()
            return
        if self.stato != "disegna":
            return
        if self.senza_premere:
            self.gestisci_senza_premere(evento)
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if math.dist(evento.pos, self.centro_pixellino()) <= c.z(VICINO_A_PIXELLINO):
                self.da_capo()
                self.disegnando = True
                self.aggiungi(evento.pos)
            elif len(self.punti) > 1 and math.dist(evento.pos, self.punti[-1]) <= c.z(VICINO_ALLA_PUNTA):
                self.disegnando = True
                self.aggiungi(evento.pos)
            elif not c.TastoCasa.rett().collidepoint(evento.pos):
                self.suggerisci("arcobaleno-continua" if len(self.punti) > 1 else "arcobaleno-da-me")
        elif evento.type == pygame.MOUSEMOTION and self.disegnando:
            self.aggiungi(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1 and self.disegnando:
            self.disegnando = False
            if len(self.punti) > 1 and not self.detto_continua:
                self.detto_continua = True
                self.voce.dici(self.frasi.testo("arcobaleno-continua"))

    def gestisci_senza_premere(self, evento: pygame.event.Event) -> None:
        """Il modo più facile: un clic su Pixellino (o sulla punta) e l'arcobaleno segue il mouse; un altro clic
        lo ferma."""
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.disegnando:
                self.disegnando = False
                if len(self.punti) > 1 and not self.detto_continua:
                    self.detto_continua = True
                    self.voce.dici(self.frasi.testo("arcobaleno-continua-facile"))
            elif math.dist(evento.pos, self.centro_pixellino()) <= c.z(VICINO_A_PIXELLINO):
                self.da_capo()
                self.disegnando = True
                self.aggiungi(evento.pos)
            elif len(self.punti) > 1 and math.dist(evento.pos, self.punti[-1]) <= c.z(VICINO_ALLA_PUNTA):
                self.disegnando = True
                self.aggiungi(evento.pos)
            elif not c.TastoCasa.rett().collidepoint(evento.pos):
                self.suggerisci("arcobaleno-continua-facile" if len(self.punti) > 1 else "arcobaleno-da-me-facile")
        elif evento.type == pygame.MOUSEMOTION and self.disegnando:
            self.aggiungi(evento.pos)

    def suggerisci(self, id_frase: str, **valori: str) -> None:
        """Un aiuto a voce, non più di uno ogni tre secondi (i clic a vuoto non lo ripetono di continuo)."""
        if self.tempo - self.ultimo_suggerimento >= 3.0:
            self.ultimo_suggerimento = self.tempo
            self.voce.dici(self.frasi.testo(id_frase, **valori))

    def aggiungi(self, posizione) -> None:
        """Allunga l'arcobaleno fino a 'posizione', controllando tutto il tratto (anche se il mouse corre)."""
        x = min(max(int(posizione[0]), 0), c.LARGO - 1)
        y = min(max(int(posizione[1]), 0), c.ALTO - 1)
        ultimo = self.punti[-1]
        lungo = math.dist(ultimo, (x, y))
        if lungo < c.z(PASSO):
            return
        raggio = c.z(RAGGIO_TOCCO)
        passi = max(1, math.ceil(lungo / max(1, raggio / 2)))
        usato = lunghezza(self.punti)
        for i in range(1, passi + 1):
            px = round(ultimo[0] + (x - ultimo[0]) * i / passi)
            py = round(ultimo[1] + (y - ultimo[1]) * i / passi)
            tocco = self.maschera.overlap(self.pennello, (px - raggio, py - raggio))
            if tocco is not None:
                self.rompi((px, py), tocco)
                return
            mobile = self.ostacolo_mobile((px, py))
            if mobile:
                self.rompi((px, py), tipo=mobile)
                return
            if self.sfida and usato + math.dist(ultimo, (px, py)) > self.colore_massimo:
                self.rompi((px, py), tipo="colore")
                return
            self.tocca((px, py))
            if math.dist((px, py), self.prato.arrivo) <= c.z(ARRIVO):
                if self.fiori_mancanti() == 0:
                    self.punti.append((px, py))
                    self.arrivato()
                    return
                mancano = self.fiori_mancanti()
                self.suggerisci("arcobaleno-fiore-manca" if mancano == 1 else "arcobaleno-fiori-mancano",
                                quanti=NUMERI.get(mancano, str(mancano)))
        self.punti.append((x, y))

    def tocca(self, punto: tuple[int, int]) -> None:
        """L'arcobaleno passa dalla chiave (si apre il cancello) o da un fiore."""
        vicino = c.z(PRENDI)
        if self.prato.chiave and not self.chiave_presa and math.dist(punto, self.prato.chiave) <= vicino:
            self.chiave_presa = True
            self.voce.dici(self.frasi.testo("arcobaleno-chiave-presa"))
            self.scintille(self.prato.chiave, 12)
        for i, fiore in enumerate(self.prato.fiori):
            if i not in self.fiori_toccati and math.dist(punto, fiore) <= vicino:
                self.fiori_toccati.add(i)
                self.scintille(fiore, 8)
                if self.fiori_mancanti() == 0:
                    self.voce.dici(self.frasi.testo("arcobaleno-fiori-tutti"))

    def scintille(self, dove, quante: int) -> None:
        for _ in range(quante):
            self.stelle.append([dove[0], dove[1], c.z(self.caso.uniform(-200, 200)), c.z(self.caso.uniform(-300, -80)),
                                0.8])

    def rompi(self, dove: tuple[int, int], tocco: tuple[int, int] | None = None, tipo: str | None = None) -> None:
        """L'arcobaleno si è rotto: per 'tocco' nella carta degli ostacoli, o per 'tipo' (quello che si muove,
        o il colore finito nella sfida)."""
        if tipo is None:
            tipo = TIPI.get(self.carta.get_at(tocco)[0], "montagna")
        self.stato, self.attesa, self.disegnando, self.rotto_in = "rotto", ROTTO_S, False, dove
        self.rotture += 1
        testo = self.frasi.testo(f"arcobaleno-{tipo}")
        if self.sfida:                          # nella sfida costa un cuore, e niente stelline d'aiuto
            if self.sfida.perdi():
                testo += " " + self.sfida.frase_persa()
                self.sfida.ricomincia()
                self.rifare = True
            else:
                testo += " " + self.frasi.testo("sfida-cuore")
        else:
            testo += " " + self.frasi.testo("arcobaleno-rotto")
            if self.rotture >= ROTTURE_PER_PIU_FACILE and self.livello > 0:
                self.livello -= 1                    # tanta fatica: il prato del livello prima, poi si risale
                self.prati_fatti = PRATI_PER_LIVELLO - 1     # basta quel prato per tornare su
                self.rifare = True
                testo += " " + self.frasi.testo("piu-facile")
            elif self.rotture >= ROTTURE_PER_AIUTO:
                self.aiuto = AIUTO_S
                testo += " " + self.frasi.testo("arcobaleno-aiuto")
        self.voce.dici(testo)
        for _ in range(10):
            self.stelle.append([dove[0], dove[1], c.z(self.caso.uniform(-220, 220)), c.z(self.caso.uniform(-300, -60)),
                                0.9])

    def fine_cammino(self) -> tuple[int, int]:
        """Dove si ferma Pixellino (i piedi): a sinistra dell'arrivo, accanto all'amica o alla colonnina."""
        x, y = self.prato.arrivo
        return (x - c.z(100), y + c.z(45)) if self.amica else (x - c.z(118), y + c.z(46))

    def arrivato(self) -> None:
        """L'arcobaleno è arrivato: Pixellino ci cammina sopra."""
        self.disegnando, self.stato, self.aiuto = False, "cammina", 0.0
        self.cammino = [self.prato.partenza] + self.punti + [self.fine_cammino()]
        self.distanze = [0.0]
        for a, b in zip(self.cammino, self.cammino[1:]):
            self.distanze.append(self.distanze[-1] + math.dist(a, b))
        self.camminato = 0.0
        self.voce.dici(self.frasi.testo("arcobaleno-fatto"))

    def punto_del_cammino(self, distanza: float) -> tuple[float, float]:
        distanza = min(max(distanza, 0.0), self.distanze[-1])
        i = max(0, min(len(self.distanze) - 2, next((k for k, d in enumerate(self.distanze) if d >= distanza), 1) - 1))
        tratto = self.distanze[i + 1] - self.distanze[i] or 1.0
        f = (distanza - self.distanze[i]) / tratto
        (x0, y0), (x1, y1) = self.cammino[i], self.cammino[i + 1]
        return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f

    # --- il tempo -----------------------------------------------------------------------------------
    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        self.aiuto = max(0.0, self.aiuto - secondi)
        for stella in self.stelle:
            stella[0] += stella[2] * secondi
            stella[1] += stella[3] * secondi
            stella[3] += c.z(700) * secondi
            stella[4] -= secondi
        self.stelle = [s for s in self.stelle if s[4] > 0]
        for cuore in self.cuori:
            cuore[1] -= c.z(110) * secondi
            cuore[2] -= secondi
        self.cuori = [cuore for cuore in self.cuori if cuore[2] > 0]
        if self.prato.levatoio and not self.ponte_tenuto():
            self.tempo_ponte += secondi
        if self.stato == "disegna" and len(self.punti) > 1 and self.sotto_una_nuvola(self.punti[-1]):
            self.rompi(self.punti[-1], tipo="nuvola")       # la nuvola è passata sulla punta
        if self.stato == "rotto":
            self.attesa -= secondi
            if self.attesa <= 0 and self.rifare:
                self.nuovo_livello(annuncia=False)
            elif self.attesa <= 0:
                self.stato, self.punti, self._arcobaleno, self.rotto_in = "disegna", [], None, None
                self.chiave_presa, self.fiori_toccati = False, set()
        elif self.stato == "cammina":
            self.camminato += c.z(VELOCITA) * secondi
            prima = self.pixellino
            self.pixellino = self.punto_del_cammino(self.camminato)
            # la direzione guarda un po' avanti, così non cambia a ogni piccola curva
            avanti = self.punto_del_cammino(self.camminato + c.z(26))
            dx, dy = avanti[0] - prima[0], avanti[1] - prima[1]
            if math.hypot(dx, dy) > c.z(2):
                self.direzione = verso(dx, dy)
            if self.camminato >= self.distanze[-1]:
                self.stato, self.attesa = "festa", FESTA_AMICA_S if self.amica else FESTA_S
                frase = "arcobaleno-amica-arrivato" if self.amica else "arcobaleno-arrivato"
                if self.sfida:
                    stelline = self.sfida.punto()
                else:
                    self.prati_fatti += 1
                    stelline = "" if self.prati_fatti < PRATI_PER_LIVELLO else self.premia(
                        "arcobaleno", self.progressi.livello_completato("arcobaleno", self.livello + 1))
                self.voce.dici(" ".join(t for t in (self.frasi.testo("brava"), self.frasi.testo(frase), stelline) if t))
                x, y = self.prato.arrivo
                for _ in range(0 if self.amica else 14):        # con l'amica, invece, i cuoricini
                    self.stelle.append([x, y, c.z(self.caso.uniform(-300, 300)), c.z(self.caso.uniform(-480, -160)), 1.3])
        elif self.stato == "festa":
            self.attesa = self.scorri(self.attesa, secondi)      # il prato nuovo aspetta che Pixellino finisca
            if self.amica and int((self.attesa + secondi) / 0.14) != int(self.attesa / 0.14):   # un cuoricino
                x = (self.fine_cammino()[0] + self.prato.arrivo[0]) / 2 + c.z(self.caso.uniform(-70, 70))
                self.cuori.append([x, self.prato.arrivo[1] - c.z(62), 1.6, self.caso.uniform(0, 6.3)])
            if self.attesa <= 0:
                if self.sfida:                  # nella sfida, un altro prato dello stesso livello
                    self.nuovo_livello()
                elif self.prati_fatti >= PRATI_PER_LIVELLO:
                    self.livello += 1
                    self.prati_fatti = 0
                    self.nuovo_livello()
                else:                           # il secondo prato dello stesso livello
                    self.nuovo_livello(annuncia=False)

    # --- il disegno -----------------------------------------------------------------------------------
    def sfondo(self) -> pygame.Surface:
        """Il prato con fiumi, ponti, laghetti, montagne e alberi (preparato una volta per livello). Il prato è
        disegnato a pixel grandi come quelli degli ostacoli (su un'immagine piccola, poi ingrandita), così tutto
        ha lo stesso stile di Pixellino."""
        if self._sfondo is None:
            p = c.pixel(GRANDEZZA_OSTACOLI)
            piccolo = pygame.Surface((-(-c.LARGO // p), -(-c.ALTO // p)))
            caso = random.Random(self.livello * 31 + 7)
            self._prato(piccolo, caso)
            for fiume in self.prato.fiumi:
                self._fiume(piccolo, fiume, caso)
            levatoio = self.prato.ponte_levatoio()
            if levatoio:          # il ponte levatoio dopo, tenendo da parte l'acqua che c'è sotto (per quando è su)
                r = self._rett_piccolo(levatoio[1]).inflate(0, 2)     # con i paletti sopra e l'ombra sotto
                toppa = piccolo.subsurface(r).copy()
                self._toppa = (pygame.transform.scale(toppa, (r.width * p, r.height * p)), (r.left * p, r.top * p))
                self._ponte(piccolo, levatoio[1])
            if self.prato.recinto:
                self._staccionata(piccolo)
            for ostacolo in self.prato.ostacoli:
                if ostacolo.tipo == "lago":
                    self._lago(piccolo, ostacolo, caso)
                else:                                   # l'ombra, un po' a destra (il sole è a sinistra)
                    w, h = ostacolo.rett.size
                    ombra = pygame.Rect(0, 0, round(w * 0.95 / p), max(3, round(h * 0.2 / p)))
                    ombra.center = (round((ostacolo.rett.centerx + w * 0.08) / p), round((ostacolo.rett.bottom - h * 0.03) / p))
                    pygame.draw.ellipse(piccolo, OMBRA, ombra)
            if not self.amica:                          # l'ombra della colonnina
                presa = misura_sprite(self.risorse, "presa", p)
                ombra = pygame.Rect(0, 0, round(presa[0] * 1.3 / p), max(3, round(presa[1] * 0.18 / p)))
                ombra.center = (round((self.prato.arrivo[0] + c.z(8)) / p), round((self.prato.arrivo[1] + presa[1] * 0.46) / p))
                pygame.draw.ellipse(piccolo, OMBRA, ombra)
            schermo = pygame.transform.scale(piccolo, (piccolo.get_width() * p, piccolo.get_height() * p))
            for ostacolo in sorted(self.prato.ostacoli, key=lambda o: o.rett.bottom):   # prima quelli più in alto
                if ostacolo.tipo != "lago":
                    schermo.blit(ostacolo.sprite(self.risorse), ostacolo.rett)
            self._sfondo = schermo
        return self._sfondo

    def _prato(self, s: pygame.Surface, caso: random.Random) -> None:
        """L'erba a chiazze, i ciuffi, i fiorellini e qualche sassolino (s è il prato a pixel grandi)."""
        larghezza, altezza = s.get_size()
        s.fill(PRATO)
        for _ in range(larghezza * altezza // 1000):
            chiazza = pygame.Rect(0, 0, caso.randint(8, 22), caso.randint(4, 9))
            chiazza.center = (caso.randrange(larghezza), caso.randrange(altezza))
            pygame.draw.ellipse(s, caso.choice((PRATO_CHIARO, PRATO_CHIARO, PRATO_CHIAZZA)), chiazza)
        for _ in range(larghezza * altezza // 160):     # ciuffi d'erba
            x, y = caso.randrange(larghezza), caso.randrange(altezza)
            for dx, dy in ((0, 1), (1, 0), (2, 1)):
                s.set_at((min(x + dx, larghezza - 1), min(y + dy, altezza - 1)), PRATO_SCURO)
        for _ in range(larghezza * altezza // 900):     # fiorellini: quattro petali e il centro giallo
            x, y = caso.randrange(1, larghezza - 1), caso.randrange(1, altezza - 2)
            petali = caso.choice(((255, 255, 255), (255, 255, 255), (255, 143, 171), (190, 160, 255)))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                s.set_at((x + dx, y + dy), petali)
            s.set_at((x, y), (255, 209, 102))
            s.set_at((x, y + 2), PRATO_SCURO)
        for _ in range(larghezza * altezza // 4000):    # sassolini
            x, y = caso.randrange(larghezza - 2), caso.randrange(altezza - 1)
            s.fill((170, 172, 180), (x, y, 2, 1))
            s.set_at((x, y + 1), OMBRA)
            s.set_at((x + 1, y + 1), OMBRA)

    def _fiume(self, s: pygame.Surface, fiume: Fiume, caso: random.Random) -> None:
        """Il fiume: erba scura e sabbia sulle rive, l'acqua con il bordo più scuro, le onde e i ponti."""
        p = c.pixel(GRANDEZZA_OSTACOLI)

        def contorno(piu_largo: float) -> list[tuple[float, float]]:
            return [(x / p, y / p) for x, y in replace(fiume, largo=fiume.largo + piu_largo).rive(c.ALTO)]

        pygame.draw.polygon(s, ERBA_RIVA, contorno(5 * p))
        pygame.draw.polygon(s, SABBIA, contorno(3 * p))
        for _ in range(s.get_height() // 3):           # sassolini nella sabbia
            y = caso.randrange(s.get_height())
            x = (fiume.x(y * p) + caso.choice((-1, 1)) * (fiume.largo / 2 + p)) / p
            s.set_at((round(x), y), SABBIA_SCURA)
        pygame.draw.polygon(s, RIVA, contorno(0))
        pygame.draw.polygon(s, ACQUA, contorno(-2 * p))
        for y in range(2, s.get_height(), 6):           # le onde ferme (quelle che si muovono: disegna)
            x = (fiume.x(y * p) + caso.uniform(-0.3, 0.3) * fiume.largo) / p
            pygame.draw.line(s, ACQUA_CHIARA, (round(x), y), (round(x) + caso.randint(1, 3), y))
        for k, (y, altezza) in enumerate(fiume.ponti):
            if not (self.prato.levatoio and fiume is self.prato.fiumi[0] and k == 0):    # il levatoio: sfondo()
                self._ponte(s, fiume.rett_ponte(y, altezza))

    @staticmethod
    def _rett_piccolo(rett: pygame.Rect) -> pygame.Rect:
        """'rett' nel prato a pixel grandi (arrotondato verso fuori)."""
        p = c.pixel(GRANDEZZA_OSTACOLI)
        r = pygame.Rect(rett.left // p, rett.top // p, 0, 0)
        r.size = (-(-rett.right // p) - r.left, -(-rett.bottom // p) - r.top)
        return r

    def _ponte(self, s: pygame.Surface, rett: pygame.Rect) -> None:
        """Il ponte di legno: le assi una accanto all'altra, le sponde con i paletti e l'ombra sull'acqua."""
        r = self._rett_piccolo(rett)
        ombra = pygame.Surface((r.width - 1, 1), pygame.SRCALPHA)
        ombra.fill((20, 40, 60, 70))
        s.blit(ombra, (r.left + 1, r.bottom))
        for x in range(r.left, r.right):                # le assi, larghe due pixel con la fessura scura
            k = x - r.left
            colore = LEGNO_SCURO if k % 3 == 2 else LEGNO_CHIARO if (k // 3) % 2 else LEGNO
            pygame.draw.line(s, colore, (x, r.top + 1), (x, r.bottom - 2))
        for y, fuori in ((r.top, -1), (r.bottom - 1, 1)):
            pygame.draw.line(s, LEGNO_SCURO, (r.left, y), (r.right - 1, y))
            for x in list(range(r.left + 1, r.right - 1, 5)) + [r.left, r.right - 1]:
                s.set_at((x, y), c.SCURO)
                s.set_at((x, y + fuori), c.SCURO)

    def _staccionata(self, s: pygame.Surface) -> None:
        """La staccionata vista dall'alto: due assi lungo tutto il prato, i pali, e i due pali grandi del
        cancello (il cancello lo disegna disegna(): si apre)."""
        p = c.pixel(GRANDEZZA_OSTACOLI)
        recinto = self.prato.recinto
        x0 = recinto.rett().left // p
        varco = self._rett_piccolo(recinto.cancello)
        for y in range(s.get_height()):
            if varco.top - 1 <= y < varco.bottom + 1:
                continue
            s.set_at((x0, y), c.SCURO)              # le due assi, con il bordo scuro
            s.fill(LEGNO, (x0 + 1, y, 2, 1))
            s.fill(LEGNO_CHIARO, (x0 + 3, y, 1, 1))
            s.set_at((x0 + 4, y), LEGNO_SCURO)
            s.set_at((x0 + 5, y), c.SCURO)
            s.set_at((x0 + 6, y), OMBRA)
            if y % 8 == 0:                          # un palo
                s.fill(c.SCURO, (x0 - 1, y, 8, 4))
                s.fill(LEGNO_CHIARO, (x0, y + 1, 6, 2))
                s.fill(LEGNO, (x0, y + 2, 6, 1))
                s.fill(OMBRA, (x0 + 7, y + 1, 1, 4))
        for y in (varco.top - 5, varco.bottom + 1):    # i pali del cancello, più grossi
            s.fill(c.SCURO, (x0 - 2, y, 10, 5))
            s.fill(LEGNO_CHIARO, (x0 - 1, y + 1, 8, 2))
            s.fill(LEGNO, (x0 - 1, y + 3, 8, 1))
            s.fill(OMBRA, (x0 + 8, y + 1, 1, 5))

    def _lago(self, s: pygame.Surface, lago: Ostacolo, caso: random.Random) -> None:
        """Il laghetto: rive di erba e sabbia, l'acqua, un riflesso, le canne, una ninfea e forse una paperella."""
        p = c.pixel(GRANDEZZA_OSTACOLI)
        cx, cy = lago.rett.center
        rx, ry = lago.rett.width / 2 / 1.17, lago.rett.height / 2 / 1.17

        def contorno(piu: float) -> list[tuple[float, float]]:
            return [((cx + (x - cx) * (1 + piu / rx)) / p, (cy + (y - cy) * (1 + piu / ry)) / p) for x, y in lago.forma]

        pygame.draw.polygon(s, ERBA_RIVA, contorno(2.5 * p))
        pygame.draw.polygon(s, SABBIA, contorno(1.5 * p))
        pygame.draw.polygon(s, RIVA, contorno(0))
        pygame.draw.polygon(s, ACQUA, contorno(-1.6 * p))
        riflesso = pygame.Rect(0, 0, round(rx * 0.5 / p), max(1, round(ry * 0.12 / p)))
        riflesso.center = (round((cx - rx * 0.3) / p), round((cy - ry * 0.45) / p))
        pygame.draw.ellipse(s, ACQUA_CHIARA, riflesso)
        # le canne, in due ciuffi sul bordo di sotto (dentro l'acqua: si toccano come il lago)
        for t in (caso.uniform(0.15, 0.35) * math.pi, caso.uniform(0.65, 0.85) * math.pi):
            x0 = round((cx + rx * 0.8 * math.cos(t)) / p)
            y0 = round((cy + ry * 0.8 * math.sin(t)) / p)
            for dx, alta in ((-1, 3), (0, 5), (1, 4)):
                pygame.draw.line(s, CANNA, (x0 + dx * 2, y0), (x0 + dx * 2, y0 - alta))
                s.fill(LEGNO_SCURO, (x0 + dx * 2, y0 - alta, 1, 2))
        # una ninfea con il fiore rosa
        nx, ny = round((cx + rx * 0.35) / p), round((cy - ry * 0.1) / p)
        pygame.draw.circle(s, NINFEA, (nx, ny), 2)
        s.set_at((nx + 2, ny), ACQUA)
        s.set_at((nx + 1, ny), ACQUA)
        s.set_at((nx - 1, ny - 1), (255, 143, 171))
        if lago.papera and not self.prato.nuotano:     # se nuotano, le disegna disegna()
            x0, y0 = round((cx - rx * 0.45) / p), round((cy + ry * 0.05) / p)
            for y, riga in enumerate(PAPERA):
                for x, v in enumerate(riga):
                    if v in COLORI_PAPERA:
                        s.set_at((x0 + x, y0 + y), COLORI_PAPERA[v])
            pygame.draw.line(s, ACQUA_CHIARA, (x0 - 1, y0 + len(PAPERA)), (x0 + len(PAPERA[0]), y0 + len(PAPERA)))

    def _onde(self, schermo: pygame.Surface) -> None:
        """Le scintille sull'acqua che scorre giù per i fiumi e dondolano nei laghetti."""
        p = c.pixel(GRANDEZZA_OSTACOLI)
        passo = c.z(60)
        for n, fiume in enumerate(self.prato.fiumi):
            ponti = [fiume.rett_ponte(y, altezza) for y, altezza in fiume.ponti]
            for k in range(c.ALTO // passo + 2):
                y = (k * passo + self.tempo * c.z(28) + n * passo / 2) % (c.ALTO + passo) - passo / 2
                x = fiume.x(y) + ((k * 5 + n * 3) % 7 - 3) / 3 * fiume.largo * 0.28
                scintilla = pygame.Rect(int(x) // p * p, int(y) // p * p, 2 * p, p)
                if scintilla.collidelist(ponti) == -1:
                    schermo.fill(SCINTILLA, scintilla)
        for i, lago in enumerate(o for o in self.prato.ostacoli if o.tipo == "lago"):
            x = lago.rett.centerx + math.sin(self.tempo * 0.8 + i) * lago.rett.width * 0.18
            schermo.fill(SCINTILLA, (int(x) // p * p, (lago.rett.centery + lago.rett.height // 5) // p * p, 2 * p, p))

    def superficie_arcobaleno(self) -> pygame.Surface | None:
        """L'arcobaleno disegnato con cairo (bordi lisci), rifatto solo quando si allunga."""
        if len(self.punti) < 2:
            return None
        if self._arcobaleno is None or self._arcobaleno[0] != len(self.punti):
            superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, c.LARGO, c.ALTO)
            cr = cairo.Context(superficie)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.set_line_join(cairo.LINE_JOIN_ROUND)
            linea = liscia(self.punti)
            larga = c.z(LARGO_ARCOBALENO)
            striscia = larga / len(COLORI)

            def traccia(punti):
                cr.move_to(*punti[0])
                for punto in punti[1:]:
                    cr.line_to(*punto)

            traccia(linea)                                  # il bordo scuro, sotto
            cr.set_source_rgb(*(v / 255 for v in c.SCURO))
            cr.set_line_width(larga + max(2, c.z(5)))
            cr.stroke()
            for i, colore in enumerate(COLORI):
                traccia(parallela(linea, (i - (len(COLORI) - 1) / 2) * striscia))
                cr.set_source_rgb(*(v / 255 for v in colore))
                cr.set_line_width(striscia + 1.2)
                cr.stroke()
            self._arcobaleno = (len(self.punti), in_pygame(superficie, alfa=True))
        return self._arcobaleno[1]

    def immagine_pixellino(self) -> pygame.Surface:
        grandezza = c.pixel(3)
        if self.stato == "festa":
            posa = "salto" if int(self.tempo / 0.3) % 2 else "braccia-su"
            return self.risorse.sprite(f"pixellino-{posa}", grandezza)
        if self.stato != "cammina":
            posa = "piegato" if self.stato == "rotto" else "normale"
            return self.risorse.sprite(f"pixellino-{posa}", grandezza)
        piede = 1 + int(self.tempo / PASSO_S) % 2
        if self.direzione in ("destra", "sinistra"):
            return self.risorse.sprite(f"pixellino-lato-passo-{piede}", grandezza, self.direzione == "sinistra")
        if self.direzione == "su":
            return self.risorse.sprite(f"pixellino-schiena-passo-{piede}", grandezza)
        return self.risorse.sprite(f"pixellino-passo-{piede}", grandezza)

    def _paperelle(self, schermo: pygame.Surface) -> None:
        """Le paperelle che nuotano in tondo nei laghetti (dal livello 16)."""
        p = c.pixel(GRANDEZZA_OSTACOLI)
        if self._papera is None:
            piccola = pygame.Surface((len(PAPERA[0]), len(PAPERA)), pygame.SRCALPHA)
            for y, riga in enumerate(PAPERA):
                for x, v in enumerate(riga):
                    if v in COLORI_PAPERA:
                        piccola.set_at((x, y), COLORI_PAPERA[v])
            grande = pygame.transform.scale(piccola, (piccola.get_width() * p, piccola.get_height() * p))
            self._papera = (grande, pygame.transform.flip(grande, True, False))
        laghi = [o for o in self.prato.ostacoli if o.tipo == "lago" and o.papera]
        for i, lago in enumerate(laghi):
            t = self.tempo * 0.45 + i * 2.1
            rx, ry = lago.rett.width / 2 / 1.17, lago.rett.height / 2 / 1.17
            x = lago.rett.centerx + rx * 0.42 * math.cos(t) - self._papera[0].get_width() / 2
            y = lago.rett.centery + ry * 0.3 * math.sin(t) - self._papera[0].get_height() / 2
            x, y = int(x) // p * p, int(y) // p * p
            papera = self._papera[1] if math.sin(t) > 0 else self._papera[0]     # guarda dove va
            schermo.fill(ACQUA_CHIARA, (x - p, y + papera.get_height(), papera.get_width() + 2 * p, p))
            schermo.blit(papera, (x, y))

    def _cancello(self, schermo: pygame.Surface) -> None:
        """Il cancello: chiuso con il lucchetto giallo, o aperto (le due ante girate verso la colonnina)."""
        p = c.pixel(GRANDEZZA_OSTACOLI)
        varco = self.prato.recinto.cancello
        if not self.chiave_presa:
            schermo.fill(c.SCURO, varco)
            schermo.fill(LEGNO_CHIARO, varco.inflate(-2 * p, -2 * p))
            for y in range(varco.top + 3 * p, varco.bottom - p, 4 * p):
                schermo.fill(LEGNO_SCURO, (varco.left + p, y, varco.width - 2 * p, p))
            lucchetto = pygame.Rect(0, 0, 8 * p, 6 * p)
            lucchetto.center = varco.center
            pygame.draw.rect(schermo, c.SCURO, lucchetto.move(0, -3 * p).inflate(-2 * p, 0), width=p)
            schermo.fill(c.SCURO, lucchetto)
            schermo.fill(c.GIALLO, lucchetto.inflate(-2 * p, -2 * p))
            schermo.fill(c.SCURO, (lucchetto.centerx - p // 2, lucchetto.centery - p // 2, p, p))
            return
        anta = (varco.height // 2 - 2 * p) // p * p
        for y in (varco.top, varco.bottom - 3 * p):
            pezzo = pygame.Rect(varco.right, y, anta, 3 * p)
            schermo.fill(c.SCURO, pezzo)
            schermo.fill(LEGNO_CHIARO, pezzo.inflate(-2 * p, -2 * p))

    def _levatoio_su(self, schermo: pygame.Surface) -> None:
        """Il ponte levatoio alzato: l'acqua dove c'era il ponte e le assi ritte sulla riva, con le catene."""
        p = c.pixel(GRANDEZZA_OSTACOLI)
        superficie, dove = self._toppa
        schermo.blit(superficie, dove)
        fiume, ponte = self.prato.ponte_levatoio()
        riva = round(fiume.x(ponte.centery) - fiume.largo / 2) // p * p
        assi = pygame.Rect(riva - 3 * p, ponte.top - 2 * p, 8 * p, ponte.height // p * p + 4 * p)
        ombra = pygame.Surface((5 * p, assi.height - 2 * p), pygame.SRCALPHA)
        ombra.fill((20, 40, 60, 80))
        schermo.blit(ombra, (assi.right, assi.top + 2 * p))
        schermo.fill(c.SCURO, assi)
        for k in range(1, 7):                       # le assi, come quelle del ponte
            colore = LEGNO_SCURO if k % 3 == 0 else LEGNO_CHIARO if k % 2 else LEGNO
            schermo.fill(colore, (assi.left + k * p, assi.top + p, p, assi.height - 2 * p))
        for y in (assi.top + 3 * p, assi.bottom - 4 * p):          # le catene, dalla cima alla riva
            for k in range(5):
                schermo.fill((90, 92, 115), (assi.left - (k + 1) * p, y + (k % 2) * p, p, p))

    def _nuvole(self, schermo: pygame.Surface) -> None:
        """Le nuvole, sopra a tutto, con la loro ombra sul prato."""
        if not self.prato.nuvole:
            return
        nuvola = self.risorse.sprite("nuvola", c.pixel(GRANDEZZA_NUVOLA))
        if self._ombra_nuvola is None:
            self._ombra_nuvola = pygame.Surface((round(nuvola.get_width() * 0.9), round(nuvola.get_height() * 0.5)),
                                                pygame.SRCALPHA)
            pygame.draw.ellipse(self._ombra_nuvola, (30, 60, 30, 60), self._ombra_nuvola.get_rect())
        for k in self.prato.nuvole:
            centro = k.centro(self.tempo)
            schermo.blit(self._ombra_nuvola, self._ombra_nuvola.get_rect(
                center=(round(centro[0] + c.z(24)), round(centro[1] + nuvola.get_height() * 0.6))))
            schermo.blit(nuvola, nuvola.get_rect(center=(round(centro[0]), round(centro[1]))))

    def _chiave_e_fiori(self, schermo: pygame.Surface) -> None:
        p = c.pixel(GRANDEZZA_OSTACOLI)
        if self.prato.chiave and not self.chiave_presa:     # la chiave dondola e luccica
            chiave = self.risorse.sprite("chiave", c.pixel(6))
            su = round(math.sin(self.tempo * 3) * c.z(4))
            dove = chiave.get_rect(center=(self.prato.chiave[0], self.prato.chiave[1] + su))
            schermo.blit(chiave, dove)
            if int(self.tempo * 2) % 3 == 0:
                luccichio = self.risorse.sprite("stellina", c.pixel(2))
                schermo.blit(luccichio, luccichio.get_rect(center=(dove.left + c.z(6), dove.top)))
        fiore = self.risorse.sprite("fiore", c.pixel(6))
        for i, (x, y) in enumerate(self.prato.fiori):
            dondolio = 0 if i in self.fiori_toccati else round(math.sin(self.tempo * 2.5 + i) * c.z(3))
            dove = fiore.get_rect(midbottom=(x + dondolio, y + fiore.get_height() // 2))
            schermo.blit(fiore, dove)
            if i in self.fiori_toccati:                     # toccato: una stellina sopra
                stellina = self.risorse.sprite("stellina", c.pixel(2))
                schermo.blit(stellina, stellina.get_rect(midbottom=(dove.centerx, dove.top - c.z(2))))

    def _barra_colore(self, schermo: pygame.Surface) -> None:
        """Sfida: il colore che resta per l'arcobaleno, a strisce come l'arcobaleno."""
        barra = pygame.Rect(0, 0, c.z(400), c.z(34))
        barra.center = (c.LARGO // 2, c.z(54))
        pygame.draw.rect(schermo, c.BIANCO, barra, border_radius=c.z(10))
        rimasto = self.colore_rimasto()
        if rimasto > 0.2 or int(self.tempo * 4) % 2:
            dentro = barra.inflate(-c.z(8), -c.z(8))
            larga = round(dentro.width * rimasto)
            for i, colore in enumerate(COLORI):
                y0 = dentro.top + dentro.height * i // len(COLORI)
                y1 = dentro.top + dentro.height * (i + 1) // len(COLORI)
                schermo.fill(colore, (dentro.left, y0, larga, y1 - y0))
        pygame.draw.rect(schermo, c.SCURO, barra, width=max(2, c.z(3)), border_radius=c.z(10))

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.sfondo(), (0, 0))
        self._onde(schermo)
        if self.prato.nuotano:
            self._paperelle(schermo)
        if self.ponte_alzato():
            self._levatoio_su(schermo)
        if self.prato.recinto:
            self._cancello(schermo)
        if self.aiuto > 0:                                  # la strada con le stelline
            piccola = self.risorse.sprite("stellina", c.pixel(2))
            for i, punto in enumerate(self.prato.strada[::3]):
                if (i + int(self.tempo * 6)) % 3:
                    schermo.blit(piccola, piccola.get_rect(center=punto))
        arcobaleno = self.superficie_arcobaleno()
        if arcobaleno is not None and not (self.stato == "rotto" and int(self.attesa * 8) % 2):
            schermo.blit(arcobaleno, (0, 0), special_flags=pygame.BLEND_PREMULTIPLIED)
        self._chiave_e_fiori(schermo)                       # sopra l'arcobaleno, che li tocca
        figura = self.immagine_pixellino()
        salto = -c.z(18) if self.stato == "festa" and int(self.tempo / 0.3) % 2 else 0
        if self._ombra is None or self._ombra.get_width() != round(figura.get_width() * 0.8):
            self._ombra = pygame.Surface((round(figura.get_width() * 0.8), max(4, c.z(14))), pygame.SRCALPHA)
            pygame.draw.ellipse(self._ombra, (30, 60, 30, 70), self._ombra.get_rect())
        if self.amica:                                      # l'amica, che saluta e poi salta con Pixellino
            amica = self.risorse.sprite(f"amica-{self.posa_amica()}", c.pixel(3))
            piedi = (self.prato.arrivo[0], self.prato.arrivo[1] + c.z(45))
            schermo.blit(self._ombra, self._ombra.get_rect(center=(piedi[0], piedi[1] - c.z(2))))
            su = -c.z(18) if self.stato == "festa" and not int(self.tempo / 0.3) % 2 else 0
            schermo.blit(amica, amica.get_rect(midbottom=(piedi[0], piedi[1] + su)))
        else:                                               # la colonnina, con il fulmine che luccica
            presa = self.rett_presa()
            schermo.blit(self.risorse.sprite("presa", c.pixel(GRANDEZZA_OSTACOLI)), presa)
            if self.stato != "festa" and int(self.tempo * 2) % 3 == 0:
                luccichio = self.risorse.sprite("stellina", c.pixel(2))
                schermo.blit(luccichio, luccichio.get_rect(center=(presa.right - c.z(4), presa.top + c.z(6))))
        # la punta dell'arcobaleno, da cui si continua
        if self.stato == "disegna" and not self.disegnando and len(self.punti) > 1 and int(self.tempo * 3) % 2 == 0:
            punta = self.risorse.sprite("stellina", c.pixel(3))
            schermo.blit(punta, punta.get_rect(center=self.punti[-1]))
        schermo.blit(self._ombra, self._ombra.get_rect(center=(round(self.pixellino[0]), round(self.pixellino[1]) - c.z(2))))
        dove = figura.get_rect(midbottom=(round(self.pixellino[0]), round(self.pixellino[1]) + salto))
        if not self.amica and self.stato == "festa":        # attaccato alla colonnina con il filo
            self._filo(schermo, (dove.right - c.z(22), dove.bottom - c.z(36)))
        schermo.blit(figura, dove)
        if not self.amica:                                  # la pila: quasi scarica, poi si ricarica
            self._pila(schermo, (dove.centerx, dove.top - c.z(8)))
        cuore = self.risorse.sprite("cuore", c.pixel(3))
        for x, y, vita, dondolio in self.cuori:
            if vita > 0.2 or int(vita * 20) % 2:
                schermo.blit(cuore, cuore.get_rect(center=(x + math.sin(self.tempo * 3 + dondolio) * c.z(14), y)))
        self._nuvole(schermo)
        piccola = self.risorse.sprite("stellina", c.pixel(3))
        for x, y, _vx, _vy, _vita in self.stelle:
            schermo.blit(piccola, piccola.get_rect(center=(x, y)))
        self.casa.disegna(schermo, self.risorse)
        if self.sfida:
            self.sfida.disegna(schermo, self.risorse, (c.z(150), c.z(24)))
            self._barra_colore(schermo)
        else:
            titolo = "Disegna l'arcobaleno fino all'amica di Pixellino!" if self.amica else \
                "Disegna l'arcobaleno fino alla colonnina!"
            # fra la casetta e la targhetta (che lascia libero l'angolo dell'orologio)
            spazio = pygame.Rect(c.TastoCasa.rett().right + c.z(16), 0, 0, c.z(104))
            spazio.width = c.rett_targhetta().left - c.z(16) - spazio.left
            dimensione = c.dimensione_che_entra(self.risorse, titolo, 28, spazio.width)
            c.scrivi(schermo, self.risorse, titolo, dimensione, c.SCURO, (spazio.centerx, c.z(52)), bordo=c.BIANCO)
        self._spunta(schermo)
        testo = "Sfida" if self.sfida else f"Livello {self.livello + 1}"
        self.targhetta(schermo, testo)

    def posa_amica(self) -> str:
        if self.stato == "festa":
            return "braccia-su"
        return "normale" if int(self.tempo / 0.45) % 2 else "braccio-giu"      # saluta con la mano

    def rett_presa(self) -> pygame.Rect:
        larghezza, altezza = misura_sprite(self.risorse, "presa", c.pixel(GRANDEZZA_OSTACOLI))
        return pygame.Rect(0, 0, larghezza, altezza).move(self.prato.arrivo[0] - larghezza // 2,
                                                          self.prato.arrivo[1] - altezza // 2)

    def tacche(self) -> int:
        """Quante tacche ha la pila di Pixellino: una sola finché non arriva, poi si accendono tutte e quattro."""
        if self.stato != "festa" or self.amica:
            return 1
        passato = FESTA_S - self.attesa
        return 1 if passato < 0.3 else min(4, 2 + int((passato - 0.3) / CARICA_S))

    def _pila(self, schermo: pygame.Surface, centro_basso: tuple[int, int]) -> None:
        """La pila sopra la testa di Pixellino: una tacca rossa che lampeggia, poi gialla, poi tutta verde."""
        g = c.pixel(3)
        corpo = pygame.Rect(0, 0, 15 * g, 7 * g)
        corpo.midbottom = (centro_basso[0] - g // 2, centro_basso[1])
        schermo.fill(c.SCURO, corpo)
        schermo.fill(c.BIANCO, corpo.inflate(-2 * g, -2 * g))
        schermo.fill(c.SCURO, (corpo.right, corpo.top + 2 * g, g, 3 * g))
        tacche = self.tacche()
        colore = (239, 71, 111) if tacche == 1 else (255, 209, 102) if tacche < 4 else (6, 214, 160)
        if tacche > 1 or int(self.tempo * 2.5) % 2 == 0:
            for k in range(tacche):
                schermo.fill(colore, (corpo.left + (2 + 3 * k) * g, corpo.top + 2 * g, 2 * g, 3 * g))

    def _filo(self, schermo: pygame.Surface, attacco: tuple[int, int]) -> None:
        """Il filo dalla presa della colonnina a Pixellino, che pende un po' nel mezzo."""
        presa = self.rett_presa()
        p = c.pixel(GRANDEZZA_OSTACOLI)
        a = (presa.left + 8 * p, presa.top + round(14.5 * p))
        mezzo = ((a[0] + attacco[0]) / 2, max(a[1], attacco[1]) + c.z(40))
        punti = []
        for i in range(17):
            t = i / 16
            punti.append(((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * mezzo[0] + t * t * attacco[0],
                          (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * mezzo[1] + t * t * attacco[1]))
        pygame.draw.lines(schermo, c.SCURO, False, punti, max(3, c.z(7)))
        pygame.draw.lines(schermo, (110, 112, 135), False, punti, max(1, c.z(2)))
        spina = pygame.Rect(0, 0, 3 * p, 3 * p)
        spina.center = a
        schermo.fill(c.SCURO, spina)

    def _spunta(self, schermo: pygame.Surface) -> None:
        rett = self.rett_spunta()
        casella = pygame.Rect(rett.left, rett.top, rett.height, rett.height)
        pygame.draw.rect(schermo, c.BIANCO, casella, border_radius=c.z(6))
        pygame.draw.rect(schermo, c.SCURO, casella, width=max(2, c.z(3)), border_radius=c.z(6))
        if self.senza_premere:                  # il segno di spunta
            punti = [(casella.left + casella.width * 0.22, casella.top + casella.height * 0.52),
                     (casella.left + casella.width * 0.43, casella.top + casella.height * 0.74),
                     (casella.left + casella.width * 0.80, casella.top + casella.height * 0.27)]
            pygame.draw.lines(schermo, (6, 160, 110), False, punti, max(3, c.z(5)))
        larghezza = self.risorse.carattere(20).size("Senza tenere premuto")[0]
        c.scrivi(schermo, self.risorse, "Senza tenere premuto", 20, c.SCURO,
                 (casella.right + c.z(12) + larghezza // 2, casella.centery), bordo=c.BIANCO)


def leggi_senza_premere(file: Path) -> bool:
    try:
        return bool(json.loads(file.read_text(encoding="utf-8")).get("senza_premere", False))
    except (OSError, ValueError, AttributeError):
        return False


def scrivi_senza_premere(file: Path, senza_premere: bool) -> None:
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps({"senza_premere": senza_premere}), encoding="utf-8")
    except OSError as errore:
        print(f"Arcobaleno: impostazione non salvata: {errore}", file=sys.stderr)
