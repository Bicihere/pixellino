"""I suoni difficili: Pixellino legge una frase; una parola ha un buco e la bambina sceglie come si scrive (GN o
NI? palla o pala?). Serve all'ortografia di seconda: le doppie, GN, GLI, SC, CHI e CHE, QU e CU
(progetto-giochi.md, gradino 2 di italiano). La frase è scritta: si legge e si ascolta.

La curva (12 livelli): 1-2 le doppie, 3-4 GN e NI, 5-6 GLI e LI, 7-8 SC e SCI, 9-10 CH e C, GH e G, 11 QU,
CU e CQU, 12 tutto insieme. Nei primi livelli di ogni coppia c'è solo il suono difficile, nel secondo anche
quello che gli somiglia.

Non si perde mai: se si sbaglia, Pixellino spiega la regola, mostra la parola giusta e quella parola torna più
avanti. Con tutte le stelline si apre la **sfida**: il dettato, Pixellino legge la frase e la parola si scrive
tutta con la tastiera; un errore costa un cuore; si contano le parole giuste di fila.
"""

from __future__ import annotations

import random
from typing import NamedTuple

import pygame

import comune as c


class Parola(NamedTuple):
    frase: str             # la frase che legge Pixellino
    prima: str             # la parola: prima + giusta + dopo (per le doppie, la parola intera è "giusta")
    dopo: str
    giusta: str
    sbagliata: str
    regola: str            # la spiegazione, se si sbaglia: suoni-regola-...

    @property
    def parola(self) -> str:
        return self.prima + self.giusta + self.dopo


def parole(regola: str, sbagliata: str, giusta: str, *voci: tuple[str, str, str]) -> list[Parola]:
    """Le parole con il buco: (frase, prima del buco, dopo il buco)."""
    return [Parola(frase, prima, dopo, giusta, sbagliata, regola) for frase, prima, dopo in voci]


def doppie(*voci: tuple[str, str, str]) -> list[Parola]:
    """Le doppie: si sceglie la parola intera (frase, giusta, sbagliata)."""
    return [Parola(frase, "", "", giusta, sbagliata, "doppia" if len(giusta) > len(sbagliata) else "semplice")
            for frase, giusta, sbagliata in voci]


DOPPIE_VERE = doppie(
    ("Gioco con la palla.", "palla", "pala"), ("Il contadino scava con la pala.", "pala", "palla"),
    ("Il nonno legge il giornale.", "nonno", "nono"), ("Ho tanta sete.", "sete", "sette"),
    ("I giorni della settimana sono sette.", "sette", "sete"), ("La rosa è un fiore.", "rosa", "rossa"),
    ("La fragola è rossa.", "rossa", "rosa"), ("Scrivo con la penna.", "penna", "pena"),
    ("Il pollo è nel pollaio.", "pollo", "polo"), ("Il carro è tirato dai cavalli.", "carro", "caro"),
    ("Ciao, caro amico!", "caro", "carro"), ("Metto la tuta da ginnastica.", "tuta", "tutta"),
    ("Ho mangiato tutta la torta.", "tutta", "tuta"))
"""Livello 1: le due parole esistono tutte e due, la frase dice quale."""
DOPPIE = doppie(
    ("Il gatto dorme sul divano.", "gatto", "gato"), ("La mamma mi abbraccia.", "mamma", "mama"),
    ("Vado a letto presto.", "letto", "leto"), ("Bevo il latte nella tazza.", "tazza", "taza"),
    ("Vado a scuola in bicicletta.", "bicicletta", "bicicleta"), ("La gallina fa le uova.", "gallina", "galina"),
    ("Il topo mangia il formaggio.", "formaggio", "formagio"), ("La mucca mangia l'erba.", "mucca", "muca"),
    ("Mi piace la pizza.", "pizza", "piza"), ("La farfalla vola sui fiori.", "farfalla", "farfala"),
    ("Sotto l'ombrello non mi bagno.", "ombrello", "ombrelo"), ("Il cappello è sulla testa.", "cappello", "capelo"))
GN = parole("gn", "ni", "gn",
            ("Il ragno fa la tela.", "ra", "o"), ("Faccio il bagno nella vasca.", "ba", "o"),
            ("Stanotte ho fatto un bel sogno.", "so", "o"), ("La maestra scrive sulla lavagna.", "lava", "a"),
            ("In montagna c'è la neve.", "monta", "a"), ("Il cigno nuota nel lago.", "ci", "o"),
            ("Lo gnomo vive nel bosco.", "", "omo"), ("Il bambino disegna una casa.", "dise", "a"),
            ("La castagna cade dall'albero.", "casta", "a"))
