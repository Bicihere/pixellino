"""Acchiappa Pixellino: Pixellino compare in punti diversi, la bambina lo clicca e lui salta. Ogni 5 prese
cambia il livello (progetto-giochi.md, la curva fino al livello 15):

- livelli 1-3: Pixellino diventa più piccolo, fino alla misura media, poi smette di rimpicciolire;
- livelli 4-6 e 10-11: resta fermo sempre meno (fino a 1 secondo);
- livelli 7-9: compaiono i suoi amici da non cliccare, prima l'amica, poi la colonnina, poi tutti e due;
- livello 12: Pixellino cammina mentre aspetta; dal 13 camminano anche gli amici, al 15 più veloci.

Nel gioco normale non si perde mai: se non lo prende, si sposta; cliccare un amico non conta come presa e
Pixellino dice chi è. Con tutte le stelline si apre la **sfida** (comune.Sfida): la difficoltà del livello
15, tre cuori, e cliccare un amico o il vuoto costa un cuore; si contano le prese di fila.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import NamedTuple

import pygame

import comune as c
import musica_giochi

PRESE_PER_LIVELLO = 12
"""Prima erano 5: un livello durava 15-20 secondi (progressione uniformata, 28 dicembre: circa un minuto per livello in tutti i giochi)."""
MOLLEGGIO_S = 0.28
"""Ogni quanto Pixellino piega e raddrizza le ginocchia mentre aspetta."""
PASSO_S = 0.16
"""Ogni quanto cambia il piede, camminando."""
LIVELLO_SFIDA = 14
"""La sfida parte dalla difficoltà del livello 15 (contato da 0)."""
PAUSA_DOPO_CUORE_S = 0.6
"""Dopo un cuore perso, un attimo in cui i clic non contano (un doppio clic non ne toglie due)."""


class Livello(NamedTuple):
    scala: int                   # grandezza dei pixel di Pixellino (e degli amici) a 1280 x 800
    secondi: float               # quanto resta in un posto prima di spostarsi
    tipi_amici: tuple            # gli amici da non cliccare che compaiono con lui
    cammina: float               # Pixellino cammina mentre aspetta (pixel al secondo a 1280 x 800; 0 = fermo)
    camminano_amici: float       # gli amici camminano


TEMPI = (4.0, 3.4, 2.8, 2.4, 2.0, 1.6, 1.6, 1.6, 1.5, 1.3, 1.1, 1.0)
"""I secondi in un posto, livello dopo livello (poi restano 1,0)."""


def difficolta(livello: int) -> Livello:
    """La difficoltà del livello (contato da 0; dal 16 resta quella del 15)."""
    n = min(max(livello, 0), 14) + 1
    tipi = () if n < 7 else ("amica",) if n == 7 else ("presa",) if n == 8 else ("amica", "presa")
    return Livello(
        scala=4 if n <= 2 else 3,
        secondi=TEMPI[min(n, len(TEMPI)) - 1],
        tipi_amici=tipi,
        cammina=0.0 if n < 12 else 90.0 if n < 15 else 120.0,
        camminano_amici=0.0 if n < 13 else 60.0 if n < 15 else 100.0,
    )


FRASI_DEL_LIVELLO = {2: "acchiappa-livello", 3: "acchiappa-livello", 7: "acchiappa-amica-arriva",
                     8: "acchiappa-colonnina-arriva", 9: "acchiappa-tutti", 12: "acchiappa-cammino",
                     13: "acchiappa-camminano"}
"""Che cosa dice Pixellino arrivando a un livello (gli altri: acchiappa-veloce o acchiappa-livello-nuovo)."""


def zona() -> pygame.Rect:
    """Dove può comparire Pixellino (sotto la barra con la casetta e le stelline)."""
    return pygame.Rect(c.z(40), c.z(150), c.LARGO - c.z(80), c.ALTO - c.z(190))


@dataclass
class Amico:
    tipo: str                    # amica, presa (la colonnina)
    x: float
    y: float
    vx: float = 0.0
    scossa: float = 0.0          # secondi in cui trema dopo un clic


class Acchiappa(c.Scena):
    MUSICA = musica_giochi.PIENA
    GIOCO = "acchiappa"    # la targhetta del livello apre la scelta del livello

    def __init__(self, *argomenti, caso: random.Random | None = None, sfida: bool = False,
                 livello: int | None = None):
        super().__init__(*argomenti)
        self.caso = caso or random.Random()
        self.sfida = c.Sfida(self, "acchiappa") if sfida else None
        if self.sfida:
            self.livello = LIVELLO_SFIDA
        else:
            self.livello = (livello or self.progressi.da_dove_ripartire("acchiappa")) - 1     # riparte da dove era arrivata
        self.prese = 0
        self.fatica = c.Fatica(3)
        self.fatica_qui = 0             # fughe di Pixellino e amici cliccati prima della prossima presa
        self.stelle: list[list[float]] = []      # stelline che volano via: x, y, vx, vy, vita
        self.allegro = 0.0                       # secondi in cui mostra il salto dopo una presa
        self.tempo = 0.0                         # per il molleggio e i passi
        self.verso = False
        self.vx = 0.0
        self.amici: list[Amico] = []
        self.pausa = 0.0
        self._sposta()
        self.voce.dici(self.frasi.testo("sfida-inizio" if self.sfida else "acchiappa-inizio"))

    @property
    def grandezza(self) -> int:
        return c.pixel(difficolta(self.livello).scala)

    def posa(self) -> str:
        if self.allegro > 0:
            return "salto"
        return "piegato" if int(self.tempo / MOLLEGGIO_S) % 2 else "normale"

    def immagine(self) -> pygame.Surface:
        if self.vx and self.allegro <= 0:        # cammina: di lato, girato dove va
            piede = 1 + int(self.tempo / PASSO_S) % 2
            return self.risorse.sprite(f"pixellino-lato-passo-{piede}", self.grandezza, self.vx < 0)
        return self.risorse.sprite(f"pixellino-{self.posa()}", self.grandezza, self.verso)

    def rett(self) -> pygame.Rect:
        larghezza, altezza = self.risorse.griglia("pixellino-normale")
        return pygame.Rect(round(self.x), round(self.y), larghezza * self.grandezza, altezza * self.grandezza)

    def immagine_amico(self, amico: Amico) -> pygame.Surface:
        if amico.tipo == "amica":
            posa = "normale" if int(self.tempo / 0.45) % 2 else "braccio-giu"         # saluta
            return self.risorse.sprite(f"amica-{posa}", self.grandezza)
        return self.risorse.sprite("presa", self.grandezza)

    def rett_amico(self, amico: Amico) -> pygame.Rect:
        nome = "amica-normale" if amico.tipo == "amica" else "presa"
        larghezza, altezza = self.risorse.griglia(nome)
        scossa = c.z(6) if amico.scossa > 0 and int(amico.scossa * 20) % 2 else 0
        return pygame.Rect(round(amico.x) + scossa, round(amico.y), larghezza * self.grandezza,
                           altezza * self.grandezza)

    def _sposta(self) -> None:
        """Pixellino (e i suoi amici, se ce ne sono) in un posto nuovo."""
        livello = difficolta(self.livello)
        larghezza, altezza = (v * self.grandezza for v in self.risorse.griglia("pixellino-normale"))
        z = zona()
        self.x = self.caso.randint(z.left, max(z.left, z.right - larghezza))
        self.y = self.caso.randint(z.top, max(z.top, z.bottom - altezza))
        self.verso = self.caso.random() < 0.5
        self.vx = c.z(livello.cammina) * self.caso.choice((-1, 1))
        self.resta = livello.secondi
        occupati = [self.rett().inflate(c.z(40), c.z(40))]
        self.amici = []
        for tipo in livello.tipi_amici:
            for _ in range(60):                  # un posto che non copre Pixellino né l'altro amico
                amico = Amico(tipo, self.caso.randint(z.left, max(z.left, z.right - larghezza)),
                              self.caso.randint(z.top, max(z.top, z.bottom - altezza)))
                if self.rett_amico(amico).collidelist(occupati) == -1:
                    amico.vx = c.z(livello.camminano_amici) * self.caso.choice((-1, 1))
                    self.amici.append(amico)
                    occupati.append(self.rett_amico(amico).inflate(c.z(40), c.z(40)))
                    break

    # --- i clic ----------------------------------------------------------------------------------------
    def guida_da_ripetere(self) -> str:
        """La barra spaziatrice: che cosa si fa."""
        return self.frasi.testo("acchiappa-inizio")

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if evento.type != pygame.MOUSEBUTTONDOWN or evento.button != 1 or self.fine:
            return
        if self.allegro > 0 or self.pausa > 0 or c.TastoCasa.rett().collidepoint(evento.pos):
            return
        if self.rett().collidepoint(evento.pos):
            self.presa()
            return
        amico = next((a for a in self.amici if self.rett_amico(a).collidepoint(evento.pos)), None)
        if amico is not None:
            amico.scossa = 0.5
            chi = "acchiappa-non-amica" if amico.tipo == "amica" else "acchiappa-non-colonnina"
            if self.sfida:
                self.perdi(self.frasi.testo(chi))
            else:
                self.fatica_qui += 2                 # un amico cliccato vale come due fughe
                self.voce.dici(self.frasi.testo(chi))
        elif self.sfida and zona().collidepoint(evento.pos):
            self.perdi()

    def presa(self) -> None:
        self.prese += 1
        self.allegro = 0.7
        centro = self.rett().center
        for _ in range(8):
            self.stelle.append([centro[0], centro[1], c.z(self.caso.uniform(-260, 260)),
                                c.z(self.caso.uniform(-420, -120)), 1.0])
        if self.sfida:
            dopo = self.sfida.punto()
            self.voce.dici(" ".join(t for t in (self.frasi.testo(self.caso.choice(["acchiappa-preso", "brava"])),
                                                dopo) if t))
            return
        faticosa, self.fatica_qui = self.fatica_qui >= 2, 0
        if self.prese % PRESE_PER_LIVELLO and self.fatica.prova(faticosa) and self.livello > 0:
            self.livello -= 1                        # tre prese faticose: il livello prima, poi si risale
            self.prese = 0
            self.voce.dici(f"{self.frasi.testo('brava')} {self.frasi.testo('piu-facile')}")
        elif self.prese % PRESE_PER_LIVELLO == 0:
            self.fatica.conta(faticosa)
            stelline = self.premia("acchiappa", self.progressi.livello_completato("acchiappa", self.livello + 1))
            self.livello += 1
            frase = FRASI_DEL_LIVELLO.get(self.livello + 1,
                                          "acchiappa-veloce" if self.livello + 1 <= 11 else "acchiappa-livello-nuovo")
            self.voce.dici(f"{self.frasi.testo(frase)} {stelline}".strip())
        else:
            self.voce.dici(self.frasi.testo(self.caso.choice(["acchiappa-preso", "brava"])))

    def perdi(self, prima: str = "") -> None:
        """Sfida: un cuore in meno; finiti, si ricomincia da capo."""
        self.pausa = PAUSA_DOPO_CUORE_S
        if self.sfida.perdi():
            self.voce.dici(" ".join(t for t in (prima, self.sfida.frase_persa()) if t))
            self.sfida.ricomincia()
            self.prese = 0
            self._sposta()
        else:
            self.voce.dici(" ".join(t for t in (prima, self.frasi.testo("sfida-cuore")) if t))

    # --- il tempo --------------------------------------------------------------------------------------
    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        self.pausa = max(0.0, self.pausa - secondi)
        for stella in self.stelle:
            stella[0] += stella[2] * secondi
            stella[1] += stella[3] * secondi
            stella[3] += c.z(700) * secondi
            stella[4] -= secondi
        self.stelle = [s for s in self.stelle if s[4] > 0]
        for amico in self.amici:
            amico.scossa = max(0.0, amico.scossa - secondi)
        if self.allegro > 0:
            self.allegro -= secondi
            if self.allegro <= 0:
                self._sposta()
            return
        self._cammina(secondi)
        self.resta -= secondi
        if self.resta <= 0:
            self.fatica_qui += 1                     # è scappato senza essere preso
            self._sposta()

    def _cammina(self, secondi: float) -> None:
        """Pixellino e gli amici che camminano: avanti e indietro dentro la zona."""
        z = zona()
        if self.vx:
            self.x += self.vx * secondi
            r = self.rett()
            if r.left < z.left or r.right > z.right:
                self.vx = -self.vx
                self.x = min(max(self.x, z.left), z.right - r.width)
        for amico in self.amici:
            if amico.vx:
                amico.x += amico.vx * secondi
                r = self.rett_amico(amico)
                if r.left < z.left or r.right > z.right:
                    amico.vx = -amico.vx
                    amico.x = min(max(amico.x, z.left), z.right - r.width)

    # --- il disegno ------------------------------------------------------------------------------------
    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.risorse.sfondo("sfondo-semplice"), (0, 0))
        self.casa.disegna(schermo, self.risorse)
        if self.sfida:
            self.sfida.disegna(schermo, self.risorse, (c.z(150), c.z(24)))
            testo = "Sfida"
        else:
            stellina = self.risorse.sprite("stellina", c.pixel(4))
            for i in range(self.prese % PRESE_PER_LIVELLO):
                schermo.blit(stellina, (c.z(150 + i * 40), c.z(40)))
            testo = f"Livello {self.livello + 1}"
        for amico in self.amici:
            schermo.blit(self.immagine_amico(amico), self.rett_amico(amico))
        schermo.blit(self.immagine(), self.rett())
        piccola = self.risorse.sprite("stellina", c.pixel(3))
        for x, y, _vx, _vy, _vita in self.stelle:
            schermo.blit(piccola, piccola.get_rect(center=(x, y)))
        self.targhetta(schermo, testo)
