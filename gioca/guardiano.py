"""Il guardiano alla fine del sentiero dell'avventura (progetto-avventura.md, punto 8, deciso con il genitore).

Il guardiano non è un nemico da battere ma un amico da aiutare. Nel mondo 1 è Sbuffo, un draghetto che ha perso
il suo fuoco e non riesce più ad accendere le lanterne delle tre torri del castello. Ogni torre è una serie di
indovinelli (parole, numeri, inglese: indovinelli.toml); la risposta si scrive con la tastiera, una lettera per
casella, come nella ruota della fortuna (si vede quante sono). A ogni risposta giusta il fuoco del drago cresce;
finiti gli indovinelli di una torre, la sua lanterna si accende. Accese le tre torri, il castello si illumina e
sulla mappa compare l'arcobaleno.

Non si perde mai e non si resta bloccati:
- una risposta sbagliata non toglie niente: le lettere al posto giusto restano, le altre si tolgono, e si riprova;
- più passa il tempo senza la risposta, più Pixellino mette lettere nelle caselle (una ogni AIUTO_S secondi,
  prima l'iniziale, al massimo massimo_aiuti: 2, 3 o 4 secondo la lunghezza della parola);
- finiti gli aiuti, la risposta compare chiara nelle caselle, da ricalcare scrivendola;
- se fa fatica (comune.Fatica), gli indovinelli dopo hanno risposte più corte.
Si può smettere a metà: le torri accese restano (progressi), e si riparte dalla torre dopo.
"""

from __future__ import annotations

import random
import tomllib
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import pygame

import comune as c

FILE_INDOVINELLI = c.QUI / "indovinelli.toml"
AIUTO_S = 20.0
"""Ogni quanti secondi senza la risposta Pixellino mette una lettera (scelta del genitore: prima 40, poi 20 il
28 dicembre, dopo le prove con la bambina, che con l'inglese e con le parole difficili restava ferma troppo a
lungo). Il tempo conta solo quando nessuno sta parlando: l'indovinello si ascolta con calma."""
PAUSA_GIUSTO_S = 2.0
PAUSA_TORRE_S = 3.0
PAUSA_FESTA_S = 5.0
FUMETTO_AIUTO_S = 3.0
TITOLI = {"parole": "torre delle parole", "numeri": "torre dei numeri", "inglese": "torre dell'inglese"}
ARCOBALENO = [(239, 71, 111), (255, 166, 43), (255, 209, 102), (6, 214, 160), (72, 149, 239), (155, 93, 229)]


@dataclass(frozen=True)
class Indovinello:
    domanda: str
    risposta: str
    gruppo: str
    traduzione: str = ""
    """Per l'inglese, la domanda in italiano (il pulsante "In italiano", richiesta del genitore)."""


def leggi_indovinelli(file: Path = FILE_INDOVINELLI) -> dict[str, list[Indovinello]]:
    dati = tomllib.loads(file.read_text(encoding="utf-8"))
    return {gruppo: [Indovinello(i["domanda"], semplice(i["risposta"]), gruppo, i.get("traduzione", "")) for i in voci]
            for gruppo, voci in dati.items()}


def semplice(testo: str) -> str:
    """Senza accenti e in maiuscolo: "è" vale "E"."""
    return "".join(ch for ch in unicodedata.normalize("NFKD", testo) if not unicodedata.combining(ch)).upper()


def massimo_aiuti(lunghezza: int) -> int:
    """Quante lettere mette al massimo Pixellino (il genitore: 2, 3 o 4 secondo la lunghezza della parola),
    lasciandone sempre almeno una da scrivere."""
    return max(0, min(lunghezza - 1, 2 if lunghezza <= 5 else 3 if lunghezza <= 7 else 4))


def senza_lingue(testo: str) -> str:
    """Il testo da leggere, senza i segni della lingua per la voce ("[en]", "[it]")."""
    return " ".join(testo.replace("[en]", " ").replace("[it]", " ").split())


def righe(risorse: c.Risorse, testo: str, dimensione: int, larghezza: int) -> list[str]:
    carattere, parole, uscita = risorse.carattere(dimensione), testo.split(), [""]
    for parola in parole:
        prova = f"{uscita[-1]} {parola}".strip()
        if carattere.size(prova)[0] <= larghezza or not uscita[-1]:
            uscita[-1] = prova
        else:
            uscita.append(parola)
    return uscita


