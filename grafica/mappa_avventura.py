#!/usr/bin/env python3
"""La mappa del primo mondo della modalità avventura ("Il regno incantato", progetto-avventura.md): zone diverse
(prato con il villaggio, bosco con le rovine, montagne innevate, vulcano, deserto con l'oasi) attraversate dal
sentiero, con i dettagli tutti vicino alla strada (idee del genitore del 28 dicembre: la mappa è intorno al
percorso, e si adatta a Pixellino, che resta grande come negli altri giochi: strada larga poco più di lui, alberi
alti il doppio). Vista dall'alto inclinata (3/4), con i disegni in rilievo come nei giochi di ruolo a 16 bit
(richiesta del genitore): luce da sinistra, facciate e tetti, ombre sul terreno. Nel gioco si vede da vicino
(ingrandita 3 volte) e scorre seguendo Pixellino.

Il sentiero, le caselle e il castello vengono da gioca/avventura.toml, lo stesso file che usa il gioco. Serve numpy
(solo qui, per disegnare: il gioco usa l'immagine pronta):

    python3 grafica/mappa_avventura.py                    scrive grafica/gioca/mappa-regno-1.png
    python3 grafica/mappa_avventura.py --anteprime CARTELLA   e in più alcune inquadrature con caselle e Pixellino
"""
import argparse
import math
import random
import sys
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

F = 2                       # la mappa è grande il doppio: Pixellino (35 x 30) resta a grandezza vera
L, A = 960 * F, 540 * F
caso = random.Random(4)
rng = np.random.default_rng(4)
K = (43, 45, 66)            # contorno


