"""Programma Pixellino: Pixellino è su un prato a quadretti e deve arrivare alla colonnina. La bambina mette in
fila le frecce (il programma), poi preme "Vai" e Pixellino le esegue una dopo l'altra. Serve a dare istruzioni
in fila, poi con le ripetizioni (progetto-giochi.md, gradini 3-4 di logica).

La curva (15 livelli):

- livelli 1-3: una freccia per ogni passo; la strada prima è dritta, poi ha una curva, poi due;
- livelli 4-6: alberi e montagne in mezzo, dove Pixellino non passa;
- livelli 7-9: le stelline da raccogliere prima di arrivare;
- livelli 10-12: le caselle del programma sono poche: premendo più volte la stessa freccia diventa "×2",
  "×3" (i numeri);
- livelli 13-15: "Ripeti": tutto il programma si ripete due, tre, quattro volte (una scala, un serpente).

Le frecce si mettono con i tasti sullo schermo o con le frecce della tastiera; Invio è "Vai", il tasto per
cancellare toglie l'ultima, un clic su una casella del programma la toglie. Non si perde mai: se il programma
sbaglia, Pixellino torna all'inizio e il programma resta, da correggere; dopo tre tentativi Pixellino mostra la
strada. Con tutte le stelline si apre la **sfida**: i prati dei livelli con i numeri e con Ripeti, e un
programma che non arriva costa un cuore; si contano i programmi giusti di fila.
"""

from __future__ import annotations

import random
from collections import deque
from typing import NamedTuple

import pygame

import comune as c

COLONNE, RIGHE = 8, 5
DIREZIONI = {"su": (0, -1), "giu": (0, 1), "sinistra": (-1, 0), "destra": (1, 0)}
ROTAZIONE = {"destra": 0, "su": 90, "sinistra": 180, "giu": 270}     # la freccia è disegnata verso destra
TASTI_FRECCE = {pygame.K_UP: "su", pygame.K_DOWN: "giu", pygame.K_LEFT: "sinistra", pygame.K_RIGHT: "destra"}
PRATO, PRATO_CHIARO = (151, 214, 128), (163, 222, 139)
SFONDO = (205, 236, 190)

PASSO_S = 0.42             # un passo di Pixellino
FERMO_S = 1.6              # dopo un errore, prima di tornare all'inizio
FESTA_S = 2.6
AIUTO_S = 7.0
TENTATIVI_PER_AIUTO = 3
TENTATIVI_PER_PIU_FACILE = 5
"""Ancora sbagliato, dopo l'aiuto: un prato del livello prima (finito quello, si torna a questo livello)."""
MAX_RIPETI = 5
LIVELLO_SFIDA = 14


class Livello(NamedTuple):
    pezzi: int             # i pezzi dritti della strada (le curve sono pezzi - 1)
    lunghi: tuple[int, int]  # quanto è lungo ogni pezzo
    ostacoli: int
    stelline: int
    caselle: int           # le caselle del programma (0: quante servono passo per passo, più qualcuna)
    numeri: bool           # una freccia può valere più passi (×2, ×3)
    ripeti: int            # 0, o quante volte si ripete il disegno della strada (si usa Ripeti)


LIVELLI = [
    Livello(1, (2, 4), 0, 0, 0, False, 0),
    Livello(2, (1, 3), 0, 0, 0, False, 0),
    Livello(3, (1, 3), 0, 0, 0, False, 0),
    Livello(3, (1, 3), 3, 0, 0, False, 0),        # gli ostacoli
    Livello(4, (1, 3), 5, 0, 0, False, 0),
    Livello(4, (1, 3), 7, 0, 0, False, 0),
    Livello(3, (2, 3), 4, 1, 0, False, 0),        # le stelline
    Livello(4, (1, 3), 5, 2, 0, False, 0),
    Livello(5, (1, 3), 6, 2, 0, False, 0),
    Livello(3, (2, 4), 4, 0, 4, True, 0),         # i numeri: poche caselle
    Livello(4, (2, 3), 5, 1, 5, True, 0),
    Livello(5, (1, 3), 6, 2, 5, True, 0),
    Livello(2, (1, 1), 3, 0, 2, True, 3),         # Ripeti: la scala
    Livello(2, (1, 2), 4, 0, 2, True, 3),
    Livello(3, (1, 2), 4, 1, 3, True, 2),
]
"""I livelli (contati da 0); dopo il 15 resta come il 15."""
FRASI_DEL_LIVELLO = {3: "programma-ostacoli-nuovo", 6: "programma-stelline-nuovo", 9: "programma-numeri-nuovo",
                     12: "programma-ripeti-nuovo"}