NI = parole("ni", "gn", "ni",
            ("Il geranio è sul balcone.", "gera", "o"), ("Non c'è niente nella scatola.", "", "ente"),
            ("Daniele gioca a calcio.", "Da", "ele"), ("Antonio è mio cugino.", "Anto", "o"),
            ("Sonia è la mia amica.", "So", "a"))
GLI = parole("gli", "li", "gli",
             ("La foglia cade dall'albero.", "fo", "a"), ("Il coniglio mangia la carota.", "coni", "o"),
             ("La mia famiglia è grande.", "fami", "a"), ("Metto la maglia rossa.", "ma", "a"),
             ("La bottiglia è piena d'acqua.", "botti", "a"), ("La sveglia suona alle sette.", "sve", "a"),
             ("Al mare trovo una conchiglia.", "conchi", "a"), ("Il cavallo mangia la paglia.", "pa", "a"))
LI = parole("li", "gli", "li",
            ("Metto l'olio sull'insalata.", "o", "o"), ("Abito in Italia.", "Ita", "a"),
            ("Giulia è la mia compagna.", "Giu", "a"), ("Emilia ha un cane.", "Emi", "a"),
            ("Il petrolio è nero.", "petro", "o"))
SC = parole("sc", "sci", "sc",
            ("Il pesce nuota nel mare.", "pe", "e"), ("Al parco c'è lo scivolo.", "", "ivolo"),
            ("La scimmia mangia la banana.", "", "immia"), ("Vado in piscina a nuotare.", "pi", "ina"),
            ("Il bambino scende le scale.", "", "ende"), ("Voglio uscire a giocare.", "u", "ire"))
SCI = parole("sci", "sc", "sci",
             ("Metto la sciarpa quando fa freddo.", "", "arpa"), ("Mangio il panino con il prosciutto.", "pro", "utto"),
             ("Mi asciugo con l'asciugamano.", "a", "ugamano"), ("Non lasciare la porta aperta.", "la", "are"),
             ("Il ghiaccio si scioglie al sole.", "", "oglie"), ("Lo sciatore scende veloce.", "", "atore"))
CH = parole("ch", "c", "ch",
            ("La chiave apre la porta.", "", "iave"), ("Mangio con la forchetta.", "for", "etta"),
            ("La chiesa ha il campanile.", "", "iesa"), ("Le mucche mangiano l'erba.", "muc", "e"),
            ("I fichi sono dolci.", "fi", "i"))
C = parole("c", "ch", "c",
           ("Il cielo è azzurro.", "", "ielo"), ("La cena è pronta.", "", "ena"),
           ("Il pulcino è giallo.", "pul", "ino"))
GH = parole("gh", "g", "gh",
            ("Raccolgo i funghi nel bosco.", "fun", "i"), ("I laghi sono pieni di pesci.", "la", "i"),
            ("Il ghepardo corre veloce.", "", "epardo"), ("Le streghe volano sulla scopa.", "stre", "e"),
            ("Il ghiaccio è freddo.", "", "iaccio"))
G = parole("g", "gh", "g",
           ("Mangio un gelato.", "", "elato"), ("La giraffa ha il collo lungo.", "", "iraffa"),
           ("Il gioco è divertente.", "", "ioco"))
QU = parole("qu", "cu", "qu",
            ("Appendo un quadro.", "", "adro"), ("Ho un quaderno nuovo.", "", "aderno"),
            ("Ho quattro matite.", "", "attro"))
CU = parole("cu", "qu", "cu",
            ("Il cuore batte forte.", "", "ore"), ("Vado a scuola.", "s", "ola"), ("Il cuoco prepara la pasta.", "", "oco"))
CQU = parole("cqu", "qu", "cqu",
             ("Bevo un bicchiere d'acqua.", "a", "a"), ("Il pesce vive nell'acquario.", "a", "ario"))

CON_IL_BUCO = GN + NI + GLI + LI + SC + SCI + CH + C + GH + G + QU + CU + CQU
LIVELLI = [DOPPIE_VERE, DOPPIE, GN, GN + NI, GLI, GLI + LI, SC, SC + SCI, CH + C, GH + G, QU + CU + CQU,
           CON_IL_BUCO + DOPPIE]
