"""Esplora l'Italia con Pixellino: la carta d'Italia da esplorare con il mouse.

Si parte dall'Italia intera con le regioni; un clic su una regione la apre: dentro ci sono le province con i
capoluoghi, i laghi, i fiumi e le montagne. Fermando il mouse su un posto Pixellino ne dice il nome; con un
clic racconta qualcosa. Con "Dov'è...?" Pixellino fa le domande ("Dov'è la Toscana?") e la bambina cerca.
Sbagliare non toglie niente: Pixellino dice che cosa si è toccato e, dopo due tentativi, fa lampeggiare il
posto giusto.

I pallini delle città (i capoluoghi di provincia) si cliccano: Pixellino racconta una curiosità e mostra
una foto della città (citta.toml, foto in citta/). Ogni posto ha più curiosità: a ogni clic ne dice
un'altra.

Dentro le regioni ci sono anche le cartoline: foto vere di posti italiani (cartoline.toml, foto in
cartoline/). Con "Cartoline" Pixellino ne mostra una e la bambina cerca in che regione è.

Con il pulsante "Satellite" la carta disegnata diventa la foto dal satellite (satellite/, preparata da
dati/prepara-satellite.py): sopra restano i confini, i fiumi, i laghi, le montagne e le città, da cliccare.

La carta (italia.json) la prepara dati/prepara-italia.py; le parole sono in luoghi.toml. Le regioni
visitate, le cartoline viste e la scelta della carta si ricordano in ~/.local/share/pixellino/esplora.json.
"""

from __future__ import annotations

import json
import math
import random
import re
import sys
import tomllib
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import cairo
import pygame

import comune as c

FILE_CARTA = c.QUI / "italia.json"
FILE_LUOGHI = c.QUI / "luoghi.toml"
FILE_CARTOLINE = c.QUI / "cartoline.toml"
CARTELLA_CARTOLINE = c.QUI / "cartoline"
FILE_CITTA = c.QUI / "citta.toml"
CARTELLA_CITTA = c.QUI / "citta"
CARTELLA_SATELLITE = c.QUI / "satellite"
FILE_RICORDI = Path.home() / ".local/share/pixellino/esplora.json"

MARE = (189, 230, 241)
MARE_ONDE = (168, 216, 233)
ESTERO = (236, 230, 214)
ESTERO_BORDO = (176, 170, 155)
ALTRE_REGIONI = (226, 220, 202)
ACQUA = (110, 185, 225)
ACQUA_BORDO = (60, 130, 185)
ISOLA = (190, 230, 170)
GRIGIO_SCRITTE = (150, 140, 120)
PASTELLI = [(255, 200, 221), (255, 222, 150), (190, 230, 170), (200, 215, 250), (225, 200, 240),
            (255, 190, 160), (170, 225, 215)]
VERDE_GIUSTO = (120, 220, 150)
ROSA_SBAGLIATO = (255, 150, 170)
GIALLO_AIUTO = (255, 209, 102)
MARE_SATELLITE = (14, 28, 58)          # dove la foto dal satellite non arriva (schermi molto larghi)
FIUME_SATELLITE = (120, 205, 255)

ATTESA_NOME_S = 0.6
LAGO_PER_DOMANDE = 28        # pixel (a 1280 x 800): un lago più piccolo sulla carta non si chiede
FESTA_S = 1.8
LAMPEGGIO_S = 3.0
MOSTRA_S = 2.6                 # sfida: dopo una risposta sbagliata, quanto lampeggia quella giusta
CARTOLINE_NELLA_SFIDA = 0.4    # sfida: quante domande, più o meno, sono sulle cartoline viste
MOLLEGGIO_S = 0.32

# Dove sta la carta, a 1280 x 800 (con z() diventa lo schermo vero)
CARTA_RETT = (300, 124, 720, 664)
COLONNA_X = 1030
ALTO_COLONNA = 92
"""Dove comincia la colonna di destra (regioni visitate, cartoline): sotto l'angolo dell'orologio del tempo
(comune.ANGOLO_OROLOGIO), che la schermata dei giochi mette lì sopra ogni gioco."""
"""Da qui a destra (a 1280 x 800) la colonna con contatori e pulsanti, a tinta unita: la carta non ci arriva, così i
pulsanti non coprono la carta e sotto di loro non si tocca nessun posto (26 dicembre: passando sul pulsante del
satellite si evidenziava la regione sotto)."""
SFONDO_COLONNA = (250, 244, 228)
ITALIA = (6.55, 36.6, 18.55, 47.1)          # lon0, lat0, lon1, lat1


# --- La carta ------------------------------------------------------------------------------------------
@dataclass(eq=False)
class Luogo:
    tipo: str                    # regione, provincia, lago, fiume, monte, cartolina
    nome: str
    detto: str                   # con l'articolo: "la Toscana"
    racconti: list = field(default_factory=list)   # le curiosità: una a ogni clic
    poligoni: list = field(default_factory=list)   # [[anello esterno, buchi...], ...], anelli di (lon, lat)
    isole: list = field(default_factory=list)      # laghi: le isole, anelli di (lon, lat)
    linee: list = field(default_factory=list)      # fiumi
    punto: tuple | None = None   # dove scrivere il nome; per i monti, la cima
    regione: str = ""            # province: la regione
    regioni: list = field(default_factory=list)    # laghi: le regioni in cui stanno
    capoluogo: str = ""          # regioni
    capoluoghi: list = field(default_factory=list)  # province: (nome, lon, lat, regionale)
    quota: int = 0
    dentro: str = ""             # regioni: "in Toscana", "nel Lazio"
    codice: str = ""             # cartoline e città: il nome del file della foto (senza .jpg)
    credito: str = ""            # cartoline e città: autore e licenza della foto
    titolo: str = ""             # cartoline e città: che cosa c'è scritto sotto la foto
    _riquadro: tuple | None = None

    @property
    def racconto(self) -> str:
        """La prima curiosità (quella che si dice la prima volta)."""
        return self.racconti[0] if self.racconti else ""

    def punti(self):
        for poligono in self.poligoni:
            yield from poligono[0]
        for linea in self.linee:
            yield from linea
        if self.punto and not self.poligoni and not self.linee:
            yield self.punto

    def riquadro_principale(self) -> tuple[float, float, float, float]:
        """Il riquadro senza le isolette lontane (Lampedusa, Pantelleria...): la vista della regione si centra
        su questo, così la regione resta grande."""
        if not self.poligoni:
            return self.riquadro()
        aree = [area(p[0]) for p in self.poligoni]
        grandi = [p for p, a in zip(self.poligoni, aree) if a >= max(aree) * 0.01]
        xs, ys = zip(*(q for p in grandi for q in p[0]))
        return min(xs), min(ys), max(xs), max(ys)

    def riquadro(self) -> tuple[float, float, float, float]:
        if self._riquadro is None:
            xs, ys = zip(*self.punti())
            self._riquadro = (min(xs), min(ys), max(xs), max(ys))
        return self._riquadro


def area(anello) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anello, anello[1:] + anello[:1]))) / 2


def decodifica(codice: list[int], precisione: int) -> list[tuple[float, float]]:
    punti, x, y = [], 0, 0
    for i in range(0, len(codice), 2):
        x, y = x + codice[i], y + codice[i + 1]
        punti.append((x / precisione, y / precisione))
    return punti


def codice_citta(nome: str) -> str:
    """Il nome del file di una città o di una vista: "Reggio di Calabria" -> "reggio-di-calabria", "Forlì" ->
    "forli" (come in dati/prepara-cartoline.py e dati/prepara-satellite.py)."""
    semplice = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", semplice).strip("-")


def racconti_di(voce: dict) -> list[str]:
    """Le curiosità di un posto in luoghi.toml: "racconti" (un elenco) o un solo "racconto"."""
    if "racconti" in voce:
        return [r for r in voce["racconti"] if r]
    return [voce["racconto"]] if voce.get("racconto") else []


def maiuscola(testo: str) -> str:
    return testo[:1].upper() + testo[1:]


def elenco(nomi: list[str]) -> str:
    return nomi[0] if len(nomi) == 1 else ", ".join(nomi[:-1]) + " e " + nomi[-1]


class Carta:
    """Regioni, province, laghi, fiumi, monti e paesi vicini, con le loro parole."""

    def __init__(self, file_carta: Path = FILE_CARTA, file_luoghi: Path = FILE_LUOGHI,
                 file_cartoline: Path = FILE_CARTOLINE, cartella_cartoline: Path = CARTELLA_CARTOLINE,
                 file_citta: Path = FILE_CITTA, cartella_citta: Path = CARTELLA_CITTA):
        dati = json.loads(file_carta.read_text(encoding="utf-8"))
        testi = tomllib.loads(file_luoghi.read_text(encoding="utf-8"))
        self.fonti: list[str] = dati.get("fonti", [])
        precisione = dati["precisione"]
        archi = [decodifica(a, precisione) for a in dati["archi"]]

        def anello(indici):
            punti: list = []
            for i in indici:
                arco = archi[i] if i >= 0 else archi[~i][::-1]
                punti += arco[1:] if punti else arco
            return punti

        def poligoni(elemento):
            return [[anello(a) for a in poligono] for poligono in elemento["poligoni"]]

        self.regioni = []
        for r in dati["regioni"]:
            t = testi["regione"][r["nome"]]
            self.regioni.append(Luogo("regione", r["nome"], t["detto"], racconti_di(t), poligoni(r),
                                      punto=tuple(r["etichetta"]), capoluogo=t["capoluogo"],
                                      dentro=t.get("in", "in " + r["nome"])))
        self.province = [
            Luogo("provincia", p["nome"], f"la provincia di {p['nome']}", poligoni=poligoni(p),
                  punto=tuple(p["etichetta"]), regione=p["regione"],
                  capoluoghi=[(q["nome"], q["lon"], q["lat"], q["regionale"]) for q in p["capoluoghi"]])
            for p in dati["province"]]
        self.laghi = []
        for l in dati["laghi"]:
            t = testi.get("lago", {}).get(l["nome"], {})
            esterni = [decodifica(a, precisione) for a in l["esterni"]]
            self.laghi.append(Luogo("lago", l["nome"], t.get("detto", l["nome"]), racconti_di(t),
                                    poligoni=[[a] for a in esterni],
                                    isole=[decodifica(a, precisione) for a in l["isole"]], regioni=l["regioni"]))
        self.fiumi = []
        for f in dati["fiumi"]:
            t = testi.get("fiume", {}).get(f["nome"], {})
            self.fiumi.append(Luogo("fiume", f["nome"], t.get("detto", f["nome"]), racconti_di(t),
                                    linee=[decodifica(l, precisione) for l in f["linee"]]))
        self.monti = [Luogo("monte", m["nome"], m["detto"], racconti_di(m), punto=(m["lon"], m["lat"]),
                            quota=m["quota"]) for m in testi.get("monte", [])]
        self.paesi = [[decodifica(a, precisione) for a in p["anelli"]] for p in dati["paesi"]]
        self.cartella_cartoline = cartella_cartoline
        self.cartoline = leggi_cartoline(file_cartoline, cartella_cartoline)
        self.cartella_citta = cartella_citta
        self.citta = leggi_citta(dati["province"], file_citta, cartella_citta)

    def regione(self, nome: str) -> Luogo:
        return next(r for r in self.regioni if r.nome == nome)

    def province_di(self, regione: Luogo) -> list[Luogo]:
        return [p for p in self.province if p.regione == regione.nome]

    def laghi_di(self, regione: Luogo) -> list[Luogo]:
        return [l for l in self.laghi if regione.nome in l.regioni]

    def cartoline_di(self, regione: Luogo) -> list[Luogo]:
        return [k for k in self.cartoline if k.regione == regione.nome]

    def citta_di(self, regione: Luogo) -> list[Luogo]:
        return [k for k in self.citta if k.regione == regione.nome]

    def cartella_foto(self, luogo: Luogo) -> Path:
        return self.cartella_citta if luogo.tipo == "citta" else self.cartella_cartoline