def livello(numero: int) -> Livello:
    return LIVELLI[min(max(numero, 0), len(LIVELLI) - 1)]


class Prato(NamedTuple):
    partenza: tuple[int, int]
    arrivo: tuple[int, int]
    ostacoli: dict[tuple[int, int], str]     # casella: disegno
    stelline: frozenset[tuple[int, int]]
    strada: list[tuple[int, int]]             # una strada giusta, casella per casella (per l'aiuto)


def dentro(casella: tuple[int, int]) -> bool:
    return 0 <= casella[0] < COLONNE and 0 <= casella[1] < RIGHE


def cammina(partenza, pezzi: list[tuple[str, int]]) -> list[tuple[int, int]] | None:
    """Le caselle percorse seguendo i pezzi, o None se si esce dal prato o si ripassa da una casella."""
    strada = [partenza]
    for direzione, quanti in pezzi:
        dx, dy = DIREZIONI[direzione]
        for _ in range(quanti):
            x, y = strada[-1]
            dopo = (x + dx, y + dy)
            if not dentro(dopo) or dopo in strada:
                return None
            strada.append(dopo)
    return strada


def genera(d: Livello, caso: random.Random) -> Prato:
    """Un prato con una strada fatta di d.pezzi pezzi dritti (ripetuti d.ripeti volte, per Ripeti), gli ostacoli
    intorno e le stelline sulla strada."""
    for _ in range(2000):
        partenza = (caso.randrange(0, 2), caso.randrange(RIGHE))
        pezzi: list[tuple[str, int]] = []
        orizzontale = True
        for k in range(d.pezzi):
            if orizzontale:
                direzione = "destra" if k == 0 or caso.random() < 0.8 else "sinistra"
            else:
                direzione = caso.choice(("su", "giu"))
            pezzi.append((direzione, caso.randint(*d.lunghi)))
            orizzontale = not orizzontale
        tutti = pezzi * max(1, d.ripeti)
        strada = cammina(partenza, tutti)
        passi = len(strada) - 1 if strada else 0
        if not strada or passi < 2 or (not d.numeri and passi > 12):
            continue
        liberi = [(x, y) for x in range(COLONNE) for y in range(RIGHE) if (x, y) not in strada]
        vicini = [k for k in liberi if any(abs(k[0] - s[0]) + abs(k[1] - s[1]) == 1 for s in strada)]
        lontani = [k for k in liberi if k not in vicini]
        caso.shuffle(vicini)
        caso.shuffle(lontani)
        scelti = (vicini[: round(d.ostacoli * 0.7)] + lontani)[:d.ostacoli]
        if len(scelti) < d.ostacoli:
            continue
        ostacoli = {k: caso.choice(("montagna", "albero", "pino", "albero")) for k in scelti}
        lungo = strada[1:-1]
        if len(lungo) < d.stelline:
            continue
        stelline = frozenset(caso.sample(lungo, d.stelline))
        prato = Prato(strada[0], strada[-1], ostacoli, stelline, strada)
        if d.ripeti:
            # con Ripeti, senza Ripeti non deve bastare: le scorciatoie con poche frecce lunghe si chiudono
            for _ in range(8):
                pezzi_minimi, scorciatoia = strada_piu_corta(prato)
                if pezzi_minimi > d.caselle:
                    break
                chiudibili = [k for k in scorciatoia if k not in strada]
                if not chiudibili:
                    break
                ostacoli[caso.choice(chiudibili)] = caso.choice(("montagna", "albero", "pino"))
            if strada_piu_corta(prato)[0] <= d.caselle:
                continue
        return prato
    raise RuntimeError("Programma: nessun prato")       # non succede: le prove lo provano


