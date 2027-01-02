#!/usr/bin/env python3
"""Gioca con Pixellino: si sceglie fra l'avventura (avventura.py: la mappa con le caselle) e il menu dei giochi
di Pixellino (mouse, tastiera, frecce, trascinare), da scegliere liberamente.

    gioca.py              a tutto schermo (dalla schermata dei giochi)
    gioca.py --finestra   in una finestra, per le prove
    gioca.py --immagine FILE [--scena NOME] [--misura 1920x1080]   salva come appare ed esce
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
# A tutto schermo SDL riduce a icona il gioco quando un'altra finestra prende il fuoco (Ctrl+Alt+G): senza
# barra delle applicazioni non si riaprirebbe più. Lo dice anche sistema/sessione-giochi, per tutti i giochi.
os.environ.setdefault("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0")
import pygame  # noqa: E402

import comune as c  # noqa: E402
import musica_giochi  # noqa: E402
import progressi  # noqa: E402
from acchiappa import Acchiappa  # noqa: E402
from arcobaleno import Arcobaleno  # noqa: E402
from avventura import Avventura, leggi_mondi  # noqa: E402
from guardiano import Guardiano  # noqa: E402
from cartelle import Cartelle  # noqa: E402
from colonnina import Colonnina  # noqa: E402
from comune import Frasi, Risorse, Scena, Voce, scrivi  # noqa: E402
from esplora import Esplora  # noqa: E402
from labirinto import Labirinto  # noqa: E402
from lettere import Lettere  # noqa: E402
from programma import Programma  # noqa: E402
from regali import Regali  # noqa: E402
from suoni import Suoni  # noqa: E402

GIOCHI = [
    # (id della frase con il nome, colore del riquadro, disegno, classe)
    ("gioco-acchiappa", (255, 200, 221), ("pixellino-salto", 4), Acchiappa),
    ("gioco-lettere", (189, 224, 254), "A", Lettere),
    ("gioco-labirinto", (205, 239, 217), ("casetta", 8), Labirinto),
    ("gioco-esplora", (255, 236, 179), ("italia", 4), Esplora),
    ("gioco-arcobaleno", (225, 200, 240), ("presa", 6), Arcobaleno),
    ("gioco-regali", (255, 214, 196), ("pacco-rosso", 4), Regali),
    ("gioco-cartelle", (255, 240, 190), ("cartella", 5), Cartelle),
    ("gioco-programma", (200, 225, 255), ("freccia", 12), Programma),
    ("gioco-colonnina", (196, 240, 214), ("pila", 7), Colonnina),
    ("gioco-suoni", (255, 226, 160), "Gn", Suoni),
]
ATTESA_NOME_S = 0.6


def disposizione(quanti: int) -> list[pygame.Rect]:
    """I riquadri dei giochi: fino a 4 in una riga, alti; di più su due righe, più bassi. Sempre dentro lo
    schermo, anche quando i giochi diventano tanti."""
    righe = 1 if quanti <= 4 else 2
    colonne = -(-quanti // righe)
    spazio = c.z(50 if colonne <= 3 else 30)
    larghezza = min(c.z(340 if colonne <= 3 else 270), (c.LARGO - c.z(80) - (colonne - 1) * spazio) // colonne)
    altezza = c.z(400) if righe == 1 else c.z(270)
    alto = c.ALTO // 2 - (righe * altezza + (righe - 1) * spazio) // 2 + c.z(50 if righe == 1 else 70)
    riquadri = []
    for riga in range(righe):
        in_riga = min(colonne, quanti - riga * colonne)
        sinistra = (c.LARGO - in_riga * larghezza - (in_riga - 1) * spazio) // 2
        riquadri += [pygame.Rect(sinistra + i * (larghezza + spazio), alto + riga * (altezza + spazio), larghezza, altezza)
                     for i in range(in_riga)]
    return riquadri


def righe_del_nome(risorse, nome: str, larghezza: int) -> tuple[list[str], int]:
    """Il nome del gioco nel riquadro: su una riga (34, o più piccolo fino a 26), altrimenti su due righe
    ("Acchiappa / Pixellino"), alla grandezza più grande che ci sta. Prima, rimpicciolito su una riga, toccava i
    bordi (controllo del 28 dicembre)."""
    for dimensione in range(34, 25, -2):
        if risorse.carattere(dimensione).size(nome)[0] <= larghezza:
            return [nome], dimensione
    parole = nome.split()
    divisioni = [[" ".join(parole[:k]), " ".join(parole[k:])] for k in range(1, len(parole))] or [[nome]]
    for dimensione in range(30, 15, -2):
        carattere = risorse.carattere(dimensione)
        adatte = [d for d in divisioni if max(carattere.size(riga)[0] for riga in d) <= larghezza]
        if adatte:
            return min(adatte, key=lambda d: max(carattere.size(riga)[0] for riga in d)), dimensione
    return [nome], 16


class Inizio(Scena):
    """L'inizio di Gioca con Pixellino (idea del genitore, 28 dicembre): due pulsanti grandi, l'Avventura (la
    mappa con le caselle) e Scegli il gioco (il menu di sempre)."""

    MUSICA = musica_giochi.PIENA

    RADICE = True
    SCELTE = (("Avventura", "avventura-pulsante", (255, 214, 196)), ("Scegli il gioco", "scegli-pulsante", (200, 225, 255)))

    def __init__(self, *argomenti):
        super().__init__(*argomenti)
        self.scelto = 0
        larghezza, altezza, spazio = c.z(460), c.z(400), c.z(60)
        sinistra = c.LARGO // 2 - larghezza - spazio // 2
        alto = c.ALTO // 2 - altezza // 2 + c.z(50)
        self.riquadri = [pygame.Rect(sinistra + i * (larghezza + spazio), alto, larghezza, altezza) for i in range(2)]
        self.voce.dici(self.frasi.testo("gioca-inizio"))

    def apri(self, indice: int) -> None:
        risorse, voce, frasi = self.risorse, self.voce, self.frasi
        classe = Avventura if indice == 0 else Menu
        self.prossima = lambda: classe(risorse, voce, frasi)

    def bentornata(self, finita: Scena) -> None:
        self.voce.dici(self.frasi.testo("gioca-inizio"))

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if evento.type == pygame.MOUSEMOTION:
            sopra = next((i for i, r in enumerate(self.riquadri) if r.collidepoint(evento.pos)), None)
            if sopra is not None and sopra != self.scelto:
                self.scelto = sopra
                self.voce.dici(self.frasi.testo(self.SCELTE[sopra][1]))
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for i, r in enumerate(self.riquadri):
                if r.collidepoint(evento.pos):
                    self.apri(i)
        elif evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.scelto = 1 - self.scelto
                self.voce.dici(self.frasi.testo(self.SCELTE[self.scelto][1]))
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.apri(self.scelto)

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.risorse.sfondo("sfondo"), (0, 0))
        self.casa.disegna(schermo, self.risorse)
        scrivi(schermo, self.risorse, "Gioca con Pixellino", 64, c.SCURO, (c.LARGO // 2, self.riquadri[0].top - c.z(90)),
               bordo=c.BIANCO)
        for i, ((titolo, _frase, colore), r) in enumerate(zip(self.SCELTE, self.riquadri)):
            pygame.draw.rect(schermo, colore, r, border_radius=c.z(36))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(8 if i == self.scelto else 3)), border_radius=c.z(36))
            scrivi(schermo, self.risorse, titolo, 44, c.SCURO, (r.centerx, r.bottom - c.z(60)))
            centro = (r.centerx, r.top + c.z(160))
            if i == 0:                         # il castello in cima al sentiero, e Pixellino che ci va
                castello = self.risorse.sprite("castello", c.pixel(6))
                schermo.blit(castello, castello.get_rect(midbottom=(centro[0] + c.z(50), centro[1] + c.z(60))))
                pixellino = self.risorse.sprite("pixellino-lato-passo-1", c.pixel(3))
                schermo.blit(pixellino, pixellino.get_rect(midbottom=(centro[0] - c.z(120), centro[1] + c.z(70))))
            else:                              # quattro giochi, come nel menu
                for k, (nome, grandezza) in enumerate((("pacco-rosso", 3), ("presa", 4), ("pila", 4), ("casetta", 5))):
                    figura = self.risorse.sprite(nome, c.pixel(grandezza))
                    posto = (centro[0] + (k % 2 * 2 - 1) * c.z(80), centro[1] + (k // 2 * 2 - 1) * c.z(55))
                    schermo.blit(figura, figura.get_rect(center=posto))


class Menu(Scena):
    MUSICA = musica_giochi.PIENA
    RADICE = True

    def __init__(self, *argomenti):
        super().__init__(*argomenti)
        self.scelto = 0
        self.sopra: int | None = None
        self.fermo = 0.0
        self.detto: int | None = None
        self.da_aprire: int | None = None
        self.riquadri = disposizione(len(GIOCHI))
        self.voce.dici(self.frasi.testo("gioca-benvenuto"))

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if evento.type == pygame.MOUSEMOTION:
            sopra = next((i for i, r in enumerate(self.riquadri) if r.collidepoint(evento.pos)), None)
            if sopra != self.sopra:
                self.sopra, self.fermo = sopra, 0.0
                if sopra is not None:
                    self.scelto = sopra
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for i, r in enumerate(self.riquadri):
                if r.collidepoint(evento.pos):
                    self.da_aprire = i
        elif evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.scelto = (self.scelto + (1 if evento.key == pygame.K_RIGHT else -1)) % len(GIOCHI)
                self.voce.dici(self.frasi.testo(GIOCHI[self.scelto][0]))
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.da_aprire = self.scelto

    def bentornata(self, finita: Scena) -> None:
        self.voce.dici(self.frasi.testo("gioca-benvenuto"))

    def aggiorna(self, secondi: float) -> None:
        if self.sopra is not None:
            self.fermo += secondi
            if self.fermo >= ATTESA_NOME_S and self.detto != self.sopra:
                self.detto = self.sopra
                self.voce.dici(self.frasi.testo(GIOCHI[self.sopra][0]))
        else:
            self.detto = None

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.risorse.sfondo("sfondo"), (0, 0))
        self.casa.disegna(schermo, self.risorse)
        scrivi(schermo, self.risorse, "Gioca con Pixellino", 64, c.SCURO, (c.LARGO // 2, self.riquadri[0].top - c.z(90)),
               bordo=c.BIANCO)
        for i, (id_nome, colore, disegno, _classe) in enumerate(GIOCHI):
            r = self.riquadri[i]
            pygame.draw.rect(schermo, colore, r, border_radius=c.z(36))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(8 if i == self.scelto else 3)), border_radius=c.z(36))
            quanto = r.height / c.z(400)              # i riquadri bassi (su due righe) hanno i disegni più piccoli
            centro = (r.centerx, r.top + round(r.height * 0.4))
            if isinstance(disegno, str):
                scrivi(schermo, self.risorse, disegno, round(170 * quanto), c.SCURO, centro)
            else:
                immagine = self.risorse.sprite(disegno[0], c.pixel(disegno[1] * quanto))
                schermo.blit(immagine, immagine.get_rect(center=centro))
            self._stelline(schermo, id_nome.removeprefix("gioco-"), r)
            nome = self.frasi.testo(id_nome).rstrip("!")
            righe, dimensione = righe_del_nome(self.risorse, nome, r.width - c.z(30))
            alto_riga = round(dimensione * 1.05)
            y = r.bottom - round(r.height * 0.175) - (len(righe) - 1) * alto_riga // 2
            for k, riga in enumerate(righe):
                scrivi(schermo, self.risorse, riga, dimensione, c.SCURO, (r.centerx, y + k * alto_riga))


    def _stelline(self, schermo: pygame.Surface, gioco: str, r: pygame.Rect) -> None:
        """Le stelline del gioco in alto nel riquadro: piene quelle prese, pallide quelle da prendere; con
        tutte le stelline, la medaglia nell'angolo (d'oro se ha finito anche la sfida)."""
        prese, tutte = self.progressi.stelline(gioco)
        if not tutte:
            return
        if self.progressi.completato(gioco):
            medaglia = self.risorse.sprite("medaglia-oro" if self.progressi.medaglia_oro(gioco) else "medaglia",
                                           c.pixel(4))
            schermo.blit(medaglia, medaglia.get_rect(topright=(r.right - c.z(16), r.top + c.z(12))))
        piena = self.risorse.sprite("stellina", c.pixel(3))
        if tutte > 8:                 # tante (Esplora l'Italia, una per regione): una stellina e il conto
            testo = f"{prese} su {tutte}"
            larga = piena.get_width() + c.z(8) + self.risorse.carattere(22).size(testo)[0]
            x = r.centerx - larga // 2
            schermo.blit(piena, (x, r.top + c.z(14)))
            scrivi(schermo, self.risorse, testo, 22, c.SCURO,
                   (x + piena.get_width() + c.z(8) + (larga - piena.get_width() - c.z(8)) // 2,
                    r.top + c.z(14) + piena.get_height() // 2))
            return
        if (piena.get_width() + c.z(4)) * tutte > r.width - c.z(24):     # riquadri stretti: stelline più piccole
            piena = self.risorse.sprite("stellina", c.pixel(2))
        pallida = piena.copy()
        pallida.set_alpha(70)
        passo = piena.get_width() + c.z(4)
        sinistra = r.centerx - (passo * tutte - c.z(4)) // 2
        for i in range(tutte):
            schermo.blit(piena if i < prese else pallida, (sinistra + i * passo, r.top + c.z(14)))


class SceltaModo(Scena):
    """Un gioco con la medaglia (tutte le stelline): si sceglie se giocare come sempre o fare la sfida."""

    MUSICA = musica_giochi.PIENA

    def __init__(self, risorse, voce, frasi, gioco: str = "acchiappa", classe=None, colore=(255, 236, 179)):
        super().__init__(risorse, voce, frasi)
        self.gioco, self.classe, self.colore = gioco, classe, colore
        self.scelto = 1                        # la sfida, già evidenziata
        larghezza, altezza = c.z(440), c.z(400)
        spazio = c.z(60)
        sinistra = c.LARGO // 2 - larghezza - spazio // 2
        alto = c.ALTO // 2 - altezza // 2 + c.z(50)
        self.riquadri = [pygame.Rect(sinistra, alto, larghezza, altezza),
                         pygame.Rect(sinistra + larghezza + spazio, alto, larghezza, altezza)]
        self.voce.dici(self.frasi.testo("sfida-scelta"))

    def apri(self, sfida: bool) -> None:
        classe = self.classe
        self.prossima = lambda: classe(self.risorse, self.voce, self.frasi, sfida=sfida)

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if evento.type == pygame.MOUSEMOTION:
            sopra = next((i for i, r in enumerate(self.riquadri) if r.collidepoint(evento.pos)), None)
            if sopra is not None:
                self.scelto = sopra
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for i, r in enumerate(self.riquadri):
                if r.collidepoint(evento.pos):
                    self.apri(sfida=i == 1)
        elif evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.scelto = 1 - self.scelto
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.apri(sfida=self.scelto == 1)

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.risorse.sfondo("sfondo"), (0, 0))
        self.casa.disegna(schermo, self.risorse)
        nome = self.frasi.testo(f"gioco-{self.gioco}").rstrip("!")
        scrivi(schermo, self.risorse, nome, 56, c.SCURO, (c.LARGO // 2, self.riquadri[0].top - c.z(90)),
               bordo=c.BIANCO)
        for i, (titolo, r) in enumerate(zip(("Come sempre", "La sfida"), self.riquadri)):
            pygame.draw.rect(schermo, self.colore if i == 0 else (255, 214, 214), r, border_radius=c.z(36))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(8 if i == self.scelto else 3)),
                             border_radius=c.z(36))
            scrivi(schermo, self.risorse, titolo, 40, c.SCURO, (r.centerx, r.bottom - c.z(60)))
        # come sempre: la medaglia
        medaglia = self.risorse.sprite("medaglia", c.pixel(8))
        schermo.blit(medaglia, medaglia.get_rect(center=(self.riquadri[0].centerx, self.riquadri[0].top + c.z(160))))
        # la sfida: i tre cuori, il record e le stelle d'oro
        r = self.riquadri[1]
        cuore = self.risorse.sprite("cuore", c.pixel(9))
        passo = cuore.get_width() + c.z(14)
        for k in range(3):
            schermo.blit(cuore, cuore.get_rect(center=(r.centerx + (k - 1) * passo, r.top + c.z(110))))
        oro, tutte = self.progressi.oro(self.gioco)
        stella = self.risorse.sprite("stella-oro", c.pixel(4))
        pallida = stella.copy()
        pallida.set_alpha(70)
        larghi = stella.get_width() + c.z(8)
        for k in range(tutte):
            schermo.blit(stella if k < oro else pallida,
                         stella.get_rect(center=(r.centerx + round((k - (tutte - 1) / 2) * larghi), r.top + c.z(190))))
        scrivi(schermo, self.risorse, f"Record: {self.progressi.record(self.gioco)}", 28, c.SCURO,
               (r.centerx, r.top + c.z(250)))


SCENE = {"inizio": Inizio, "menu": Menu, "avventura": Avventura, "acchiappa": Acchiappa, "lettere": Lettere, "labirinto": Labirinto, "esplora": Esplora,
         "arcobaleno": Arcobaleno, "regali": Regali, "cartelle": Cartelle,
         "colonnina": Colonnina, "suoni": Suoni, "programma": Programma,
         # il guardiano del mondo 1 da solo, per provarlo senza fare tutte le caselle
         "guardiano": lambda risorse, voce, frasi: Guardiano(risorse, voce, frasi, leggi_mondi()[0], 1)}


def apri_gioco(indice: int, risorse, voce, frasi) -> Scena:
    """Il gioco scelto nel menu; se ha già la medaglia, prima la scelta tra gioco normale e sfida."""
    id_nome, colore, _disegno, classe = GIOCHI[indice]
    gioco = id_nome.removeprefix("gioco-")
    if progressi.condivisi().completato(gioco):
        return SceltaModo(risorse, voce, frasi, gioco=gioco, classe=classe, colore=colore)
    return classe(risorse, voce, frasi)


def crea_scena(nome: str, risorse, voce, frasi) -> Scena:
    return SCENE[nome](risorse, voce, frasi)


class Navigazione:
    """Le schermate aperte, una sopra l'altra: si gioca con quella in cima. Una schermata RADICE (l'inizio, il
    menu, la mappa) apre la sua sopra di sé; le altre (la scelta del livello o della sfida) lasciano il posto a
    quella che aprono. Quando una schermata finisce si torna a quella sotto, che lo sa (bentornata)."""

    def __init__(self, prima: Scena, risorse, voce, frasi, musica=None):
        self.pila = [prima]
        self.risorse, self.voce, self.frasi = risorse, voce, frasi
        self.musica = musica                       # musica_giochi.Musica; None nelle prove e nei video

    @property
    def scena(self) -> Scena:
        return self.pila[-1]

    def evento(self, evento: pygame.event.Event) -> None:
        scena = self.scena
        if scena.casella_superata:                 # la festa della casella: si torna alla mappa
            return
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_SPACE and scena.spazio():
            return                                 # la barra spaziatrice: Pixellino ripete la sua guida
        if not scena.tocca_targhetta(evento):      # la targhetta del livello apre la scelta del livello
            scena.gestisci(evento)

    def avanti(self, secondi: float) -> bool:
        """Un passo: le schermate nuove, il tempo, il ritorno. False quando si esce da Gioca con Pixellino."""
        scena = self.scena
        if isinstance(scena, Menu) and scena.da_aprire is not None:
            indice, scena.da_aprire = scena.da_aprire, None
            scena.prossima = lambda: apri_gioco(indice, self.risorse, self.voce, self.frasi)
        if scena.prossima is not None:             # un gioco, la scelta "come sempre / sfida", del livello...
            prossima, scena.prossima = scena.prossima, None
            nuova = prossima()
            if scena.RADICE:
                self.pila.append(nuova)
            else:
                self.pila[-1] = nuova
        scena = self.scena
        if not scena.casella_superata:             # a casella superata il gioco resta fermo sulla festa
            scena.aggiorna(secondi)
        scena.premio.aggiorna(secondi)
        scena.aggiorna_casella(secondi)
        if scena.fine:
            finita = self.pila.pop()
            if not self.pila:
                return False                       # dall'inizio, la casetta torna alla schermata dei giochi
            self.scena.bentornata(finita)
        if self.musica is not None:                # il volume della schermata in cima, più basso se Pixellino parla
            self.musica.passo(self.scena.MUSICA, self.voce.sta_parlando(), secondi)
        return True


def main() -> int:
    opzioni = argparse.ArgumentParser(description="Gioca con Pixellino")
    opzioni.add_argument("--finestra", action="store_true", help="in una finestra invece che a tutto schermo")
    opzioni.add_argument("--immagine", metavar="FILE", help="salva come appare la scena ed esce")
    opzioni.add_argument("--scena", default="inizio", choices=list(SCENE))
    opzioni.add_argument("--misura", default="1280x800", help="con --immagine o --finestra: LARGHEZZAxALTEZZA")
    scelte = opzioni.parse_args()

    # L'audio con più margine del solito (2048 campioni, 46 millesimi invece di 12): sui PC lenti, mentre si apre
    # un gioco, la musica non fa buchi (prova nella VM del 2 gennaio 2027: buchi di 60 ms all'apertura dei giochi)
    pygame.mixer.pre_init(44100, -16, 2, musica_giochi.MARGINE_AUDIO)
    pygame.init()
    pygame.display.set_caption("Gioca con Pixellino")
    if scelte.immagine or scelte.finestra:
        larghezza, altezza = (int(n) for n in scelte.misura.lower().split("x"))
        schermo = pygame.display.set_mode((larghezza, altezza))
    else:
        # A tutto schermo alla risoluzione vera del monitor: scritte e righe nitide, pixel netti
        info = pygame.display.Info()
        larghezza, altezza = info.current_w, info.current_h
        schermo = pygame.display.set_mode((larghezza, altezza), pygame.FULLSCREEN)
    c.imposta_schermo(larghezza, altezza)
    risorse, frasi = Risorse(), Frasi()
    voce = Voce() if not scelte.immagine else \
        type("Muta", (), {"dici": lambda *_: None, "chiudi": lambda *_: None, "sta_parlando": lambda *_: False})()
    scena = crea_scena(scelte.scena, risorse, voce, frasi)

    if scelte.immagine:
        scena.aggiorna(0.0)
        scena.disegna(schermo)
        scena.premio.disegna(schermo, risorse)
        pygame.image.save(schermo, scelte.immagine)
        return 0

    musica = musica_giochi.Musica()
    navigazione = Navigazione(scena, risorse, voce, frasi, musica)
    orologio = pygame.time.Clock()
    try:
        while True:
            secondi = orologio.tick(navigazione.scena.FPS) / 1000
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    return 0
                navigazione.evento(evento)
            if not navigazione.avanti(secondi):
                return 0
            navigazione.scena.disegna(schermo)
            navigazione.scena.premio.disegna(schermo, risorse)   # le feste (stelline, casella), sopra il gioco
            pygame.display.flip()
    finally:
        musica.chiudi()
        voce.chiudi()
        pygame.quit()


if __name__ == "__main__":
    sys.exit(main())