# --- rumore liscio ----------------------------------------------------------------------------------
def rumore(scala, seme):
    r = np.random.default_rng(seme)
    gw, gh = L // scala + 3, A // scala + 3
    griglia = r.random((gh, gw))
    ys, xs = np.mgrid[0:A, 0:L] / scala
    x0, y0 = xs.astype(int), ys.astype(int)
    fx, fy = xs - x0, ys - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = griglia[y0, x0] * (1 - fx) + griglia[y0, x0 + 1] * fx
    b = griglia[y0 + 1, x0] * (1 - fx) + griglia[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


N1, N2, N3 = rumore(60 * F, 1), rumore(18 * F, 2), rumore(6 * F, 3)
ys, xs = np.mgrid[0:A, 0:L]


def maschera(disegna):
    im = Image.new("L", (L, A), 0)
    disegna(ImageDraw.Draw(im))
    return np.array(im) > 0


def chaikin(punti, volte=4):
    for _ in range(volte):
        nuovo = [punti[0]]
        for (a, b), (c, d) in zip(punti, punti[1:]):
            nuovo += [(0.75 * a + 0.25 * c, 0.75 * b + 0.25 * d), (0.25 * a + 0.75 * c, 0.25 * b + 0.75 * d)]
        punti = nuovo + [punti[-1]]
    return punti


# --- il mondo -------------------------------------------------------------------------------------
COSTA = [(40, 300), (70, 200), (60, 120), (110, 50), (230, 25), (420, 30), (560, 20), (760, 25), (900, 40), (935, 140),
         (920, 260), (940, 380), (900, 470), (760, 505), (620, 495), (520, 515), (400, 500), (290, 520), (150, 495),
         (60, 430)]
FIUME = [(500, 0), (530, 50), (505, 110), (535, 175), (500, 240), (538, 310), (502, 380), (532, 445), (508, 540)]
QUI = Path(__file__).resolve().parent
MONDO = tomllib.loads((QUI.parent / "gioca" / "avventura.toml").read_text(encoding="utf-8"))["mondo"][0]
SENTIERO = [tuple(p) for p in MONDO["sentiero"]]          # già a grandezza vera (come COSTA * F)
CASELLE = MONDO["caselle"]
CASTELLO = tuple(MONDO["castello"])
LAGO = (228, 418, 34, 16)            # il laghetto del prato
LAGO_GHIACCIATO = (175, 108, 38, 18)
OASI = (742, 448, 26, 12)

def per_f(punti):
    return [(x * F, y * F) for x, y in punti]


COSTA, FIUME = per_f(COSTA), per_f(FIUME)
LAGO, LAGO_GHIACCIATO, OASI = (tuple(v * F for v in c) for c in (LAGO, LAGO_GHIACCIATO, OASI))
curva = chaikin(SENTIERO + [CASTELLO])                    # la strada arriva al portone (come curva_della_strada)
CENTRI = [min(curva, key=lambda q: math.dist(q, SENTIERO[k])) for k in CASELLE]   # le caselle, sulla strada
terra = maschera(lambda d: d.polygon(COSTA, fill=1))
fiume_curva = chaikin(FIUME, 3)
fiume = maschera(lambda d: d.line(fiume_curva, fill=1, width=12 * F))
canyon = maschera(lambda d: d.line(fiume_curva, fill=1, width=26 * F)) & ~fiume
strada = maschera(lambda d: d.line(curva, fill=1, width=40, joint="curve"))
bordo_strada = maschera(lambda d: d.line(curva, fill=1, width=48, joint="curve"))


def ellisse(c):
    x, y, rx, ry = c
    return ((xs - x) / rx) ** 2 + ((ys - y) / ry) ** 2 < 1


lago, ghiaccio, oasi = ellisse(LAGO), ellisse(LAGO_GHIACCIATO), ellisse(OASI)

# le zone, con i confini mossi dal rumore
bx, by = xs / F + (N2 - 0.5) * 50, ys / F + (N2 - 0.5) * 50
zona = np.full((A, L), 0)                              # 0 prato
zona[(bx > 225) & (bx < 505) & (by > 170) & (by < 345)] = 1                 # bosco
zona[(by < 200 - (bx - 120) * 0.05) & (bx < 505)] = 2                      # neve
zona[(bx > 530) & (by < 255 + (bx - 530) * 0.02)] = 3                      # vulcano
zona[(bx > 530) & (by >= 255 + (bx - 530) * 0.02)] = 4                     # deserto

# --- i colori del suolo ------------------------------------------------------------------------------
img = np.zeros((A, L, 3), dtype=np.int32)
mare = np.array([30, 96, 168])
img[:] = mare
onde = ((xs + (ys // 10) * 7) % 34 < 5) & (ys % 10 == 0)
img[onde] = [62, 132, 200]
SUOLI = {
    0: [(128, 200, 84), (112, 186, 72), (146, 212, 98)],     # prato
    1: [(70, 140, 60), (58, 124, 52), (86, 156, 70)],        # bosco
    2: [(236, 242, 250), (214, 226, 242), (250, 252, 255)],  # neve
    3: [(66, 60, 70), (52, 48, 58), (84, 76, 86)],           # vulcano
    4: [(232, 188, 112), (214, 168, 94), (244, 204, 132)],   # deserto
}
macchie = N1 + (N2 - 0.5) * 0.3                # zone più chiare e più scure, grandi e morbide
puntini = rng.random((A, L))
for z, (base, scuro, chiaro) in SUOLI.items():
    m = terra & (zona == z)
    img[m] = base
    img[m & (macchie < 0.38)] = [(b + s_) // 2 for b, s_ in zip(base, scuro)]
    img[m & (macchie > 0.66)] = [(b + c) // 2 for b, c in zip(base, chiaro)]
    img[m & (puntini < 0.035)] = scuro            # ciuffi e granelli fini
    img[m & (puntini > 0.985)] = chiaro
    if z in (0, 1):                                # i fili d'erba: due pixel in verticale
        fili = m & (puntini < 0.012)
        img[np.roll(fili, -1, 0)] = scuro
# ciuffi e granelli
granelli = rng.random((A, L))
img[terra & (zona == 0) & (granelli < 0.02)] = [88, 160, 60]
img[terra & (zona == 4) & (granelli < 0.02)] = [196, 150, 84]
img[terra & (zona == 2) & (granelli < 0.01)] = [190, 206, 228]

# la scogliera sul mare: la terra finisce con una parete, poi la schiuma
sotto = np.zeros_like(terra)
for k in range(1, 10 * F):
    sotto[k:] |= terra[:-k]
parete = sotto & ~terra
img[parete] = [150, 96, 60]
img[parete & ((xs * 3 + ys) % 7 == 0)] = [118, 72, 44]
img[parete & (zona == 2)] = [170, 170, 186]
schiuma = np.zeros_like(terra)
for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1), (0, 2), (2, 0), (-2, 0)):
    schiuma |= np.roll(np.roll(terra | parete, dy, 0), dx, 1)
schiuma &= ~(terra | parete)
img[schiuma] = [214, 240, 252]

# il canyon e il fiume (con le cascate dove scende)
img[canyon & terra] = [96, 70, 56]
img[canyon & terra & ((ys + xs) % 5 == 0)] = [76, 54, 44]
img[canyon & terra & (zona == 2)] = [150, 150, 168]
img[fiume] = [56, 170, 222]
img[fiume & ((ys + xs * 2) % 9 < 2)] = [170, 230, 250]
for y in (60, 190, 330, 470):                           # le cascate: righe di schiuma
    img[fiume & (abs(ys - y * F) < 6 * F) & ((xs + ys) % 3 > 0)] = [232, 248, 255]

# i laghi
img[lago] = [52, 150, 210]
img[lago & ((xs + ys) % 11 == 0)] = [150, 220, 245]
img[ghiaccio] = [178, 226, 244]
img[ghiaccio & ((xs - ys) % 13 == 0)] = [240, 252, 255]
img[oasi] = [40, 190, 200]
for m in (lago, oasi):
    orlo = np.zeros_like(m)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        orlo |= np.roll(np.roll(m, dy, 0), dx, 1)
    img[orlo & ~m] = [210, 190, 140] if m is oasi else [90, 150, 70]

# le crepe di lava nel vulcano
lava = maschera(lambda d: None)
im_lava = Image.new("L", (L, A), 0)
dl = ImageDraw.Draw(im_lava)
for _ in range(26):
    x, y = caso.uniform(540, 920) * F, caso.uniform(30, 250) * F
    punti = [(x, y)]
    for _ in range(12):
        x += caso.uniform(-14, 14) * F; y += caso.uniform(2, 12) * F
        punti.append((x, y))
    dl.line(punti, fill=1, width=caso.choice([2, 3, 4, 5]))
lava = (np.array(im_lava) > 0) & terra & (zona == 3)
alone = np.zeros_like(lava)
for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    alone |= np.roll(np.roll(lava, dy, 0), dx, 1)
img[alone & ~lava & terra & (zona == 3)] = [150, 60, 40]
img[lava] = [250, 120, 40]
img[lava & (granelli < 0.3)] = [255, 210, 90]

# la strada di ciottoli
img[bordo_strada & terra] = [110, 100, 96]
riga = ys // 7
colonna = (xs + (riga % 2) * 5) // 10
sasso = (riga * 7919 + colonna * 104729) % 97          # un numero per ogni sasso
toni = np.array([[176, 168, 156], [190, 182, 170], [160, 152, 142], [200, 192, 180], [168, 162, 154]])
m = strada & terra
img[m] = toni[(sasso % 5)][m]
fuga = ((ys % 7) == 0) | (((xs + (riga % 2) * 5) % 10) == 0)
img[m & fuga] = [124, 116, 108]
img[m & ~fuga & (((ys % 7) == 1) | (((xs + (riga % 2) * 5) % 10) == 1))] = [214, 206, 194]   # la luce sul sasso
# i ponti di pietra dove la strada passa sul fiume
acqua_o_canyon = fiume | canyon
impiantito = strada & acqua_o_canyon
parapetto = bordo_strada & ~strada & acqua_o_canyon
ponte = impiantito | parapetto
fronte, fronte_alta = np.zeros_like(ponte), np.zeros_like(ponte)   # la faccia del ponte, che scende verso l'acqua
for k in range(1, 11):
    fronte |= np.roll(ponte, k, 0)
    if k <= 3:
        fronte_alta |= np.roll(ponte, k, 0)
fronte &= acqua_o_canyon & ~ponte
ombra = np.roll(ponte, 18, 0) & fiume & ~ponte & ~fronte
img[ombra] = [34, 110, 160]
img[fronte] = [132, 126, 122]
img[fronte & (((ys % 5) == 0) | (((xs + (ys // 5 % 2) * 4) % 8) == 0))] = [104, 98, 96]
img[fronte & fiume & ~fronte_alta] = [36, 44, 58]                 # sotto l'arco, il buio
img[impiantito] = [196, 190, 182]
img[impiantito & (((xs + ys) // 6) % 2 == 0)] = [182, 176, 168]
img[parapetto] = [104, 100, 108]
img[parapetto & ((xs // 6 + ys // 6) % 3 == 0)] = [150, 146, 154]
img[parapetto & ~np.roll(parapetto, 2, 0)] = [178, 174, 182]      # la parte di sopra del parapetto

immagine = Image.fromarray(img.clip(0, 255).astype(np.uint8), "RGB")
d = ImageDraw.Draw(immagine)


# --- i disegni (pixel art in vista 3/4, come i giochi di ruolo a 16 bit) --------------------------------
# La luce viene da sinistra in alto: la faccia di sinistra è chiara, quella di destra in ombra, e di ogni cosa si
# vede anche la parte di sopra (i tetti, il bordo del pozzo, la bocca del vulcano, la cima degli altopiani).
# Ogni disegno getta un'ombra sul terreno (ombra_a_terra) e quelli più in basso coprono quelli dietro.
class Doppio:
    """Disegna con le coordinate dei disegni piccoli (anche con la virgola), ma grande il doppio."""

    def __init__(self, d):
        self.d = d

    def _p(self, punti):
        return [(x * F, y * F) for x, y in punti]

    def polygon(self, punti, **k):
        self.d.polygon(self._p(punti), **k)

    def rectangle(self, b, **k):
        x0, y0, x1, y1 = b
        self.d.rectangle([x0 * F, y0 * F, x1 * F + F - 1, y1 * F + F - 1], **k)

    def ellipse(self, b, **k):
        x0, y0, x1, y1 = b
        self.d.ellipse([x0 * F, y0 * F, x1 * F + F - 1, y1 * F + F - 1], **k)

    def tondo(self, cx, cy, r, fill):
        self.d.ellipse([(cx - r) * F, (cy - r) * F, (cx + r) * F, (cy + r) * F], fill=fill)

    def line(self, punti, width=1, **k):
        self.d.line(self._p(punti), width=max(1, round(width * F)), **k)

    def point(self, p, fill=None):
        x, y = p
        self.d.rectangle([x * F, y * F, x * F + F - 1, y * F + F - 1], fill=fill)


def tela(w, h):
    t = Image.new("RGBA", (round(w * F), round(h * F)), (0, 0, 0, 0))
    return t, Doppio(ImageDraw.Draw(t))


def tono(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def quattro_toni(c):
    """Quattro toni dello stesso colore: ombra, colore, luce, riflesso."""
    return tono(c, 0.68), c, tono(c, 1.22), tono(c, 1.5)


def chioma(g, cerchi, colori):
    """Una chioma fatta di ciuffi tondi: ognuno scuro sotto a destra, chiaro sopra a sinistra."""
    scuro, medio, chiaro, luce = colori
    for cx, cy, r in cerchi:
        g.tondo(cx, cy, r + 0.6, K)
    for cx, cy, r in cerchi:                       # prima i ciuffi dietro: quelli davanti li coprono
        g.tondo(cx, cy, r, scuro)
        g.tondo(cx - r * 0.14, cy - r * 0.17, r * 0.78, medio)
        g.tondo(cx - r * 0.32, cy - r * 0.38, r * 0.42, chiaro)
        g.tondo(cx - r * 0.42, cy - r * 0.5, r * 0.14, luce)


def tronco(g, cx, y0, y1, largo=2.5):
    legno = (122, 80, 48)
    g.polygon([(cx - largo, y1), (cx - largo * 0.6, y0), (cx + largo * 0.6, y0), (cx + largo, y1)], fill=legno, outline=K)
    g.polygon([(cx + 0.2, y0), (cx + largo * 0.6, y0), (cx + largo, y1), (cx + 0.4, y1)], fill=tono(legno, 0.7))
    g.line([(cx - largo * 0.4, y0 + 1), (cx - largo * 0.5, y1 - 1)], fill=tono(legno, 1.25))


def albero(scuro=False, grande=1.0):
    w, h = 24 * grande, 30 * grande
    t, g = tela(w, h)
    colori = quattro_toni((44, 112, 52) if scuro else (60, 146, 66))
    cx, r = w / 2, w / 2 - 1.5
    tronco(g, cx, h - 10 * grande, h - 1, 2.5 * grande)
    chioma(g, [(cx, r * 0.78, r * 0.6), (cx, r + 0.6, r * 0.86), (cx - r * 0.46, r * 1.22, r * 0.58),
               (cx + r * 0.46, r * 1.26, r * 0.58)], colori)
    return t


def pino(neve=False):
    t, g = tela(18, 31)
    cx = 9
    verde = quattro_toni((40, 104, 64))
    for y0, lw, hh in ((13, 8, 11), (6, 6.5, 10), (0, 4.5, 9)):      # dal basso in alto: i rami sopra coprono
        yb = y0 + hh
        arco = [(cx + lw * math.cos(a), yb + 1.8 * math.sin(a)) for a in np.linspace(0, math.pi, 11)]
        g.polygon([(cx, y0)] + arco, fill=verde[0], outline=K)
        sinistra = [(cx, y0 + 0.5)] + [(cx + (lw - 1) * math.cos(a), yb + 1.2 * math.sin(a))
                                       for a in np.linspace(math.pi / 2, math.pi, 6)]
        g.polygon(sinistra, fill=verde[1])
        g.line([(cx - 0.5, y0 + 1.5), (cx - lw + 1.5, yb)], fill=verde[2], width=1)
        if neve:
            g.polygon([(cx, y0 + 0.5), (cx + lw * 0.55, y0 + hh * 0.55), (cx + lw * 0.2, y0 + hh * 0.45),
                       (cx - lw * 0.15, y0 + hh * 0.62), (cx - lw * 0.6, y0 + hh * 0.5)], fill=(244, 248, 255))
            g.polygon([(cx, y0 + 0.5), (cx + lw * 0.55, y0 + hh * 0.55), (cx + lw * 0.2, y0 + hh * 0.45)],
                      fill=(196, 212, 236))
    tronco(g, cx, 25, 30, 2)
    return t


def casa():
    """Una casetta col tetto a capanna: si vedono la facciata e le due falde del tetto che vanno indietro."""
    t, g = tela(34, 38)
    crema, legno = (238, 222, 186), (126, 86, 54)
    tegola = quattro_toni((196, 92, 64))
    # la facciata, con il frontone
    g.rectangle([7, 24, 27, 35], fill=crema, outline=K)
    g.polygon([(7, 24), (17, 15), (27, 24)], fill=tono(crema, 0.9), outline=K)
    g.rectangle([7.5, 24, 26.5, 25], fill=tono(crema, 0.78))                     # l'ombra sotto la gronda
    g.rectangle([7.5, 34, 26.5, 35], fill=(150, 146, 150))                       # lo zoccolo di pietra
    g.line([(7, 24), (27, 24)], fill=legno, width=1)
    g.line([(17, 16), (17, 24)], fill=legno, width=1)
    g.rectangle([15, 29, 19, 35], fill=legno, outline=K)                        # la porta
    g.rectangle([17.5, 29.5, 19, 35], fill=tono(legno, 0.7))
    g.point((16, 32), fill=(250, 210, 100))
    for x in (9, 22):                                                           # le finestre accese
        g.rectangle([x, 27, x + 3, 30], fill=(255, 216, 110), outline=K)
        g.line([(x + 1.5, 27), (x + 1.5, 30)], fill=legno, width=0.5)
        g.rectangle([x - 0.5, 30.5, x + 3.5, 31], fill=legno)
    g.polygon([(14, 36), (20, 36), (20, 37), (14, 37)], fill=(160, 156, 160))   # il gradino
    # le due falde: la sinistra al sole, la destra in ombra
    g.polygon([(17, 15), (3, 25), (3, 14), (17, 4)], fill=tegola[1], outline=K)
    g.polygon([(17, 15), (31, 25), (31, 14), (17, 4)], fill=tegola[0], outline=K)
    for k in range(1, 5):
        x = 3 + k * 2.8
        g.line([(x, 14 - (x - 3) * 10 / 14 + 0.6), (x, 25 - (x - 3) * 10 / 14 - 0.6)], fill=tono(tegola[1], 0.8))
        x = 31 - k * 2.8
        g.line([(x, 14 - (31 - x) * 10 / 14 + 0.6), (x, 25 - (31 - x) * 10 / 14 - 0.6)], fill=tono(tegola[0], 0.78))
    g.line([(4, 14.5), (16.5, 5)], fill=tegola[2], width=1)                     # la luce sul colmo
    g.line([(3, 25), (17, 15), (31, 25)], fill=(96, 60, 40), width=1.2)         # il bordo del tetto
    # il camino, sulla falda in ombra
    g.rectangle([23, 7, 26, 12], fill=(150, 146, 154), outline=K)
    g.rectangle([25, 7, 26, 12], fill=(112, 108, 118))
    g.rectangle([22.5, 5.5, 26.5, 7], fill=(186, 182, 190), outline=K)
    g.rectangle([23.5, 6, 25.5, 6.5], fill=(40, 40, 50))
    return t


def pozzo():
    t, g = tela(18, 22)
    pietra = quattro_toni((150, 150, 162))
    g.ellipse([2, 16, 16, 21], fill=pietra[1], outline=K)                       # il corpo rotondo
    g.rectangle([2, 13, 16, 18.5], fill=pietra[1])
    g.ellipse([11, 16, 16, 21], fill=pietra[0])
    g.rectangle([12, 13, 16, 18.5], fill=pietra[0])
    g.line([(2, 13), (2, 18.5)], fill=K); g.line([(16, 13), (16, 18.5)], fill=K)
    for y, sfasa in ((15.5, 0), (18, 2)):
        g.line([(2.5, y), (15.5, y)], fill=tono(pietra[1], 0.8))
        for x in range(4 + sfasa, 16, 4):
            g.line([(x, y - 2.3), (x, y)], fill=tono(pietra[1], 0.8))
    g.ellipse([2, 10, 16, 16], fill=pietra[2], outline=K)                       # il bordo, visto da sopra
    g.ellipse([4, 11.4, 14, 14.8], fill=(28, 64, 104))                          # l'acqua in fondo
    g.ellipse([5.5, 12, 8.5, 13], fill=(90, 160, 220))
    g.rectangle([2.5, 2, 3.5, 13], fill=(126, 86, 54), outline=K)               # i pali e il tettuccio
    g.rectangle([14.5, 2, 15.5, 13], fill=(96, 62, 40), outline=K)
    g.line([(3, 4.5), (15, 4.5)], fill=(96, 62, 40), width=1)
    g.line([(9, 4.5), (9, 10)], fill=(200, 190, 160), width=0.5)
    g.rectangle([8, 9, 10, 11], fill=(126, 86, 54), outline=K)
    g.polygon([(0.5, 5.5), (17.5, 5.5), (15, 0.5), (3, 0.5)], fill=(196, 92, 64), outline=K)
    g.polygon([(9, 5.5), (17.5, 5.5), (15, 0.5), (9, 0.5)], fill=(150, 66, 50))
    g.line([(3, 0.8), (15, 0.8)], fill=(226, 130, 96))
    return t


def colonna_rotta(g, x, ytop, ybase, largo=7):
    """Una colonna rotta: un cilindro chiaro a sinistra e scuro a destra, con la cima spezzata vista da sopra."""
    pietra = quattro_toni((160, 168, 148))
    g.rectangle([x - 1, ybase - 2, x + largo + 1, ybase], fill=pietra[0], outline=K)          # il basamento
    g.rectangle([x - 1, ybase - 3.5, x + largo + 1, ybase - 2], fill=pietra[2], outline=K)
    g.rectangle([x, ytop, x + largo, ybase - 3.5], fill=pietra[1], outline=K)
    g.rectangle([x + 0.5, ytop + 0.5, x + largo * 0.3, ybase - 4], fill=pietra[2])
    g.rectangle([x + largo * 0.68, ytop + 0.5, x + largo - 0.5, ybase - 4], fill=pietra[0])
    for k in (0.5, 0.75):
        g.line([(x + largo * k - 0.3, ytop + 2), (x + largo * k - 0.3, ybase - 4)], fill=tono(pietra[1], 0.85))
    g.ellipse([x, ytop - 1.8, x + largo, ytop + 1.8], fill=pietra[3], outline=K)               # la cima spezzata
    g.polygon([(x + 1, ytop), (x + 3, ytop - 1.4), (x + 5, ytop + 0.2), (x + 6, ytop - 1)], fill=pietra[2])
    g.ellipse([x + 0.5, ytop - 1.6, x + largo * 0.6, ytop + 0.4], fill=(96, 156, 72))           # il muschio


def rovine():
    t, g = tela(56, 42)
    pietra = quattro_toni((150, 158, 140))
    # il muro dietro, rotto: la faccia davanti e sopra il suo spessore
    cima = [(2, 22), (10, 18), (16, 21), (24, 15), (30, 19), (40, 17), (46, 23), (54, 21)]
    g.polygon(cima + [(54, 34), (2, 34)], fill=pietra[1], outline=K)
    g.polygon(cima + [(x, y - 3) for x, y in reversed(cima)], fill=pietra[2], outline=K)
    g.polygon([(x, y - 3) for x, y in cima[:4]] + [(x, y - 1.5) for x, y in reversed(cima[:4])], fill=(96, 156, 72))
    for y in range(24, 34, 4):
        g.line([(2.5, y), (53.5, y)], fill=tono(pietra[1], 0.82))
        for x in range(4 + (y // 4 % 2) * 4, 54, 8):
            g.line([(x, y), (x, y + 4)], fill=tono(pietra[1], 0.82))
    g.rectangle([25, 25, 31, 34], fill=(40, 46, 40)); g.ellipse([25, 21.5, 31, 28], fill=(40, 46, 40))   # l'arco
    for x, alto in ((4, 14), (17, 8), (36, 12), (47, 19)):                      # le colonne davanti
        colonna_rotta(g, x, alto, 40)
    # un pezzo di colonna caduto, sdraiato
    g.rectangle([26, 37, 34, 40], fill=pietra[1], outline=K)
    g.rectangle([26, 37, 34, 38], fill=pietra[2])
    g.ellipse([32.5, 36.8, 35.5, 40.2], fill=pietra[3], outline=K)
    return t


def fungo():
    t, g = tela(13, 14)
    g.rectangle([4.5, 6, 8.5, 13], fill=(240, 232, 212), outline=K)
    g.rectangle([7, 7, 8.5, 13], fill=(196, 186, 166))
    g.ellipse([0, 0, 12, 9], fill=(214, 56, 68), outline=K)
    g.ellipse([1.5, 5.5, 10.5, 8.5], fill=(232, 210, 186))                      # le lamelle sotto il cappello
    g.ellipse([7, 1.5, 11.5, 6], fill=(170, 40, 54))
    g.ellipse([1.5, 1, 6, 4], fill=(240, 96, 104))
    for x, y in ((3, 2), (7, 1.5), (5, 4), (9, 4)):
        g.ellipse([x, y, x + 1.6, y + 1.2], fill=(255, 255, 255))
    return t


def roccia(colore=(140, 140, 150)):
    t, g = tela(16, 12)
    scuro, medio, chiaro, luce = quattro_toni(colore)
    g.polygon([(1, 11), (2, 6), (5, 2), (10, 1), (14, 4), (15, 11)], fill=medio, outline=K)
    g.polygon([(2.5, 6), (5, 2.5), (10, 1.5), (13.3, 4.4), (9, 6.5)], fill=chiaro)
    g.polygon([(9, 6.5), (13.3, 4.4), (14.6, 10.6), (10, 10.6)], fill=scuro)
    g.line([(4.5, 3.5), (8, 2.2)], fill=luce)
    g.line([(6, 8), (7.5, 10)], fill=scuro)
    return t


def montagna(w=60, h=46):
    t, g = tela(w, h)
    cima, cresta = (w * 0.47, 1), (w * 0.57, h - 1)
    luce, ombra = (170, 170, 188), (110, 110, 134)
    sagoma = [(0, h - 1), (w * 0.16, h * 0.6), (w * 0.3, h * 0.42), cima, (w * 0.66, h * 0.3), (w * 0.8, h * 0.52),
              (w - 1, h - 1)]
    g.polygon(sagoma, fill=luce, outline=K)
    g.polygon([cima, (w * 0.66, h * 0.3), (w * 0.8, h * 0.52), (w - 1, h - 1), cresta], fill=ombra)
    g.polygon([(w * 0.3, h * 0.42), (w * 0.38, h * 0.62), (w * 0.33, h - 1), (w * 0.2, h - 1), (w * 0.22, h * 0.7)],
              fill=tono(luce, 0.88))                                           # una costola di roccia
    g.line([cima, cresta], fill=tono(ombra, 0.8), width=1)
    for k in range(3):                                                         # le cenge
        y = h * (0.55 + k * 0.14)
        g.line([(w * (0.12 + k * 0.05), y), (w * (0.3 + k * 0.04), y + 1.5)], fill=tono(luce, 0.8))
        g.line([(w * (0.64 - k * 0.02), y - 1), (w * (0.82 - k * 0.04), y + 1)], fill=tono(ombra, 0.78))
    g.polygon([cima, (w * 0.57, h * 0.22), (w * 0.52, h * 0.27), (w * 0.47, h * 0.22), (w * 0.4, h * 0.32),
               (w * 0.34, h * 0.28), (w * 0.39, h * 0.16)], fill=(248, 250, 255))   # la neve al sole
    g.polygon([cima, (w * 0.66, h * 0.3), (w * 0.62, h * 0.34), (w * 0.57, h * 0.22)], fill=(194, 208, 234))
    g.polygon([(0.5, h - 1), (w - 1.5, h - 1), (w * 0.9, h - 4), (w * 0.08, h - 4)], fill=tono(ombra, 0.85))
    return t


def vulcano():
    t, g = tela(64, 62)
    o = 10                                                                     # sopra c'è il fumo
    g.polygon([(0, o + 51), (22, o + 10), (42, o + 10), (63, o + 51)], fill=(98, 86, 98), outline=K)
    g.polygon([(34, o + 10), (42, o + 10), (63, o + 51), (38, o + 51)], fill=(62, 54, 66))
    g.polygon([(22, o + 10), (27, o + 12), (14, o + 40), (6, o + 44)], fill=(118, 104, 116))
    for y in (o + 24, o + 36):
        g.line([(14 - (y - o - 24) * 0.3, y), (24, y + 1)], fill=(82, 72, 84))
        g.line([(44, y - 1), (52 + (y - o - 24) * 0.2, y + 1)], fill=(48, 42, 52))
    g.ellipse([21, o + 6, 43, o + 14], fill=(120, 106, 116), outline=K)       # il bordo della bocca
    g.ellipse([23.5, o + 7.6, 40.5, o + 12.6], fill=(220, 90, 30))
    g.ellipse([26, o + 8.6, 38, o + 11.8], fill=(255, 170, 60))
    g.ellipse([29, o + 9.2, 34, o + 11], fill=(255, 230, 140))
    for punti in (((31, o + 13), (29, o + 22), (31, o + 31), (28, o + 42)), ((36, o + 13), (38, o + 20), (37, o + 27))):
        g.line(punti, fill=(200, 70, 30), width=2.4)
        g.line(punti, fill=(255, 170, 60), width=1)
    for x, y, r in ((30, 6, 4), (35, 1.5, 4.6), (29, -1, 3)):                  # il fumo
        g.tondo(x, y + o - 6, r + 0.5, (70, 70, 80))
        g.tondo(x, y + o - 6, r, (130, 128, 136))
        g.tondo(x - r * 0.3, y + o - 6 - r * 0.3, r * 0.55, (172, 170, 178))
    return t


def roccia_scura():
    t, g = tela(18, 24)
    g.polygon([(1, 23), (5, 6), (8, 0), (11, 8), (14, 3), (17, 23)], fill=(64, 56, 70), outline=K)
    g.polygon([(5, 6), (8, 0), (9, 23), (1, 23)], fill=(96, 86, 102))
    g.polygon([(11, 8), (14, 3), (17, 23), (12, 23)], fill=(44, 38, 50))
    g.line([(7.5, 2), (5.5, 9)], fill=(140, 128, 146))
    g.line([(9, 14), (10.5, 18), (9.5, 22)], fill=(250, 130, 50), width=0.6)   # una crepa che brilla
    return t


def torre(g, x0, x1, ytop, ybase, tetto=(120, 40, 70)):
    """Una torre rotonda: il cilindro in ombra a destra e il tetto a cono."""
    muro = quattro_toni((88, 86, 102))
    g.ellipse([x0, ybase - 2.5, x1, ybase + 2.5], fill=muro[1], outline=K)
    g.rectangle([x0, ytop, x1, ybase], fill=muro[1])
    g.rectangle([x0 + (x1 - x0) * 0.62, ytop, x1, ybase], fill=muro[0])
    g.rectangle([x0 + 0.5, ytop, x0 + (x1 - x0) * 0.25, ybase], fill=muro[2])
    g.line([(x0, ytop), (x0, ybase)], fill=K); g.line([(x1, ytop), (x1, ybase)], fill=K)
    for y in range(int(ytop) + 4, int(ybase), 4):
        g.line([(x0 + 0.5, y), (x1 - 0.5, y)], fill=tono(muro[1], 0.8))
    m = (x0 + x1) / 2
    g.rectangle([m - 1.2, ytop + 6, m + 1.2, ytop + 10], fill=(255, 190, 70), outline=K)
    tt = quattro_toni(tetto)
    g.ellipse([x0 - 2, ytop - 2.5, x1 + 2, ytop + 2.5], fill=tt[0], outline=K)
    g.polygon([(x0 - 2, ytop), (m, ytop - (x1 - x0) * 1.3), (x1 + 2, ytop)], fill=tt[1], outline=K)
    g.polygon([(m, ytop - (x1 - x0) * 1.3), (x1 + 2, ytop), (m + 1, ytop + 2.4)], fill=tt[0])
    g.line([(m - 1, ytop - (x1 - x0) * 1.1), (x0 - 0.5, ytop - 0.5)], fill=tt[2])


def merli(g, x0, x1, y, colore):
    for x in np.arange(x0, x1 - 1, 4):
        g.rectangle([x, y - 2.5, x + 2, y], fill=colore, outline=K)
        g.rectangle([x, y - 2.5, x + 2, y - 1.8], fill=tono(colore, 1.3))


def castello_scuro():
    t, g = tela(76, 74)
    muro = quattro_toni((84, 82, 98))
    # il mastio dietro: la faccia davanti e il terrazzo in cima
    g.rectangle([26, 20, 50, 54], fill=muro[1], outline=K)
    g.rectangle([42, 20, 50, 54], fill=muro[0])
    g.polygon([(26, 20), (50, 20), (50, 15), (26, 15)], fill=muro[2], outline=K)
    merli(g, 26, 50, 20, muro[1])
    for x in (30, 39):
        g.rectangle([x, 26, x + 3, 31], fill=(255, 190, 70), outline=K)
    g.line([(38, 15), (38, 2)], fill=K, width=0.8)
    g.polygon([(38.4, 2), (47, 4.5), (38.4, 7.5)], fill=(200, 40, 56), outline=K)
    # le mura davanti, con il camminamento
    g.rectangle([14, 44, 62, 70], fill=muro[1], outline=K)
    g.polygon([(14, 44), (62, 44), (62, 40), (14, 40)], fill=muro[2], outline=K)
    merli(g, 14, 62, 44, muro[1])
    for y in range(49, 70, 5):
        g.line([(14.5, y), (61.5, y)], fill=tono(muro[1], 0.82))
    g.ellipse([31, 52, 45, 64], fill=(36, 26, 30), outline=K)                  # il portone
    g.rectangle([31, 58, 45, 70], fill=(36, 26, 30), outline=K)
    g.rectangle([32, 59, 44, 70], fill=(70, 44, 40))
    for x in (35, 38, 41):
        g.line([(x, 56), (x, 70)], fill=(36, 26, 30))
    # le due torri davanti
    torre(g, 3, 18, 34, 70)
    torre(g, 58, 73, 34, 70)
    return t


def mesa(w=58, h=44):
    t, g = tela(w, h)
    sopra, davanti, fianco = (240, 180, 112), (208, 132, 72), (164, 98, 54)
    cima = [(5, 9), (w * 0.3, 4), (w - 9, 4), (w - 3, 9), (w * 0.62, 13), (9, 12)]
    g.polygon([(5, 9), (9, 12), (w * 0.62, 13), (w * 0.64, h - 1), (3, h - 1)], fill=davanti, outline=K)
    g.polygon([(w * 0.62, 13), (w - 3, 9), (w - 1, h - 1), (w * 0.64, h - 1)], fill=fianco, outline=K)
    for k, y in enumerate(range(18, h - 2, 6)):                                # gli strati di roccia
        g.line([(4 + k * 0.3, y), (w * 0.63, y + 1)], fill=tono(davanti, 0.82), width=1)
        g.line([(w * 0.63, y + 1), (w - 1.5, y - 2)], fill=tono(fianco, 0.8), width=1)
    g.line([(7, 13), (5, h - 3)], fill=tono(davanti, 1.12), width=1)
    g.polygon(cima, fill=sopra, outline=K)
    g.polygon([(9, 9), (w * 0.3, 6), (w * 0.5, 7), (w * 0.3, 9.5)], fill=tono(sopra, 1.1))
    g.ellipse([w * 0.55, 6.5, w * 0.62, 8.5], fill=(90, 150, 70))              # un ciuffo d'erba lassù
    return t


def cactus():
    t, g = tela(13, 22)
    verde = quattro_toni((70, 152, 72))

    def ramo(x0, y0, x1, y1):
        g.rectangle([x0, y0, x1, y1], fill=verde[1], outline=K)
        g.rectangle([x0 + 0.5, y0 + 0.5, x0 + (x1 - x0) * 0.35, y1], fill=verde[2])
        g.rectangle([x0 + (x1 - x0) * 0.7, y0 + 0.5, x1 - 0.3, y1], fill=verde[0])

    ramo(4.5, 2, 8.5, 21)
    ramo(0.5, 4, 3, 10); ramo(1, 9, 5, 11.5)
    ramo(10, 6, 12.5, 12); ramo(8, 11, 11.5, 13.5)
    g.ellipse([4.5, 1, 8.5, 3.5], fill=verde[3], outline=K)
    for x, y in ((5.5, 7), (7, 12), (5.5, 16), (2, 7), (11, 9)):
        g.point((x, y), fill=(240, 236, 200))
    return t


def palma():
    t, g = tela(28, 32)
    for k in range(7):                                                         # il tronco ad anelli
        y = 31 - k * 3
        x = 13 + math.sin(k * 0.45) * 1.6
        g.ellipse([x - 2, y - 2, x + 2, y + 1], fill=(146, 100, 58), outline=K)
        g.ellipse([x - 1.4, y - 1.7, x, y], fill=(184, 134, 82))
    cx, cy = 14.5, 10
    for dx, dy in ((-13, 5), (13, 6), (-10, -3), (10, -2), (-2, -8), (4, -7)):
        punta = (cx + dx, cy + dy)
        meta = (cx + dx * 0.5, cy + dy * 0.5 - 3)
        g.polygon([(cx, cy), meta, punta, (cx + dx * 0.55, cy + dy * 0.5 + 0.5)], fill=(40, 124, 62), outline=K)
        g.polygon([(cx, cy), meta, punta], fill=(78, 170, 84))
    for x, y in ((13, 11), (15.5, 11.5), (14, 13)):
        g.ellipse([x - 1.3, y - 1.3, x + 1.3, y + 1.3], fill=(116, 76, 40), outline=K)
    return t


def cristallo():
    t, g = tela(11, 17)
    g.polygon([(5.5, 0), (10, 6), (8, 16), (3, 16), (1, 6)], fill=(150, 206, 250), outline=K)
    g.polygon([(5.5, 0), (5.5, 16), (3, 16), (1, 6)], fill=(226, 244, 255))
    g.polygon([(5.5, 0), (10, 6), (8, 16), (7, 16), (7, 6)], fill=(110, 168, 226))
    g.point((3.5, 5), fill=(255, 255, 255))
    return t


def fiori():
    t, g = tela(12, 8)
    for _ in range(6):
        x, y = caso.randrange(1, 11), caso.randrange(2, 7)
        g.point((x, y + 0.5), fill=(40, 110, 50))
        g.point((x, y), fill=caso.choice([(255, 140, 170), (255, 210, 100), (255, 255, 255), (190, 160, 240)]))
    t.info["senza_ombra"] = True
    return t


def ombra_a_terra(tela_ombre, x, y, s):
    """L'ombra sul terreno, larga quanto il disegno, un po' spostata a destra (la luce viene da sinistra)."""
    w = s.width
    if s.info.get("senza_ombra"):                                              # i fiori sono rasoterra
        return
    alt = max(6, w * 0.26)
    cx = x + w * 0.1
    ImageDraw.Draw(tela_ombre).ellipse([cx - w * 0.45, y - alt * 0.6, cx + w * 0.45, y + alt * 0.4], fill=(20, 24, 40, 80))


ZONE_OGGETTI = {
    0: [(casa, 0.0), (lambda: albero(), 0.3), (pino, 0.3), (lambda: roccia(), 0.06), (fiori, 0.34)],
    1: [(lambda: albero(True, 1.25), 0.6), (lambda: albero(True), 0.25), (fungo, 0.05), (lambda: roccia((110, 120, 104)), 0.1)],
    2: [(lambda: pino(True), 0.5), (lambda: montagna(), 0.15), (cristallo, 0.15), (lambda: roccia((170, 176, 196)), 0.2)],
    3: [(roccia_scura, 0.6), (vulcano, 0.12), (lambda: roccia((60, 54, 64)), 0.28)],
    4: [(cactus, 0.5), (lambda: mesa(), 0.06), (lambda: roccia((200, 150, 100)), 0.36), (lambda: mesa(40, 30), 0.08)],
}


def scegli(z):
    r, somma = caso.random(), 0
    for f, p in ZONE_OGGETTI[z]:
        somma += p
        if r < somma:
            return f()
    return ZONE_OGGETTI[z][-1][0]()


# la distanza dalla strada, per mettere i dettagli vicino (e niente sulla strada)
distanza = np.full((A, L), 999.0)
for k in range(0, len(curva), 1):
    x, y = curva[k]
    x0, x1, y0, y1 = int(max(0, x - 260)), int(min(L, x + 260)), int(max(0, y - 260)), int(min(A, y + 260))
    dd = np.hypot(xs[y0:y1, x0:x1] - x, ys[y0:y1, x0:x1] - y)
    distanza[y0:y1, x0:x1] = np.minimum(distanza[y0:y1, x0:x1], dd)

# gli elementi fissi, accanto alla strada
def grande(t, k):
    return t.resize((int(t.width * k), int(t.height * k)), Image.NEAREST)


fissi = [(372, 92, casa()), (376, 140, casa()), (440, 82, casa()), (398, 84, pozzo()), (288, 380, grande(rovine(), 1.5)),
         (88, 220, montagna(70, 52)), (70, 300, montagna(64, 48)), (130, 400, montagna(56, 42)),
         (232, 640, vulcano()), (150, 660, vulcano()), (120, 870, vulcano()), (CASTELLO[1] // F + 4, CASTELLO[0] // F, castello_scuro()),
         (440, 710, palma()), (444, 776, palma()), (432, 744, palma()), (468, 758, palma()), (330, 670, mesa(70, 54)), (300, 880, mesa(64, 50))]
oggetti = []
occupato = np.zeros((A, L), dtype=bool)
vietato = ~terra | fiume | canyon | lago | ghiaccio | oasi | parete
for y, x, s in fissi:                                    # prima i disegni fissi: gli altri non ci vanno sopra
    y, x = y * F, x * F
    occupato[max(0, y - s.height):y + 6, max(0, x - s.width // 2 - 4):x + s.width // 2 + 4] = True
    oggetti.append((y, x, s))
for _ in range(30000):
    x, y = caso.randrange(L), caso.randrange(A)
    dist = distanza[y, x]
    if dist < 30 or vietato[y, x] or occupato[y, x] or any(math.dist((x, y), q) < 60 for q in CENTRI):
        continue
    vicino = dist < 220                                  # il fascio dei dettagli intorno alla strada
    if not vicino and caso.random() > 0.12:              # lontano: solo un po' di riempimento
        continue
    if z_ := int(zona[y, x]) == 4 and caso.random() > 0.6:   # il deserto è più vuoto
        continue
    z = int(zona[y, x])
    s = scegli(z)
    w, h = s.size
    if y - h < 0 or x - w // 2 < 0 or x + w // 2 >= L:
        continue
    piedi = (slice(max(0, y - min(h // 3, 24)), y + 1), slice(max(0, x - w // 2), x + w // 2))
    if vietato[piedi].any() or (distanza[piedi] < 28).any() or occupato[piedi].any():
        continue
    if occupato[max(0, y - h + 4):y + 1, max(0, x - w // 2 + 2):x + w // 2 - 2].any():
        continue
    occupato[max(0, y - h):y + 3, max(0, x - w // 2 - 1):x + w // 2 + 1] = True
    oggetti.append((y, x, s))

ombre = Image.new("RGBA", immagine.size, (0, 0, 0, 0))
for y, x, s in oggetti:
    ombra_a_terra(ombre, x, y, s)
immagine = Image.alpha_composite(immagine.convert("RGBA"), ombre)
for y, x, s in sorted(oggetti, key=lambda o: o[0]):                  # dall'alto in basso: chi è davanti copre
    immagine.alpha_composite(s, (x - s.width // 2, y - s.height + 1))
immagine = immagine.convert("RGB")

# --- l'uscita ------------------------------------------------------------------------------------------
opzioni = argparse.ArgumentParser(description="La mappa del regno incantato")
opzioni.add_argument("--anteprime", metavar="CARTELLA", help="anche alcune inquadrature con caselle e Pixellino")
scelte = opzioni.parse_args()
uscita = QUI / "gioca" / f"{MONDO['mappa']}-1.png"
immagine.save(uscita)
print(f"Scritta {uscita} ({L} x {A})")
if scelte.anteprime:
    anteprima = immagine.copy()
    d = ImageDraw.Draw(anteprima)
    for n, (x, y) in enumerate(CENTRI):
        colore = (6, 214, 160) if n < 4 else ((255, 209, 102) if n == 4 else (250, 250, 250))
        d.ellipse([x - 18, y - 6, x + 18, y + 11], fill=(60, 60, 75))
        d.ellipse([x - 18, y - 9, x + 18, y + 8], fill=colore, outline=K, width=2)
    pix = Image.open(QUI / "gioca" / "pixellino-normale-1.png").convert("RGBA")
    x, y = CENTRI[4]
    anteprima.paste(pix, (int(x) - pix.width // 2, int(y) - pix.height + 1), pix)
    cartella = Path(scelte.anteprime)
    cartella.mkdir(parents=True, exist_ok=True)
    anteprima.save(cartella / "regno-tutto.png")
    for nome, (cx, cy) in {"bosco": CENTRI[4], "villaggio": CENTRI[0], "ponte": SENTIERO[18],
                           "deserto": CENTRI[10], "castello": SENTIERO[-1]}.items():
        w, h = 1280 // 3, 800 // 3                     # lo schermo: la mappa ingrandita 3 volte
        x0 = int(min(max(0, cx - w // 2), L - w)); y0 = int(min(max(0, cy - h // 2 - 20), A - h))
        anteprima.crop((x0, y0, x0 + w, y0 + h)).resize((w * 3, h * 3), Image.NEAREST).save(cartella / f"regno-{nome}.png")
    print(f"Anteprime in {cartella}")
