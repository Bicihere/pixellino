#!/usr/bin/env python3
"""Logo di Pixellino in pixel art: il computer con la faccia.

Ogni disegno è una griglia di pixel costruita qui sotto. Lo script scrive, nella cartella indicata
(predefinita: la cartella di questo file) per ogni disegno un SVG (un quadrato per pixel, bordi netti,
scalabile senza sfocature) e un PNG ingrandito 16 volte.

    python3 grafica/pixellino.py [cartella]
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

# --- Colori ------------------------------------------------------------------------------------------
CONTORNO = "#2b2d42"   # blu notte: contorni, pupille, bocca
BIANCO = "#ffffff"
GUANCE = "#ff8fab"
LED = "#06d6a0"
SCARPE = "#ef476f"
ARTI = "#8d99ae"      # braccia e gambe: si vedono sia sul chiaro sia sullo scuro

# Il classico PC color crema, schermo azzurro chiaro con la faccia scura (scelto dal genitore, 24 dicembre)
TEMI = {
    "crema": {"corpo": "#f2e8cf", "ombra": "#d6c7a1", "schermo": "#8ee3ef", "faccia": CONTORNO,
              "fessura": "#8a8170"},
    # l'amica di Pixellino (nel gioco dell'arcobaleno): lilla, con lo schermo rosa e il fiocco in testa
    "amica": {"corpo": "#e6d8fb", "ombra": "#c3aee8", "schermo": "#ffc8dd", "faccia": CONTORNO,
              "fessura": "#8f7aa8", "fiocco": "#ef476f", "scarpe": "#9b5de5"},
}
FIOCCO = [
    "KK...KK",
    "KPK.KPK",
    "KPPKPPK",
    "KPK.KPK",
    "KK...KK",
]


class Griglia:
    def __init__(self, larghezza, altezza):
        self.l, self.a = larghezza, altezza
        self.px = {}

    def punto(self, x, y, colore):
        if 0 <= x < self.l and 0 <= y < self.a:
            self.px[(x, y)] = colore

    def rett(self, x0, y0, x1, y1, colore):
        """Rettangolo pieno, estremi compresi."""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.punto(x, y, colore)

    def incolla(self, altra, dx, dy):
        for (x, y), c in altra.px.items():
            self.punto(x + dx, y + dy, c)


# --- Il computer -------------------------------------------------------------------------------------
ESPRESSIONI = ("normale", "chiusi", "stanco", "dorme")


def testa(tema, espressione="normale"):
    """Il monitor con la faccia: 22 x 18 pixel. espressione: normale, chiusi (mentre sbatte le palpebre),
    stanco (occhi socchiusi, bocca piccola), dorme (occhi chiusi, bocca a "o")."""
    t = TEMI[tema]
    g = Griglia(22, 18)
    # contorno con gli angoli arrotondati
    g.rett(1, 0, 20, 17, CONTORNO)
    g.rett(0, 1, 21, 16, CONTORNO)
    # corpo, con l'ombra a destra e in basso
    g.rett(1, 1, 20, 16, t["corpo"])
    g.rett(2, 1, 20, 1, t["corpo"])
    g.rett(20, 2, 20, 16, t["ombra"])
    g.rett(2, 16, 20, 16, t["ombra"])
    # schermo, con gli angoli arrotondati e un riflesso
    g.rett(3, 2, 18, 12, CONTORNO)
    g.rett(4, 3, 17, 11, t["schermo"])
    for x, y in ((4, 3), (17, 3), (4, 11), (17, 11)):
        g.punto(x, y, CONTORNO)
    if tema == "crema":
        g.punto(15, 4, BIANCO)
        g.punto(16, 5, BIANCO)
    f = t["faccia"]
    for ox in (7, 13):
        if espressione == "normale":           # occhi 2 x 3, con il punto di luce
            g.rett(ox, 4, ox + 1, 6, f)
            g.punto(ox, 4, BIANCO)
        elif espressione == "stanco":          # occhi socchiusi: metà altezza, senza luce
            g.rett(ox, 5, ox + 1, 6, f)
        else:                                  # chiusi: una lineetta
            g.rett(ox, 6, ox + 1, 6, f)
    # guance
    g.rett(5, 7, 6, 7, GUANCE)
    g.rett(15, 7, 16, 7, GUANCE)
    # bocca, staccata dagli occhi
    if espressione == "dorme":                 # una "o" piccola
        g.rett(10, 8, 11, 8, f)
        g.rett(10, 10, 11, 10, f)
        g.punto(9, 9, f)
        g.punto(12, 9, f)
    elif espressione == "stanco":              # una lineetta
        g.rett(9, 9, 12, 9, f)
    else:                                      # sorriso
        g.punto(8, 8, f)
        g.punto(13, 8, f)
        g.rett(9, 9, 12, 9, f)
    # fessura del floppy e lucina accesa
    g.rett(4, 14, 10, 14, t["fessura"])
    g.punto(17, 14, LED)
    g.punto(18, 14, LED)
    return g


# La mano, alzata: "K" contorno, "H" colore della mano. Per la mano abbassata si capovolge.
# Provate anche mani con le dita (guanto, mano aperta) e a pinza: il genitore ha scelto la pallina.
MANI = {
    "palla": [
        ".KK.",
        "KHHK",
        "KHHK",
        ".KK.",
    ],
}


def mano(g, forma, x0, y0, colore, capovolta=False):
    """Disegna la mano con l'angolo in alto a sinistra in (x0, y0). capovolta: girata di mezzo giro."""
    righe = MANI[forma]
    if capovolta:
        righe = [r[::-1] for r in reversed(righe)]
    colori = {"K": CONTORNO, "H": colore}
    for y, riga in enumerate(righe):
        for x, v in enumerate(riga):
            if v in colori:
                g.punto(x0 + x, y0 + y, colori[v])
    return len(righe[0]), len(righe)


def linea(g, x0, y0, x1, y1, colore):
    """Linea di pixel (Bresenham) da (x0, y0) a (x1, y1)."""
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        g.punto(x0, y0, colore)
        if (x0, y0) == (x1, y1):
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def zeta(g, x0, y0):
    """Le "z" del sonno: una grande in basso a sinistra e una piccola più in alto a destra (8 x 7)."""
    for forma, (zx, zy) in ((["ZZZZ", "..Z.", ".Z..", "ZZZZ"], (0, 3)), (["ZZZ", ".Z.", "ZZZ"], (5, 0))):
        for y, riga in enumerate(forma):
            for x, v in enumerate(riga):
                if v == "Z":
                    g.punto(x0 + zx + x, y0 + zy + y, CONTORNO)


BRACCIA = ("saluta", "giu", "su", "destra")
"""saluta: la sinistra alzata (il disegno di sempre); giu: tutte e due giù; su: tutte e due alzate (evviva);
destra: la destra alzata."""
GAMBE = ("ferme", "passo-sx", "passo-dx", "piegate")
"""ferme; passo-sx / passo-dx: un piede alzato (per camminare); piegate: ginocchia piegate, tutto il corpo
più basso di 2 pixel (per prendere lo slancio e per atterrare dal salto)."""