"""Le parole di ogni livello (contato da 0); dopo il 12 resta come il 12."""
FRASI_DEL_LIVELLO = {2: "suoni-gn-nuovo", 4: "suoni-gli-nuovo", 6: "suoni-sc-nuovo", 8: "suoni-ch-nuovo",
                     10: "suoni-qu-nuovo"}
GIUSTE_PER_LIVELLO = 6
GIUSTO_S = 1.6
SBAGLIATO_S = 3.2
LIVELLO_SFIDA = 11
DETTATO = [p for p in CON_IL_BUCO + DOPPIE if p.parola.islower()]
"""Le parole della sfida (il dettato): tutte, tranne i nomi di persona e di luogo."""


def livello(numero: int) -> list[Parola]:
    return LIVELLI[min(max(numero, 0), len(LIVELLI) - 1)]


class Suoni(c.Scena):
    GIOCO = "suoni"    # la targhetta del livello apre la scelta del livello

    def __init__(self, *argomenti, caso: random.Random | None = None, sfida: bool = False,
                 livello: int | None = None):
        super().__init__(*argomenti)
        self.caso = caso or random.Random()
        self.sfida = c.Sfida(self, "suoni") if sfida else None
        self.livello = LIVELLO_SFIDA if self.sfida else (livello or self.progressi.da_dove_ripartire("suoni")) - 1
        self.tempo = 0.0
        if self.sfida:
            intro = [self.frasi.testo("sfida-inizio"), self.frasi.testo("suoni-sfida")]
        else:
            intro = [self.frasi.testo("suoni-inizio")]
            if FRASI_DEL_LIVELLO.get(self.livello):
                intro.append(self.frasi.testo(FRASI_DEL_LIVELLO[self.livello]))
        self.nuovo_livello(intro)

    # --- le parole -----------------------------------------------------------------------------------
    def nuovo_livello(self, prima: list[str]) -> None:
        self.giuste = 0
        if not hasattr(self, "fatica"):
            self.fatica = c.Fatica(3)
        self.piu_facile = False         # dopo la spiegazione si torna al livello prima
        mazzo = list(DETTATO if self.sfida else livello(self.livello))
        self.caso.shuffle(mazzo)
        self.mazzo = mazzo
        self.nuova_parola(prima)

    def nuova_parola(self, prima: list[str] | None = None) -> None:
        if not self.mazzo:                         # finite (sfida, o tante sbagliate): si rimescola
            self.mazzo = list(DETTATO if self.sfida else livello(self.livello))
            self.caso.shuffle(self.mazzo)
        self.parola = self.mazzo.pop(0)
        scelte = [self.parola.giusta, self.parola.sbagliata]
        self.caso.shuffle(scelte)
        self.scelte = scelte
        self.stato = "scegli"                      # scegli, giusto, sbagliato
        self.attesa = 0.0
        self.scelta = ""                           # quella scelta (o la parola scritta, nella sfida)
        self.scritta = ""
        self.voce.dici(" ".join([*(prima or []), self.parola.frase]))

    def rett_scelte(self) -> list[pygame.Rect]:
        # larghi abbastanza per "formaggio" (prima erano 330 e la parola usciva: genitore, 28 dicembre)
        larghezza, altezza, spazio = c.z(420), c.z(150), c.z(60)
        sinistra = c.LARGO // 2 - larghezza - spazio // 2
        return [pygame.Rect(sinistra + i * (larghezza + spazio), c.z(470), larghezza, altezza) for i in range(2)]

    def scegli(self, scelta: str) -> None:
        self.scelta = scelta
        if scelta.lower() == (self.parola.parola if self.sfida else self.parola.giusta).lower():
            self.stato, self.attesa = "giusto", GIUSTO_S
            parti = [self.frasi.testo("brava"), self.frasi.testo("suoni-giusto", parola=self.parola.parola)]
            if self.sfida:
                parti.append(self.sfida.punto())
            else:
                self.giuste += 1
                self.fatica.conta(False)
                if self.giuste >= GIUSTE_PER_LIVELLO:
                    parti.append(self.premia("suoni", self.progressi.livello_completato("suoni", self.livello + 1)))
            self.voce.dici(" ".join(p for p in parti if p))
            return
        self.stato, self.attesa = "sbagliato", SBAGLIATO_S
        testo = self.frasi.testo(f"suoni-regola-{self.parola.regola}", parola=self.parola.parola)
        if self.sfida:
            if self.sfida.perdi():
                testo += " " + self.sfida.frase_persa()
                self.sfida.ricomincia()
            else:
                testo += " " + self.frasi.testo("sfida-cuore")
        else:                                       # la parola torna più avanti
            self.mazzo.insert(min(len(self.mazzo), 2), self.parola)
            self.piu_facile = self.fatica.prova(True) and self.livello > 0
        self.voce.dici(testo)

    def dopo(self) -> None:
        if self.piu_facile:                        # tre parole sbagliate di fila: il livello prima
            self.livello -= 1
            self.nuovo_livello([self.frasi.testo("piu-facile")])
        elif not self.sfida and self.giuste >= GIUSTE_PER_LIVELLO:
            self.livello += 1
            self.nuovo_livello([self.frasi.testo(FRASI_DEL_LIVELLO.get(self.livello, "suoni-livello-nuovo"))])
        else:
            self.nuova_parola()

    # --- eventi e tempo --------------------------------------------------------------------------------
    def guida_da_ripetere(self) -> str | None:
        """La barra spaziatrice: Pixellino rilegge la frase con il buco."""
        return self.parola.frase if getattr(self, "parola", None) else super().guida_da_ripetere()

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if self.fine or self.stato != "scegli":
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.rett_ripeti().collidepoint(evento.pos):
                self.voce.dici(self.parola.frase)
            elif self.sfida and self.rett_ok().collidepoint(evento.pos) and self.scritta:
                self.scegli(self.scritta)
            elif not self.sfida:
                for scelta, r in zip(self.scelte, self.rett_scelte()):
                    if r.collidepoint(evento.pos):
                        self.scegli(scelta)
        elif evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_SPACE:
                self.voce.dici(self.parola.frase)
            elif not self.sfida:
                return
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.scritta:
                self.scegli(self.scritta)
            elif evento.key == pygame.K_BACKSPACE:
                self.scritta = self.scritta[:-1]
            elif evento.unicode and (evento.unicode.isalpha() or evento.unicode == "'") and len(self.scritta) < 16:
                self.scritta += evento.unicode.lower()

    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        if self.stato != "scegli":
            self.attesa = self.scorri(self.attesa, secondi)
            if self.attesa <= 0:
                self.dopo()

    # --- il disegno ----------------------------------------------------------------------------------
    def rett_ripeti(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, c.z(200), c.z(64))
        r.midtop = (c.LARGO // 2, c.z(370))
        return r

    def rett_ok(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, c.z(140), c.z(100))
        r.midleft = (c.LARGO // 2 + c.z(200), c.z(545))
        return r

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.risorse.sfondo("sfondo-semplice"), (0, 0))
        self._frase(schermo)
        r = self.rett_ripeti()
        pygame.draw.rect(schermo, c.AZZURRO, r, border_radius=c.z(20))
        pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(3)), border_radius=c.z(20))
        c.scrivi(schermo, self.risorse, "Ascolta", 26, c.SCURO, r.center)
        if self.sfida:
            self._dettato(schermo)
        else:
            self._scelte(schermo)
        posa = ("salto" if int(self.tempo / 0.3) % 2 else "braccia-su") if self.stato == "giusto" else \
            "piegato" if self.stato == "sbagliato" else "normale"
        figura = self.risorse.sprite(f"pixellino-{posa}", c.pixel(4))
        schermo.blit(figura, figura.get_rect(midbottom=(c.z(130), c.ALTO - c.z(30))))
        self._testata(schermo)

    def _frase(self, schermo: pygame.Surface) -> None:
        """La frase, con la parola difficile: con il buco, poi riempita (verde se giusta)."""
        cartellino = pygame.Rect(c.z(110), c.z(150), c.LARGO - c.z(220), c.z(190))
        pygame.draw.rect(schermo, c.BIANCO, cartellino, border_radius=c.z(28))
        pygame.draw.rect(schermo, c.SCURO, cartellino, width=max(2, c.z(4)), border_radius=c.z(28))
        p = self.parola
        inizio = p.frase.index(p.parola)
        prima, dopo = p.frase[:inizio], p.frase[inizio + len(p.parola):]
        if self.stato == "scegli":
            buco = "_" * max(len(p.parola), 5) if self.sfida else p.prima + "__" * max(2, len(p.giusta)) + p.dopo
            if self.sfida and self.scritta:
                buco = self.scritta
            colore = (70, 110, 210)
        else:
            buco, colore = p.parola, (20, 150, 90)
        pezzi = [(prima, c.SCURO), (buco, colore), (dopo, c.SCURO)]
        dimensione = c.dimensione_che_entra(self.risorse, "".join(t for t, _ in pezzi), 44,
                                            cartellino.width - 2 * c.z(30))
        carattere = self.risorse.carattere(dimensione)
        larghezza = sum(carattere.size(t)[0] for t, _ in pezzi)
        x = cartellino.centerx - larghezza // 2
        y = cartellino.centery
        for k, (testo, col) in enumerate(pezzi):
            if not testo:
                continue
            superficie = carattere.render(testo, True, col)
            schermo.blit(superficie, superficie.get_rect(midleft=(x, y)))
            if k == 1:                              # la parola difficile è sottolineata
                pygame.draw.line(schermo, col, (x, y + c.z(30)), (x + superficie.get_width(), y + c.z(30)),
                                 max(2, c.z(4)))
            x += superficie.get_width()

    def _scelte(self, schermo: pygame.Surface) -> None:
        for scelta, r in zip(self.scelte, self.rett_scelte()):
            colore = c.GIALLO
            if self.stato != "scegli" and scelta == self.parola.giusta:
                colore = c.VERDE
            elif self.stato == "sbagliato" and scelta == self.scelta:
                colore = (255, 170, 170)
            pygame.draw.rect(schermo, colore, r, border_radius=c.z(30))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(5)), border_radius=c.z(30))
            testo = scelta.upper() if self.parola.prima or self.parola.dopo else scelta
            c.scrivi_dentro(schermo, self.risorse, testo, 64, c.SCURO, r, margine=c.z(24))
            if self.stato == "sbagliato" and scelta == self.scelta:
                pygame.draw.line(schermo, (200, 40, 70), (r.left + c.z(40), r.centery), (r.right - c.z(40), r.centery),
                                 max(3, c.z(8)))

    def _dettato(self, schermo: pygame.Surface) -> None:
        r = pygame.Rect(0, 0, c.z(460), c.z(100))
        r.midright = (c.LARGO // 2 + c.z(170), c.z(545))
        pygame.draw.rect(schermo, c.BIANCO, r, border_radius=c.z(20))
        pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(4)), border_radius=c.z(20))
        cursore = "|" if int(self.tempo * 2) % 2 == 0 and self.stato == "scegli" else ""
        # la dimensione si calcola sempre con il cursore, così non cambia mentre lampeggia
        dimensione = c.dimensione_che_entra(self.risorse, self.scritta + "|", 48, r.width - 2 * c.z(20))
        c.scrivi(schermo, self.risorse, self.scritta + cursore, dimensione, c.SCURO, r.center)
        ok = self.rett_ok()
        pygame.draw.rect(schermo, c.VERDE, ok, border_radius=c.z(20))
        pygame.draw.rect(schermo, c.SCURO, ok, width=max(2, c.z(4)), border_radius=c.z(20))
        c.scrivi(schermo, self.risorse, "OK", 40, c.SCURO, ok.center)
        c.scrivi(schermo, self.risorse, "scrivi la parola e premi Invio", 20, c.SCURO, (c.LARGO // 2, r.top - c.z(20)))

    def _testata(self, schermo: pygame.Surface) -> None:
        self.casa.disegna(schermo, self.risorse)
        if self.sfida:
            self.sfida.disegna(schermo, self.risorse, (c.z(150), c.z(24)))
        else:
            c.scrivi(schermo, self.risorse, "I suoni difficili", 48, c.SCURO, (c.LARGO // 2, c.z(68)), bordo=c.BIANCO)
            stellina = self.risorse.sprite("stellina", c.pixel(3))
            for i in range(self.giuste):
                schermo.blit(stellina, stellina.get_rect(center=(c.LARGO // 2 + (i - (GIUSTE_PER_LIVELLO - 1) / 2)
                                                                 * c.z(40), c.z(122))))
        self.targhetta(schermo, "Sfida" if self.sfida else f"Livello {self.livello + 1}")