def leggi_crediti(cartella: Path) -> dict:
    try:
        return json.loads((cartella / "crediti.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as errore:
        print(f"Esplora: crediti delle foto non letti: {errore}", file=sys.stderr)
        return {}


def credito(voce: dict) -> str:
    return f"Foto: {voce.get('autore', '?')}, {voce.get('licenza', '?')}, da Wikimedia Commons"


def leggi_citta(province: list, file: Path, cartella: Path) -> list[Luogo]:
    """I capoluoghi di provincia (da italia.json), con le curiosità e la foto (se c'è: senza, solo il racconto)."""
    try:
        testi = tomllib.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as errore:
        print(f"Esplora: città non lette: {errore}", file=sys.stderr)
        testi = {}
    crediti = leggi_crediti(cartella)
    citta = []
    for p in province:
        for q in p["capoluoghi"]:
            t = testi.get(q["nome"], {})
            codice = codice_citta(q["nome"])
            foto = codice in crediti and (cartella / f"{codice}.jpg").is_file()
            citta.append(Luogo("citta", q["nome"], q["nome"], racconti_di(t), punto=(q["lon"], q["lat"]),
                               regione=p["regione"], quota=1 if q["regionale"] else 0,
                               codice=codice if foto else "", credito=credito(crediti[codice]) if foto else "",
                               titolo=t.get("titolo", q["nome"])))
    return citta


def leggi_cartoline(file: Path, cartella: Path) -> list[Luogo]:
    """Le cartoline con la foto al suo posto (una foto che manca toglie solo quella cartolina)."""
    try:
        elenco = tomllib.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as errore:
        print(f"Esplora: cartoline non lette: {errore}", file=sys.stderr)
        return []
    crediti = leggi_crediti(cartella)
    cartoline = []
    for codice, k in elenco.items():
        if not (cartella / f"{codice}.jpg").is_file():
            continue
        cartoline.append(Luogo("cartolina", k["titolo"], k["titolo"], racconti_di(k), punto=(k["lon"], k["lat"]),
                               regione=k["regione"], codice=codice, credito=credito(crediti.get(codice, {})),
                               titolo=k["titolo"]))
    return cartoline


_CARTA: Carta | None = None


def carta_condivisa() -> Carta:
    """La carta si legge una volta sola (si riusa tornando al gioco dal menu)."""
    global _CARTA
    if _CARTA is None:
        _CARTA = Carta()
    return _CARTA


def colori_vicini(luoghi: list[Luogo]) -> dict[Luogo, tuple]:
    """Un colore pastello per luogo, diverso da quello dei vicini (confini con punti in comune)."""
    punti = [{(round(x, 3), round(y, 3)) for pol in l.poligoni for (x, y) in pol[0]} for l in luoghi]
    scelti: list[int] = []
    for i in range(len(luoghi)):
        vietati = {scelti[j] for j in range(i) if len(punti[i] & punti[j]) > 1}
        scelti.append(next(k for k in range(len(PASTELLI)) if k not in vietati))
    return {l: PASTELLI[k] for l, k in zip(luoghi, scelti)}


# --- Proiezione ----------------------------------------------------------------------------------------
class Vista:
    """Da lon/lat a pixel dello schermo: il riquadro geografico entra tutto nel rettangolo, centrato."""

    def __init__(self, riquadro: tuple[float, float, float, float], rett: pygame.Rect):
        lon0, lat0, lon1, lat1 = riquadro
        self.k = math.cos(math.radians((lat0 + lat1) / 2))
        self.s = min(rett.width / max(1e-6, (lon1 - lon0) * self.k), rett.height / max(1e-6, lat1 - lat0))
        self.lon_c, self.lat_c = (lon0 + lon1) / 2, (lat0 + lat1) / 2
        self.x_c, self.y_c = rett.centerx, rett.centery

    def __call__(self, lon: float, lat: float) -> tuple[float, float]:
        return self.x_c + (lon - self.lon_c) * self.k * self.s, self.y_c - (lat - self.lat_c) * self.s

    def inversa(self, x: float, y: float) -> tuple[float, float]:
        """Da pixel dello schermo a lon/lat."""
        return self.lon_c + (x - self.x_c) / (self.k * self.s), self.lat_c - (y - self.y_c) / self.s


# --- La carta dal satellite ----------------------------------------------------------------------------
class Satellite:
    """Le foto dal satellite (satellite/CODICE.jpg, una per l'Italia e una per regione) con il loro riquadro
    geografico (satellite/viste.json). Sono in plate carrée: lon e lat vanno dritte sui pixel, come nella Vista,
    quindi per lo schermo basta ritagliare e ingrandire."""

    def __init__(self, cartella: Path = CARTELLA_SATELLITE):
        self.cartella = cartella
        try:
            dati = json.loads((cartella / "viste.json").read_text(encoding="utf-8"))
            self.viste = {k: tuple(v) for k, v in dati["viste"].items()
                          if (cartella / f"{k}.jpg").is_file()}
            self.fonte = dati.get("fonte", "")
        except (OSError, ValueError, KeyError, TypeError):
            self.viste, self.fonte = {}, ""
        self._foto: dict[str, pygame.Surface] = {}

    def c_e(self, codice: str) -> bool:
        return codice in self.viste

    def foto(self, codice: str) -> pygame.Surface:
        if codice not in self._foto:
            if len(self._foto) >= 2:             # sono grandi: in memoria al massimo due
                self._foto.clear()
            immagine = pygame.image.load(str(self.cartella / f"{codice}.jpg"))
            self._foto[codice] = immagine.convert() if pygame.display.get_surface() else immagine
        return self._foto[codice]

    def sfondo(self, codice: str, vista: Vista, larghezza: int, altezza: int) -> pygame.Surface:
        """Lo schermo intero con la foto dal satellite al posto giusto per 'vista'."""
        schermo = pygame.Surface((larghezza, altezza))
        schermo.fill(MARE_SATELLITE)
        try:
            foto = self.foto(codice)
        except (pygame.error, FileNotFoundError) as errore:
            print(f"Esplora: foto dal satellite mancante {codice}: {errore}", file=sys.stderr)
            return schermo
        lon0, lat0, lon1, lat1 = self.viste[codice]
        w, h = foto.get_size()
        # dove cadono gli angoli dello schermo sulla foto (in pixel della foto)
        (a_lon, a_lat), (b_lon, b_lat) = vista.inversa(0, 0), vista.inversa(larghezza, altezza)
        fx0, fy0 = (a_lon - lon0) / (lon1 - lon0) * w, (lat1 - a_lat) / (lat1 - lat0) * h
        fx1, fy1 = (b_lon - lon0) / (lon1 - lon0) * w, (lat1 - b_lat) / (lat1 - lat0) * h
        sx, sy = larghezza / (fx1 - fx0), altezza / (fy1 - fy0)          # pixel dello schermo per pixel della foto
        ritaglio = pygame.Rect(math.floor(max(0.0, fx0)), math.floor(max(0.0, fy0)), 0, 0)
        ritaglio.width = min(w, math.ceil(min(w, fx1))) - ritaglio.left
        ritaglio.height = min(h, math.ceil(min(h, fy1))) - ritaglio.top
        if ritaglio.width <= 0 or ritaglio.height <= 0:
            return schermo
        x, y = (ritaglio.left - fx0) * sx, (ritaglio.top - fy0) * sy
        misura = (max(1, round(ritaglio.width * sx)), max(1, round(ritaglio.height * sy)))
        schermo.blit(pygame.transform.smoothscale(foto.subsurface(ritaglio), misura), (round(x), round(y)))
        return schermo


# --- Disegni con cairo (bordi lisci) ------------------------------------------------------------------
def rgb(colore, alfa: float = 1.0):
    return colore[0] / 255, colore[1] / 255, colore[2] / 255, alfa


def schiarisci(colore, f: float):
    return tuple(int(v + (255 - v) * f) for v in colore)


def scurisci(colore, f: float):
    return tuple(int(v * (1 - f)) for v in colore)


def in_pygame(superficie: cairo.ImageSurface, alfa: bool) -> pygame.Surface:
    superficie.flush()
    immagine = pygame.image.frombuffer(bytes(superficie.get_data()),
                                       (superficie.get_width(), superficie.get_height()), "BGRA")
    if not pygame.display.get_surface():
        return immagine.copy()
    return immagine.convert_alpha() if alfa else immagine.convert()


def traccia_anelli(cr: cairo.Context, vista: Vista, anelli) -> None:
    for anello in anelli:
        for i, (lon, lat) in enumerate(anello):
            if i == 0:
                cr.move_to(*vista(lon, lat))
            else:
                cr.line_to(*vista(lon, lat))
        cr.close_path()


def traccia_luogo(cr: cairo.Context, vista: Vista, luogo: Luogo) -> None:
    for poligono in luogo.poligoni:
        traccia_anelli(cr, vista, poligono)


def riempi(cr, colore, bordo=None, spessore=1.0, alfa=1.0) -> None:
    cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    cr.set_source_rgba(*rgb(colore, alfa))
    if bordo is None:
        cr.fill()
        return
    cr.fill_preserve()
    cr.set_source_rgba(*rgb(bordo))
    cr.set_line_width(spessore)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.stroke()


def linee_fiume(cr, vista: Vista, fiume: Luogo, colore, spessore) -> None:
    for linea in fiume.linee:
        for i, (lon, lat) in enumerate(linea):
            if i == 0:
                cr.move_to(*vista(lon, lat))
            else:
                cr.line_to(*vista(lon, lat))
    cr.set_source_rgba(*rgb(colore))
    cr.set_line_width(spessore)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.stroke()


def monte(cr, x: float, y: float, s: float) -> None:
    """Una montagna a pixel, con la neve in cima: la base è in (x, y), un pixel è grande s."""
    for riga in range(7):
        larga = 2 * riga + 1
        cr.set_source_rgba(*rgb((255, 255, 255) if riga < 3 else (150, 140, 165)))
        cr.rectangle(x - larga * s / 2, y - (7 - riga) * s, larga * s, s)
        cr.fill()
    cr.set_source_rgba(*rgb(c.SCURO))
    for riga in range(7):
        larga = 2 * riga + 1
        cr.rectangle(x - larga * s / 2 - s, y - (7 - riga) * s, s, s)
        cr.rectangle(x + larga * s / 2, y - (7 - riga) * s, s, s)
    cr.rectangle(x - 15 * s / 2 - s, y, 17 * s, s)
    cr.fill()


class Scritte:
    """Scritte sulla carta, con l'alone bianco, senza sovrapporsi: se non c'è posto una scritta si salta."""

    def __init__(self, cr: cairo.Context):
        self.cr = cr
        self.occupati: list[tuple[float, float, float, float]] = []

    def libero(self, r) -> bool:
        return all(r[2] < o[0] or r[0] > o[2] or r[3] < o[1] or r[1] > o[3] for o in self.occupati)

    def occupa(self, x0, y0, x1, y1) -> None:
        self.occupati.append((x0, y0, x1, y1))

    def scrivi(self, testo, x, y, dimensione, colore=c.SCURO, corsivo=False, grassetto=True,
               posizioni=("centro",), distanza=0.0, alone=True) -> bool:
        cr = self.cr
        cr.select_font_face("DejaVu Sans", cairo.FONT_SLANT_ITALIC if corsivo else cairo.FONT_SLANT_NORMAL,
                            cairo.FONT_WEIGHT_BOLD if grassetto else cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(dimensione)
        est = cr.text_extents(testo)
        w, h = est.x_advance, dimensione
        for posizione in posizioni:
            bx, by = {"centro": (x - w / 2, y + h * 0.35), "destra": (x + distanza, y + h * 0.35),
                      "sinistra": (x - distanza - w, y + h * 0.35), "sopra": (x - w / 2, y - distanza),
                      "sotto": (x - w / 2, y + distanza + h * 0.8)}[posizione]
            r = (bx - 2, by - h * 0.85, bx + w + 2, by + h * 0.25)
            if self.libero(r):
                self.occupati.append(r)
                if alone:
                    cr.move_to(bx, by)
                    cr.text_path(testo)
                    cr.set_source_rgba(1, 1, 1, 0.9)
                    cr.set_line_width(dimensione / 4)
                    cr.set_line_join(cairo.LINE_JOIN_ROUND)
                    cr.stroke()
                cr.move_to(bx, by)
                cr.set_source_rgba(*rgb(colore))
                cr.show_text(testo)
                cr.new_path()
                return True
        return False


# --- Il gioco --------------------------------------------------------------------------------------------
def leggi_ricordi(file: Path) -> dict:
    """Le regioni visitate, le cartoline viste, se la carta è quella dal satellite, i posti aperti (che
    sbloccano le loro domande) e le risposte: per ogni regione, ogni domanda con l'esito dell'ultima volta."""
    try:
        dati = json.loads(file.read_text(encoding="utf-8"))
        risposte = {str(r): {str(k): bool(v) for k, v in d.items()}
                    for r, d in dati.get("risposte", {}).items() if isinstance(d, dict)}
        return {"visitate": set(dati.get("visitate", [])), "cartoline": set(dati.get("cartoline", [])),
                "satellite": bool(dati.get("satellite", False)), "aperti": set(dati.get("aperti", [])),
                "risposte": risposte}
    except (OSError, ValueError, AttributeError):
        return {"visitate": set(), "cartoline": set(), "satellite": False, "aperti": set(), "risposte": {}}


def leggi_visitate(file: Path) -> set[str]:
    return leggi_ricordi(file)["visitate"]


def scrivi_ricordi(file: Path, visitate: set[str], cartoline: set[str], satellite: bool = False,
                   aperti: set[str] | None = None, risposte: dict | None = None) -> None:
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps({"visitate": sorted(visitate), "cartoline": sorted(cartoline),
                                    "satellite": satellite, "aperti": sorted(aperti or ()),
                                    "risposte": risposte or {}}, ensure_ascii=False), encoding="utf-8")
    except OSError as errore:
        print(f"Esplora: ricordi non salvati: {errore}", file=sys.stderr)


def a_capo(testo: str, carattere: pygame.font.Font, larghezza: int) -> list[str]:
    """Il testo spezzato in righe che stanno in 'larghezza' (una parola più lunga resta da sola sulla sua riga)."""
    righe, riga = [], ""
    for parola in testo.split():
        prova = f"{riga} {parola}".strip()
        if carattere.size(prova)[0] > larghezza and riga:
            righe.append(riga)
            riga = parola
        else:
            riga = prova
    return righe + [riga] if riga else righe


class Pulsante:
    def __init__(self, testo: str, colore, rett: pygame.Rect):
        self.testo, self.colore, self.rett = testo, colore, rett

    def disegna(self, schermo, risorse, evidenziato=False, disegno: pygame.Surface | None = None) -> None:
        """Il pulsante; con 'disegno', un'immagine piccola a sinistra della scritta."""
        ombra = self.rett.move(0, c.z(6))
        pygame.draw.rect(schermo, scurisci(self.colore, 0.25), ombra, border_radius=c.z(22))
        pygame.draw.rect(schermo, self.colore, self.rett, border_radius=c.z(22))
        spazio = self.rett.inflate(-c.z(24), 0)
        if disegno is not None:
            posto = disegno.get_rect(midleft=(self.rett.left + c.z(14), self.rett.centery))
            schermo.blit(disegno, posto)
            pygame.draw.rect(schermo, c.SCURO, posto.inflate(2, 2), width=max(1, c.z(2)))
            spazio.width -= posto.width + c.z(8)
            spazio.left = posto.right + c.z(8)
        pygame.draw.rect(schermo, c.SCURO, self.rett, width=max(2, c.z(6 if evidenziato else 4)),
                         border_radius=c.z(22))
        dimensione = 30
        while dimensione > 16 and risorse.carattere(dimensione).size(self.testo)[0] > spazio.width:
            dimensione -= 2
        c.scrivi(schermo, risorse, self.testo, dimensione, c.SCURO, spazio.center)

    def premuto(self, evento) -> bool:
        return evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 and self.rett.collidepoint(evento.pos)


DOMANDE_PER_STELLINA = 5
"""Le stelline (idea del genitore, 26 dicembre): aprire un posto ne sblocca la domanda (la regione visitata,
una provincia, una città o un lago cliccati, una cartolina vista); ogni domanda ricorda l'esito dell'ultima
volta (giusta se al primo tentativo). Una stellina per regione quando ha risposto ad almeno
DOMANDE_PER_STELLINA domande diverse di quella regione (o a tutte, se ne ha meno) e almeno GIUSTE_PER_STELLINA
di quelle sono giuste."""
GIUSTE_PER_STELLINA = 0.8


def chiave(luogo: "Luogo") -> str:
    """Il nome di un posto nei ricordi ("provincia:Siena", "cartolina:mole")."""
    return f"{luogo.tipo}:{luogo.codice or luogo.nome}"


class Esplora(c.Scena):
    def __init__(self, *argomenti, carta: Carta | None = None, ricordi: Path = FILE_RICORDI,
                 caso: random.Random | None = None, satellite: Satellite | None = None, sfida: bool = False):
        super().__init__(*argomenti)
        # la sfida (comune.Sfida, con tutte le stelline): le domande su tutta l'Italia, regioni e cartoline viste
        # mescolate, senza aiuti; una risposta sbagliata costa un cuore e Pixellino mostra quella giusta
        self.sfida = c.Sfida(self, "esplora") if sfida else None
        self.carta = carta or carta_condivisa()
        self.sat = satellite if satellite is not None else Satellite()
        self.caso = caso or random.Random()
        self.file_ricordi = ricordi
        ricordati = leggi_ricordi(ricordi)
        self.visitate = ricordati["visitate"] & {r.nome for r in self.carta.regioni}
        self.viste = ricordati["cartoline"] & {k.codice for k in self.carta.cartoline}
        self.satellite = ricordati["satellite"] and self.sat.c_e("italia")
        self.aperti: set[str] = ricordati["aperti"]
        self.risposte: dict[str, dict[str, bool]] = ricordati["risposte"]
        self.rett_carta = pygame.Rect(c.z(CARTA_RETT[0]), c.z(CARTA_RETT[1]), c.z(CARTA_RETT[2]), c.z(CARTA_RETT[3]))
        self.domande = Pulsante("Dov'è...?", GIALLO_AIUTO, pygame.Rect(c.z(1040), c.z(560), c.z(220), c.z(84)))
        self.indietro = Pulsante("◀ Italia", c.CREMA, pygame.Rect(c.z(1040), c.z(668), c.z(220), c.z(84)))
        self.pulsante_cartoline = Pulsante("Cartoline", (255, 200, 221), self.indietro.rett.copy())
        self.pulsante_satellite = Pulsante("Satellite", (200, 215, 250),
                                           pygame.Rect(c.z(1040), c.z(474), c.z(220), c.z(74)))
        self.giri: dict[Luogo, int] = {}       # quante curiosità di ogni posto ha già detto Pixellino
        self.pallino_spiegato = False          # "clicca sul pallino della città": lo dice una volta
        self.regione: Luogo | None = None
        self.quiz = False
        self.modo = "dove"            # le domande: "dove" (Dov'è...?) o "cartoline" (di che regione è?)
        self.aperta: Luogo | None = None       # la cartolina mostrata in grande
        self.cartolina: Luogo | None = None    # la cartolina della domanda
        self._foto: dict = {}
        self.domanda: Luogo | None = None
        self.sbagli = 0
        self.giuste = 0
        self.festa = 0.0
        self.lampeggio = 0.0
        self.mostra = 0.0             # sfida: i secondi in cui lampeggia la risposta giusta, poi la domanda dopo
        self.toccato: tuple[Luogo, float] | None = None   # il posto sbagliato, che si colora per un momento
        self.sopra: Luogo | None = None
        self.mouse = (0, 0)
        self.fermo = 0.0
        self.detto: Luogo | None = None
        self.tempo = 0.0
        self.fumetto = ""
        self._fumetto_superficie: pygame.Surface | None = None
        self._sfondi: dict = {}
        self._mappe: dict = {}
        self._evidenziati: dict = {}
        self._interfaccia: list[pygame.Rect] = []   # testata, Pixellino, fumetto: sotto non si tocca la carta
        if self.sfida:
            self.quiz = True
            domanda = self.nuova_domanda(annuncia=False)
            self.di(" ".join((self.frasi.testo("sfida-inizio"), self.frasi.testo("esplora-sfida"), domanda)))
        else:
            self.entra(None)

    # --- che cosa si vede ---------------------------------------------------------------------------
    def luoghi_attivi(self) -> list[Luogo]:
        """I posti che si possono toccare nella vista di adesso (l'ordine conta: gli ultimi stanno sopra)."""
        if self.regione is None:
            return list(self.carta.regioni)
        altre = [r for r in self.carta.regioni if r is not self.regione]
        province = self.carta.province_di(self.regione)
        dentro = province if len(province) > 1 else [self.regione]
        return (altre + dentro + self.fiumi_visibili() + self.laghi_visibili() + self.monti_visibili()
                + self.carta.citta_di(self.regione) + self.carta.cartoline_di(self.regione))

    def _nel_riquadro(self, luogo: Luogo, margine: float = 0.0) -> bool:
        x0, y0, x1, y1 = self.riquadro_vista()
        a0, b0, a1, b1 = luogo.riquadro()
        return not (a1 < x0 - margine or a0 > x1 + margine or b1 < y0 - margine or b0 > y1 + margine)

    def laghi_visibili(self) -> list[Luogo]:
        return [l for l in self.carta.laghi if self._nel_riquadro(l)]

    def fiumi_visibili(self) -> list[Luogo]:
        return [f for f in self.carta.fiumi if self._nel_riquadro(f)]

    def monti_visibili(self) -> list[Luogo]:
        x0, y0, x1, y1 = self.riquadro_vista()
        return [m for m in self.carta.monti if x0 <= m.punto[0] <= x1 and y0 <= m.punto[1] <= y1]

    def riquadro_vista(self) -> tuple[float, float, float, float]:
        if self.regione is None:
            return ITALIA
        x0, y0, x1, y1 = self.regione.riquadro_principale()
        mx, my = (x1 - x0) * 0.06 + 0.05, (y1 - y0) * 0.06 + 0.05
        # Quello che la vista mostra davvero, allargato al rettangolo della carta
        vista = Vista((x0 - mx, y0 - my, x1 + mx, y1 + my), self.rett_carta)
        mezzo_w = self.rett_carta.width / 2 / (vista.s * vista.k)
        mezzo_h = self.rett_carta.height / 2 / vista.s
        return vista.lon_c - mezzo_w, vista.lat_c - mezzo_h, vista.lon_c + mezzo_w, vista.lat_c + mezzo_h

    def vista(self) -> Vista:
        if self.regione is None:
            return Vista(ITALIA, self.rett_carta)
        return Vista(self.riquadro_vista(), self.rett_carta)

    def chiave(self):
        return (self.regione.nome if self.regione else "", self.quiz, self.modo, self.satellite, c.LARGO, c.ALTO)

    def codice_vista(self) -> str:
        """Il nome della foto dal satellite di questa vista: "italia" o la regione ("valle-d-aosta")."""
        return codice_citta(self.regione.nome) if self.regione else "italia"

    def con_satellite(self) -> bool:
        return self.satellite and self.sat.c_e(self.codice_vista())

    # --- cambiare vista ------------------------------------------------------------------------------
    def entra(self, regione: Luogo | None) -> None:
        self.regione = regione
        self.sopra = self.detto = None
        self.domanda, self.sbagli, self.lampeggio, self.toccato = None, 0, 0.0, None
        if regione is None:
            if self.quiz:
                self.nuova_domanda()
            else:
                self.di(self.frasi.testo("esplora-inizio"))
            return
        self.visitate.add(regione.nome)
        self.ricorda()
        parti = [maiuscola(regione.detto) + "!", self.prossimo_racconto(regione),
                 self.frasi.testo("esplora-capoluogo", capoluogo=regione.capoluogo)]
        if self.quiz and (self.modo != "dove" or not self.domande_possibili()):
            if self.modo == "dove":           # niente di sbloccato qui: prima si esplora
                parti.append(self.frasi.testo("esplora-prima-scopri"))
            self.quiz, self.modo = False, "dove"
            self.domande.testo = "Dov'è...?"
            parti.append(self.frasi.testo(self.frase_dentro()))
        elif self.quiz:
            parti.append(self.nuova_domanda(annuncia=False))
        else:
            parti.append(self.frasi.testo(self.frase_dentro()))
        self.di(" ".join(p for p in parti if p))

    # --- domande sbloccate e stelline -----------------------------------------------------------------
    def apre(self, luogo: Luogo) -> None:
        """La bambina ha aperto un posto: la sua domanda è sbloccata."""
        if luogo.tipo in ("provincia", "lago", "citta") and chiave(luogo) not in self.aperti:
            self.aperti.add(chiave(luogo))
            self.ricorda()

    def sbloccata(self, luogo: Luogo) -> bool:
        """Si può fare la domanda su questo posto: la regione visitata, la cartolina vista, il posto aperto."""
        if luogo.tipo == "regione":
            return luogo.nome in self.visitate
        if luogo.tipo == "cartolina":
            return luogo.codice in self.viste
        return chiave(luogo) in self.aperti

    def domande_della_regione(self, regione: Luogo) -> int:
        """Quante domande si possono fare su una regione: lei stessa, province, laghi, città e cartoline."""
        province = self.carta.province_di(regione)
        return (1 + (len(province) if len(province) > 1 else 0) + len(self.carta.laghi_di(regione))
                + len(self.carta.citta_di(regione)) + len(self.carta.cartoline_di(regione)))

    def regione_della_domanda(self) -> Luogo | None:
        """La regione a cui conta la domanda di adesso."""
        if self.modo == "cartoline":
            return self.domanda                   # la regione della cartolina
        if self.regione is None:
            return self.domanda                   # "Dov'è la Toscana?"
        return self.regione

    def stellina_della_regione(self, regione: Luogo) -> bool:
        """Abbastanza risposte su questa regione, e abbastanza giuste."""
        esiti = self.risposte.get(regione.nome, {})
        if len(esiti) < min(DOMANDE_PER_STELLINA, self.domande_della_regione(regione)):
            return False
        return sum(esiti.values()) >= GIUSTE_PER_STELLINA * len(esiti)

    def segna_risposta(self, giusta: bool) -> str:
        """Ricorda l'esito della domanda di adesso; se la regione merita la stellina, la frase da aggiungere."""
        regione = self.regione_della_domanda()
        posto = self.cartolina if self.modo == "cartoline" else self.domanda
        if regione is None or posto is None:
            return ""
        self.risposte.setdefault(regione.nome, {})[chiave(posto)] = giusta
        self.ricorda()
        if not self.stellina_della_regione(regione):
            return ""
        return self.premia("esplora", self.progressi.segna("esplora", f"regione:{regione.nome}"))

    def ricorda(self) -> None:
        scrivi_ricordi(self.file_ricordi, self.visitate, self.viste, self.satellite, self.aperti, self.risposte)

    def cambia_carta(self) -> None:
        """Dalla carta disegnata a quella dal satellite, e ritorno."""
        self.satellite = not self.satellite
        self.ricorda()
        self.di(self.frasi.testo("esplora-satellite" if self.satellite else "esplora-disegno"))

    def frase_dentro(self) -> str:
        """Che cosa si può cliccare dentro la regione (la Valle d'Aosta non ha province)."""
        return "esplora-dentro" if len(self.carta.province_di(self.regione)) > 1 else "esplora-dentro-piccola"

    def di(self, testo: str, solo_fumetto: bool = False) -> None:
        self.fumetto = testo
        self._fumetto_superficie = None
        if not solo_fumetto:
            self.voce.dici(testo)

    # --- domande -----------------------------------------------------------------------------------
    def domande_possibili(self) -> list[Luogo]:
        """Le domande che si possono fare adesso: solo sui posti già scoperti (sbloccata)."""
        if self.modo == "cartoline":
            return [k for k in self.carta.cartoline if self.sbloccata(k)]
        if self.sfida:                            # tutte le regioni (con la medaglia le ha visitate tutte)
            return list(self.carta.regioni)
        if self.regione is None:
            return [r for r in self.carta.regioni if self.sbloccata(r)]
        province = self.carta.province_di(self.regione)
        possibili = province if len(province) > 1 else []
        tutte = (possibili + [l for l in self.carta.laghi_di(self.regione) if self.grande_sulla_carta(l)]
                 + self.carta.citta_di(self.regione))
        return [l for l in tutte if self.sbloccata(l)]

    def da_imparare(self, possibili: list[Luogo]) -> list[Luogo]:
        """Prima le domande mai fatte o sbagliate l'ultima volta (se ce ne sono); nella sfida tutte."""
        if self.sfida:
            return possibili
        if self.modo == "cartoline":
            giuste = lambda k: self.risposte.get(k.regione, {}).get(chiave(k), False)     # noqa: E731
        else:
            esiti = self.risposte.get(self.regione.nome, {}) if self.regione else {}
            giuste = lambda l: (self.risposte.get(l.nome, {}).get(chiave(l), False) if self.regione is None
                                else esiti.get(chiave(l), False))                        # noqa: E731
        return [l for l in possibili if not giuste(l)] or possibili

    def grande_sulla_carta(self, luogo: Luogo) -> bool:
        """Abbastanza grande da trovarlo (il lago di Barrea, sulla carta dell'Abruzzo, è un puntino)."""
        vista = self.vista()
        x0, y0, x1, y1 = luogo.riquadro()
        (a, b), (c_, d) = vista(x0, y0), vista(x1, y1)
        return max(abs(c_ - a), abs(d - b)) >= c.z(LAGO_PER_DOMANDE)

    def nuova_domanda(self, annuncia: bool = True) -> str:
        """Sceglie la domanda dopo (mai la stessa due volte di fila); la dice, se 'annuncia', e la restituisce."""
        self.sbagli, self.lampeggio, self.toccato = 0, 0.0, None
        if self.sfida:                            # regioni e cartoline viste, mescolate
            vista = [k for k in self.carta.cartoline if self.sbloccata(k)]
            self.modo = "cartoline" if vista and self.caso.random() < CARTOLINE_NELLA_SFIDA else "dove"
        if self.modo == "cartoline":
            # una cartolina (prima quelle mai viste); la domanda è la sua regione
            sbloccate = self.domande_possibili()
            tutte = [k for k in sbloccate if k is not self.cartolina] or sbloccate
            self.cartolina = self.caso.choice(self.da_imparare(tutte)) if tutte else None
            if self.cartolina is None:
                self.domanda = None
                return ""
            self.domanda = self.carta.regione(self.cartolina.regione)
            self.aperta = self.cartolina
            domanda = self.frasi.testo("esplora-cartolina-domanda")
            if annuncia:
                self.di(domanda)
            return domanda
        possibili = [l for l in self.domande_possibili() if l is not self.domanda] or self.domande_possibili()
        self.domanda = self.caso.choice(self.da_imparare(possibili)) if possibili else None
        if self.domanda is None:
            return ""
        domanda = self.frasi.testo("esplora-dove", luogo=self.domanda.detto)
        if annuncia:
            self.di(domanda)
        return domanda

    def cambia_quiz(self, modo: str = "dove") -> None:
        """Comincia le domande ('dove' o 'cartoline'), o le finisce se sono già cominciate."""
        self.quiz = not self.quiz
        self.modo = modo if self.quiz else "dove"
        self.domande.testo = "Esploriamo!" if self.quiz else "Dov'è...?"
        self.aperta = None
        if self.quiz and not self.domande_possibili():
            # niente di sbloccato: prima si esplora
            self.quiz, self.modo = False, "dove"
            self.domande.testo = "Dov'è...?"
            self.di(self.frasi.testo("esplora-prima-scopri"))
            return
        if self.quiz:
            self.giuste = 0
            self.nuova_domanda()
        else:
            self.domanda = self.cartolina = None
            self.di(self.frasi.testo(self.frase_dentro() if self.regione else "esplora-inizio"))

    def risposta(self, luogo: Luogo) -> bool:
        """La bambina ha toccato 'luogo' durante una domanda: True se è giusto."""
        if self.domanda is None or self.festa > 0 or self.mostra > 0:
            return False
        if self.sfida:
            return self.risposta_della_sfida(luogo)
        if luogo is self.domanda:
            stellina = self.segna_risposta(self.sbagli == 0)
            self.giuste += 1
            self.festa = FESTA_S
            self.lampeggio = 0.0
            if self.modo == "cartoline" and self.cartolina is not None:
                self.vista_cartolina(self.cartolina)
                testo = self.frasi.testo("esplora-cartolina-giusto", posto=self.cartolina.nome, regione=luogo.dentro)
            else:
                testo = self.frasi.testo("esplora-trovato", luogo=luogo.detto)
            self.di(" ".join(t for t in (self.frasi.testo("brava"), testo, stellina) if t))
            return True
        self.sbagli += 1
        self.toccato = (luogo, 1.0)
        testo = self.frasi.testo("esplora-sbagliato", luogo=luogo.detto)
        if self.sbagli >= 2:
            self.lampeggio = LAMPEGGIO_S
            testo += " " + self.frasi.testo("esplora-aiuto")
        self.di(testo)
        return False

    def risposta_della_sfida(self, luogo: Luogo) -> bool:
        """Sfida: giusta, un punto; sbagliata, un cuore in meno, e lampeggia quella giusta prima della domanda
        dopo (finiti i cuori, si ricomincia a contare)."""
        if luogo is self.domanda:
            self.festa = FESTA_S
            if self.modo == "cartoline" and self.cartolina is not None:
                testo = self.frasi.testo("esplora-cartolina-giusto", posto=self.cartolina.nome, regione=luogo.dentro)
            else:
                testo = self.frasi.testo("esplora-trovato", luogo=luogo.detto)
            self.di(" ".join(t for t in (self.frasi.testo("brava"), testo, self.sfida.punto()) if t))
            return True
        self.toccato = (luogo, 1.0)
        self.lampeggio = self.mostra = MOSTRA_S
        testo = self.frasi.testo("esplora-sfida-sbagliato", luogo=luogo.detto, giusto=maiuscola(self.domanda.detto))
        if self.sfida.perdi():
            testo += " " + self.sfida.frase_persa()
            self.sfida.ricomincia()
        else:
            testo += " " + self.frasi.testo("sfida-cuore")
        self.di(testo)
        return False

    # --- racconti ----------------------------------------------------------------------------------
    def prossimo_racconto(self, luogo: Luogo) -> str:
        """Una curiosità del posto: la prima volta la prima, poi le altre a turno."""
        if not luogo.racconti:
            return ""
        giro = self.giri.get(luogo, 0)
        self.giri[luogo] = giro + 1
        return luogo.racconti[giro % len(luogo.racconti)]

    def racconta(self, luogo: Luogo) -> None:
        self.apre(luogo)
        parti = [maiuscola(luogo.detto) + "!"]
        if luogo.tipo == "provincia":
            nomi = [q[0] for q in luogo.capoluoghi]
            if len(nomi) > 1:
                parti.append(self.frasi.testo("esplora-capoluoghi", capoluoghi=elenco(nomi)))
            elif nomi and nomi[0] != luogo.nome:
                parti.append(self.frasi.testo("esplora-capoluogo", capoluogo=nomi[0]))
            if not self.pallino_spiegato:
                self.pallino_spiegato = True
                parti.append(self.frasi.testo("esplora-pallino"))
        if luogo.tipo == "monte":
            parti.append(self.frasi.testo("esplora-quota", quota=str(luogo.quota)))
        parti.append(self.prossimo_racconto(luogo))
        self.di(" ".join(p for p in parti if p))

    def apri(self, luogo: Luogo) -> None:
        """La cartolina o la foto della città in grande, con il racconto di Pixellino (senza foto, solo il
        racconto)."""
        if luogo.codice:
            self.aperta = luogo
        if luogo.tipo == "cartolina":
            self.vista_cartolina(luogo)
        if luogo.tipo == "citta" and luogo.quota:          # capoluogo di regione
            testo = self.frasi.testo("esplora-capoluogo-regione", citta=luogo.nome)
        else:
            testo = f"{luogo.nome}!"
        self.apre(luogo)
        self.di(" ".join(t for t in (testo, self.prossimo_racconto(luogo)) if t))

    def vista_cartolina(self, cartolina: Luogo) -> None:
        if cartolina.codice not in self.viste:
            self.viste.add(cartolina.codice)
            self.ricorda()

    def tocca(self, luogo: Luogo) -> None:
        if luogo.tipo == "cartolina":
            if not self.quiz:
                self.apri(luogo)
            return
        if luogo.tipo == "citta" and not (self.quiz and self.domanda is not None):
            self.apri(luogo)
            return
        if self.quiz and self.domanda is not None:
            # dentro una regione, durante le domande, le altre regioni non si aprono e non contano
            if not (luogo.tipo == "regione" and self.regione is not None and luogo is not self.regione):
                self.risposta(luogo)
            return
        if luogo.tipo == "regione" and luogo is not self.regione:
            self.entra(luogo)
        else:
            self.racconta(luogo)

    # --- eventi ------------------------------------------------------------------------------------
    def rett_colonna(self) -> pygame.Rect:
        return pygame.Rect(c.z(COLONNA_X), 0, c.LARGO - c.z(COLONNA_X), c.ALTO)

    def luogo_in(self, posizione) -> Luogo | None:
        """Il posto della carta in quel punto; nessuno sopra la colonna dei pulsanti, la casetta, la testata,
        Pixellino e il suo fumetto (li coprono)."""
        if any(r.collidepoint(posizione) for r in [self.rett_colonna(), self.casa.rett()] + self._interfaccia):
            return None
        mappa, luoghi = self.mappa_dei_tocchi()
        x, y = posizione
        if not (0 <= x < mappa.get_width() and 0 <= y < mappa.get_height()):
            return None
        r, g, b, *_ = mappa.get_at((int(x), int(y)))
        if b != 1:
            return None
        indice = r + 256 * g
        return luoghi[indice] if indice < len(luoghi) else None

    def gestisci(self, evento: pygame.event.Event) -> None:
        if self.casa.premuto(evento):
            self.fine = True
            return
        if self.aperta is not None:
            # la cartolina grande si chiude con un clic qualsiasi o con Esc
            if (evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1) or \
                    (evento.type == pygame.KEYDOWN and evento.key in (pygame.K_ESCAPE, pygame.K_RETURN)):
                self.aperta = None
            elif evento.type == pygame.KEYDOWN and evento.key == pygame.K_SPACE and self.fumetto:
                self.voce.dici(self.fumetto)
            return
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                if self.regione is not None:
                    self.entra(None)
                else:
                    self.fine = True
            elif evento.key == pygame.K_SPACE and self.fumetto:
                self.voce.dici(self.fumetto)
            return
        if evento.type == pygame.MOUSEMOTION:
            self.mouse = evento.pos
            sopra = self.luogo_in(evento.pos)
            if sopra is not self.sopra:
                self.sopra, self.fermo = sopra, 0.0
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.domande.premuto(evento) and not self.sfida and (self.quiz or self.domande_possibili()):
                self.cambia_quiz(self.modo if self.quiz else "dove")
            elif self.sat.c_e("italia") and self.pulsante_satellite.premuto(evento):
                self.cambia_carta()
            elif self.regione is not None and self.indietro.premuto(evento):
                self.entra(None)
            elif self.regione is None and not self.quiz and self.carta.cartoline and \
                    self.pulsante_cartoline.premuto(evento):
                self.cambia_quiz("cartoline")
            elif self.modo == "cartoline" and self.cartolina is not None and \
                    self.rett_miniatura().collidepoint(evento.pos):
                self.aperta = self.cartolina
            else:
                luogo = self.luogo_in(evento.pos)
                if luogo is not None:
                    self.tocca(luogo)

    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        self.lampeggio = max(0.0, self.lampeggio - secondi)
        if self.toccato:
            luogo, resto = self.toccato
            self.toccato = (luogo, resto - secondi) if resto > secondi else None
        if self.festa > 0:
            self.festa = self.scorri(self.festa, secondi)
            if self.festa <= 0:
                self.festa = 0.0
                self.nuova_domanda()
        if self.mostra > 0:
            self.mostra = self.scorri(self.mostra, secondi)
            if self.mostra <= 0:
                self.mostra = 0.0
                self.nuova_domanda()
        # mouse fermo su un posto: Pixellino ne dice il nome (non durante le domande: sarebbe un aiuto)
        if self.sopra is not None and not self.quiz and self.aperta is None:
            self.fermo += secondi
            if self.fermo >= ATTESA_NOME_S and self.detto is not self.sopra:
                self.detto = self.sopra
                self.voce.dici(self.sopra.nome)
        elif self.sopra is None:
            self.detto = None

    # --- disegno ------------------------------------------------------------------------------------
    def mappa_dei_tocchi(self) -> tuple[pygame.Surface, list[Luogo]]:
        """Una carta nascosta: ogni posto colorato con il suo numero. Il colore sotto il mouse dice il posto."""
        chiave = self.chiave()
        if chiave not in self._mappe:
            if len(self._mappe) >= 6:
                self._mappe.clear()
            vista = self.vista()
            luoghi = self.luoghi_attivi()
            mappa = pygame.Surface((c.LARGO, c.ALTO))
            mappa.fill((0, 0, 0))
            for i, luogo in enumerate(luoghi):
                colore = (i % 256, i // 256, 1)
                for poligono in luogo.poligoni:
                    esterno = [vista(*p) for p in poligono[0]]
                    if len(esterno) >= 3:
                        pygame.draw.polygon(mappa, colore, esterno)
                        if luogo.tipo == "lago":     # i laghi piccoli si prendono anche un po' fuori dal bordo
                            pygame.draw.lines(mappa, colore, True, esterno, max(4, c.z(10)))
                for linea in luogo.linee:
                    punti = [vista(*p) for p in linea]
                    if len(punti) >= 2:
                        pygame.draw.lines(mappa, colore, False, punti, max(6, c.z(12)))
                if luogo.tipo == "monte":
                    x, y = vista(*luogo.punto)
                    pygame.draw.circle(mappa, colore, (int(x), int(y - c.z(10))), c.z(22))
                if luogo.tipo == "citta":
                    # al massimo fino a metà strada dalla città più vicina (Massa e Carrara si toccano entrambe)
                    x, y = vista(*luogo.punto)
                    vicine = [math.hypot(x - a, y - b) for a, b in (vista(*k.punto) for k in luoghi
                                                                    if k.tipo == "citta" and k is not luogo)]
                    raggio = min([c.z(17)] + [d / 2 for d in vicine])
                    pygame.draw.circle(mappa, colore, (int(x), int(y)), max(3, int(raggio)))
                if luogo.tipo == "cartolina":
                    x, y = self.posto_francobollo(luogo, vista)
                    pygame.draw.circle(mappa, colore, (int(x), int(y)), c.z(24))
            self._mappe[chiave] = (mappa, luoghi)
        return self._mappe[chiave]

    def _strati(self) -> tuple[pygame.Surface, pygame.Surface]:
        chiave = self.chiave()
        if chiave not in self._sfondi:
            if len(self._sfondi) >= 4:       # sono grandi come lo schermo: non tenerli tutti in memoria
                self._sfondi.clear()
            self._sfondi[chiave] = self._disegna_sfondo()
        return self._sfondi[chiave]

    def sfondo(self) -> pygame.Surface:
        """La carta sotto: mare, estero e i territori colorati (regioni o province)."""
        return self._strati()[0]

    def strato_sopra(self) -> pygame.Surface:
        """La carta sopra, trasparente: confini della regione, fiumi, laghi, città, monti, scritte e stelline.
        Le regioni e le province evidenziate stanno fra i due strati, così non coprono nulla (26 dicembre: una
        provincia evidenziata nascondeva città, nomi e fiumi)."""
        return self._strati()[1]

    def _disegna_sfondo(self) -> tuple[pygame.Surface, pygame.Surface]:
        """La carta disegnata; o, con il satellite, la foto dal satellite con sopra il velo dei territori
        (disegnati con cairo su un foglio trasparente). E lo strato sopra, trasparente (vedi strato_sopra)."""
        satellite = self.con_satellite()
        superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, c.LARGO, c.ALTO)
        cr = cairo.Context(superficie)
        superficie_sopra = cairo.ImageSurface(cairo.FORMAT_ARGB32, c.LARGO, c.ALTO)
        sopra = cairo.Context(superficie_sopra)
        vista = self.vista()
        if not satellite:
            # il mare, con qualche onda a pixel
            cr.set_source_rgba(*rgb(MARE))
            cr.paint()
            caso = random.Random(7)
            p = c.pixel(4)
            cr.set_source_rgba(*rgb(MARE_ONDE))
            for _ in range(110):
                x, y = caso.randrange(0, c.LARGO), caso.randrange(0, c.ALTO)
                for dx, dy in ((0, 1), (1, 0), (2, 0), (3, 1)):
                    cr.rectangle(x + dx * p, y + dy * p, p, p)
            cr.fill()
            for anelli in self.carta.paesi:
                traccia_anelli(cr, vista, anelli)
                riempi(cr, ESTERO, ESTERO_BORDO, max(1.0, c.z(1.5)))
        scritte = Scritte(sopra)
        # niente scritte dove ci sono la testata, i pulsanti e Pixellino con il suo fumetto
        for x0, y0, x1, y1 in ((0, 0, 780, 124), (COLONNA_X, 0, 1280, 800), (0, 330, 300, 800)):
            scritte.occupa(c.z(x0), c.z(y0), c.z(x1), c.z(y1))
        if self.regione is None:
            self._disegna_italia(cr, sopra, vista, scritte, satellite)
        else:
            self._disegna_regione(cr, sopra, vista, scritte, satellite)
        strato = in_pygame(superficie_sopra, alfa=True)
        if not satellite:
            return in_pygame(superficie, alfa=False), strato
        sfondo = self.sat.sfondo(self.codice_vista(), vista, c.LARGO, c.ALTO)
        sfondo.blit(in_pygame(superficie, alfa=True), (0, 0), special_flags=pygame.BLEND_PREMULTIPLIED)
        return sfondo, strato

    def _disegna_italia(self, cr, sopra, vista: Vista, scritte: Scritte, satellite: bool = False) -> None:
        """Le regioni colorate su 'cr'; laghi, nomi e stelline su 'sopra'."""
        colori = colori_vicini(self.carta.regioni)
        for regione in self.carta.regioni:
            traccia_luogo(cr, vista, regione)
            if satellite:         # un velo del colore della regione, con i confini bianchi: si vede la foto
                riempi(cr, colori[regione], c.BIANCO, max(1.5, c.z(2)), alfa=0.28)
            else:
                riempi(cr, colori[regione], c.SCURO, max(1.5, c.z(2)))
        for lago in self.carta.laghi:
            traccia_luogo(sopra, vista, lago)
            riempi(sopra, ACQUA, alfa=0.6 if satellite else 1.0)
        if not self.quiz:
            for regione in sorted(self.carta.regioni, key=lambda r: -len(r.poligoni[0][0])):
                scritte.scrivi(regione.nome, *vista(*regione.punto), c.z(15),
                               posizioni=("centro", "sotto", "sopra"), distanza=c.z(4))
        self._stelle_regioni(sopra, vista)

    def _stelle_regioni(self, cr, vista: Vista) -> None:
        """Un pallino sulle regioni già visitate, una stella su quelle conquistate con le domande."""
        if self.quiz:
            return
        conquistate = {t.id.removeprefix("regione:") for t in self.progressi.raggiunte("esplora")}
        for regione in self.carta.regioni:
            if regione.nome not in self.visitate and regione.nome not in conquistate:
                continue
            x, y = vista(*regione.punto)
            cr.new_path()
            if regione.nome in conquistate:
                for i in range(10):              # stella a cinque punte
                    raggio = c.z(11) if i % 2 == 0 else c.z(4.5)
                    angolo = -math.pi / 2 + i * math.pi / 5
                    punto = (x + raggio * math.cos(angolo), y - c.z(22) + raggio * math.sin(angolo))
                    (cr.move_to if i == 0 else cr.line_to)(*punto)
                cr.close_path()
            else:
                cr.arc(x, y - c.z(20), c.z(6), 0, 2 * math.pi)
            riempi(cr, GIALLO_AIUTO, c.SCURO, max(1.0, c.z(2)))

    def _disegna_regione(self, cr, sopra, vista: Vista, scritte: Scritte, satellite: bool = False) -> None:
        """Le altre regioni e le province colorate su 'cr'; il confine della regione, fiumi, laghi, città,
        monti e scritte su 'sopra'."""
        regione = self.regione
        for altra in self.carta.regioni:
            if altra is not regione and self._nel_riquadro(altra, 0.5):
                traccia_luogo(cr, vista, altra)
                if satellite:     # le altre regioni un po' più scure: risalta quella aperta
                    riempi(cr, (20, 22, 38), (225, 225, 230), max(1.0, c.z(1.5)), alfa=0.45)
                else:
                    riempi(cr, ALTRE_REGIONI, ESTERO_BORDO, max(1.0, c.z(2)))
        province = self.carta.province_di(regione)
        colori = colori_vicini(province) if len(province) > 1 else {}
        for provincia in province:
            traccia_luogo(cr, vista, provincia)
            colore = colori.get(provincia, PASTELLI[2])
            if satellite:
                riempi(cr, colore, c.BIANCO, max(1.5, c.z(2.5)), alfa=0.22)
            else:
                riempi(cr, colore, scurisci(colore, 0.4), max(1.5, c.z(2)))
        traccia_luogo(sopra, vista, regione)
        sopra.set_line_join(cairo.LINE_JOIN_ROUND)
        if satellite:             # il confine della regione: giallo, con il bordo scuro
            sopra.set_source_rgba(*rgb(c.SCURO))
            sopra.set_line_width(max(5.0, c.z(9)))
            sopra.stroke_preserve()
            sopra.set_source_rgba(*rgb(GIALLO_AIUTO))
            sopra.set_line_width(max(2.5, c.z(4)))
        else:
            sopra.set_source_rgba(*rgb(c.SCURO))
            sopra.set_line_width(max(3.0, c.z(5)))
        sopra.stroke()
        for fiume in self.fiumi_visibili():
            spessore = max(2.0, c.z(5 if fiume.nome == "Po" else 3.5))
            if satellite:
                linee_fiume(sopra, vista, fiume, c.SCURO, spessore + max(2.0, c.z(3)))
                linee_fiume(sopra, vista, fiume, FIUME_SATELLITE, spessore)
            else:
                linee_fiume(sopra, vista, fiume, ACQUA_BORDO, spessore)
        for lago in self.laghi_visibili():
            traccia_luogo(sopra, vista, lago)
            if satellite:
                riempi(sopra, ACQUA, FIUME_SATELLITE, max(1.5, c.z(2.5)), alfa=0.45)
            else:
                riempi(sopra, ACQUA, ACQUA_BORDO, max(1.0, c.z(2)))
                if lago.isole:
                    traccia_anelli(sopra, vista, lago.isole)
                    riempi(sopra, ISOLA)
        # Le scritte: prima i capoluoghi (i più importanti), poi monti e regioni vicine
        punti_capoluoghi = []
        for provincia in province:
            for nome, lon, lat, regionale in provincia.capoluoghi:
                x, y = vista(lon, lat)
                raggio = c.z(9 if regionale else 7)
                sopra.new_path()
                sopra.arc(x, y, raggio, 0, 2 * math.pi)
                riempi(sopra, c.BIANCO, c.SCURO, max(2.0, c.z(3.5)))
                if regionale:
                    sopra.new_path()
                    sopra.arc(x, y, raggio * 0.45, 0, 2 * math.pi)
                    riempi(sopra, c.SCURO)
                scritte.occupa(x - raggio, y - raggio, x + raggio, y + raggio)
                punti_capoluoghi.append((nome, x, y, regionale, raggio))
        for monte_ in self.monti_visibili():
            x, y = vista(*monte_.punto)
            s = c.pixel(3)
            monte(sopra, x, y, s)
            scritte.occupa(x - 9 * s, y - 8 * s, x + 9 * s, y + s)
        for cartolina in self.carta.cartoline_di(regione):      # i francobolli si disegnano sopra, dopo
            x, y = self.posto_francobollo(cartolina, vista)
            scritte.occupa(x - c.z(26), y - c.z(20), x + c.z(26), y + c.z(20))
        if not self.quiz:
            for nome, x, y, regionale, raggio in sorted(punti_capoluoghi, key=lambda p: not p[3]):
                scritte.scrivi(nome, x, y, c.z(22 if regionale else 18), posizioni=("destra", "sinistra", "sopra", "sotto"),
                               distanza=raggio + c.z(4))
            for monte_ in self.monti_visibili():
                x, y = vista(*monte_.punto)
                scritte.scrivi(monte_.nome, x, y, c.z(15), posizioni=("sotto", "destra", "sinistra"),
                               distanza=c.z(8))
        for altra in self.carta.regioni:
            if altra is not regione and self._nel_riquadro(altra):
                x, y = vista(*altra.punto)
                if self.rett_carta.collidepoint(x, y):
                    scritte.scrivi(altra.nome.upper(), x, y, c.z(14), colore=c.SCURO if satellite else GRIGIO_SCRITTE,
                                   alone=satellite)

    def evidenziato(self, luogo: Luogo, colore, spessore: float) -> tuple[pygame.Surface, tuple[int, int]]:
        """Il posto ridisegnato sopra la carta (più chiaro o colorato, con il bordo spesso), già pronto."""
        chiave = (self.chiave(), id(luogo), colore, spessore)
        if chiave not in self._evidenziati:
            if len(self._evidenziati) > 40:
                self._evidenziati.clear()
            vista = self.vista()
            satellite = self.con_satellite()
            margine = spessore + c.z(30)
            if luogo.tipo in ("monte", "citta"):
                x, y = vista(*luogo.punto)
                x0, y0, x1, y1 = x - c.z(30), y - c.z(40), x + c.z(30), y + c.z(30)
            else:
                xs, ys = zip(*(vista(*p) for p in luogo.punti()))
                x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
            x0, y0 = int(max(0, x0 - margine)), int(max(0, y0 - margine))
            x1, y1 = int(min(c.LARGO, x1 + margine)), int(min(c.ALTO, y1 + margine))
            superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(1, x1 - x0), max(1, y1 - y0))
            cr = cairo.Context(superficie)
            cr.translate(-x0, -y0)
            if luogo.tipo == "fiume":
                linee_fiume(cr, vista, luogo, colore, spessore * 2.2)
                linee_fiume(cr, vista, luogo, ACQUA_BORDO, max(2.0, c.z(4)))
            elif luogo.tipo == "monte":
                x, y = vista(*luogo.punto)
                cr.arc(x, y - c.z(10), c.z(24), 0, 2 * math.pi)
                riempi(cr, colore, c.SCURO, max(2.0, c.z(3)), alfa=0.85)
                monte(cr, x, y, c.pixel(3))
            elif luogo.tipo == "citta":       # il pallino della città, più grande e colorato
                x, y = vista(*luogo.punto)
                cr.arc(x, y, c.z(15), 0, 2 * math.pi)
                riempi(cr, colore, c.SCURO, max(2.0, c.z(4)))
                cr.new_path()
                cr.arc(x, y, c.z(5), 0, 2 * math.pi)
                riempi(cr, c.SCURO)
            else:
                traccia_luogo(cr, vista, luogo)
                base = ACQUA if luogo.tipo == "lago" else colore
                # sul satellite il colore è un velo (sotto si vede la foto) e il bordo è più spesso
                riempi(cr, base, c.SCURO if luogo.tipo != "lago" else colore, spessore * (1.4 if satellite else 1),
                       alfa=0.5 if satellite else 1.0)
                if luogo.isole and not satellite:
                    traccia_anelli(cr, vista, luogo.isole)
                    riempi(cr, ISOLA)
            self._evidenziati[chiave] = (in_pygame(superficie, alfa=True), (x0, y0))
        return self._evidenziati[chiave]

    def _metti(self, schermo, luogo: Luogo, colore, spessore) -> None:
        immagine, posizione = self.evidenziato(luogo, colore, spessore)
        schermo.blit(immagine, posizione, special_flags=pygame.BLEND_PREMULTIPLIED)

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.sfondo(), (0, 0))
        # i posti evidenziati: sotto il mouse, giusto, sbagliato, da trovare
        sopra = self.sopra
        evidenziati = []
        if self.lampeggio > 0 and self.domanda is not None and int(self.lampeggio * 4) % 2 == 0:
            evidenziati.append((self.domanda, GIALLO_AIUTO, max(3.0, c.z(6))))
        if self.toccato:
            evidenziati.append((self.toccato[0], ROSA_SBAGLIATO, max(3.0, c.z(5))))
        if self.festa > 0 and self.domanda is not None:
            evidenziati.append((self.domanda, VERDE_GIUSTO, max(3.0, c.z(6))))
        elif sopra is not None and sopra.tipo != "cartolina" and \
                not (self.regione is not None and sopra.tipo == "regione" and self.quiz):
            colore = (255, 250, 230) if sopra.tipo in ("regione", "provincia") else GIALLO_AIUTO
            evidenziati.append((sopra, colore, max(3.0, c.z(5))))
        # regioni e province sotto lo strato con città, fiumi e scritte, che restano visibili; fiumi, laghi,
        # monti e città evidenziati (sono loro le cose sopra) invece sopra tutto
        for luogo, colore, spessore in evidenziati:
            if luogo.tipo in ("regione", "provincia"):
                self._metti(schermo, luogo, colore, spessore)
        schermo.blit(self.strato_sopra(), (0, 0), special_flags=pygame.BLEND_PREMULTIPLIED)
        for luogo, colore, spessore in evidenziati:
            if luogo.tipo not in ("regione", "provincia"):
                self._metti(schermo, luogo, colore, spessore)
        if self.regione is not None:
            vista = self.vista()
            for cartolina in self.carta.cartoline_di(self.regione):
                self._francobollo(schermo, self.posto_francobollo(cartolina, vista),
                                  cartolina is sopra and self.aperta is None, cartolina.codice not in self.viste)
        colonna = self.rett_colonna()
        schermo.fill(SFONDO_COLONNA, colonna)
        pygame.draw.line(schermo, c.SCURO, colonna.topleft, colonna.bottomleft, max(2, c.z(4)))
        self._interfaccia = []
        self.casa.disegna(schermo, self.risorse)
        self._testata(schermo)
        if not self.sfida and (self.quiz or self.domande_possibili()):
            self.domande.disegna(schermo, self.risorse, evidenziato=self.quiz)
        if self.regione is not None:
            self.indietro.disegna(schermo, self.risorse)
        elif not self.quiz and self.carta.cartoline:
            self.pulsante_cartoline.disegna(schermo, self.risorse)
        if self.sat.c_e("italia"):
            self._pulsante_satellite(schermo)
        if self.modo == "cartoline" and self.cartolina is not None:
            self._miniatura(schermo)
        elif self.carta.cartoline:
            self._conto_cartoline(schermo)
        if self.aperta is not None:
            self._cartolina_grande(schermo, self.aperta)
        self._pixellino(schermo)
        if sopra is not None and not self.quiz and self.aperta is None:
            self._cartellino(schermo, sopra.nome)
        righe = []
        if self.con_satellite() and self.sat.fonte:
            righe.append(self.sat.fonte)
        if self.regione is None:
            testo = " · ".join(f.split(":")[1].split(",")[0].split("(")[0].strip() for f in self.carta.fonti
                               if ":" in f)
            righe.append("Dati: " + testo)
        for i, testo in enumerate(reversed(righe)):
            larghezza = self.risorse.carattere(12).size(testo)[0]
            c.scrivi(schermo, self.risorse, testo, 12, (90, 90, 105),             # sulla carta, accanto alla colonna
                     (c.z(COLONNA_X) - larghezza // 2 - c.z(12), c.ALTO - c.z(12) - i * c.z(17)), bordo=c.BIANCO)

    def _pulsante_satellite(self, schermo) -> None:
        """Il pulsante per cambiare carta: mostra un pezzetto dell'altra carta e il suo nome."""
        lato = self.pulsante_satellite.rett.height - c.z(18)
        if self.satellite:
            self.pulsante_satellite.testo = "Disegno"
            disegno = self.risorse.sprite("italia", max(1, lato // max(1, self.risorse.griglia("italia")[1])))
            riquadro = pygame.Surface((lato, lato))
            riquadro.fill(MARE)
            riquadro.blit(disegno, disegno.get_rect(center=riquadro.get_rect().center))
        else:
            self.pulsante_satellite.testo = "Satellite"
            riquadro = self._miniatura_satellite(lato)
        self.pulsante_satellite.disegna(schermo, self.risorse, disegno=riquadro)

    def _miniatura_satellite(self, lato: int) -> pygame.Surface:
        """Un quadratino della foto dal satellite (l'Italia intera), per il pulsante."""
        chiave = ("miniatura", lato)
        if chiave not in self._foto:
            vista = Vista((9.5, 38.5, 16.5, 46.0), pygame.Rect(0, 0, lato, lato))
            self._foto[chiave] = self.sat.sfondo("italia", vista, lato, lato)
        return self._foto[chiave]

    def _testata(self, schermo) -> None:
        titolo = self.regione.nome if self.regione else "Esplora l'Italia"
        carattere = self.risorse.carattere(44)
        larghezza = carattere.size(titolo)[0] + c.z(60)
        if self.regione is not None:
            sotto = self._sottotitolo()
            larghezza = max(larghezza, self.risorse.carattere(20).size(sotto)[0] + c.z(60))
        rett = pygame.Rect(c.z(140), c.z(20), larghezza, c.z(96))
        self._interfaccia.append(rett)
        pygame.draw.rect(schermo, c.CREMA, rett, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, rett, width=max(2, c.z(4)), border_radius=c.z(24))
        if self.regione is None:
            c.scrivi(schermo, self.risorse, titolo, 44, c.SCURO, rett.center)
        else:
            c.scrivi(schermo, self.risorse, titolo, 40, c.SCURO, (rett.centerx, rett.top + c.z(38)))
            c.scrivi(schermo, self.risorse, self._sottotitolo(), 20, c.SCURO, (rett.centerx, rett.top + c.z(76)))
        if self.sfida:                # al posto delle regioni visitate: i cuori, il conto e il record
            riquadro = pygame.Rect(c.z(1040), c.z(ALTO_COLONNA), c.z(220), c.z(96))
            pygame.draw.rect(schermo, c.CREMA, riquadro, border_radius=c.z(24))
            pygame.draw.rect(schermo, c.SCURO, riquadro, width=max(2, c.z(4)), border_radius=c.z(24))
            cuore = self.risorse.sprite("cuore", c.pixel(4))     # stretto nella colonna: i cuori, sotto il conto
            vuoto = cuore.copy()
            vuoto.set_alpha(60)
            passo = cuore.get_width() + c.z(8)
            sinistra = riquadro.centerx - (passo * self.sfida.CUORI - c.z(8)) // 2
            for i in range(self.sfida.CUORI):
                schermo.blit(cuore if i < self.sfida.cuori else vuoto, (sinistra + i * passo, riquadro.top + c.z(12)))
            testo = f"{self.sfida.punti} {self.sfida.unita} · record {max(self.sfida.record_prima, self.sfida.punti)}"
            dimensione = 20
            while dimensione > 12 and self.risorse.carattere(dimensione).size(testo)[0] > riquadro.width - c.z(24):
                dimensione -= 1
            c.scrivi(schermo, self.risorse, testo, dimensione, c.SCURO, (riquadro.centerx, riquadro.bottom - c.z(22)))
            return
        # le regioni visitate, in alto a destra, con la spunta verde (le stelline sono per le domande)
        stelle = pygame.Rect(c.z(1040), c.z(ALTO_COLONNA), c.z(220), c.z(96))
        pygame.draw.rect(schermo, c.CREMA, stelle, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, stelle, width=max(2, c.z(4)), border_radius=c.z(24))
        spunta = self.risorse.sprite("spunta", c.pixel(4))
        schermo.blit(spunta, spunta.get_rect(midleft=(stelle.left + c.z(16), stelle.top + c.z(42))))
        c.scrivi(schermo, self.risorse, f"{len(self.visitate)} su {len(self.carta.regioni)}", 32, c.SCURO,
                 (stelle.left + c.z(140), stelle.top + c.z(40)))
        c.scrivi(schermo, self.risorse, "regioni visitate", 16, c.SCURO, (stelle.centerx, stelle.top + c.z(78)))
        if self.quiz:
            stellina = self.risorse.sprite("stellina", c.pixel(4))     # una per ogni risposta giusta
            alto = 400 if self.modo == "cartoline" else 260
            for i in range(self.giuste % 10):
                schermo.blit(stellina, stellina.get_rect(center=(c.z(1062 + (i % 5) * 44),
                                                                 c.z(alto + (i // 5) * 44))))

    # --- cartoline ----------------------------------------------------------------------------------
    def foto(self, cartolina: Luogo, larghezza: int, altezza: int) -> pygame.Surface:
        """La foto della cartolina rimpicciolita per stare in larghezza x altezza (preparata una volta)."""
        chiave = (cartolina.tipo, cartolina.codice, larghezza, altezza)
        if chiave not in self._foto:
            if len(self._foto) > 12:
                self._foto.clear()
            try:
                immagine = pygame.image.load(str(self.carta.cartella_foto(cartolina) / f"{cartolina.codice}.jpg"))
            except (pygame.error, FileNotFoundError) as errore:
                print(f"Esplora: foto mancante {cartolina.codice}: {errore}", file=sys.stderr)
                immagine = pygame.Surface((4, 3))
                immagine.fill(c.CREMA)
            scala = min(larghezza / immagine.get_width(), altezza / immagine.get_height())
            misura = (max(1, int(immagine.get_width() * scala)), max(1, int(immagine.get_height() * scala)))
            piccola = pygame.transform.smoothscale(immagine.convert() if pygame.display.get_surface() else immagine,
                                                   misura)
            self._foto[chiave] = piccola
        return self._foto[chiave]

    def posto_francobollo(self, cartolina: Luogo, vista: Vista) -> tuple[float, float]:
        """Dove sta il francobollo: sul posto, o accanto se lì c'è il pallino di una città (Roma), in un posto
        dove non copre nessun pallino (Milano, con Monza vicina)."""
        x, y = vista(*cartolina.punto)
        pallini = [vista(*k.punto) for k in self.carta.citta_di(self.carta.regione(cartolina.regione))]

        def libero(px: float, py: float) -> bool:
            return all(math.hypot(px - cx, py - cy) >= c.z(34) for cx, cy in pallini)

        if libero(x, y):
            return x, y
        cx, cy = min(pallini, key=lambda p: math.hypot(x - p[0], y - p[1]))
        for dx, dy in ((28, -34), (-28, -34), (28, 34), (-28, 34), (46, 0), (-46, 0)):
            if libero(cx + c.z(dx), cy + c.z(dy)):
                return cx + c.z(dx), cy + c.z(dy)
        return cx + c.z(28), cy - c.z(34)

    def _francobollo(self, schermo, posizione, sopra: bool, nuova: bool) -> None:
        """Il segno della cartolina sulla carta: una cartolina piccola con il francobollo rosso."""
        x, y = posizione
        grande = 1.35 if sopra else 1.0
        if nuova:   # quelle mai viste "respirano", per farsi notare
            grande *= 1.0 + 0.08 * math.sin(self.tempo * 4)
        w, h = int(c.z(38) * grande), int(c.z(28) * grande)
        rett = pygame.Rect(0, 0, w, h)
        rett.center = (int(x), int(y))
        pygame.draw.rect(schermo, (60, 60, 70), rett.move(c.z(3), c.z(3)), border_radius=c.z(4))
        pygame.draw.rect(schermo, c.BIANCO, rett, border_radius=c.z(4))
        dentro = rett.inflate(-c.z(8) * grande, -c.z(8) * grande)
        pygame.draw.rect(schermo, (142, 205, 240), dentro)
        prato = pygame.Rect(dentro.left, dentro.centery, dentro.width, dentro.height - dentro.height // 2)
        pygame.draw.rect(schermo, (130, 200, 120), prato)
        bollo = pygame.Rect(0, 0, max(3, dentro.width // 3), max(3, dentro.height // 2))
        bollo.topright = dentro.topright
        pygame.draw.rect(schermo, (239, 71, 111), bollo)
        pygame.draw.rect(schermo, c.SCURO, rett, width=max(2, c.z(3)), border_radius=c.z(4))

    def _conto_cartoline(self, schermo) -> None:
        rett = pygame.Rect(c.z(1040), c.z(ALTO_COLONNA + 108), c.z(220), c.z(84))
        pygame.draw.rect(schermo, c.CREMA, rett, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, rett, width=max(2, c.z(4)), border_radius=c.z(24))
        self._francobollo(schermo, (rett.left + c.z(40), rett.top + c.z(34)), False, False)
        c.scrivi(schermo, self.risorse, f"{len(self.viste)} su {len(self.carta.cartoline)}", 28, c.SCURO,
                 (rett.left + c.z(145), rett.top + c.z(34)))
        c.scrivi(schermo, self.risorse, "cartoline viste", 16, c.SCURO, (rett.centerx, rett.top + c.z(66)))

    def rett_miniatura(self) -> pygame.Rect:
        if self.cartolina is None:
            return pygame.Rect(0, 0, 0, 0)
        foto = self.foto(self.cartolina, c.z(196), c.z(170))
        rett = foto.get_rect().inflate(c.z(16), c.z(16))
        rett.midtop = (c.z(1150), c.z(132))
        return rett

    def _miniatura(self, schermo) -> None:
        """Durante le domande delle cartoline: la cartolina piccola, in alto a destra (un clic la ingrandisce)."""
        rett = self.rett_miniatura()
        pygame.draw.rect(schermo, (60, 60, 70), rett.move(c.z(4), c.z(4)), border_radius=c.z(8))
        pygame.draw.rect(schermo, c.BIANCO, rett, border_radius=c.z(8))
        pygame.draw.rect(schermo, c.SCURO, rett, width=max(2, c.z(3)), border_radius=c.z(8))
        foto = self.foto(self.cartolina, c.z(196), c.z(170))
        schermo.blit(foto, foto.get_rect(center=rett.center))
        c.scrivi(schermo, self.risorse, "clicca per vederla", 15, c.SCURO, (rett.centerx, rett.bottom + c.z(16)),
                 bordo=c.BIANCO)

    def _cartolina_grande(self, schermo, cartolina: Luogo) -> None:
        velo = pygame.Surface((c.LARGO, c.ALTO), pygame.SRCALPHA)
        velo.fill((40, 40, 60, 120))
        schermo.blit(velo, (0, 0))
        foto = self.foto(cartolina, c.z(620), c.z(440))
        margine = c.z(18)
        # le foto strette (in verticale) stanno in mezzo a una cartolina abbastanza larga per le scritte
        carta = pygame.Rect(0, 0, max(c.z(620), foto.get_width() + 2 * margine),
                            foto.get_height() + margine + c.z(92))
        carta.center = (c.z(660), c.z(430))
        pygame.draw.rect(schermo, (40, 40, 55), carta.move(c.z(8), c.z(10)), border_radius=c.z(12))
        pygame.draw.rect(schermo, c.BIANCO, carta, border_radius=c.z(12))
        pygame.draw.rect(schermo, c.SCURO, carta, width=max(2, c.z(3)), border_radius=c.z(12))
        schermo.blit(foto, foto.get_rect(midtop=(carta.centerx, carta.top + margine)))
        # sotto la foto: il titolo, chi l'ha fatta e la licenza; a destra il francobollo con il cuore
        spazio = carta.width - 2 * margine - c.z(84)
        scritta_titolo = cartolina.titolo or cartolina.nome
        dimensione = 30
        while dimensione > 16 and self.risorse.carattere(dimensione).size(scritta_titolo)[0] > spazio:
            dimensione -= 2
        titolo = self.risorse.carattere(dimensione).render(scritta_titolo, True, c.SCURO)
        schermo.blit(titolo, titolo.get_rect(midleft=(carta.left + margine, carta.bottom - c.z(58))))
        piccolo = self.risorse.carattere(13)
        credito = cartolina.credito
        while len(credito) > 10 and piccolo.size(credito)[0] > spazio:
            credito = credito[:-2]
        if credito != cartolina.credito:
            credito = credito.rstrip(" ,") + "…"
        scritta = piccolo.render(credito, True, (100, 100, 115))
        schermo.blit(scritta, scritta.get_rect(midleft=(carta.left + margine, carta.bottom - c.z(24))))
        bollo = pygame.Rect(0, 0, c.z(62), c.z(70))
        bollo.bottomright = (carta.right - margine, carta.bottom - c.z(10))
        pygame.draw.rect(schermo, (255, 236, 200), bollo)
        pygame.draw.rect(schermo, (239, 71, 111), bollo, width=max(2, c.z(3)))
        cuore = self.risorse.sprite("cuore", c.pixel(3))
        schermo.blit(cuore, cuore.get_rect(center=bollo.center))
        # il segno per chiudere
        x = pygame.Rect(0, 0, c.z(44), c.z(44))
        x.center = (carta.right - c.z(4), carta.top + c.z(4))
        pygame.draw.circle(schermo, c.BIANCO, x.center, x.width // 2)
        pygame.draw.circle(schermo, c.SCURO, x.center, x.width // 2, width=max(2, c.z(3)))
        d = c.z(9)
        pygame.draw.line(schermo, c.SCURO, (x.centerx - d, x.centery - d), (x.centerx + d, x.centery + d),
                         max(2, c.z(4)))
        pygame.draw.line(schermo, c.SCURO, (x.centerx - d, x.centery + d), (x.centerx + d, x.centery - d),
                         max(2, c.z(4)))

    def _sottotitolo(self) -> str:
        province = self.carta.province_di(self.regione)
        quante = f"{len(province)} province · " if len(province) > 1 else ""
        return f"{quante}capoluogo {self.regione.capoluogo}"

    def _cartellino(self, schermo, testo: str) -> None:
        carattere = self.risorse.carattere(22)
        superficie = carattere.render(testo, True, c.SCURO)
        rett = superficie.get_rect().inflate(c.z(24), c.z(12))
        rett.midbottom = (self.mouse[0], self.mouse[1] - c.z(18))
        rett.clamp_ip(schermo.get_rect())
        pygame.draw.rect(schermo, c.BIANCO, rett, border_radius=c.z(12))
        pygame.draw.rect(schermo, c.SCURO, rett, width=max(2, c.z(3)), border_radius=c.z(12))
        schermo.blit(superficie, superficie.get_rect(center=rett.center))

    def _pixellino(self, schermo) -> None:
        if self.festa > FESTA_S - 0.8:
            posa = "salto"
        elif self.festa > 0:
            posa = "braccia-su"
        else:
            posa = "piegato" if int(self.tempo / MOLLEGGIO_S) % 2 else "normale"
        figura = self.risorse.sprite(f"pixellino-{posa}", c.pixel(5))
        piedi = (c.z(150), c.ALTO - c.z(24))
        rett = figura.get_rect(midbottom=piedi)
        schermo.blit(figura, rett)
        self._interfaccia.append(rett)
        if self.fumetto:
            fumetto = self._superficie_fumetto()
            posto = fumetto.get_rect(midbottom=(c.z(150), rett.top - c.z(8)))
            posto.left = max(c.z(12), posto.left)
            schermo.blit(fumetto, posto)
            self._interfaccia.append(posto)

    def altezza_fumetto(self) -> int:
        """Quanto può essere alto il fumetto: da sopra Pixellino fin sotto il titolo in alto."""
        pixellino = self.risorse.griglia("pixellino-normale")[1] * c.pixel(5)
        return c.ALTO - c.z(24) - pixellino - c.z(8) - c.z(126)

    def _superficie_fumetto(self) -> pygame.Surface:
        """Il fumetto di Pixellino con quello che ha detto, a capo dove serve (preparato una volta)."""
        if self._fumetto_superficie is None:
            larghezza = c.z(272)
            punta = c.z(22)
            # tutto il testo, senza tagliare righe (prima si fermava a 12): con il carattere 20 se ci sta
            # nell'altezza che c'è sopra Pixellino, se no più piccolo (controllo del 28 dicembre)
            for dimensione in range(20, 11, -2):
                carattere = self.risorse.carattere(dimensione)
                righe = a_capo(self.fumetto, carattere, larghezza - c.z(36))
                alto_riga = carattere.get_linesize()
                if len(righe) * alto_riga + c.z(28) + punta <= self.altezza_fumetto():
                    break
            altezza = len(righe) * alto_riga + c.z(28)
            superficie = pygame.Surface((larghezza, altezza + punta), pygame.SRCALPHA)
            corpo = pygame.Rect(0, 0, larghezza, altezza)
            pygame.draw.rect(superficie, c.BIANCO, corpo, border_radius=c.z(20))
            pygame.draw.rect(superficie, c.SCURO, corpo, width=max(2, c.z(4)), border_radius=c.z(20))
            centro = larghezza // 2
            triangolo = [(centro - c.z(16), altezza - max(2, c.z(4))), (centro, altezza + punta - 2),
                         (centro + c.z(16), altezza - max(2, c.z(4)))]
            pygame.draw.polygon(superficie, c.BIANCO, triangolo)
            pygame.draw.lines(superficie, c.SCURO, False, triangolo, max(2, c.z(4)))
            for i, testo in enumerate(righe):
                immagine = carattere.render(testo, True, c.SCURO)
                superficie.blit(immagine, (c.z(18), c.z(14) + i * alto_riga))
            self._fumetto_superficie = superficie
        return self._fumetto_superficie