def personaggio(tema, mani="palla", giu=None, espressione="normale", saluta=True, braccia=None, gambe="ferme"):
    """Il computer intero. Di solito saluta con la mano sinistra (mani) e tiene giù la destra (giu: se non
    indicata, la stessa forma). braccia (vedi BRACCIA) e gambe (vedi GAMBE) danno le altre pose; saluta=False
    è come braccia="giu". Tutte le pose hanno la stessa misura. La grandezza dipende dalle mani."""
    corpo = TEMI[tema]["corpo"]
    giu = giu or mani
    braccia = braccia or ("saluta" if saluta else "giu")
    l, a = (len(MANI[mani][0]), len(MANI[mani]))
    l2 = len(MANI[giu][0])
    hx, hy0 = l // 2 + 5, max(3, a - 7)  # dove sta la testa (22 x 18)
    g = Griglia(hx + 26 + l2 - l2 // 2, hy0 + 27)
    hy = hy0 + (2 if gambe == "piegate" else 0)  # piegato: testa e braccia più in basso
    sinistra_su = braccia in ("saluta", "su")
    destra_su = braccia in ("destra", "su")
    if sinistra_su:
        # mano sinistra alzata: il polso (in basso al centro) a 4 pixel dalla testa
        x0, y0 = 4 - l // 2, hy + 7 - a
        mano(g, mani, x0, y0, corpo)
        linea(g, hx - 1, hy + 11, x0 + l // 2, y0 + a, ARTI)
    else:
        # mano sinistra abbassata, come la destra
        x0, y0 = hx - 4 - l2 + l2 // 2, hy + 13
        linea(g, hx - 1, hy + 9, x0 + l2 // 2, y0 - 1, ARTI)
        mano(g, giu, x0, y0, corpo, capovolta=True)
    if destra_su:
        # mano destra alzata, simmetrica della sinistra
        centro = 2 * hx + 17
        x1, y1 = centro - l // 2, hy + 7 - a
        mano(g, mani, x1, y1, corpo)
        linea(g, hx + 22, hy + 11, centro - 1, y1 + a, ARTI)
    else:
        # mano destra abbassata
        x1, y1 = hx + 22 + 4 - l2 // 2, hy + 13
        linea(g, hx + 22, hy + 9, x1 + l2 // 2 - 1, y1 - 1, ARTI)
        mano(g, giu, x1, y1, corpo, capovolta=True)
    g.incolla(testa(tema, espressione), hx, hy)
    if "fiocco" in TEMI[tema]:                          # il fiocco, in testa a destra
        forma_a(g, FIOCCO, hx + 13, hy - 3, {"K": CONTORNO, "P": TEMI[tema]["fiocco"]})
    # gambe e scarpe: le scarpe stanno a terra (hy0 + 23), salvo il piede alzato del passo
    alzata = {"passo-sx": hx + 3, "passo-dx": hx + 13}.get(gambe)
    for gamba, x0 in ((hx + 6, hx + 3), (hx + 14, hx + 13)):
        su = 2 if x0 == alzata else 0
        g.rett(gamba, hy + 18, gamba + 1, hy0 + 23 - su, ARTI)
        g.rett(x0, hy0 + 23 - su, x0 + 5, hy0 + 26 - su, CONTORNO)
        g.rett(x0 + 1, hy0 + 24 - su, x0 + 4, hy0 + 25 - su, TEMI[tema].get("scarpe", SCARPE))
        g.punto(x0 + 1, hy0 + 24 - su, BIANCO)
        g.punto(x0 if x0 == hx + 3 else x0 + 5, hy0 + 23 - su, None)
    return g


def testa_retro(tema):
    """Il monitor visto da dietro (22 x 18): la scatola, le prese d'aria e il filo. Per Pixellino che si
    allontana, verso l'alto dello schermo."""
    t = TEMI[tema]
    g = Griglia(22, 18)
    g.rett(1, 0, 20, 17, CONTORNO)
    g.rett(0, 1, 21, 16, CONTORNO)
    g.rett(1, 1, 20, 16, t["corpo"])
    # da dietro l'ombra è a sinistra (la luce viene sempre dallo stesso lato)
    g.rett(1, 2, 1, 16, t["ombra"])
    g.rett(1, 16, 19, 16, t["ombra"])
    # il retro sporge: un riquadro più scuro, con le prese d'aria
    g.rett(4, 3, 17, 12, t["ombra"])
    g.rett(4, 3, 17, 3, CONTORNO)
    g.rett(4, 12, 17, 12, CONTORNO)
    g.rett(4, 3, 4, 12, CONTORNO)
    g.rett(17, 3, 17, 12, CONTORNO)
    for y in (5, 7, 9):
        g.rett(6, y, 15, y, t["fessura"])
    # l'etichetta e il filo che esce in basso
    g.rett(7, 14, 10, 14, BIANCO)
    g.rett(14, 13, 15, 15, CONTORNO)
    return g


def testa_lato(tema):
    """Il monitor girato a destra, di tre quarti (22 x 18): il fianco a sinistra e lo schermo, più stretto, a
    destra, con la faccia che guarda dove va. Per andare a sinistra si specchia."""
    t = TEMI[tema]
    g = Griglia(22, 18)
    g.rett(1, 0, 20, 17, CONTORNO)
    g.rett(0, 1, 21, 16, CONTORNO)
    # il fianco, più scuro, con due fessure
    g.rett(1, 1, 6, 16, t["ombra"])
    g.rett(7, 1, 7, 16, CONTORNO)
    for y in (5, 8, 11):
        g.rett(2, y, 5, y, t["fessura"])
    # la parte davanti
    g.rett(8, 1, 20, 16, t["corpo"])
    g.rett(9, 2, 19, 12, CONTORNO)
    g.rett(10, 3, 18, 11, t["schermo"])
    for x, y in ((10, 3), (18, 3), (10, 11), (18, 11)):
        g.punto(x, y, CONTORNO)
    g.punto(17, 4, BIANCO)
    f = t["faccia"]
    for ox in (12, 16):                        # occhi più vicini, spostati verso dove guarda
        g.rett(ox, 4, ox + 1, 6, f)
        g.punto(ox, 4, BIANCO)
    g.rett(11, 7, 11, 7, GUANCE)
    g.rett(18, 7, 18, 7, GUANCE)
    g.punto(13, 8, f)
    g.punto(17, 8, f)
    g.rett(14, 9, 16, 9, f)
    g.rett(10, 14, 13, 14, t["fessura"])
    g.punto(18, 14, LED)
    return g


def scarpa(g, x0, y0, verso_destra=True):
    """Una scarpa vista di lato (6 x 4), con la punta verso destra (o sinistra)."""
    g.rett(x0, y0, x0 + 5, y0 + 3, CONTORNO)
    g.rett(x0 + 1, y0 + 1, x0 + 4, y0 + 2, SCARPE)
    g.punto(x0 + (4 if verso_destra else 1), y0 + 1, BIANCO)
    g.punto(x0 if verso_destra else x0 + 5, y0, None)


def personaggio_lato(tema, gambe="ferme"):
    """Pixellino che cammina verso destra (stessa misura di personaggio: 35 x 30). gambe: ferme, passo-1 e
    passo-2 (le gambe aperte, una avanti e una indietro, a turno). Le braccia vanno al contrario delle gambe."""
    corpo = TEMI[tema]["corpo"]
    hx, hy = 7, 3
    g = Griglia(35, 30)
    terra = 26                                   # dove stanno le scarpe (in alto)
    if gambe == "ferme":
        piedi = [(hx + 7, hx + 7, False), (hx + 13, hx + 13, False)]
        mani = [(hx - 3, hy + 13), (hx + 22, hy + 13)]
    elif gambe == "passo-1":
        piedi = [(hx + 8, hx + 4, True), (hx + 12, hx + 15, False)]      # (anca, punta, alzato)
        mani = [(hx - 1, hy + 14), (hx + 21, hy + 13)]
    else:
        piedi = [(hx + 8, hx + 15, False), (hx + 12, hx + 4, True)]
        mani = [(hx - 4, hy + 12), (hx + 23, hy + 14)]
    for anca, x0, alzato in piedi:
        su = 2 if alzato else 0
        linea(g, anca, hy + 18, x0 + 2, terra - 1 - su, ARTI)
        linea(g, anca + 1, hy + 18, x0 + 3, terra - 1 - su, ARTI)
        scarpa(g, x0, terra - su)
    for x0, y0 in mani:                          # un braccio dal fianco, uno dal davanti
        attacco = (hx, hy + 9) if x0 < hx + 10 else (hx + 21, hy + 9)
        linea(g, attacco[0], attacco[1], x0 + 2, y0 - 1, ARTI)
        mano(g, "palla", x0, y0, corpo, capovolta=True)
    g.incolla(testa_lato(tema), hx, hy)
    return g


def personaggio_retro(tema, gambe="ferme"):
    """Pixellino visto da dietro, che si allontana (35 x 30): come personaggio, con le braccia giù e il retro
    del monitor; le scarpe mostrano la suola."""
    g = personaggio(tema, braccia="giu", gambe=gambe)
    hx, hy = 7, 3 + (2 if gambe == "piegate" else 0)
    g.incolla(testa_retro(tema), hx, hy)
    for (x, y), colore in list(g.px.items()):
        if colore == BIANCO and y >= hy + 18:     # niente lucine sulle scarpe: da dietro si vede il tacco
            g.px[(x, y)] = SCARPE
    return g


# --- La scritta --------------------------------------------------------------------------------------
LETTERE = {
    "P": ["1111.", "1...1", "1...1", "1111.", "1....", "1....", "1...."],
    "I": ["111", ".1.", ".1.", ".1.", ".1.", ".1.", "111"],
    "X": ["1...1", "1...1", ".1.1.", "..1..", ".1.1.", "1...1", "1...1"],
    "E": ["11111", "1....", "1....", "1111.", "1....", "1....", "11111"],
    "L": ["1....", "1....", "1....", "1....", "1....", "1....", "11111"],
    "N": ["1...1", "11..1", "1.1.1", "1..11", "1...1", "1...1", "1...1"],
    "O": [".111.", "1...1", "1...1", "1...1", "1...1", "1...1", ".111."],
}
ARCOBALENO = ["#ef476f", "#f78c6b", "#ffd166", "#06d6a0", "#4cc9f0", "#4361ee", "#9b5de5", "#f15bb5",
              "#ef476f"]


def scritta(testo="PIXELLINO"):
    """Lettere colorate, ogni lettera di un colore, con il contorno scuro tutto intorno (come un adesivo):
    si leggono sia sul chiaro sia sullo scuro."""
    larghezza = sum(len(LETTERE[c][0]) + 3 for c in testo) - 1
    g = Griglia(larghezza, 9)
    x = 1
    for i, c in enumerate(testo):
        forma = LETTERE[c]
        pieni = [(x + dx, y + 1) for y, riga in enumerate(forma) for dx, v in enumerate(riga) if v == "1"]
        for px, py in pieni:
            for ax in (-1, 0, 1):
                for ay in (-1, 0, 1):
                    g.punto(px + ax, py + ay, CONTORNO)
        for px, py in pieni:
            g.punto(px, py, ARCOBALENO[i % len(ARCOBALENO)])
        x += len(forma[0]) + 3
    return g


def logo_orizzontale(tema):
    """La testa e, accanto, la scritta."""
    s = scritta()
    g = Griglia(22 + 3 + s.l, 18)
    g.incolla(testa(tema), 0, 0)
    g.incolla(s, 25, 4)
    return g


# --- Le scene: paesaggio a pixel in colori pastello -----------------------------------------------------
# Cielo che sfuma dall'azzurro al lilla e al rosa, nuvolette, arcobaleno con i colori della scritta,
# colline verdi con i fiori e qualche cuoricino (richiesta del genitore, 24 dicembre: "adatto a una
# bambina e a Pixellino").
CIELO = ["#bde0fe", "#cdd7fb", "#d9cdf6", "#e9c9ec", "#ffc8dd"]   # dall'alto verso l'orizzonte
NUVOLA, NUVOLA_OMBRA = "#ffffff", "#dfe4fb"
COLLINA_LONTANA, COLLINA_VICINA, ERBA_SCURA = "#a7e3c0", "#74c69d", "#52b788"
FIORI = ["#ffffff", "#ffd166", "#ff8fab", "#f15bb5"]
CUORE = "#ff8fab"
SFONDO_TINTA = CIELO[0]          # colore pieno per lo sfondo della schermata di accensione

NUVOLE = [
    "..HHH.....",
    ".HHHHHHH..",
    "HHHHHHHHHH",
    ".OOOOOOOO.",
]
CUORICINO = [
    ".H.H.",
    "HHHHH",
    ".HHH.",
    "..H..",
]


def forma_a(g, forma, x0, y0, colori):
    for y, riga in enumerate(forma):
        for x, v in enumerate(riga):
            if v in colori:
                g.punto(x0 + x, y0 + y, colori[v])


def paesaggio(larghezza, altezza, colline=True, arcobaleno=None, seme=7, nuvole=True):
    """Sfondo a pixel. arcobaleno: (centro x, raggio esterno) oppure None. Nuvole, cuoricini e fiori sono
    sempre negli stessi posti: il caso parte da un seme fisso. nuvole=False: senza nuvole e cuoricini nel
    cielo, da mettere a mano (i fiori restano negli stessi posti)."""
    import math
    import random
    caso = random.Random(seme)
    g = Griglia(larghezza, altezza)
    # cielo a fasce, con il passaggio da una fascia all'altra a scacchiera (come nei vecchi giochi)
    fascia = altezza / len(CIELO)
    for y in range(altezza):
        i = min(int(y / fascia), len(CIELO) - 1)
        for x in range(larghezza):
            c = CIELO[i]
            if i + 1 < len(CIELO) and y >= (i + 1) * fascia - 2 and (x + y) % 2:
                c = CIELO[i + 1]
            g.punto(x, y, c)
    orizzonte = int(altezza * 0.74) if colline else altezza
    # arcobaleno, dietro le colline
    if arcobaleno:
        cx, r = arcobaleno
        for k, c in enumerate(ARCOBALENO[:7]):
            for y in range(altezza):                 # fino in fondo: le colline lo coprono dopo
                for x in range(larghezza):
                    dist = math.hypot(x - cx, min(0, y - orizzonte))   # sotto l'orizzonte: dritto in giù
                    if r - (k + 1) * 2 <= dist < r - k * 2:
                        g.punto(x, y, c)
    # nuvole
    for _ in range(max(2, larghezza * altezza // 2500)):
        x, y = caso.randrange(-4, larghezza - 6), caso.randrange(1, max(2, orizzonte // 2))
        if nuvole:
            forma_a(g, NUVOLE, x, y, {"H": NUVOLA, "O": NUVOLA_OMBRA})
    # cuoricini sparsi nel cielo
    for _ in range(max(1, larghezza * altezza // 6000)):
        x, y = caso.randrange(larghezza - 5), caso.randrange(1, max(2, orizzonte - 12))
        if nuvole:
            forma_a(g, CUORICINO, x, y, {"H": CUORE})
    if colline:
        for colore, base, ampiezza, passo in ((COLLINA_LONTANA, altezza * 0.80, 5, 40),
                                              (COLLINA_VICINA, altezza * 0.90, 4, 55)):
            for x in range(larghezza):
                cima = int(base - ampiezza * (1 + math.sin(x * 2 * math.pi / passo + base)))
                g.rett(x, cima, x, altezza - 1, colore)
                if colore == COLLINA_VICINA:
                    g.punto(x, cima, ERBA_SCURA)
        # fiorellini sulla collina vicina
        for _ in range(larghezza // 5):
            x = caso.randrange(larghezza)
            y = caso.randrange(int(altezza * 0.88), altezza - 1)
            if g.px.get((x, y)) == COLLINA_VICINA:
                c = caso.choice(FIORI)
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, -1)):
                    g.punto(x + dx, y + dy, c)
                g.punto(x, y, "#ffd166" if c != "#ffd166" else "#f78c6b")
                g.punto(x, y + 1, ERBA_SCURA)
    return g


def isoletta(larghezza):
    """Un ciuffo di prato con due fiori, su cui sta Pixellino quando non c'è il paesaggio."""
    g = Griglia(larghezza, 4)
    g.rett(2, 1, larghezza - 3, 3, COLLINA_VICINA)
    g.rett(1, 2, larghezza - 2, 2, COLLINA_VICINA)
    g.rett(2, 0, larghezza - 3, 0, ERBA_SCURA)
    for x, c in ((5, "#ff8fab"), (larghezza - 6, "#ffd166")):
        g.punto(x, 1, c)
    return g


def splash():
    """Sfondo del menu della chiavetta, 640 x 480 con pixel da 4: la scritta in alto a sinistra (al posto
    del titolo), Pixellino che saluta in basso a destra, sulla collina."""
    p = pulisci(personaggio("crema"))
    g = paesaggio(160, 120, arcobaleno=(118, 34), seme=5)
    g.incolla(pulisci(scritta()), 10, 9)
    g.incolla(p, 160 - p.l - 8, 120 - p.a - 3)
    return g, 4


def banner():
    """Striscia in alto nell'installatore grafico, 800 x 75 con pixel da 3: la testa e la scritta al
    centro, sul cielo con le nuvolette (senza colline)."""
    g = paesaggio(267, 25, colline=False, seme=3)
    t, s = pulisci(testa("crema")), pulisci(scritta())
    larghezza = t.l + 4 + s.l
    x = (267 - larghezza) // 2
    g.incolla(t, x, (25 - t.a) // 2)
    g.incolla(s, x + t.l + 4, 8)
    return g, 3


def accensione():
    """Immagine della schermata di accensione (Plymouth): Pixellino sul suo ciuffo di prato, con la
    scritta sotto, su fondo trasparente; lo sfondo (SFONDO_TINTA) lo mette Plymouth."""
    p, s = pulisci(personaggio("crema")), pulisci(scritta())
    prato = isoletta(p.l - 4)
    g = Griglia(max(p.l, s.l), p.a + 3 + 6 + s.a)
    g.incolla(prato, (g.l - prato.l) // 2, p.a - 2)
    g.incolla(p, (g.l - p.l) // 2, 0)
    g.incolla(s, (g.l - s.l) // 2, p.a + 3 + 6)
    return g, 6


def sfondo():
    """Sfondo della schermata di accesso del genitore, 1920 x 1080 con pixel da 6."""
    p = pulisci(personaggio("crema"))
    # Lontano dai bordi: lo schermo di accesso ritaglia l'immagine sui lati se non è 16:9
    g = paesaggio(320, 180, arcobaleno=(226, 56), seme=11)
    g.incolla(p, 320 - p.l - 44, 180 - p.a - 6)
    return g, 6


CUORE_GRANDE = [
    ".KK.KK.",
    "KBPKPPK",
    "KPPPPPK",
    ".KPPPK.",
    "..KPK..",
    "...K...",
]


def kofi():
    """Immagine del profilo della pagina delle donazioni (Ko-fi), 1008 x 1008 con pixel da 24: Pixellino che
    saluta, con un cuore sopra la testa. Ko-fi la ritaglia a cerchio: nuvole, cuore e mani stanno dentro."""
    n = 42
    g = paesaggio(n, n, colline=False, nuvole=False)          # il cielo fino in fondo...
    for (x, y), c in paesaggio(n, n, seme=1, nuvole=False).px.items():
        if y >= 29:                                            # ...e le colline basse, tagliate sotto le mani
            g.punto(x, y, c)
    for x, y in ((9, 5), (25, 3)):
        forma_a(g, NUVOLE, x, y, {"H": NUVOLA, "O": NUVOLA_OMBRA})
    p = pulisci(personaggio("crema"))
    g.incolla(p, (n - p.l) // 2, 8)
    forma_a(g, CUORE_GRANDE, (n - 7) // 2, 2, {"K": CONTORNO, "P": SCARPE, "B": BIANCO})
    return g, 24


def menu_avvio():
    """Sfondo del menu di avvio (GRUB), 1920 x 1080 con pixel da 6. GRUB lo ritaglia sullo schermo
    ("crop"): su uno schermo 4:3 si perdono i lati, quindi scritta e Pixellino stanno nella parte centrale
    (da 240 a 1680 pixel). Le voci del menu vanno a sinistra, sul cielo libero."""
    p = pulisci(personaggio("crema"))
    x_p = 280 - p.l                            # il bordo destro di Pixellino a 280 (1680 pixel)
    g = paesaggio(320, 180, arcobaleno=(x_p + p.l // 2 - 6, 48), seme=13)
    s = pulisci(scritta())
    g.incolla(s, 46, 14)
    g.incolla(p, x_p, 180 - p.a - 6)
    return g, 6


def cornice_scelta(cartella):
    """La voce scelta del menu di GRUB: un riquadro bianco con il bordo scuro, in 9 pezzi (angoli, lati,
    centro) che GRUB allarga secondo la voce."""
    from PIL import Image as Img
    lato = 6
    pezzi = {
        "nw": [[CONTORNO] * lato] + [[CONTORNO] + [BIANCO] * (lato - 1)] * (lato - 1),
        "n": [[CONTORNO]] + [[BIANCO]] * (lato - 1),
        "c": [[BIANCO]],
        "w": [[CONTORNO] + [BIANCO] * (lato - 1)],
    }
    def salva(nome, righe):
        img = Img.new("RGB", (len(righe[0]), len(righe)))
        for y, riga in enumerate(righe):
            for x, c in enumerate(riga):
                img.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)))
        img.save(cartella / f"scelta_{nome}.png")
    salva("nw", pezzi["nw"])
    salva("ne", [r[::-1] for r in pezzi["nw"]])
    salva("sw", pezzi["nw"][::-1])
    salva("se", [r[::-1] for r in pezzi["nw"][::-1]])
    salva("n", pezzi["n"])
    salva("s", pezzi["n"][::-1])
    salva("w", pezzi["w"])
    salva("e", [r[::-1] for r in pezzi["w"]])
    salva("c", pezzi["c"])


PIASTRA_AVVIO = "#7e4fd4"   # viola: la parte della riga dove GRUB scrive "Pixellino", in bianco


def riga_avvio():
    """La riga "Pixellino" del menu di accensione (GRUB di Mint), 670 x 76 con pixel da 2: a sinistra la
    piastra viola su cui GRUB scrive il nome, poi una striscia arcobaleno e il paesaggio con Pixellino. Il
    resto del menu è su fondo scuro: si capisce che solo questa voce porta a Pixellino. Misure legate a
    tema-grub/theme-avvio.txt (larghezza del menu meno i margini, altezza della voce più la cornice)."""
    larghezza, altezza, piastra = 335, 38, 94
    p = pulisci(personaggio("crema"))
    x_p = larghezza - p.l - 12
    g = paesaggio(larghezza, altezza, arcobaleno=(x_p + p.l // 2, 24), seme=4)
    g.incolla(p, x_p, altezza - p.a - 1)
    for y in range(altezza):
        scalino = (y // 3) % 2
        for x in range(piastra + scalino):
            g.punto(x, y, PIASTRA_AVVIO)
        for k, c in enumerate(ARCOBALENO[:6]):
            g.punto(piastra + scalino + k, y, c)
    for x in range(larghezza):
        g.punto(x, 0, CONTORNO)
        g.punto(x, altezza - 1, CONTORNO)
    for y in range(altezza):
        g.punto(0, y, CONTORNO)
        g.punto(larghezza - 1, y, CONTORNO)
    for x, y in ((0, 0), (1, 0), (0, 1)):                     # angoli smussati
        for ax, ay in ((x, y), (larghezza - 1 - x, y), (x, altezza - 1 - y), (larghezza - 1 - x, altezza - 1 - y)):
            g.px.pop((ax, ay), None)
    return g, 2


def cornice_avvio(cartella):
    """La voce scelta nel menu di accensione: solo una cornice gialla (il centro è trasparente, così sulla
    riga di Pixellino si vede il disegno), in 9 pezzi da 6 pixel con il bordo di 4."""
    from PIL import Image as Img
    lato, bordo, giallo = 6, 4, (255, 209, 102, 255)
    def pezzo(nome, w, h, dentro):
        img = Img.new("RGBA", (w, h), (0, 0, 0, 0))
        for y in range(h):
            for x in range(w):
                if dentro(x, y):
                    img.putpixel((x, y), giallo)
        img.save(cartella / f"cornice_{nome}.png")
    pezzo("nw", lato, lato, lambda x, y: x < bordo or y < bordo)
    pezzo("ne", lato, lato, lambda x, y: x >= lato - bordo or y < bordo)
    pezzo("sw", lato, lato, lambda x, y: x < bordo or y >= lato - bordo)
    pezzo("se", lato, lato, lambda x, y: x >= lato - bordo or y >= lato - bordo)
    pezzo("n", 1, lato, lambda x, y: y < bordo)
    pezzo("s", 1, lato, lambda x, y: y >= lato - bordo)
    pezzo("w", lato, 1, lambda x, y: x < bordo)
    pezzo("e", lato, 1, lambda x, y: x >= lato - bordo)
    pezzo("c", 1, 1, lambda x, y: False)


# --- I giochi di Pixellino ---------------------------------------------------------------------------------
CASETTA = [
    "......KKKK......",
    "....KKRRRRKK....",
    "..KKRRRRRRRRKK..",
    "KKRRRRRRRRRRRRKK",
    "KRRRRRRRRRRRRRRK",
    "KKKKKKKKKKKKKKKK",
    ".KCCCCCCCCCCCCK.",
    ".KCKKKCCCCKKKCK.",
    ".KCKAKCCCCKBKCK.",
    ".KCKKKCCCCKBKCK.",
    ".KCCCCCCCCKBKCK.",
    ".KCCCCCCCCKBKCK.",
    ".KKKKKKKKKKKKKK.",
]
STELLINA = [
    "....K....",
    "...KYK...",
    "...KYK...",
    "KKKKYKKKK",
    "KYYYYYYYK",
    ".KYYYYYK.",
    "..KYYYK..",
    ".KYYKYYK.",
    ".KYK.KYK.",
    ".KK...KK.",
]
PRESA = [
    "..KKKKKKKKKKKK..",
    ".KGGGGGGGGGGGGK.",
    "KGLKKKKKKKKKKGDK",
    "KGLKSSSSSSSSKGDK",
    "KGLKSSSSYYSSKGDK",
    "KGLKSSSYYSSSKGDK",
    "KGLKSSYYYYYSKGDK",
    "KGLKSSSSYYSSKGDK",
    "KGLKSSSYYSSSKGDK",
    "KGLKSSSYSSSSKGDK",
    "KGLKKKKKKKKKKGDK",
    "KGLGGGGGGGGGGGDK",
    "KGLGGKKKKKKGGGDK",
    "KGLGKWWWWWWKGGDK",
    "KGLGKWKWWKWKGGDK",
    "KGLGKWKWWKWKGGDK",
    "KGLGKWWWWWWKGGDK",
    "KGLGGKKKKKKGGGDK",
    "KGGGGGGGGGGGGGDK",
    "KDDDDDDDDDDDDDDK",
    ".KKKKKKKKKKKKKK.",
    "....KDDDDDDK....",
    "...KKKKKKKKKK...",
]
"""La colonnina per ricaricare Pixellino: lo schermo con il fulmine e la presa."""
CHIAVE = [
    ".KKKK.........",
    "KYYYYK........",
    "KY..YKKKKKKKKK",
    "KY..YYYYYYYYYK",
    "KYYYYKKKYKKKYK",
    ".KKKK..KYK.KYK",
    ".......KKK.KKK",
]
"""La chiave (Labirinto e L'arcobaleno), in tre colori."""
FIORE = [
    "...KKK...",
    "..KPPPK..",
    ".KKPPPKK.",
    "KPPKYKPPK",
    "KPPYYYPPK",
    "KPPKYKPPK",
    ".KKPPPKK.",
    "..KKGKK..",
    "....KGK..",
    "...KGK...",
]
"""Il fiore da toccare con l'arcobaleno."""
FORMA_NUVOLA = [
    "....KKKK........",
    "..KKWWWWKK.KKK..",
    ".KWWWWWWWWKWWWK.",
    "KWWWWWWWWWWWWWWK",
    "KWWWWWWWWWWWWWWK",
    "KGWWWWWWWWWWWWGK",
    ".KGGGGGGGGGGGGK.",
    "..KKKKKKKKKKKK..",
]
"""La nuvola che si sposta (Labirinto e L'arcobaleno)."""
MEDAGLIA = [
    "KKK......KKK",
    "KNNK....KNNK",
    ".KNNK..KNNK.",
    "..KNNKKNNK..",
    "...KNNNNK...",
    "..KKKKKKKK..",
    ".KYYYYYYYYK.",
    "KYYWYYYYYOYK",
    "KYWYYYYYYOYK",
    "KYYYYYYYYOYK",
    "KYYYYYYYOOYK",
    ".KYYOOOOOYK.",
    "..KKKKKKKK..",
]
"""La medaglia di un gioco completato (d'argento) e della sfida (d'oro)."""
SPUNTA = [
    ".........KK",
    "........KVK",
    ".......KVVK",
    "KK....KVVK.",
    "KVK..KVVK..",
    "KVVKKVVK...",
    ".KVVVVK....",
    "..KVVK.....",
    "...KK......",
]
"""La spunta verde (Esplora l'Italia: le regioni visitate; le stelline sono per le domande)."""
FIOCCO_ANELLO = [
    "..KKKKK...",
    ".KRWWRRK..",
    "KRWRRRRRK.",
    "KRRRRRRNRK",
    "KRRRNNNNRK",
    ".KRRRRRRRK",
    "..KKNNNRRK",
    "....KKKKK.",
]
"""L'anello sinistro del fiocco del pacco (il destro è lo specchio)."""


def pacco(colori, aperto=False):
    """Il pacco regalo (I regali di Pixellino), 28 x 26: il contorno solo fuori, dentro luci e ombre, così con
    pixel piccoli resta fine (richiesta del genitore, 27 dicembre: prima era 14 x 13, "a quadrettoni").
    colori: B scatola, L luce, D ombra, R nastro, N ombra del nastro, W riflesso, I l'interno del pacco aperto.
    Il pacco aperto ha la stessa misura (così aprendolo non si sposta)."""
    g = Griglia(28, 26)
    B, L, D, R, N, W = (colori[k] for k in "BLDRNW")
    g.rett(1, 12, 26, 25, CONTORNO)          # la scatola
    g.rett(2, 13, 25, 24, B)
    g.rett(2, 13, 2, 24, L)
    g.rett(22, 13, 25, 24, D)
    g.rett(2, 24, 25, 24, D)
    g.rett(3, 13, 25, 13, D)                 # l'ombra del coperchio
    g.rett(12, 13, 15, 24, R)                # il nastro, verticale e orizzontale
    g.rett(15, 13, 15, 24, N)
    g.rett(2, 17, 25, 19, R)
    g.rett(2, 19, 25, 19, N)
    g.rett(12, 17, 12, 18, W)
    if aperto:
        g.rett(1, 9, 26, 12, CONTORNO)       # l'interno, scuro, visto dall'alto
        g.rett(2, 10, 25, 11, colori["I"])
        return g
    g.rett(0, 7, 27, 12, CONTORNO)           # il coperchio
    g.rett(1, 8, 26, 11, B)
    g.rett(1, 8, 26, 8, L)
    g.rett(23, 9, 26, 11, D)
    g.rett(1, 11, 26, 11, D)
    g.rett(12, 8, 15, 11, R)
    g.rett(15, 8, 15, 11, N)
    g.rett(12, 8, 13, 8, W)
    for y, riga in enumerate(FIOCCO_ANELLO):  # il fiocco: due anelli e il nodo
        for x, ch in enumerate(riga):
            colore = {"K": CONTORNO, "R": R, "N": N, "W": W}.get(ch)
            if colore:
                g.punto(2 + x, y, colore)
                g.punto(25 - x, y, colore)
    g.rett(11, 3, 16, 7, CONTORNO)
    g.rett(12, 4, 15, 6, R)
    g.rett(15, 4, 15, 6, N)
    g.rett(12, 4, 13, 4, W)
    return g


ELFO = [
    "...........KKK....",
    "..........KYYYK...",
    "..........KYWYK...",
    ".........KHKKK....",
    "........KHHK......",
    ".......KHHHK......",
    "......KHHHHK......",
    ".....KHHHHHHK.....",
    "....KHHHHHHHHK....",
    "...KhhhhhhhhhhK...",
    "..K.KSSSSSSSSK.K..",
    "..KSKSSSSSSSSKSK..",
    "...KSSKSSSSKSSK...",
    "...KSSKSSSSKSSK...",
    "....KPSSSSSSPK....",
    "....KSSSmmSSSK....",
    ".....KSSSSSSK.....",
    "......KKKKKK......",
    "....KKTTTTTTKK....",
    "...KTKTTTTTTKTK...",
    "...KTKTTTTTTKTK...",
    "...KSKYYYYYYKSK...",
    "....KKTTTTTTKK....",
    ".....KTTTTTTK.....",
    ".....KTKTTKTK.....",
    ".....KGWKKWGK.....",
    ".....KWGKKGWK.....",
    ".....KGWKKWGK.....",
    "....KMMMKKMMMK....",
    "...KMMKK..KKMMK...",
]
"""L'elfetto che sposta i pacchi (I regali di Pixellino, idea del genitore, 27 dicembre): un personaggio nostro,
con il cappello verde a punta e il pon pon, le orecchie a punta, la tunica rossa con la cintura e le calze a
righe. Stessa densità di pixel dei pacchi."""
COLORI_ELFO = {"K": CONTORNO, "Y": "#ffd166", "W": BIANCO, "H": "#06d6a0", "h": "#05a57b", "S": "#ffd7b5",
               "P": "#ff8fab", "m": "#c2304f", "T": "#ef476f", "G": "#06d6a0", "M": "#8b5a3c"}


def elfo(passo=0, porta=False):
    """L'elfetto: passo 0 fermo, 1 e 2 un piede alzato (la camminata); porta: le braccia alzate per tenere un
    pacco sopra la testa."""
    r = [list(riga) for riga in ELFO]
    if porta:
        for y in range(18, 22):              # via le braccia lungo i fianchi
            for x in (3, 14):
                r[y][x] = "."
            r[y][4] = r[y][13] = "K"
        for y in range(9, 19):               # le braccia in alto, fuori dalle orecchie
            r[y][1] = r[y][16] = "K"
            r[y][2] = r[y][15] = "T"
            if r[y][3] == ".":
                r[y][3] = "K"
            if r[y][14] == ".":
                r[y][14] = "K"
        for x in (1, 2, 3, 14, 15, 16):      # le mani
            r[7][x] = "K"
            r[8][x] = "S" if x in (2, 15) else "K"
    if passo:                                # un piede alzato di due righe
        lato = range(3, 9) if passo == 1 else range(9, 15)
        for y in range(25, len(r)):
            for x in lato:
                r[y][x] = r[y + 2][x] if y + 2 < len(r) else "."
    return figura(["".join(riga) for riga in r], COLORI_ELFO)
PALLA = [
    "...KKKKKK...",
    "..KRRRRRRK..",
    ".KRWRRRRRRK.",
    "KRWRRRRRRRRK",
    "KYYYYYYYYYYK",
    "KYYYYYYYYYYK",
    "KBBBBBBBBBBK",
    "KBBBBBBBBBBK",
    "KRRRRRRRRRRK",
    ".KRRRRRRRRK.",
    "..KRRRRRRK..",
    "...KKKKKK...",
]
ORSETTO = [
    ".KK......KK.",
    "KMMK....KMMK",
    "KMLMKKKKMLMK",
    ".KMMMMMMMMK.",
    ".KMMKMMKMMK.",
    ".KMMMLLMMMK.",
    ".KMMLKKLMMK.",
    "..KMMLLMMK..",
    ".KKMMMMMMKK.",
    "KMMKMLLMKMMK",
    "KMMKLLLLKMMK",
    ".KKMMMMMMKK.",
    "..KMMKKMMK..",
    "..KKK..KKK..",
]
MACCHININA = [
    "....KKKKK.....",
    "...KAAKAAK....",
    "..KAAAKAAAK...",
    "KKRRRRRRRRRKK.",
    "KRRRRRRRRRRRRK",
    "KRWRRRRRRRRRYK",
    "KRRRKKKRRRRKKK",
    ".KGGGK..KGGGK.",
    ".KGWGK..KGWGK.",
    "..KKK....KKK..",
]
AQUILONE = [
    ".....K.....",
    "....KRK....",
    "...KRRYK...",
    "..KRRRYYK..",
    ".KRRRRYYYK.",
    "KKKKKKKKKKK",
    ".KBBBBGGGK.",
    "..KBBBGGK..",
    "...KBBGK...",
    "....KBK....",
    ".....K.....",
    "......K....",
    ".....KPK...",
    "......K....",
    ".....K.....",
    "....KPK....",
    ".....K.....",
]
LIBRO = [
    ".KKKKKKKKKK.",
    "KBBBBBBBBBWK",
    "KBYYYYYYBBWK",
    "KBYKKKKYBBWK",
    "KBYYYYYYBBWK",
    "KBBBBBBBBBWK",
    "KBBBBBBBBBWK",
    "KBBBBBBBBBWK",
    "KBBBBBBBBBWK",
    "KDDDDDDDDDWK",
    ".KKKKKKKKKK.",
]
PAPERELLA = [
    "...KKK...",
    "..KYYYK..",
    "..KYKYOO.",
    "K.KYYYK..",
    "KYKKYYK..",
    "KYYYYYYK.",
    ".KYYWYYK.",
    "..KKKKK..",
]
"""I giocattoli nei pacchi (I regali di Pixellino); la paperella è quella dei laghetti dell'arcobaleno."""
FRECCIA = [
    ".....KK....",
    ".....KYK...",
    "KKKKKKYYK..",
    "KYYYYYYYYK.",
    "KYYYYYYYYYK",
    "KYYYYYYYYK.",
    "KKKKKKYYK..",
    ".....KYK...",
    ".....KK....",
]
"""La freccia di Programma Pixellino (verso destra; il gioco la gira)."""
PILA = [
    "KKKKKKKKKKKKKKK..",
    "KWWWWWWWWWWWWWKK.",
    "KWGGWGGWGGWYYWKKK",
    "KWGGWGGWGGWYYWKWK",
    "KWGGWGGWGGWYYWKWK",
    "KWGGWGGWGGWYYWKKK",
    "KWWWWWWWWWWWWWKK.",
    "KKKKKKKKKKKKKKK..",
]
"""La pila di Ricarica la colonnina (per il menu): tre decine verdi e un po' di unità blu, come nel gioco."""
FORMA_CUORE = [
    ".KK.KK.",
    "KPPKPPK",
    "KPPPPPK",
    ".KPPPK.",
    "..KPK..",
    "...K...",
]


# --- I giocattoli dei regali, a pixel piccoli --------------------------------------------------------
# Disegnati come i pacchi (richiesta del genitore, 27 dicembre): forme calcolate, il contorno solo fuori
# (contorna) e dentro la luce in alto a sinistra e l'ombra in basso a destra (dipingi). Sono disegni a parte
# ("regalo-palla"...): fiore, chiave, stellina, cuore e paperella di prima servono anche negli altri giochi.
def disco(cx, cy, r):
    return {(x, y) for y in range(int(cy - r) - 1, int(cy + r) + 2) for x in range(int(cx - r) - 1, int(cx + r) + 2)
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r}

def ellisse(cx, cy, rx, ry):
    return {(x, y) for y in range(int(cy - ry) - 1, int(cy + ry) + 2) for x in range(int(cx - rx) - 1, int(cx + rx) + 2)
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1}

def poligono(punti):
    xs, ys = [p[0] for p in punti], [p[1] for p in punti]
    dentro = set()
    for y in range(int(min(ys)) - 1, int(max(ys)) + 2):
        for x in range(int(min(xs)) - 1, int(max(xs)) + 2):
            px, py, c = x + 0.5, y + 0.5, False
            for (x1, y1), (x2, y2) in zip(punti, punti[1:] + punti[:1]):
                if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
                    c = not c
            if c:
                dentro.add((x, y))
    return dentro

def rett_pieno(x0, y0, x1, y1):
    return {(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)}

# --- colore con luce in alto a sinistra e ombra in basso a destra -----------------------------------
def dipingi(g, forma, tavolozza, ombra=2, luce=1, contorno_forma=None):
    """tavolozza: (base, luce, ombra) oppure una funzione (x, y) -> (base, luce, ombra). L'ombra va sui pixel
    vicini al bordo in basso a destra di 'contorno_forma' (di solito la forma stessa), la luce in alto a sinistra."""
    bordo = contorno_forma or forma
    for (x, y) in forma:
        base, chiaro, scuro = tavolozza(x, y) if callable(tavolozza) else tavolozza
        colore = base
        if any((x + k, y + k) not in bordo or (x + k, y) not in bordo and k == 1 or (x, y + k) not in bordo
               for k in range(1, ombra + 1)):
            colore = scuro
        elif luce and any((x - k, y - k) not in bordo for k in range(1, luce + 1)) and \
                ((x - 1, y) not in bordo or (x, y - 1) not in bordo):
            colore = chiaro
        g.punto(x, y, colore)

ROSSO = ("#ef476f", "#f7859f", "#c2304f")
GIALLO = ("#ffd166", "#ffe4a3", "#e0a526")
AZZURRO = ("#4cc9f0", "#8fdff7", "#2a9ec4")
VERDE = ("#06d6a0", "#6ee8c6", "#05a57b")
VIOLA = ("#9b5de5", "#c4a3f2", "#7341b8")
BIANCHI = ("#ffffff", "#ffffff", "#d7dbe6")
MARRONE = ("#b07a46", "#cf9b66", "#8a5a2e")
CHIARO = ("#e3b98a", "#f2d4b0", "#c99a68")
GRIGIO = ("#5c5f73", "#7d8196", "#3f4152")
ORO = ("#ffd166", "#fff0c2", "#d99a1e")
ROSA = ("#ff8fab", "#ffc2d1", "#e0607e")
BLU = ("#4361ee", "#6f88f5", "#2c3fa8")
ARANCIO = ("#f78c6b", "#fbb49c", "#d8643f")

def finisci(g):
    return contorna(pulisci(g))

def palla():
    g = Griglia(26, 26)
    f = disco(13, 13, 11)
    def spicchio(x, y):
        a = math.atan2(y + 0.5 - 13, x + 0.5 - 13)
        if (x + 0.5 - 13) ** 2 + (y + 0.5 - 13) ** 2 < 3:
            return BIANCHI
        return (ROSSO, GIALLO, AZZURRO, ROSSO, GIALLO, AZZURRO)[int((a + math.pi / 2) / (2 * math.pi) * 6) % 6]
    dipingi(g, f, spicchio)
    for p in disco(8.5, 8, 2):
        g.punto(*p, BIANCO)
    return finisci(g)

def orsetto():
    g = Griglia(26, 28)
    corpo = ellisse(13, 20, 6.5, 6)
    braccia = disco(6, 18, 2.8) | disco(20, 18, 2.8)
    piedi = disco(8, 25, 2.8) | disco(18, 25, 2.8)
    orecchie = disco(6.5, 4.5, 3.2) | disco(19.5, 4.5, 3.2)
    testa = disco(13, 9.5, 7.2)
    for parte in (braccia, piedi, corpo, orecchie):
        dipingi(g, parte, MARRONE)
    dipingi(g, ellisse(13, 21, 3.6, 3.6), CHIARO, ombra=1)
    for parte in (disco(8, 25.5, 1.4), disco(18, 25.5, 1.4), disco(6.5, 4.8, 1.5), disco(19.5, 4.8, 1.5)):
        dipingi(g, parte, CHIARO, ombra=0, luce=0)
    dipingi(g, testa, MARRONE)
    dipingi(g, ellisse(13, 12.5, 3.6, 2.6), CHIARO, ombra=1)
    for x, y in ((9, 8), (9, 9), (16, 8), (16, 9), (12, 11), (13, 11), (12, 12), (13, 12)):
        g.punto(x, y, CONTORNO)
    g.punto(12, 11, "#5a3d2b")
    return finisci(g)

def macchinina():
    g = Griglia(30, 20)
    cabina = poligono([(7, 8), (10.5, 2), (19.5, 2), (23, 8)])
    carrozzeria = rett_pieno(1, 8, 28, 14) - {(1, 8), (28, 8), (1, 14), (28, 14)}
    dipingi(g, cabina, ROSSO, ombra=1)
    dipingi(g, poligono([(9.2, 8), (11.6, 3.5), (14.6, 3.5), (14.6, 8)]), ("#bde0fe", "#e6f3ff", "#8ec5f5"), ombra=1)
    dipingi(g, poligono([(15.8, 8), (15.8, 3.5), (18.6, 3.5), (21, 8)]), ("#bde0fe", "#e6f3ff", "#8ec5f5"), ombra=1)
    dipingi(g, carrozzeria, ROSSO)
    for x, y in ((15, 9), (15, 10), (15, 11), (15, 12)):
        g.punto(x, y, "#c2304f")
    dipingi(g, rett_pieno(26, 9, 27, 10), GIALLO, ombra=0)
    dipingi(g, rett_pieno(2, 9, 2, 10), ("#ffb703", "#ffb703", "#ffb703"), ombra=0, luce=0)
    for cx in (8, 21):
        dipingi(g, disco(cx, 15, 3.6), GRIGIO)
        dipingi(g, disco(cx, 15, 1.4), ("#dfe3ec", "#ffffff", "#b8bccb"), ombra=0)
    return finisci(g)

def aquilone():
    g = Griglia(24, 36)
    cx, cy = 12, 11
    vela = poligono([(12, 0.5), (22, 10), (12, 22), (2, 10)])
    def quarto(x, y):
        alto, sinistra = y + 0.5 < 10.2, x + 0.5 < 12
        return {(True, True): ROSSO, (True, False): GIALLO, (False, True): AZZURRO, (False, False): VERDE}[(alto, sinistra)]
    dipingi(g, vela, quarto)
    for y in range(1, 22):
        g.punto(12, y, "#8a5a2e")
    for x in range(3, 22):
        g.punto(x, 10, "#8a5a2e")
    coda = [(12, 22), (12, 23), (13, 24), (13, 25), (13, 26), (12, 27), (11, 28), (11, 29), (11, 30), (12, 31),
            (13, 32), (13, 33)]
    for x, y in coda:
        g.punto(x, y, CONTORNO)
    for cx, cy in ((13, 25.5), (11, 30.5)):           # due fiocchi sulla coda
        dipingi(g, poligono([(cx - 5, cy - 2.5), (cx + 0.5, cy), (cx - 5, cy + 2.5)]), VIOLA, ombra=1)
        dipingi(g, poligono([(cx + 5.5, cy - 2.5), (cx, cy), (cx + 5.5, cy + 2.5)]), VIOLA, ombra=1)
    return finisci(g)

def libro():
    g = Griglia(24, 28)
    dipingi(g, rett_pieno(4, 1, 21, 22), BIANCHI, ombra=0)                     # le pagine (si vedono a destra e sotto)
    for y in range(3, 22, 2):
        g.punto(21, y, "#c9cddc")
    copertina = rett_pieno(2, 0, 19, 21)
    dipingi(g, copertina, BLU)
    dipingi(g, rett_pieno(2, 0, 4, 21), ("#2c3fa8", "#3a50c4", "#1f2e80"), ombra=0, luce=0)   # il dorso
    dipingi(g, rett_pieno(8, 5, 16, 10), GIALLO, ombra=1)                    # l'etichetta del titolo
    for x in range(10, 15):
        g.punto(x, 7, CONTORNO)
    for x in range(10, 13):
        g.punto(x, 9 - 0, "#c28a1e")
    dipingi(g, rett_pieno(15, 21, 16, 25) - {(15, 25), (16, 25)} | {(15, 25)}, ROSSO, ombra=0)   # il segnalibro
    return finisci(g)

def paperella():
    g = Griglia(28, 24)
    coda = poligono([(2, 9), (7, 13), (3, 15)])
    corpo = ellisse(13, 16, 10.5, 6)
    testa = disco(17, 8, 5.4)
    dipingi(g, coda | corpo, GIALLO, contorno_forma=coda | corpo)
    dipingi(g, testa, GIALLO)
    dipingi(g, ellisse(24, 9, 3.2, 1.7), ARANCIO, ombra=1)
    for x in range(22, 27):
        g.punto(x, 10, "#d8643f")
    dipingi(g, ellisse(11, 15.5, 4.5, 2.6), ("#ffc94a", "#ffe08a", "#e0a526"), ombra=1, luce=0)
    g.punto(18, 6, CONTORNO); g.punto(18, 7, CONTORNO); g.punto(19, 6, BIANCO)
    return finisci(g)

def fiore():
    g = Griglia(24, 30)
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        dipingi(g, disco(12 + 5.6 * math.cos(a), 10 + 5.6 * math.sin(a), 3.8), ROSA)
    dipingi(g, disco(12, 10, 3.2), GIALLO, ombra=1)
    dipingi(g, rett_pieno(11, 16, 12, 29), VERDE, ombra=1, luce=0)
    dipingi(g, poligono([(11, 24), (4, 19), (6, 25)]), VERDE, ombra=1)
    dipingi(g, poligono([(13, 22), (20, 17), (18, 23)]), VERDE, ombra=1)
    return finisci(g)

def chiave():
    g = Griglia(30, 16)
    anello = disco(7, 8, 6) - disco(7, 8, 2.6)
    asta = rett_pieno(12, 6, 28, 9)
    denti = rett_pieno(20, 10, 22, 12) | rett_pieno(25, 10, 27, 13)
    dipingi(g, anello | asta | denti, ORO)
    return finisci(g)

def stellina():
    g = Griglia(26, 26)
    punti = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 12 if k % 2 == 0 else 5
        punti.append((13 + r * math.cos(a), 13.8 + r * math.sin(a)))
    dipingi(g, poligono(punti), ORO)
    return finisci(g)

def cuore():
    g = Griglia(26, 26)
    f = set()
    for y in range(26):
        for x in range(26):
            u, v = (x + 0.5 - 13) / 10, -(y + 0.5 - 13.5) / 10
            if (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0:
                f.add((x, y))
    dipingi(g, f, ROSA)
    for p in disco(7.5, 6.5, 1.8):
        g.punto(*p, "#ffe1ea")
    return finisci(g)

GIOCATTOLI_FINI = {"palla": palla, "orsetto": orsetto, "macchinina": macchinina, "aquilone": aquilone, "libro": libro,
         "paperella": paperella, "fiore": fiore, "chiave": chiave, "stellina": stellina, "cuore": cuore}


# --- Le cartelle di Pixellino -----------------------------------------------------------------------
# Come i regali: forme calcolate, il contorno solo fuori, luce in alto a sinistra e ombra in basso a destra.
# Le icone dei file (foglio, foto) hanno lo spazio vuoto per la figurina, che il gioco disegna sopra.
CARTONE = ("#d9a066", "#ebbd8a", "#b07a46")
GIALLO_SCURO = ("#e0a526", "#f0c060", "#c28a1e")
CIELO_FOTO = ("#bde0fe", "#e6f3ff", "#8ec5f5")

def scatola():
    """La scatola di cartone aperta, vista davanti (34 x 30): i primi livelli, nella cameretta. Davanti il
    cartellino bianco, dove il gioco disegna che cosa ci va."""
    g = Griglia(34, 30)
    dipingi(g, rett_pieno(4, 6, 29, 10), ("#8a5a2e", "#8a5a2e", "#6e4622"), ombra=0, luce=0)   # l'interno
    dipingi(g, poligono([(4, 10), (1, 3), (10, 5), (12, 10)]), CARTONE, ombra=1)               # le alette
    dipingi(g, poligono([(30, 10), (33, 3), (24, 5), (22, 10)]), CARTONE, ombra=1)
    dipingi(g, rett_pieno(2, 10, 31, 28), CARTONE)
    for x in range(3, 31):                                                                     # lo scotch
        g.punto(x, 11, "#c99a68")
    dipingi(g, rett_pieno(7, 14, 26, 26), BIANCHI, ombra=1)                                    # il cartellino
    return finisci(g)

def cartella(aperta=False):
    """La cartella gialla (32 x 26), con la linguetta. Aperta (quando ci passa sopra una cosa trascinata) il
    davanti si piega in avanti e si vede il dentro."""
    g = Griglia(32, 26)
    dipingi(g, rett_pieno(1, 1, 12, 5) - {(1, 1), (12, 1)}, GIALLO_SCURO, ombra=0)
    dipingi(g, rett_pieno(1, 4, 30, 23), GIALLO_SCURO, ombra=1)
    if aperta:
        dipingi(g, rett_pieno(3, 6, 28, 12), BIANCHI, ombra=0, luce=0)                         # un foglio dentro
        fronte = poligono([(5, 11), (31.5, 11), (29, 24.5), (1, 24.5)])
    else:
        fronte = rett_pieno(1, 7, 30, 23)
    dipingi(g, fronte, GIALLO)
    return finisci(g)

def foglio():
    """Il file di un disegno (26 x 30): un foglio bianco con l'angolo piegato; il disegno lo mette il gioco."""
    g = Griglia(26, 30)
    forma = poligono([(1, 1), (18, 1), (24.5, 7.5), (24.5, 28.5), (1, 28.5)])
    dipingi(g, forma, BIANCHI)
    dipingi(g, poligono([(18, 1), (18, 7.5), (24.5, 7.5)]), ("#d7dbe6", "#d7dbe6", "#b8bccb"), ombra=0, luce=0)
    return finisci(g)

def foto():
    """Il file di una foto (28 x 28): la cornice bianca e dentro il cielo, il prato sotto; la figura la mette
    il gioco."""
    g = Griglia(28, 28)
    dipingi(g, rett_pieno(1, 1, 26, 26), BIANCHI)
    dipingi(g, rett_pieno(4, 4, 23, 19), CIELO_FOTO, ombra=0, luce=0)
    dipingi(g, rett_pieno(4, 17, 23, 19), VERDE, ombra=0, luce=0)
    for x in range(4, 24):
        g.punto(x, 3, "#b8bccb")
        g.punto(x, 20, "#e6e9f0")
    for y in range(3, 21):
        g.punto(3, y, "#b8bccb")
    return finisci(g)

def nota():
    """Il file di una canzone (26 x 28): due note legate, viola."""
    g = Griglia(26, 28)
    gambi = rett_pieno(9, 4, 10, 21) | rett_pieno(21, 2, 22, 19)
    trave = poligono([(9, 4.5), (23, 0.5), (23, 5.5), (9, 9.5)])
    teste = ellisse(6.5, 22, 4.2, 3.4) | ellisse(18.5, 20, 4.2, 3.4)
    dipingi(g, gambi | trave | teste, VIOLA)
    return finisci(g)

def busta():
    """Il file di una lettera (30 x 22): la busta bianca chiusa, con il francobollo."""
    g = Griglia(30, 22)
    dipingi(g, rett_pieno(1, 1, 28, 20), BIANCHI)
    for x, y in ((x, y) for x in range(1, 29) for y in range(1, 21)):
        if abs(y - 1 - (x - 1) * 0.5) < 0.6 and x <= 15 or abs(y - 1 - (28 - x) * 0.5) < 0.6 and x >= 14:
            g.punto(x, y, "#b8bccb")                                                           # la piega
    dipingi(g, rett_pieno(21, 3, 26, 8), ROSA, ombra=1)                                        # il francobollo
    return finisci(g)

def gatto():
    """La testa di un gatto (26 x 24), arancione, per le foto."""
    g = Griglia(26, 24)
    orecchie = poligono([(3, 1), (11, 6), (4, 11)]) | poligono([(23, 1), (15, 6), (22, 11)])
    dipingi(g, orecchie, ARANCIO, ombra=1)
    dipingi(g, poligono([(5, 4), (9, 7), (5.5, 9)]) | poligono([(21, 4), (17, 7), (20.5, 9)]), ROSA, ombra=0, luce=0)
    dipingi(g, ellisse(13, 14, 10, 8.5), ARANCIO)
    dipingi(g, ellisse(13, 18, 4.5, 3), ("#ffe4d1", "#ffffff", "#f2c7a8"), ombra=1, luce=0)
    for x, y in ((8, 12), (8, 13), (18, 12), (18, 13)):
        g.punto(x, y, CONTORNO)
    g.punto(12, 16, ROSSO[2]); g.punto(13, 16, ROSSO[2])
    for x in (12, 14):
        g.punto(x, 18, CONTORNO)
    g.punto(13, 17, CONTORNO)
    finisci(g)
    for y in (15, 18):                                                     # i baffi, dopo il contorno: sottili
        for x in (0, 1, 2):
            g.punto(x, y, CONTORNO)
            g.punto(25 - x, y, CONTORNO)
    return g

def cane():
    """La testa di un cane (28 x 24), marrone chiaro con le orecchie scure che pendono, per le foto."""
    g = Griglia(28, 24)
    dipingi(g, ellisse(14, 12, 9, 9.5), CHIARO)
    orecchie = ellisse(4.5, 11, 3.5, 7.5) | ellisse(23.5, 11, 3.5, 7.5)
    dipingi(g, orecchie, MARRONE)
    dipingi(g, ellisse(14, 17, 5, 4), ("#fff3e6", "#ffffff", "#f0d9bf"), ombra=1, luce=0)
    dipingi(g, ellisse(14, 15, 2, 1.4), GRIGIO, ombra=0)
    for x, y in ((10, 10), (10, 11), (18, 10), (18, 11)):
        g.punto(x, y, CONTORNO)
    for x in (13, 14):
        g.punto(x, 17, CONTORNO)
    for x, y in ((12, 18), (15, 18)):
        g.punto(x, y, CONTORNO)
    dipingi(g, rett_pieno(13, 19, 14, 21), ROSA, ombra=0, luce=0)                              # la lingua
    return finisci(g)

def pesce():
    """Un pesciolino azzurro (28 x 20), di lato, per le foto."""
    g = Griglia(28, 20)
    coda = poligono([(1, 3), (8, 10), (1, 17)])
    corpo = ellisse(16, 10, 10, 7)
    dipingi(g, coda | corpo, AZZURRO, contorno_forma=coda | corpo)
    dipingi(g, poligono([(12, 3.5), (17, 0.5), (19, 4)]), AZZURRO, ombra=0)                    # la pinna
    for y in range(5, 16):
        g.punto(11, y, "#2a9ec4")
    g.punto(21, 8, CONTORNO); g.punto(21, 9, CONTORNO); g.punto(22, 8, BIANCO)
    for x in (23, 24):
        g.punto(x, 12, CONTORNO)
    return finisci(g)

def cestino(pieno=False):
    """Il cestino (28 x 32): azzurro, con le righe; pieno, ne escono i fogli appallottolati."""
    g = Griglia(28, 32)
    if pieno:
        for cx, cy, r in ((9, 7, 4), (17, 6, 4.5), (13, 4, 3.5)):
            dipingi(g, disco(cx, cy, r), BIANCHI, ombra=1)
    corpo = poligono([(3, 10), (25, 10), (22.5, 30.5), (5.5, 30.5)])
    dipingi(g, corpo, AZZURRO)
    for x in (9, 14, 19):
        for y in range(13, 29):
            g.punto(x, y, "#2a9ec4")
    dipingi(g, rett_pieno(1, 8, 26, 10), ("#2a9ec4", "#4cc9f0", "#1f7fa0"), ombra=0)          # il bordo
    return finisci(g)

def scarabocchio():
    """Uno scarabocchio (24 x 24): righe storte di tre colori, per il disegno da buttare nel cestino."""
    g = Griglia(24, 24)
    caso = random.Random(5)
    for colore in ("#ef476f", "#4361ee", "#3f9a47"):
        x, y = caso.uniform(3, 20), caso.uniform(3, 20)
        for _ in range(7):
            nx, ny = min(21, max(2, x + caso.uniform(-12, 12))), min(21, max(2, y + caso.uniform(-12, 12)))
            linea(g, round(x), round(y), round(nx), round(ny), colore)      # due volte: un tratto di pennarello
            linea(g, round(x) + 1, round(y), round(nx) + 1, round(ny), colore)
            x, y = nx, ny
    return g

CARTELLE_FINI = {"scatola": scatola, "cartella": cartella, "cartella-aperta": lambda: cartella(aperta=True),
                 "foglio": foglio, "foto": foto, "nota": nota, "busta": busta,
                 "gatto": gatto, "cane": cane, "pesce": pesce,
                 "cestino": cestino, "cestino-pieno": lambda: cestino(pieno=True), "scarabocchio": scarabocchio}
"""I disegni delle Cartelle di Pixellino (gioca/cartelle.py)."""


# --- La modalità avventura: il castello (la mappa la disegna grafica/mappa_avventura.py) ---------------
CASTELLO = [
    "...R.........R.........R....",
    "...RR........RR........RR...",
    "...K.........K.........K....",
    ".KKKKK.....KKKKKK.....KKKKK.",
    ".KWWWK.....KWWWWK.....KWWWK.",
    ".KWWWKK.K.KKWWWWKK.K.KKWWWK.",
    ".KWKWKKKKKKKWKKWKKKKKKKWKWK.",
    ".KWKWKWWWWWKWKKWKWWWWWKWKWK.",
    ".KWWWKWWWWWKWWWWKWWWWWKWWWK.",
    ".KWWWKWWWWWKWWWWKWWWWWKWWWK.",
    ".KWWWKWKWKWKWWWWKWKWKWKWWWK.",
    ".KWWWKWKWKWKWWWWKWKWKWKWWWK.",
    ".KWWWKWWWWWKWWWWKWWWWWKWWWK.",
    ".KWWWKWWWWWWWKKWWWWWWWKWWWK.",
    ".KWWWKWWWWWWKBBKWWWWWWKWWWK.",
    ".KWWWKWWWWWWKBBKWWWWWWKWWWK.",
    ".KDDDKDDDDDDKBBKDDDDDDKDDDK.",
    ".KKKKKKKKKKKKKKKKKKKKKKKKKK.",
]


# --- La modalità avventura: Sbuffo, il draghetto guardiano del mondo 1 (progetto-avventura.md, punto 8) -----
# Rotondo come Pixellino, un po' più grande (48 x 46): viola con la pancia gialla, ali arancioni, corna crema.
# Le pose: triste (ha perso il fuoco: solo uno sbuffo di fumo), normale, felice, fuoco (ritrovato: la fiammata
# va di lato, verso la lanterna, mai verso qualcuno; la fiammata è un disegno a parte, "fiammata").
DRAGO_CORPO, DRAGO_OMBRA, DRAGO_LUCE = "#9d7fe0", "#7859c2", "#c3adf6"
DRAGO_PANCIA, DRAGO_PANCIA_RIGA = "#ffd98a", "#e6b35c"
DRAGO_ALI, DRAGO_ALI_OMBRA, DRAGO_CORNA = "#ff9f6b", "#de7446", "#f2e8cf"
DRAGO_FUMO, DRAGO_FUMO_SCURO = "#d8d8e0", "#a9a9b8"
DRAGO_FUOCO = ("#ffe066", "#ffa62b", "#ef476f")
POSE_DRAGO = ("triste", "normale", "felice", "fuoco")


def pezzo_del_drago(g, pixel, colore, ombra=None, luce=None, contorno=CONTORNO):
    """Un pezzo con il suo contorno, che copre i pezzi dietro; ombra in basso a destra, luce in alto a sinistra."""
    for x, y in pixel:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in pixel:
                g.punto(x + dx, y + dy, contorno)
    xs, ys = [q[0] for q in pixel], [q[1] for q in pixel]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    w, h = max(1, max(xs) - min(xs)), max(1, max(ys) - min(ys))
    for x, y in pixel:
        k = (x - cx) / w + (y - cy) / h
        g.punto(x, y, ombra if ombra and k > 0.32 else luce if luce and k < -0.42 else colore)


def drago(posa="normale"):
    g = Griglia(48, 46)
    p = pezzo_del_drago
    punta = 14 if posa != "triste" else 20          # triste: le ali giù
    for verso in (-1, 1):                           # le ali, dietro
        cx = 24 + verso * 13
        ala = poligono([(24 + verso * 6, 27), (cx + verso * 8, punta), (cx + verso * 10, 22), (cx + verso * 7, 25),
                        (cx + verso * 8, 29), (cx + verso * 3, 30), (24 + verso * 6, 33)])
        p(g, ala, DRAGO_ALI, DRAGO_ALI_OMBRA)
        for t in (0.35, 0.65):                      # le stecche dell'ala
            x0, y0, x1, y1 = 24 + verso * 6, 28, cx + verso * 8, punta + 2
            for k in range(1, 7):
                q = (round(x0 + (x1 - x0) * t * k / 6 + verso * k * t), round(y0 + (y1 - y0) * k / 6 + k * t * 1.2))
                if q in ala:
                    g.punto(*q, DRAGO_ALI_OMBRA)
    coda = set()                                    # la coda, a destra, con la punta
    for k in range(12):
        coda |= ellisse(33 + k * 0.9, 41 - k * 0.55 - (k > 7) * (k - 7) * 0.8, 2.6 - k * 0.1, 2.2 - k * 0.08)
    p(g, coda, DRAGO_CORPO, DRAGO_OMBRA)
    p(g, poligono([(42, 30), (46, 28), (45, 34)]), DRAGO_ALI, DRAGO_ALI_OMBRA)
    p(g, ellisse(24, 34, 11, 10), DRAGO_CORPO, DRAGO_OMBRA, DRAGO_LUCE)       # il corpo e la pancia
    pancia = ellisse(24, 36, 7, 7.5)
    p(g, pancia, DRAGO_PANCIA)
    for y in (33, 36, 39):
        for x in range(18, 31):
            if (x, y) in pancia and (x, y - 1) in pancia:
                g.punto(x, y, DRAGO_PANCIA_RIGA)
    for x in (17, 31):                              # i piedi, con le unghie
        p(g, ellisse(x, 43, 4.2, 2.6), DRAGO_CORPO, DRAGO_OMBRA)
        for dx in (-2, 0, 2):
            g.punto(x + dx, 44, DRAGO_CORNA)
    for verso in (-1, 1):                           # le braccine (felice: in alto)
        braccio = ellisse(24 + verso * 12, 25, 2.2, 3.6) if posa == "felice" else ellisse(24 + verso * 9, 34, 2.4, 3.4)
        p(g, braccio, DRAGO_CORPO, DRAGO_OMBRA)
    for verso in (-1, 1):                           # le corna
        p(g, poligono([(24 + verso * 5.5, 6), (24 + verso * 10.5, -0.5), (24 + verso * 12, 1.5), (24 + verso * 10.5, 7)]),
          DRAGO_CORNA)
    p(g, ellisse(24, 13, 13, 10.5), DRAGO_CORPO, DRAGO_OMBRA, DRAGO_LUCE)     # la testa, grande e tonda
    for x, y in ((20, 3), (24, 2), (28, 3)):        # la cresta
        p(g, poligono([(x - 1.5, y + 2), (x + 0.5, y - 1.5), (x + 2, y + 2)]), DRAGO_ALI, DRAGO_ALI_OMBRA)
    p(g, ellisse(24, 18.3, 7, 3.9), DRAGO_LUCE, DRAGO_CORPO, contorno=DRAGO_OMBRA)   # il muso
    for x in (22, 26):
        g.punto(x, 16, CONTORNO)                    # le narici
    for x in (18, 30):                              # gli occhi
        if posa == "felice":                        # chiusi dalla gioia
            for dx, dy in ((-3, 1), (-2, 0), (-1, -1), (0, -1), (1, 0), (2, 1)):
                g.punto(x + dx, 12 + dy, CONTORNO); g.punto(x + dx, 13 + dy, CONTORNO)
            continue
        p(g, ellisse(x, 12, 2.8, 3.4), BIANCO)
        g.rett(x - 1, 11, x, 13, CONTORNO)
        g.punto(x - 1, 11, BIANCO)                  # il riflesso
        if posa == "triste":                        # la palpebra giù e il sopracciglio triste
            g.rett(x - 2, 9, x + 2, 10, DRAGO_CORPO)
            g.rett(x - 2, 10, x + 2, 10, CONTORNO)
            dx = 1 if x < 24 else -1
            for q in ((x + 2 * dx, 7), (x + dx, 7), (x, 8), (x - dx, 8)):
                g.punto(*q, CONTORNO)
    for x in (14, 34):                              # le guance
        g.rett(x - 1, 16, x + 1, 16, GUANCE)
    if posa == "triste":                            # la bocca
        for dx, dy in ((-2, 1), (-1, 0), (0, 0), (1, 0), (2, 1)):
            g.punto(24 + dx, 19 + dy, CONTORNO)
        for cx, cy, r in ((39, 18, 1.6), (42, 15, 2.2), (44.5, 11, 1.8)):    # lo sbuffo di fumo
            p(g, ellisse(cx, cy, r, r), DRAGO_FUMO, DRAGO_FUMO_SCURO)
    elif posa in ("felice", "fuoco"):
        g.rett(21, 18, 27, 18, CONTORNO)
        g.rett(21, 19, 27, 20, "#a8344f")
        g.rett(22, 21, 26, 21, CONTORNO)
        for q in ((20, 19), (28, 19), (21, 21), (27, 21)):
            g.punto(*q, CONTORNO)
        g.rett(23, 20, 25, 20, GUANCE)
    else:
        for dx, dy in ((-3, 0), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1), (3, 0)):
            g.punto(24 + dx, 19 + dy, CONTORNO)
    return pulisci(g)


def fiammata():
    """La fiammata di Sbuffo, verso destra (16 x 11): si mette accanto al muso del drago nella posa "fuoco"."""
    g = Griglia(16, 11)
    for colore, (lungo, alto) in zip(DRAGO_FUOCO[::-1], ((15, 5), (11, 3.5), (6, 2))):
        for x, y in poligono([(0, 5.5 - alto * 0.5), (lungo * 0.5, 5.5 - alto), (lungo * 0.8, 5.5 - alto * 0.8), (lungo, 5.5),
                               (lungo * 0.8, 5.5 + alto * 0.8), (lungo * 0.5, 5.5 + alto), (0, 5.5 + alto * 0.5)]):
            g.punto(x, y, colore)
    return contorna(pulisci(g))


def figura(forma, colori):
    g = Griglia(len(forma[0]), len(forma))
    forma_a(g, forma, 0, 0, colori)
    return pulisci(g)


# --- Gli ostacoli dell'arcobaleno (montagne e alberi), disegnati con qualche regola invece che a mano ----
NEVE_OMBRA = "#cfdcf0"
ROCCIA = ("#c9ccd8", "#a3a7b8", "#7d8296", "#62677c")    # dalla più chiara (al sole) alla più scura
FOGLIE = ("#9be07f", "#62c25e", "#3f9a47", "#2f7a3a")     # idem
PINO = ("#5fb873", "#3e9a5a", "#2c7a48", "#215f39")
TRONCO = ("#a86d36", "#7a4a22")
MELA = "#ef476f"


def contorna(g, colore=CONTORNO):
    """Il contorno scuro tutto intorno al disegno: nei punti vuoti accanto (non in diagonale) a un punto pieno."""
    pieni = set(g.px)
    for (x, y) in pieni:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in pieni:
                g.punto(x + dx, y + dy, colore)
    return g


def montagna(larghezza, altezza, cime, seme):
    """Una montagna vista di lato, come sulle cartine disegnate. cime: (x, altezza, mezza base) di ogni cima.
    Il sole viene da sinistra: i pendii a sinistra di ogni cresta sono chiari, quelli a destra in ombra. In cima
    la neve, con il bordo a zig zag; qua e là sassi e venature."""
    import random
    caso = random.Random(seme)
    g = Griglia(larghezza + 2, altezza + 2)            # un punto in più per parte, per il contorno
    creste = {}
    for i, (cx, h, _b) in enumerate(cime):             # la cresta scende un po' storta, non a piombo
        x, creste[i] = 0, {}
        for y in range(altezza - h, altezza + 1):
            creste[i][y] = cx + x
            if (y - altezza + h) % 3 == 2:
                x = max(-2, min(2, x + caso.choice((-1, 0, 1))))
    neve = [caso.choice((0, 1, 1, 2)) for _ in range(larghezza)]
    davanti = sorted(range(len(cime)), key=lambda i: -cime[i][1])    # la cima più alta è la più vicina
    padrone = {}
    for x in range(larghezza):
        for y in range(altezza):
            sopra = altezza - y                         # quanto è alto questo punto
            for i in davanti:
                cx, h, b = cime[i]
                if sopra <= h * (1 - abs(x - cx) / b):
                    break
            else:
                continue
            padrone[(x, y)] = davanti.index(i)
            cresta = creste[i].get(y, cx)
            sole = x <= cresta
            if sopra > h * 0.62 + neve[x] - (2 if x % 4 in (1, 2) else 0):
                colore = BIANCO if sole else NEVE_OMBRA
            else:
                colore = ROCCIA[1] if sole else ROCCIA[2]
                if y >= altezza - 2:                    # la base un po' più scura: la montagna "poggia"
                    colore = ROCCIA[2] if sole else ROCCIA[3]
                elif sole and cresta - 1 <= x:
                    colore = ROCCIA[0]                  # la luce sulla cresta
            g.punto(x + 1, y + 1, colore)
    # dove una cima sta dietro a un'altra, il contorno di quella davanti
    for (x, y), dietro in padrone.items():
        if any(padrone.get((x + dx, y + dy), dietro) < dietro for dx, dy in ((1, 0), (-1, 0), (0, -1))):
            g.punto(x + 1, y + 1, CONTORNO)
    # venature e sassi: righette più scure sui pendii (non sulla neve)
    for _ in range(larghezza * altezza // 40):
        x, y = caso.randrange(larghezza), caso.randrange(altezza)
        if g.px.get((x + 1, y + 1)) in (ROCCIA[1], ROCCIA[2]) and g.px.get((x + 2, y + 1)) in (ROCCIA[1], ROCCIA[2]):
            scuro = ROCCIA[2] if g.px[(x + 1, y + 1)] == ROCCIA[1] else ROCCIA[3]
            g.punto(x + 1, y + 1, scuro)
            g.punto(x + 2, y + 1, scuro)
    return contorna(g)


def pino(seme=0):
    """Un abete: tre piani di rami, chiari a sinistra e scuri a destra, con l'orlo seghettato."""
    import random
    caso = random.Random(seme)
    g = Griglia(18, 28)
    for x in range(8, 10):                              # il tronco
        for y in range(21, 26):
            g.punto(x, y, TRONCO[0] if x == 8 else TRONCO[1])
    piani = ((1, 9, 4), (5, 15, 6), (10, 21, 8))
    for cima, fondo, mezza in reversed(piani):          # prima quello in basso: quelli sopra lo coprono
        for y in range(cima, fondo + 1):
            larga = round((y - cima) / (fondo - cima) * mezza)
            for x in range(9 - larga - 1, 9 + larga + 1):
                if y == fondo and (x - 9) % 2:
                    continue                            # l'orlo seghettato
                dx = x - 8.5
                colore = PINO[0] if dx < -larga * 0.4 else PINO[1] if dx < 0.5 else PINO[2]
                if y >= fondo - 1 and dx > 0:
                    colore = PINO[3]
                g.punto(x, y, colore)
        if fondo < piani[-1][1]:                        # l'ombra che il piano fa su quello sotto
            for x in range(9 - mezza - 1, 9 + mezza + 1):
                if (x - 9) % 2 and g.px.get((x, fondo)) is None and g.px.get((x, fondo + 1)):
                    g.punto(x, fondo, PINO[3])
                if g.px.get((x, fondo + 1)) and g.px.get((x, fondo)) in PINO[:3]:
                    g.punto(x, fondo + 1, PINO[3])
        for _ in range(mezza):                          # qualche ago più chiaro o più scuro
            y = caso.randint(cima + 2, fondo - 2)
            x = 9 + caso.randint(-mezza + 2, mezza - 2)
            if g.px.get((x, y)) in PINO[1:3]:
                g.punto(x, y, PINO[2] if x >= 9 else PINO[0])
    return contorna(pulisci(g))


def albero_tondo(seme=0, mele=True):
    """Un albero con la chioma tonda e bitorzoluta: luce in alto a sinistra, ombra in basso a destra, foglie
    sparse più scure; se mele, tre mele rosse."""
    import math
    import random
    caso = random.Random(seme)
    g = Griglia(22, 25)
    for y in range(15, 24):                             # il tronco, che si allarga in fondo nelle radici
        for x in range(9, 13):
            g.punto(x, y, TRONCO[0] if x < 11 else TRONCO[1])
    for x in (8, 13):
        g.punto(x, 23, TRONCO[0] if x == 8 else TRONCO[1])
    palle = ((11, 8.5, 7.5), (6, 11, 5), (16, 11, 5), (11, 13, 5.5), (7.5, 5.5, 4), (14.5, 5.5, 4))
    for y in range(g.a):
        for x in range(g.l):
            if not any(math.hypot(x + 0.5 - px, y + 0.5 - py) < r for px, py, r in palle):
                continue
            luce = -((x - 11) / 10 + (y - 9) / 9)       # più alto in alto a sinistra
            colore = FOGLIE[0] if luce > 0.75 else FOGLIE[1] if luce > -0.35 else FOGLIE[2]
            if luce < -0.85:
                colore = FOGLIE[3]
            g.punto(x, y, colore)
    for _ in range(26):                                 # ciuffi di foglie: due punti più scuri a "v"
        x, y = caso.randrange(2, 20), caso.randrange(1, 17)
        if g.px.get((x, y)) == FOGLIE[1] and g.px.get((x + 1, y + 1)) == FOGLIE[1]:
            g.punto(x, y, FOGLIE[2])
            g.punto(x + 1, y + 1, FOGLIE[2])
    if mele:
        for x, y in ((6, 10), (14, 7), (12, 13)):
            g.punto(x, y, MELA)
            g.punto(x + 1, y, MELA)
            g.punto(x, y + 1, MELA)
            g.punto(x + 1, y + 1, "#b8324f")
            g.punto(x, y, "#ff9db5")                    # il riflesso
    return contorna(pulisci(g))


def bosco():
    """Un boschetto: un abete dietro e due alberi tondi davanti (prima quello dietro, poi quelli davanti)."""
    g = Griglia(38, 31)
    g.incolla(albero_tondo(5, mele=False), 8, 0)
    g.incolla(pino(3), -1, 3)
    g.incolla(albero_tondo(8, mele=True), 17, 6)
    return pulisci(g)


def montagne_ostacoli():
    """Le due montagne del gioco: una con una cima sola e una grande con due cime."""
    return {
        "montagna": montagna(30, 20, [(15, 20, 15)], seme=4),
        "montagne": montagna(42, 26, [(26, 26, 16), (12, 18, 12)], seme=9),
    }


def italia_pixel(altezza=44):
    """L'Italia a pixel (per il riquadro di "Esplora l'Italia"), dalla carta vera di gioca/italia.json:
    terra verde con il contorno scuro."""
    import json
    import math
    dati = json.loads((Path(__file__).resolve().parent.parent / "gioca" / "italia.json").read_text(encoding="utf-8"))
    precisione = dati["precisione"]
    archi = []
    for codice in dati["archi"]:
        x = y = 0
        punti = []
        for i in range(0, len(codice), 2):
            x, y = x + codice[i], y + codice[i + 1]
            punti.append((x / precisione, y / precisione))
        archi.append(punti)
    k = math.cos(math.radians(42))
    lon0, lon1, lat0, lat1 = 6.6, 18.6, 36.6, 47.1
    scala = (altezza - 2) / (lat1 - lat0)
    larghezza = int((lon1 - lon0) * k * scala) + 3
    terra = Image.new("1", (larghezza * 4, altezza * 4), 0)
    d = ImageDraw.Draw(terra)
    for regione in dati["regioni"]:
        for poligono in regione["poligoni"]:
            punti = []
            for i in poligono[0]:
                arco = archi[i] if i >= 0 else archi[~i][::-1]
                punti += arco
            d.polygon([(4 * (1 + (lon - lon0) * k * scala), 4 * (1 + (lat1 - lat) * scala)) for lon, lat in punti],
                      fill=1)
    # 4 volte più grande e poi ridotta: un pixel è terra se lo è almeno metà
    piena = terra.convert("L").resize((larghezza, altezza), Image.BOX)
    g = Griglia(larghezza, altezza)
    for y in range(altezza):
        for x in range(larghezza):
            if piena.getpixel((x, y)) >= 100:
                g.punto(x, y, "#9bd88f")
    for (x, y) in list(g.px):
        if any((x + dx, y + dy) not in g.px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            g.px[(x, y)] = CONTORNO
    return g


def scrivi_giochi(cartella):
    """Le immagini per "Gioca con Pixellino", a grandezza 1 (un pixel del disegno = un pixel dell'immagine): il
    gioco le ingrandisce di un numero intero di volte, secondo lo schermo, così i pixel restano sempre netti.
    Gli sfondi sono in 16:9 (320 x 180); il gioco li ritaglia se lo schermo è diverso."""
    cartella.mkdir(exist_ok=True)
    for vecchio in cartella.glob("*.png"):         # le versioni precedenti (grandezze 2, 3, 4)
        if not vecchio.name.startswith("mappa-"):  # le mappe dell'avventura le fa grafica/mappa_avventura.py
            vecchio.unlink()
    immagine(pulisci(paesaggio(320, 180, arcobaleno=(250, 54), seme=21)), 1).save(cartella / "sfondo-1.png")
    immagine(pulisci(paesaggio(320, 180, seme=23)), 1).save(cartella / "sfondo-semplice-1.png")
    immagine(figura(CASETTA, {"K": CONTORNO, "R": "#ef476f", "C": "#f2e8cf", "A": "#8ee3ef", "B": "#a0522d"}),
             1).save(cartella / "casetta-1.png")
    immagine(figura(STELLINA, {"K": CONTORNO, "Y": "#ffd166"}), 1).save(cartella / "stellina-1.png")
    immagine(figura(FORMA_CUORE, {"K": CONTORNO, "P": "#ff8fab"}), 1).save(cartella / "cuore-1.png")
    immagine(figura(SPUNTA, {"K": CONTORNO, "V": "#3cb44b"}), 1).save(cartella / "spunta-1.png")
    immagine(figura(STELLINA, {"K": CONTORNO, "Y": "#ffb703"}), 1).save(cartella / "stella-oro-1.png")
    for nome, giallo in (("chiave", "#ffd166"), ("chiave-rossa", "#ef476f"), ("chiave-blu", "#4cc9f0")):
        immagine(figura(CHIAVE, {"K": CONTORNO, "Y": giallo}), 1).save(cartella / f"{nome}-1.png")
    immagine(figura(FIORE, {"K": CONTORNO, "P": "#ff8fab", "Y": "#ffd166", "G": "#3f9a47"}),
             1).save(cartella / "fiore-1.png")
    immagine(figura(FORMA_NUVOLA, {"K": CONTORNO, "W": BIANCO, "G": "#d7dbe6"}), 1).save(cartella / "nuvola-1.png")
    immagine(figura(MEDAGLIA, {"K": CONTORNO, "N": "#4cc9f0", "Y": "#dfe3ec", "W": BIANCO, "O": "#a3a7b8"}),
             1).save(cartella / "medaglia-1.png")
    immagine(figura(MEDAGLIA, {"K": CONTORNO, "N": "#ef476f", "Y": "#ffd166", "W": BIANCO, "O": "#e0a526"}),
             1).save(cartella / "medaglia-oro-1.png")
    immagine(italia_pixel(), 1).save(cartella / "italia-1.png")
    # I regali di Pixellino: i pacchi chiusi e aperti, e i giocattoli
    for nome, (scatola, chiaro, scuro, nastro, ombra_nastro, riflesso) in {
            "rosso": ("#ef476f", "#f7859f", "#c2304f", "#ffd166", "#e0a526", "#fff3c4"),
            "blu": ("#4cc9f0", "#8fdff7", "#2a9ec4", "#ff8fab", "#e0607e", "#ffe1ea"),
            "verde": ("#06d6a0", "#6ee8c6", "#05a57b", "#9b5de5", "#7341b8", "#e4d4fa"),
            "giallo": ("#ffd166", "#ffe4a3", "#e0a526", "#ef476f", "#c2304f", "#ffd6df"),
    }.items():
        colori = {"B": scatola, "L": chiaro, "D": scuro, "R": nastro, "N": ombra_nastro, "W": riflesso,
                  "I": "#5a3d2b"}
        immagine(pulisci(pacco(colori)), 1).save(cartella / f"pacco-{nome}-1.png")
        immagine(pulisci(pacco(colori, aperto=True)), 1).save(cartella / f"pacco-aperto-{nome}-1.png")
    # l'elfetto: fermo, i due passi, e i due passi con il pacco sopra la testa
    for nome, (passo, porta) in {"elfo": (0, False), "elfo-passo-1": (1, False), "elfo-passo-2": (2, False),
                                 "elfo-porta-1": (1, True), "elfo-porta-2": (2, True)}.items():
        immagine(elfo(passo, porta), 1).save(cartella / f"{nome}-1.png")
    giocattoli = {
        "palla": (PALLA, {"R": "#ef476f", "W": BIANCO, "Y": "#ffd166", "B": "#4cc9f0"}),
        "orsetto": (ORSETTO, {"M": "#b07a46", "L": "#e3b98a"}),
        "macchinina": (MACCHININA, {"A": "#bde0fe", "R": "#ef476f", "W": BIANCO, "Y": "#ffd166",
                                    "G": "#5c5f73"}),
        "aquilone": (AQUILONE, {"R": "#ef476f", "Y": "#ffd166", "B": "#4cc9f0", "G": "#06d6a0", "P": "#9b5de5"}),
        "libro": (LIBRO, {"B": "#4361ee", "Y": "#ffd166", "W": BIANCO, "D": "#2c3fa8"}),
        "paperella": (PAPERELLA, {"Y": "#ffd166", "O": "#f78c6b", "W": "#ffecaa"}),
    }
    for nome, (forma, colori) in giocattoli.items():
        immagine(figura(forma, dict(colori, K=CONTORNO)), 1).save(cartella / f"{nome}-1.png")
    for nome, disegno in GIOCATTOLI_FINI.items():   # quelli dei regali, a pixel piccoli
        immagine(disegno(), 1).save(cartella / f"regalo-{nome}-1.png")
    for nome, disegno in CARTELLE_FINI.items():     # le cartelle di Pixellino
        immagine(disegno(), 1).save(cartella / f"{nome}-1.png")
    immagine(figura(FRECCIA, {"K": CONTORNO, "Y": "#ffd166"}), 1).save(cartella / "freccia-1.png")
    # la modalità avventura: il castello (sul pulsante dell'inizio); le mappe le fa grafica/mappa_avventura.py
    immagine(figura(CASTELLO, {"K": CONTORNO, "W": "#e9e4f2", "D": "#bdb5d1", "B": "#7a5230", "R": "#ef476f"}),
             1).save(cartella / "castello-1.png")
    for posa in POSE_DRAGO:                        # Sbuffo, il guardiano del mondo 1
        immagine(drago(posa), 1).save(cartella / f"drago-{posa}-1.png")
    immagine(fiammata(), 1).save(cartella / "fiammata-1.png")
    immagine(figura(PILA, {"K": CONTORNO, "W": BIANCO, "G": "#06d6a0", "Y": "#4895ef"}), 1).save(cartella / "pila-1.png")
    # gli ostacoli dell'arcobaleno
    ostacoli = dict(montagne_ostacoli(), albero=albero_tondo(), pino=pino(), bosco=bosco())
    for nome, disegno in ostacoli.items():
        immagine(disegno, 1).save(cartella / f"{nome}-1.png")
    immagine(figura(PRESA, {"K": CONTORNO, "G": "#7bd88f", "L": "#a8ecb5", "D": "#4fae66", "S": "#3d3f52",
                            "Y": "#ffd166", "W": BIANCO}), 1).save(cartella / "presa-1.png")
    # Pixellino che cammina nelle quattro direzioni: di faccia (passo-1, passo-2), di schiena e girato a
    # destra (per la sinistra il gioco lo specchia)
    for nome, gambe in (("", "ferme"), ("-passo-1", "passo-sx"), ("-passo-2", "passo-dx")):
        immagine(pulisci(personaggio_retro("crema", gambe=gambe)), 1).save(cartella / f"pixellino-schiena{nome}-1.png")
    for nome, gambe in (("", "ferme"), ("-passo-1", "passo-1"), ("-passo-2", "passo-2")):
        immagine(pulisci(personaggio_lato("crema", gambe=gambe)), 1).save(cartella / f"pixellino-lato{nome}-1.png")
    pose = {
        "normale": dict(), "piegato": dict(gambe="piegate"),         # molleggia sulle ginocchia
        "braccio-giu": dict(braccia="giu"), "braccia-su": dict(braccia="su"),
        "salto": dict(braccia="su"), "passo-1": dict(braccia="giu", gambe="passo-sx"),
        "passo-2": dict(braccia="giu", gambe="passo-dx"),
    }
    for nome, posa in pose.items():
        immagine(pulisci(personaggio("crema", **posa)), 1).save(cartella / f"pixellino-{nome}-1.png")
    # l'amica di Pixellino: saluta (normale e braccio-giu, alternati) e salta di gioia (braccia-su)
    for nome in ("normale", "braccio-giu", "braccia-su"):
        immagine(pulisci(personaggio("amica", **pose[nome])), 1).save(cartella / f"amica-{nome}-1.png")


# --- Uscita ------------------------------------------------------------------------------------------
def pulisci(g):
    """Toglie i punti cancellati (None) e restituisce la griglia stessa."""
    g.px = {k: v for k, v in g.px.items() if v}
    return g


def svg(g, percorso):
    righe = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {g.l} {g.a}" '
             f'width="{g.l * 16}" height="{g.a * 16}" shape-rendering="crispEdges">']
    for y in range(g.a):
        x = 0
        while x < g.l:
            c = g.px.get((x, y))
            if not c:
                x += 1
                continue
            inizio = x
            while x < g.l and g.px.get((x, y)) == c:
                x += 1
            righe.append(f'<rect x="{inizio}" y="{y}" width="{x - inizio}" height="1" fill="{c}"/>')
    righe.append("</svg>")
    Path(percorso).write_text("\n".join(righe) + "\n")


def immagine(g, scala, sfondo=None):
    img = Image.new("RGBA", (g.l * scala, g.a * scala), sfondo or (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for (x, y), c in g.px.items():
        d.rectangle([x * scala, y * scala, (x + 1) * scala - 1, (y + 1) * scala - 1], fill=c)
    return img


def main():
    uscita = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
    uscita.mkdir(parents=True, exist_ok=True)
    disegni = {
        "pixellino": personaggio("crema"),          # il personaggio intero, che saluta
        "pixellino-testa": testa("crema"),          # solo la testa: per le icone e i posti piccoli
        "pixellino-logo": logo_orizzontale("crema"),  # testa e scritta
    }
    for nome, g in disegni.items():
        pulisci(g)
        svg(g, uscita / f"{nome}.svg")
        immagine(g, 16).save(uscita / f"{nome}.png")
    # immagini per la chiavetta e per il sistema, già alla grandezza giusta
    # fotogrammi per la schermata dei giochi (pixel da 4): espressioni, e il braccio giù per il saluto
    cartella = uscita / "schermata"
    cartella.mkdir(exist_ok=True)
    # Tutti della stessa misura (altrimenti cambiando fotogramma Pixellino si sposta): 16 pixel di margine in
    # alto (lo spazio per il salto e per le "z" quando dorme) e 8 a destra.
    def fotogramma(espressione="normale", braccia="saluta", gambe="ferme", in_aria=False):
        p = pulisci(personaggio("crema", espressione=espressione, braccia=braccia, gambe=gambe))
        g = Griglia(p.l + 8, p.a + 16)
        g.incolla(p, 0, 8 if in_aria else 16)
        if espressione == "dorme":
            zeta(g, p.l - 4, 8)
        return pulisci(g)
    FOTOGRAMMI = {
        "normale": fotogramma(),                                    # saluta con la sinistra
        "chiusi": fotogramma("chiusi"),                             # battito di palpebre
        "braccio-giu": fotogramma(braccia="giu"),
        "chiusi-giu": fotogramma("chiusi", braccia="giu"),
        "braccia-su": fotogramma(braccia="su"),                     # evviva
        "destra": fotogramma(braccia="destra"),                     # saluta con l'altra mano
        "stanco": fotogramma("stanco", braccia="giu"),              # stanco: occhi socchiusi, braccia giù
        "dorme": fotogramma("dorme", braccia="giu"),
        "piegato": fotogramma(braccia="giu", gambe="piegate"),      # salto: prende lo slancio, atterra
        "salto": fotogramma(braccia="su", in_aria=True),            # salto: in aria
        "passo-1": fotogramma(braccia="giu", gambe="passo-sx"),     # camminata
        "passo-2": fotogramma(braccia="giu", gambe="passo-dx"),
    }
    for nome, g in FOTOGRAMMI.items():
        immagine(g, 4).save(cartella / f"pixellino-{nome}.png")
    # schermata di accensione (Plymouth): i quadratini dell'avanzamento, 5 colorati e quello spento
    cartella = uscita / "plymouth"
    cartella.mkdir(exist_ok=True)
    for i, colore in enumerate(["#ef476f", "#ffd166", "#06d6a0", "#4cc9f0", "#9b5de5", "#e3ecfb"]):
        q = Griglia(4, 4)
        q.rett(0, 0, 3, 3, CONTORNO)
        q.rett(1, 1, 2, 2, colore)
        immagine(q, 6).save(cartella / (f"quadratino-{i + 1}.png" if i < 5 else "quadratino-spento.png"))
    scrivi_giochi(uscita / "gioca")
    tema = uscita / "tema-grub"
    tema.mkdir(exist_ok=True)
    cornice_scelta(tema)                       # chiavetta: il menu sul paesaggio
    immagine(pulisci(menu_avvio()[0]), 6).save(tema / "sfondo.png")
    cornice_avvio(tema)                        # accensione (menu di Mint): fondo scuro, riga di Pixellino
    g, scala = riga_avvio()
    immagine(g, scala).save(tema / "riga-pixellino.png")
    for nome, (g, scala) in {"splash": splash(), "banner": banner(), "accensione": accensione(),
                             "sfondo": sfondo(), "pixellino-kofi": kofi()}.items():
        img = immagine(pulisci(g), scala)
        if nome == "banner":
            img = img.crop((0, 0, 800, 75))      # 267 pixel da 3 sono 801: l'installatore vuole 800
        img.save(uscita / f"{nome}.png")
    print(f"Scritto in {uscita}")


if __name__ == "__main__":
    main()