def strada_piu_corta(prato: Prato) -> tuple[int, list[tuple[int, int]]]:
    """Il programma con meno frecce (ognuna lunga quanto si vuole, senza Ripeti) che raccoglie le stelline e
    arriva: quante frecce, e le caselle che percorre."""
    inizio = (prato.partenza, frozenset())
    da = {inizio: None}
    coda = deque([(inizio, 0)])
    while coda:
        (casella, prese), frecce = coda.popleft()
        if casella == prato.arrivo and prese == prato.stelline:
            caselle, stato = [], (casella, prese)
            while da[stato] is not None:
                stato, percorse = da[stato]
                caselle = percorse + caselle
            return frecce, caselle
        for dx, dy in DIREZIONI.values():
            x, y = casella
            percorse: list[tuple[int, int]] = []
            raccolte = set(prese)
            while True:
                x, y = x + dx, y + dy
                if not dentro((x, y)) or (x, y) in prato.ostacoli:
                    break
                percorse.append((x, y))
                if (x, y) in prato.stelline:
                    raccolte.add((x, y))
                stato = ((x, y), frozenset(raccolte))
                if stato not in da:
                    da[stato] = ((casella, prese), list(percorse))
                    coda.append((stato, frecce + 1))
    return 99, []


def caselle_che_servono(d: Livello, prato: Prato) -> int:
    """Quante caselle ha il programma: con i numeri quelle del livello, senza un passo per casella più tre."""
    if d.caselle:
        return d.caselle
    return min(14, len(prato.strada) - 1 + 3)


def passi_del_programma(programma: list[list], ripeti: int) -> list[tuple[str, int]]:
    """Ogni passo che farà Pixellino: (direzione, indice della casella del programma)."""
    passi = []
    for _ in range(max(1, ripeti)):
        for i, (direzione, volte) in enumerate(programma):
            passi += [(direzione, i)] * volte
    return passi