class Guardiano(c.Scena):
    def __init__(self, risorse: c.Risorse, voce: c.Voce, frasi: c.Frasi, mondo: dict, numero: int,
                 indovinelli: dict[str, list[Indovinello]] | None = None, caso: random.Random | None = None):
        super().__init__(risorse, voce, frasi)
        self.mondo, self.numero = mondo, numero
        self.dati = mondo["guardiano"]
        self.nome = self.dati["nome"]
        self.torri = self.dati["torri"]
        self.domande = int(self.dati["domande"])
        self.indovinelli = indovinelli or leggi_indovinelli()
        self.caso = caso or random.Random()
        self.torre = min(self.progressi.torri_accese(numero), len(self.torri) - 1)   # quella da accendere
        self.fatte = 0                     # risposte giuste in questa torre
        self.fatica = c.Fatica()
        self.facili = 0                    # quanti indovinelli facili ancora (dopo la fatica)
        self.usati: set[str] = set()
        self.superato = False
        self.tempo = 0.0
        self.fumetto_aiuto = 0.0
        self.indovinello: Indovinello | None = None
        self.caselle: list[str] = []
        self.da_pixellino: set[int] = set()
        self.giuste: set[int] = set()
        self.fantasma = False
        self.tradotto = False
        self.aiuti = self.errori = 0
        self.tempo_domanda = 0.0
        self.stato = "racconto"            # racconto, domanda, giusto, torre, festa
        self.attesa = 0.5
        primo = "guardiano-inizio" if self.torre == 0 else "guardiano-bentornata"
        self.voce.dici(" ".join((self.frasi.testo(primo, drago=self.nome), self.frase_torre())))
        self.fumetto = (f"Ciao, sono {self.nome}! Ho perso il mio fuoco: mi aiuti ad accendere le lanterne?"
                        if self.torre == 0 else
                        f"{'Bentornato' if self.frasi.maschile else 'Bentornata'}! "
                        f"Andiamo nella {TITOLI.get(self.gruppo, 'torre')}!")
        self._parla_da = 0.0
        self._sfondo: tuple | None = None

    # --- le torri e gli indovinelli ----------------------------------------------------------------------
    @property
    def gruppo(self) -> str:
        return self.torri[self.torre]

    def frase_torre(self) -> str:
        return self.frasi.testo("guardiano-torre", torre=TITOLI.get(self.gruppo, self.gruppo))

    def nuovo_indovinello(self) -> None:
        tutti = self.indovinelli[self.gruppo]
        scelta = [i for i in tutti if i.domanda not in self.usati] or tutti
        if self.facili:
            self.facili -= 1
            scelta = [i for i in scelta if len(i.risposta) <= 5] or scelta
        self.indovinello = self.caso.choice(scelta)
        self.usati.add(self.indovinello.domanda)
        self.caselle = [""] * len(self.indovinello.risposta)
        self.da_pixellino, self.giuste = set(), set()
        self.fantasma = False
        self.tradotto = False
        self.aiuti = self.errori = 0
        self.tempo_domanda = 0.0
        self.stato = "domanda"
        self.fumetto = self.indovinello.domanda
        self.voce.dici(self.frase_indovinello())

    def frase_indovinello(self) -> str:
        if self.indovinello is None:
            return ""
        if self.indovinello.gruppo == "inglese":      # detto dalla voce inglese (voce/voce_pixellino.py)
            return f"{self.frasi.testo('guardiano-inglese')} [en] {self.indovinello.domanda} [it]"
        return self.indovinello.domanda

    def si_traduce(self) -> bool:
        return self.stato == "domanda" and bool(self.indovinello and self.indovinello.traduzione)

    def traduci(self) -> None:
        """La domanda in italiano: Pixellino la dice, e nel fumetto compare sotto quella in inglese."""
        if self.si_traduce():
            self.tradotto = True
            self.voce.dici(self.frasi.testo("guardiano-traduzione", traduzione=self.indovinello.traduzione))

    def risposta_detta(self) -> str:
        risposta = self.indovinello.risposta
        if self.indovinello.gruppo == "inglese":
            return f"[en] {risposta.lower()} [it]"
        return risposta if risposta.isdigit() else risposta.lower()

    def fisse(self) -> set[int]:
        """Le caselle che non si cancellano: le lettere di Pixellino e quelle già giuste."""
        return self.da_pixellino | self.giuste

    # --- scrivere ---------------------------------------------------------------------------------------
    def scrivi(self, carattere: str) -> None:
        if self.stato != "domanda" or not carattere:
            return
        lettera = semplice(carattere)
        numeri = self.indovinello.risposta.isdigit()
        if len(lettera) != 1 or not (lettera.isdigit() if numeri else "A" <= lettera <= "Z"):
            return
        vuote = [i for i, x in enumerate(self.caselle) if not x]
        if vuote:
            self.caselle[vuote[0]] = lettera
        if all(self.caselle):
            self.controlla()

    def cancella(self) -> None:
        if self.stato != "domanda":
            return
        scritte = [i for i, x in enumerate(self.caselle) if x and i not in self.fisse()]
        if scritte:
            self.caselle[scritte[-1]] = ""

    def controlla(self) -> None:
        risposta = self.indovinello.risposta
        if "".join(self.caselle) == risposta:
            self.giusto()
            return
        self.errori += 1
        for i, lettera in enumerate(self.caselle):
            if lettera == risposta[i]:
                self.giuste.add(i)
            else:
                self.caselle[i] = ""
        self.voce.dici(self.frasi.testo("guardiano-quasi"))

    def giusto(self) -> None:
        self.stato = "giusto"
        self.fatte += 1
        if self.fatica.prova(self.errori >= 2 or self.fantasma):
            self.facili = 2
        self.fumetto = f"Giusto: {self.indovinello.risposta}!"
        self.voce.dici(self.frasi.testo("guardiano-giusto", risposta=self.risposta_detta()))
        self.attesa = PAUSA_GIUSTO_S

    def aiuta(self) -> None:
        """Pixellino mette una lettera: la prima, se è ancora vuota, se no una a caso fra le vuote."""
        vuote = [i for i, x in enumerate(self.caselle) if not x]
        if not vuote:
            return
        i = 0 if 0 in vuote else self.caso.choice(vuote)
        self.caselle[i] = self.indovinello.risposta[i]
        self.da_pixellino.add(i)
        self.aiuti += 1
        self.fumetto_aiuto = FUMETTO_AIUTO_S
        cosa = "una cifra" if self.indovinello.risposta.isdigit() else "una lettera"
        self.voce.dici(self.frasi.testo("guardiano-aiuto", cosa=cosa))
        if all(self.caselle):
            self.controlla()

    def mostra_soluzione(self) -> None:
        self.fantasma = True
        self.voce.dici(self.frasi.testo("guardiano-soluzione", risposta=self.risposta_detta()))

    # --- eventi e tempo ---------------------------------------------------------------------------------
    def spazio(self) -> bool:
        """La barra spaziatrice qui la usa già il gioco (ripete l'indovinello): il tasto arriva a gestisci()."""
        return False

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if self.fine:
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.stato == "domanda" and self.rett_ascolta().collidepoint(evento.pos):
                self.voce.dici(self.frase_indovinello())
            elif self.si_traduce() and self.rett_traduci().collidepoint(evento.pos):
                self.traduci()
        elif evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_SPACE:
                if self.stato == "domanda":
                    self.voce.dici(self.frase_indovinello())
            elif evento.key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                self.cancella()
            elif evento.unicode:
                self.scrivi(evento.unicode)

    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        self.fumetto_aiuto = max(0.0, self.fumetto_aiuto - secondi)
        if self.stato == "domanda":
            parla = self.voce.sta_parlando()
            self._parla_da = self._parla_da + secondi if parla else 0.0
            if not parla or self._parla_da > c.VOCE_AL_MASSIMO_S:   # la voce incantata non blocca gli aiuti
                self.tempo_domanda += secondi
            massimo = massimo_aiuti(len(self.caselle))
            if self.aiuti < massimo and self.tempo_domanda >= (self.aiuti + 1) * AIUTO_S:
                self.aiuta()
            elif not self.fantasma and self.aiuti >= massimo and self.tempo_domanda >= (massimo + 1) * AIUTO_S:
                self.mostra_soluzione()
            return
        self.attesa = self.scorri(self.attesa, secondi)
        if self.attesa <= 0:
            self.dopo()

    def dopo(self) -> None:
        """Finita la pausa: l'indovinello dopo, la torre accesa, la festa, il ritorno alla mappa."""
        if self.stato == "racconto":
            self.nuovo_indovinello()
        elif self.stato == "giusto":
            if self.fatte < self.domande:
                self.nuovo_indovinello()
                return
            self.stato = "torre"
            self.progressi.torre_accesa(self.numero)
            self.fumetto = f"La lanterna della {TITOLI.get(self.gruppo, 'torre')} si è accesa!"
            self.voce.dici(self.frasi.testo("guardiano-torre-accesa", drago=self.nome))
            self.attesa = PAUSA_TORRE_S
        elif self.stato == "torre":
            self.torre += 1
            self.fatte = 0
            if self.torre >= len(self.torri):
                self.stato = "festa"
                self.superato = True
                self.progressi.guardiano_superato(self.numero)
                self.fumetto = "Grazie! Ho ritrovato il mio fuoco!"
                self.premio.mostra(f"Hai aiutato {self.nome}!", "il castello si illumina", "stellina")
                self.voce.dici(self.frasi.testo("guardiano-festa", drago=self.nome))
                self.attesa = PAUSA_FESTA_S
            else:
                self.stato = "racconto"
                self.fumetto = self.frase_torre()
                self.voce.dici(self.fumetto)
                self.attesa = 0.3
        elif self.stato == "festa":
            self.fine = True

    def torri_accese(self) -> int:
        return len(self.torri) if self.superato else self.torre + (self.stato == "torre")

    # --- il disegno --------------------------------------------------------------------------------------
    def rett_fumetto(self) -> pygame.Rect:
        return pygame.Rect(c.z(300), c.z(140), c.z(900), c.z(170))

    def rett_ascolta(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, c.z(190), c.z(56))
        r.topright = (self.rett_fumetto().right, self.rett_fumetto().bottom + c.z(14))
        return r

    def rett_traduci(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, c.z(210), c.z(56))
        r.topright = (self.rett_ascolta().left - c.z(16), self.rett_ascolta().top)
        return r

    def rett_caselle(self) -> list[pygame.Rect]:
        n = max(1, len(self.caselle))
        spazio = c.z(14)
        larga = min(c.z(104), (c.z(920) - (n - 1) * spazio) // n)
        alta = c.z(124)
        sinistra = c.z(770) - (n * larga + (n - 1) * spazio) // 2
        return [pygame.Rect(sinistra + i * (larga + spazio), c.z(420), larga, alta) for i in range(n)]

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.sfondo(), (0, 0))
        if self.stato == "festa":
            self._arcobaleno(schermo)
        self._testata(schermo)
        self._lanterne(schermo)
        self._drago(schermo)
        self._fumetto(schermo)
        if self.stato in ("domanda", "giusto"):
            self._caselle(schermo)
        self._fuoco(schermo)
        self._pixellino(schermo)

    def sfondo(self) -> pygame.Surface:
        """Il castello e il vulcano della mappa, da vicino e più scuri."""
        chiave = (c.LARGO, c.ALTO)
        if self._sfondo is None or self._sfondo[0] != chiave:
            base = self.risorse._base(self.mondo["mappa"])
            g = c.pixel(3)
            vista = pygame.Rect(0, 0, c.LARGO // g + 1, c.ALTO // g + 1)
            cx, cy = self.mondo["castello"]
            vista.midtop = (cx, cy - c.ALTO // g + 40)
            vista.clamp_ip(base.get_rect())
            pezzo = base.subsurface(vista.clip(base.get_rect()))
            grande = pygame.transform.scale(pezzo, (pezzo.get_width() * g, pezzo.get_height() * g))
            velo = pygame.Surface(grande.get_size(), pygame.SRCALPHA)
            velo.fill((10, 10, 30, 120))
            grande.blit(velo, (0, 0))
            self._sfondo = (chiave, grande)
        return self._sfondo[1]

    def _testata(self, schermo: pygame.Surface) -> None:
        self.casa.disegna(schermo, self.risorse)
        if self.stato == "festa":
            titolo, sotto = f"Il castello di {self.nome}", "Tutte le torri accese!"
        else:
            titolo = f"La {TITOLI.get(self.gruppo, 'torre')}"
            sotto = "Torre accesa!" if self.stato == "torre" else \
                f"Indovinello {min(self.fatte + (self.stato != 'giusto'), self.domande)} di {self.domande}"
        larghezza = c.z(480)
        cartellino = pygame.Rect(c.TastoCasa.rett().right + c.z(20), c.z(20), larghezza, c.z(96))
        pygame.draw.rect(schermo, c.CREMA, cartellino, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, cartellino, width=max(2, c.z(4)), border_radius=c.z(24))
        c.scrivi(schermo, self.risorse, titolo, c.dimensione_che_entra(self.risorse, titolo, 30, larghezza - c.z(30)),
                 c.SCURO, (cartellino.centerx, cartellino.top + c.z(36)))
        c.scrivi(schermo, self.risorse, sotto, 22, c.SCURO, (cartellino.centerx, cartellino.top + c.z(72)))

    def _lanterne(self, schermo: pygame.Surface) -> None:
        """Le tre torri, in alto a destra (prima dell'orologio): le lanterne accese."""
        accese = self.torri_accese()
        for i in range(len(self.torri)):
            r = pygame.Rect(0, 0, c.z(64), c.z(84))
            r.topleft = (c.z(880) + i * c.z(92), c.z(26))
            pygame.draw.rect(schermo, (74, 72, 90), r, border_radius=c.z(12))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(4)), border_radius=c.z(12))
            accesa = i < accese
            if accesa:
                alone = pygame.Surface((c.z(80), c.z(80)), pygame.SRCALPHA)
                pygame.draw.circle(alone, (255, 209, 102, 90), (c.z(40), c.z(40)), c.z(38))
                schermo.blit(alone, alone.get_rect(center=r.center))
            fiamma = pygame.Rect(0, 0, c.z(32), c.z(42))
            fiamma.center = r.center
            pygame.draw.ellipse(schermo, c.GIALLO if accesa else (40, 40, 54), fiamma)
            pygame.draw.ellipse(schermo, c.SCURO, fiamma, max(2, c.z(3)))

    def _drago(self, schermo: pygame.Surface) -> None:
        if self.stato in ("torre", "festa"):
            posa = "fuoco"
        elif self.stato == "giusto":
            posa = "felice"
        else:
            posa = "triste" if self.torri_accese() == 0 else "normale"
        g = c.pixel(5)
        figura = self.risorse.sprite(f"{self.dati['disegno']}-{posa}", g)
        salto = c.z(8) if posa == "felice" and int(self.tempo / 0.25) % 2 else 0
        r = figura.get_rect(midbottom=(c.z(150), c.ALTO - c.z(80) - salto))
        schermo.blit(figura, r)
        if posa == "fuoco" and int(self.tempo / 0.15) % 4:
            fiamma = self.risorse.sprite("fiammata", g)
            schermo.blit(fiamma, (r.left + 29 * g, r.top + 14 * g))

    def _fumetto(self, schermo: pygame.Surface) -> None:
        r = self.rett_fumetto()
        pygame.draw.polygon(schermo, c.BIANCO, [(r.left + c.z(20), r.bottom - c.z(40)), (c.z(250), c.z(380)),
                                                 (r.left + c.z(80), r.bottom - c.z(2))])
        pygame.draw.lines(schermo, c.SCURO, False, [(r.left + c.z(20), r.bottom - c.z(30)), (c.z(250), c.z(380)),
                                                     (r.left + c.z(80), r.bottom)], max(2, c.z(4)))
        pygame.draw.rect(schermo, c.BIANCO, r, border_radius=c.z(30))
        pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(4)), border_radius=c.z(30))
        testi = [(senza_lingue(self.fumetto), c.SCURO)]
        if self.tradotto and self.stato == "domanda":                 # sotto, la domanda in italiano
            testi.append((self.indovinello.traduzione, (35, 120, 200)))
        for dimensione in (34, 30, 26, 22, 18):
            linee = [(linea, colore) for testo, colore in testi
                     for linea in righe(self.risorse, testo, dimensione, r.width - c.z(60))]
            if len(linee) <= 3 or (len(testi) > 1 and len(linee) <= 4 and dimensione <= 26):
                break
        alta = self.risorse.carattere(dimensione).get_linesize()
        primo = r.centery - alta * (len(linee) - 1) // 2
        for k, (linea, colore) in enumerate(linee):
            c.scrivi(schermo, self.risorse, linea, dimensione, colore, (r.centerx, primo + k * alta))
        if self.stato == "domanda":
            tasti = [(self.rett_ascolta(), "Ascolta")]
            if self.si_traduce():
                tasti.append((self.rett_traduci(), "In italiano"))
            for a, scritta in tasti:
                pygame.draw.rect(schermo, c.AZZURRO, a, border_radius=c.z(18))
                pygame.draw.rect(schermo, c.SCURO, a, width=max(2, c.z(3)), border_radius=c.z(18))
                c.scrivi(schermo, self.risorse, scritta, 24, c.SCURO, a.center)

    def _caselle(self, schermo: pygame.Surface) -> None:
        risposta = self.indovinello.risposta
        vuote = [i for i, x in enumerate(self.caselle) if not x]
        for i, r in enumerate(self.rett_caselle()):
            lettera = self.caselle[i]
            if self.stato == "giusto":
                fondo, colore = (198, 246, 222), (20, 120, 80)
            elif i in self.da_pixellino:
                fondo, colore = (214, 240, 255), (35, 120, 200)
            elif i in self.giuste:
                fondo, colore = (198, 246, 222), (20, 120, 80)
            else:
                fondo, colore = c.BIANCO, c.SCURO
            pygame.draw.rect(schermo, fondo, r, border_radius=c.z(16))
            prossima = self.stato == "domanda" and vuote and i == vuote[0]
            bordo = c.GIALLO if prossima and int(self.tempo * 2) % 2 == 0 else c.SCURO
            pygame.draw.rect(schermo, bordo, r, width=max(2, c.z(5 if prossima else 4)), border_radius=c.z(16))
            dimensione = min(72, int(r.width / c.SCALA * 0.75)) if c.SCALA else 72
            if lettera:
                c.scrivi(schermo, self.risorse, lettera, dimensione, colore, r.center)
            elif self.fantasma:                         # la soluzione chiara, da ricalcare
                c.scrivi(schermo, self.risorse, risposta[i], dimensione, (200, 204, 214), r.center)
            else:
                pygame.draw.line(schermo, c.SCURO, (r.left + c.z(18), r.bottom - c.z(22)),
                                 (r.right - c.z(18), r.bottom - c.z(22)), max(2, c.z(5)))

    def _fuoco(self, schermo: pygame.Surface) -> None:
        """Il fuoco del drago: cresce a ogni risposta giusta della torre."""
        r = pygame.Rect(0, 0, c.z(560), c.z(40))
        r.midbottom = (c.z(770), c.ALTO - c.z(40))
        pygame.draw.rect(schermo, (40, 40, 54), r, border_radius=c.z(20))
        parte = 1.0 if self.stato in ("torre", "festa") else self.fatte / max(1, self.domande)
        if parte > 0:
            pieno = r.inflate(-c.z(8), -c.z(8))
            pieno.width = max(pieno.height, int(pieno.width * parte))
            pygame.draw.rect(schermo, (255, 166, 43), pieno, border_radius=c.z(16))
        pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(4)), border_radius=c.z(20))
        c.scrivi(schermo, self.risorse, f"Il fuoco di {self.nome}", 20, c.BIANCO, r.center, bordo=c.SCURO)

    def _pixellino(self, schermo: pygame.Surface) -> None:
        posa = "braccia-su" if self.stato in ("giusto", "festa") else "normale"
        figura = self.risorse.sprite(f"pixellino-{posa}", c.pixel(3))
        r = figura.get_rect(bottomright=(c.LARGO - c.z(30), c.ALTO - c.z(30)))
        schermo.blit(figura, r)
        if self.fumetto_aiuto > 0:
            nuvola = pygame.Rect(0, 0, c.z(300), c.z(64))
            nuvola.bottomright = (r.left - c.z(6), r.top + c.z(6))
            pygame.draw.rect(schermo, c.BIANCO, nuvola, border_radius=c.z(20))
            pygame.draw.rect(schermo, c.SCURO, nuvola, width=max(2, c.z(3)), border_radius=c.z(20))
            c.scrivi(schermo, self.risorse, "Ti aiuto io!", 22, c.SCURO, nuvola.center)

    def _arcobaleno(self, schermo: pygame.Surface) -> None:
        """La festa: l'arcobaleno sopra il castello."""
        centro = (c.LARGO // 2 + c.z(120), c.z(700))
        banda = c.z(26)
        for k, colore in enumerate(ARCOBALENO):
            pygame.draw.circle(schermo, colore, centro, c.z(600) - k * banda, banda + 1,
                               draw_top_left=True, draw_top_right=True)