class Programma(c.Scena):
    GIOCO = "programma"    # la targhetta del livello apre la scelta del livello

    def __init__(self, *argomenti, caso: random.Random | None = None, sfida: bool = False,
                 livello: int | None = None):
        super().__init__(*argomenti)
        self.caso = caso or random.Random()
        self.sfida = c.Sfida(self, "programma") if sfida else None
        self.livello = LIVELLO_SFIDA if self.sfida else (livello or self.progressi.da_dove_ripartire("programma")) - 1
        self.tempo = 0.0
        self.rifare = False            # sfida: finiti i cuori, dopo l'errore un prato nuovo
        if self.sfida:
            intro = [self.frasi.testo("sfida-inizio"), self.frasi.testo("programma-sfida")]
        else:
            intro = [self.frasi.testo("programma-inizio")]
            if FRASI_DEL_LIVELLO.get(self.livello):
                intro.append(self.frasi.testo(FRASI_DEL_LIVELLO[self.livello]))
        self.nuovo_prato(intro)

    @property
    def d(self) -> Livello:
        return livello(self.livello_del_prato)

    # --- il prato ------------------------------------------------------------------------------------
    def nuovo_prato(self, prima: list[str] | None = None) -> None:
        # nella sfida: un prato con i numeri o con Ripeti, a caso
        self.livello_del_prato = self.caso.choice((11, 13, 14)) if self.sfida else self.livello
        self.prato = genera(self.d, self.caso)
        self.caselle = caselle_che_servono(self.d, self.prato)
        self.programma: list[list] = []          # [direzione, volte]
        self.ripeti = 1
        self.tentativi = 0
        self.aiuto = 0.0
        self.torna_all_inizio()
        if prima:
            self.voce.dici(" ".join(prima))

    def torna_all_inizio(self) -> None:
        self.stato = "scrivi"                    # scrivi, cammina, fermo (dopo un errore), festa
        self.casella = self.prato.partenza
        self.da = self.prato.partenza            # per il passo disegnato a metà
        self.direzione = "destra"
        self.prese: set[tuple[int, int]] = set()
        self.passi: list[tuple[str, int]] = []
        self.passo = 0
        self.attesa = 0.0
        self.eseguita: int | None = None         # la casella del programma che sta eseguendo

    # --- scrivere il programma -----------------------------------------------------------------------
    def aggiungi(self, direzione: str) -> None:
        if self.d.numeri and self.programma and self.programma[-1][0] == direzione:
            self.programma[-1][1] += 1           # ×2, ×3...
            return
        if len(self.programma) >= self.caselle:
            frase = "programma-pieno-ripeti" if self.d.ripeti else "programma-pieno-numeri" if self.d.numeri \
                else "programma-pieno"
            self.voce.dici(self.frasi.testo(frase))
            return
        self.programma.append([direzione, 1])

    def togli_ultima(self) -> None:
        if not self.programma:
            return
        if self.programma[-1][1] > 1:
            self.programma[-1][1] -= 1
        else:
            self.programma.pop()

    def vai(self) -> None:
        if not self.programma:
            self.voce.dici(self.frasi.testo("programma-vuoto"))
            return
        self.torna_all_inizio()
        self.stato = "cammina"
        self.passi = passi_del_programma(self.programma, self.ripeti if self.d.ripeti else 1)
        self.aiuto = 0.0
        self.attesa = PASSO_S

    # --- Pixellino che esegue ------------------------------------------------------------------------
    def fai_un_passo(self) -> None:
        """Il prossimo passo del programma: si muove, o sbatte, o esce, o arriva."""
        if self.passo >= len(self.passi):
            fermo = "programma-stelline-mancano" if self.casella == self.prato.arrivo else "programma-finito"
            self.sbaglia(fermo)
            return
        direzione, self.eseguita = self.passi[self.passo]
        self.passo += 1
        self.direzione = direzione
        dx, dy = DIREZIONI[direzione]
        dopo = (self.casella[0] + dx, self.casella[1] + dy)
        if not dentro(dopo):
            self.sbaglia("programma-fuori")
            return
        if dopo in self.prato.ostacoli:
            self.sbaglia("programma-ostacolo")
            return
        self.da, self.casella = self.casella, dopo
        if dopo in self.prato.stelline:
            self.prese.add(dopo)
        if dopo == self.prato.arrivo and self.prese == set(self.prato.stelline):
            self.arrivato()
            return
        self.attesa = PASSO_S

    def sbaglia(self, id_frase: str) -> None:
        self.stato, self.attesa = "fermo", FERMO_S
        self.da = self.casella
        testo = self.frasi.testo(id_frase)
        self.tentativi += 1
        if self.sfida:
            if self.sfida.perdi():
                testo += " " + self.sfida.frase_persa()
                self.sfida.ricomincia()
                self.rifare = True
            else:
                testo += " " + self.frasi.testo("sfida-cuore")
        elif self.tentativi >= TENTATIVI_PER_PIU_FACILE and self.livello > 0:
            self.livello -= 1                        # tanta fatica: il prato del livello prima, poi si risale
            self.rifare = True
            testo += " " + self.frasi.testo("piu-facile")
        elif self.tentativi >= TENTATIVI_PER_AIUTO:
            testo += " " + self.frasi.testo("programma-aiuto")
            self.aiuto = AIUTO_S
        self.voce.dici(testo)

    def arrivato(self) -> None:
        self.stato, self.attesa = "festa", FESTA_S
        parti = [self.frasi.testo("brava"), self.frasi.testo("programma-arrivato")]
        if self.sfida:
            parti.append(self.sfida.punto())
        else:
            parti.append(self.premia("programma", self.progressi.livello_completato("programma", self.livello + 1)))
        self.voce.dici(" ".join(p for p in parti if p))

    # --- eventi e tempo --------------------------------------------------------------------------------
    def guida_da_ripetere(self) -> str:
        """La barra spaziatrice: come si fa il programma, e la cosa nuova del livello se c'è."""
        if self.sfida:
            return self.frasi.testo("programma-sfida")
        nuova = FRASI_DEL_LIVELLO.get(self.livello)
        return " ".join(self.frasi.testo(f) for f in ("programma-inizio", nuova) if f)

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if self.fine or self.stato != "scrivi":
            return
        if evento.type == pygame.KEYDOWN:
            if evento.key in TASTI_FRECCE:
                self.aggiungi(TASTI_FRECCE[evento.key])
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.vai()
            elif evento.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                self.togli_ultima()
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for direzione, r in self.rett_frecce().items():
                if r.collidepoint(evento.pos):
                    self.aggiungi(direzione)
                    return
            if self.rett_vai().collidepoint(evento.pos):
                self.vai()
            elif self.rett_cancella().collidepoint(evento.pos):
                self.togli_ultima()
            elif self.d.ripeti and self.rett_ripeti_meno().collidepoint(evento.pos):
                self.ripeti = max(1, self.ripeti - 1)
            elif self.d.ripeti and self.rett_ripeti_piu().collidepoint(evento.pos):
                self.ripeti = min(MAX_RIPETI, self.ripeti + 1)
            else:
                for i, r in enumerate(self.rett_caselle()):
                    if r.collidepoint(evento.pos) and i < len(self.programma):
                        self.programma.pop(i)          # un clic su una casella la toglie
                        return

    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        self.aiuto = max(0.0, self.aiuto - secondi)
        if self.stato == "scrivi":
            return
        # un passo dopo l'altro; dopo la festa, il prato nuovo aspetta che Pixellino finisca di parlare
        self.attesa = self.scorri(self.attesa, secondi) if self.stato == "festa" else self.attesa - secondi
        if self.attesa > 0:
            return
        if self.stato == "cammina":
            self.fai_un_passo()
        elif self.stato == "fermo":
            if self.rifare:
                self.rifare = False
                self.nuovo_prato()
            else:
                self.torna_all_inizio()
        elif self.stato == "festa":
            if not self.sfida:
                self.livello += 1
                nuova = FRASI_DEL_LIVELLO.get(self.livello)
                self.nuovo_prato([self.frasi.testo(nuova or "programma-nuovo")])
            else:
                self.nuovo_prato()

    # --- dove stanno le cose -------------------------------------------------------------------------
    def lato(self) -> int:
        return c.z(86)

    def origine(self) -> tuple[int, int]:
        return c.z(40), c.z(140)

    def rett_casella(self, casella) -> pygame.Rect:
        x0, y0 = self.origine()
        return pygame.Rect(x0 + casella[0] * self.lato(), y0 + casella[1] * self.lato(), self.lato(), self.lato())

    def rett_frecce(self) -> dict[str, pygame.Rect]:
        lato, cx, cy = c.z(96), c.z(1000), c.z(290)
        posti = {"su": (cx, cy - lato - c.z(8)), "giu": (cx, cy + lato + c.z(8)), "sinistra": (cx - lato - c.z(8), cy),
                 "destra": (cx + lato + c.z(8), cy)}
        return {d: pygame.Rect(0, 0, lato, lato).move(x - lato // 2, y - lato // 2) for d, (x, y) in posti.items()}

    def rett_vai(self) -> pygame.Rect:
        return pygame.Rect(c.z(1100), c.z(470), c.z(150), c.z(100))

    def rett_cancella(self) -> pygame.Rect:
        return pygame.Rect(c.z(790), c.z(470), c.z(150), c.z(100))

    def rett_ripeti_meno(self) -> pygame.Rect:
        return pygame.Rect(c.z(880), c.z(640), c.z(76), c.z(76))

    def rett_ripeti_piu(self) -> pygame.Rect:
        return pygame.Rect(c.z(1170), c.z(640), c.z(76), c.z(76))

    def rett_caselle(self) -> list[pygame.Rect]:
        lato, spazio = c.z(76), c.z(10)
        return [pygame.Rect(c.z(40) + i * (lato + spazio), c.z(640), lato, lato) for i in range(self.caselle)]

    # --- il disegno ----------------------------------------------------------------------------------
    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.fill(SFONDO)
        self._prato(schermo)
        self._comandi(schermo)
        self._programma(schermo)
        self._testata(schermo)

    def _sprite_che_sta(self, nome: str, quanto: float = 0.8) -> pygame.Surface:
        w, h = self.risorse.griglia(nome)
        return self.risorse.sprite(nome, max(1, int(self.lato() * quanto) // max(w, h)))

    def _prato(self, schermo: pygame.Surface) -> None:
        for x in range(COLONNE):
            for y in range(RIGHE):
                schermo.fill(PRATO if (x + y) % 2 else PRATO_CHIARO, self.rett_casella((x, y)))
        x0, y0 = self.origine()
        pygame.draw.rect(schermo, c.SCURO, (x0, y0, COLONNE * self.lato(), RIGHE * self.lato()), max(2, c.z(4)))
        if self.aiuto > 0:                       # la strada giusta, con le stelline piccole
            piccola = self.risorse.sprite("stellina", c.pixel(2))
            for k, casella in enumerate(self.prato.strada[1:-1]):
                if (k + int(self.tempo * 4)) % 3:
                    schermo.blit(piccola, piccola.get_rect(center=self.rett_casella(casella).center))
        for casella, disegno in self.prato.ostacoli.items():
            figura = self._sprite_che_sta(disegno, 0.9)
            schermo.blit(figura, figura.get_rect(midbottom=self.rett_casella(casella).midbottom).move(0, -c.z(4)))
        for casella in self.prato.stelline - self.prese:
            figura = self.risorse.sprite("stellina", c.pixel(4))
            su = round(abs((self.tempo * 2 + casella[0]) % 2 - 1) * c.z(6))
            schermo.blit(figura, figura.get_rect(center=self.rett_casella(casella).center).move(0, -su))
        presa = self._sprite_che_sta("presa", 1.0)
        schermo.blit(presa, presa.get_rect(midbottom=self.rett_casella(self.prato.arrivo).midbottom).move(0, -c.z(4)))
        # Pixellino: a metà fra la casella di prima e quella di adesso, mentre cammina
        f = 1.0
        if self.stato == "cammina" and self.da != self.casella:
            f = min(1.0, 1 - self.attesa / PASSO_S)
        a, b = self.rett_casella(self.da).midbottom, self.rett_casella(self.casella).midbottom
        piedi = (round(a[0] + (b[0] - a[0]) * f), round(a[1] + (b[1] - a[1]) * f) - c.z(6))
        schermo.blit(self._figura(), self._figura().get_rect(midbottom=piedi))

    def _figura(self) -> pygame.Surface:
        g = max(1, int(self.lato() * 0.85) // 35)
        if self.stato == "festa":
            return self.risorse.sprite("pixellino-salto" if int(self.tempo / 0.3) % 2 else "pixellino-braccia-su", g)
        if self.stato == "fermo":
            return self.risorse.sprite("pixellino-piegato", g)
        if self.stato != "cammina":
            return self.risorse.sprite("pixellino-normale", g)
        piede = 1 + int(self.tempo / 0.16) % 2
        if self.direzione in ("destra", "sinistra"):
            return self.risorse.sprite(f"pixellino-lato-passo-{piede}", g, self.direzione == "sinistra")
        if self.direzione == "su":
            return self.risorse.sprite(f"pixellino-schiena-passo-{piede}", g)
        return self.risorse.sprite(f"pixellino-passo-{piede}", g)

    def freccia(self, direzione: str, grandezza: int) -> pygame.Surface:
        return pygame.transform.rotate(self.risorse.sprite("freccia", grandezza), ROTAZIONE[direzione])

    def _comandi(self, schermo: pygame.Surface) -> None:
        attivi = self.stato == "scrivi"
        for direzione, r in self.rett_frecce().items():
            pygame.draw.rect(schermo, c.BIANCO if attivi else (225, 225, 225), r, border_radius=c.z(20))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(4)), border_radius=c.z(20))
            figura = self.freccia(direzione, c.pixel(6))
            schermo.blit(figura, figura.get_rect(center=r.center))
        for r, testo, colore in ((self.rett_vai(), "Vai!", c.VERDE), (self.rett_cancella(), "Cancella", (255, 200, 200))):
            pygame.draw.rect(schermo, colore, r, border_radius=c.z(24))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(4)), border_radius=c.z(24))
            c.scrivi(schermo, self.risorse, testo, 34 if testo == "Vai!" else 24, c.SCURO, r.center)
        if self.d.ripeti:                         # Ripeti ×N, con − e +
            meno, piu = self.rett_ripeti_meno(), self.rett_ripeti_piu()
            for r, segno in ((meno, "−"), (piu, "+")):
                pygame.draw.rect(schermo, c.GIALLO, r, border_radius=c.z(12))
                pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(3)), border_radius=c.z(12))
                c.scrivi(schermo, self.risorse, segno, 36, c.SCURO, r.center)
            mezzo = pygame.Rect(meno.right + c.z(10), meno.top, piu.left - meno.right - c.z(20), meno.height)
            pygame.draw.rect(schermo, c.BIANCO, mezzo, border_radius=c.z(14))
            pygame.draw.rect(schermo, c.SCURO, mezzo, width=max(2, c.z(3)), border_radius=c.z(14))
            c.scrivi(schermo, self.risorse, f"Ripeti ×{self.ripeti}", 30, c.SCURO, mezzo.center)

    def _programma(self, schermo: pygame.Surface) -> None:
        caselle = self.rett_caselle()
        c.scrivi(schermo, self.risorse, "Il programma:", 24, c.SCURO, (c.z(40) + c.z(90), caselle[0].top - c.z(26)))
        for i, r in enumerate(caselle):
            eseguita = self.stato in ("cammina", "fermo") and i == self.eseguita
            pygame.draw.rect(schermo, c.GIALLO if eseguita else c.BIANCO, r, border_radius=c.z(14))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(5 if eseguita else 3)), border_radius=c.z(14))
            if i < len(self.programma):
                direzione, volte = self.programma[i]
                figura = self.freccia(direzione, c.pixel(5))
                schermo.blit(figura, figura.get_rect(center=r.center))
                if volte > 1:
                    bollo = pygame.Rect(0, 0, c.z(40), c.z(30))
                    bollo.center = (r.right - c.z(6), r.top + c.z(4))
                    pygame.draw.rect(schermo, c.ROSA, bollo, border_radius=c.z(10))
                    pygame.draw.rect(schermo, c.SCURO, bollo, width=max(1, c.z(2)), border_radius=c.z(10))
                    c.scrivi(schermo, self.risorse, f"×{volte}", 20, c.SCURO, bollo.center)
        if self.d.ripeti and self.ripeti > 1 and self.programma:
            ultima = caselle[len(self.programma) - 1]
            c.scrivi(schermo, self.risorse, f"ripeti ×{self.ripeti}", 24, c.SCURO,
                     (ultima.right + c.z(80), ultima.centery))

    def _testata(self, schermo: pygame.Surface) -> None:
        self.casa.disegna(schermo, self.risorse)
        if self.sfida:
            self.sfida.disegna(schermo, self.risorse, (c.z(150), c.z(24)))
        else:
            c.scrivi(schermo, self.risorse, "Programma Pixellino", 44, c.SCURO, (c.LARGO // 2, c.z(68)), bordo=c.BIANCO)
        self.targhetta(schermo, "Sfida" if self.sfida else f"Livello {self.livello + 1}")
