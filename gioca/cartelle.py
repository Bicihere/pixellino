"""Le cartelle di Pixellino: come si usano i file e le cartelle del computer (idea del genitore, 27 dicembre
2026: sviluppi-futuri.md). È il passo dopo i giochi del mouse: lì si impara il gesto (trascinare
nell'Arcobaleno, doppio clic nei Regali), qui a che cosa serve. Tutto è finto e sicuro: i file e le cartelle
sono disegnati dal gioco, non sono quelli veri del computer.

La curva (prima parte, 6 livelli):

- livelli 1-2, **le scatole**: nella cameretta di Pixellino ci sono cose sparse (disegni, foto, canzoni,
  lettere) e le scatole con il cartellino; si trascina ogni cosa nella sua scatola;
- livelli 3-4, **le cartelle**: le scatole diventano cartelle gialle in una finestra, come nel computer.
  Pixellino cerca una cosa: si apre la cartella giusta con il doppio clic, si apre la cosa con il doppio clic,
  e con la freccia **Indietro** si torna dove si era;
- livello 5, **le cartelle dentro le cartelle**: Animali, e dentro Gatti, Cani e Pesci. In alto il **percorso**
  dice dove si è; toccando un nome ci si torna;
- livello 6, **mettere in ordine**: dentro la cartella Animali le foto sono sparse; si trascinano nelle
  cartelle dentro (i gatti in Gatti...).

Non si perde mai: una cosa messa nel posto sbagliato torna fuori con un indizio, e dopo tre sbagli quello da
toccare salta. Le stelline vanno al talento Mani svelte. Con tutte le stelline si apre la **sfida**: cercare
nelle cartelle dentro le cartelle, e aprire la cosa sbagliata costa un cuore.

Da fare (sviluppi-futuri.md, livelli 7-13): la cartella nuova e il nome, Rinomina, copia e incolla, taglia e
incolla, gli stessi con la tastiera, prendere più file insieme, il cestino.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import NamedTuple

import pygame

import comune as c
from regali import GIOCATTOLI

TIPI = {
    # tipo: (disegno dell'icona, con l'articolo, nome della scatola, "va nella scatola ...")
    "disegno": ("foglio", "il disegno", "Disegni", "dei disegni"),
    "foto": ("foto", "la foto", "Foto", "delle foto"),
    "musica": ("nota", "la canzone", "Musica", "della musica"),
    "lettera": ("busta", "la lettera", "Lettere", "delle lettere"),
}
ANIMALI = {"gatto": ("il gatto", "Gatti"), "cane": ("il cane", "Cani"), "pesce": ("il pesce", "Pesci")}
CANZONI = {"girotondo": "il girotondo", "ninna nanna": "la ninna nanna", "tamburo": "il tamburo",
           "trenino": "il trenino", "pioggia": "la pioggia", "farfalla": "la farfalla"}
LETTERE = {"nonna": "la nonna", "nonno": "il nonno", "zia": "la zia", "maestra": "la maestra", "amica": "l'amica",
           "papà": "il papà"}
"""Le canzoni e le lettere (si mettono nelle scatole, non si cercano): il titolo, con l'articolo."""
RADICE = "Pixellino"
"""La cartella da cui si parte nella finestra: come la cartella di casa sul computer, con il nome di chi la usa."""

SFONDO = (255, 240, 214)
MURO = (205, 230, 245)
SELEZIONE = (189, 224, 254)

DOPPIO_S = 0.6             # quanto possono stare lontani i due clic del doppio clic
MUOVERSI = 12              # i due clic del doppio clic così vicini; oltre, tenendo premuto, si trascina
UN_CLIC_S = 8.0            # "ne servono due!" non più spesso di così
ANTEPRIMA_S = 1.6          # la cosa aperta, grande in mezzo alla finestra
GIRO_FATTO_S = 2.0         # la festa prima del giro dopo
SALTA_S = 0.5              # la scatola o la cartella che salta quando ci si mette una cosa
SBAGLI_PER_AIUTO = 3
LIVELLO_SFIDA = 4


class Livello(NamedTuple):
    modo: str              # "scatole" (cameretta), "trova" (finestra: cercare e aprire), "riordina"
    tipi: int              # scatole: quante scatole; trova: quante cartelle in cima; riordina: quante dentro
    cose: int              # scatole e riordina: quante cose da mettere a posto
    dentro: bool           # le cartelle dentro le cartelle
    giri: int              # quanti giri per finire il livello


LIVELLI = [
    Livello("scatole", 2, 3, False, 2),       # due scatole, poche cose
    Livello("scatole", 3, 5, False, 2),
    Livello("trova", 2, 0, False, 3),         # la finestra: doppio clic e Indietro
    Livello("trova", 3, 0, False, 3),
    Livello("trova", 3, 0, True, 3),          # le cartelle dentro le cartelle, il percorso
    Livello("riordina", 3, 5, True, 2),       # mettere in ordine dentro una cartella
]
"""I livelli (contati da 0); dopo il 6 resta come il 6."""
FRASI_DEL_LIVELLO = {2: "cartelle-finestra-nuovo", 4: "cartelle-dentro-nuovo", 5: "cartelle-riordina-nuovo"}
"""Quello che spiega Pixellino all'inizio di un livello con una cosa nuova (contato da 0)."""


def livello(numero: int) -> Livello:
    return LIVELLI[min(max(numero, 0), len(LIVELLI) - 1)]


def con_di(con_articolo: str) -> str:
    """'la palla' -> 'della palla', 'il gatto' -> 'del gatto', "l'orsetto" -> "dell'orsetto"."""
    for articolo, preposizione in (("il ", "del "), ("lo ", "dello "), ("la ", "della "), ("l'", "dell'"),
                                   ("i ", "dei "), ("le ", "delle ")):
        if con_articolo.startswith(articolo):
            return preposizione + con_articolo[len(articolo):]
    return "di " + con_articolo


# --- i file e le cartelle, finti ---------------------------------------------------------------------
@dataclass(eq=False)
class Cosa:
    """Un file: un disegno, una foto, una canzone o una lettera."""
    tipo: str
    soggetto: str                  # che cosa c'è disegnato o fotografato ("palla", "gatto"), o il titolo
    nome: str = ""                 # il nome scritto sotto l'icona
    madre: "Cartella | None" = None
    rett: pygame.Rect | None = None    # nella cameretta: dove sta (e casa, dove torna se va nella scatola sbagliata)
    casa: pygame.Rect | None = None

    def chi(self) -> str:
        """Come la chiama Pixellino: 'il disegno della palla', 'la foto del gatto', 'la canzone'."""
        if self.tipo in ("disegno", "foto"):
            soggetto = ANIMALI[self.soggetto][0] if self.soggetto in ANIMALI else GIOCATTOLI[self.soggetto][0]
            return f"{TIPI[self.tipo][1]} {con_di(soggetto)}"
        if self.tipo == "lettera":
            return f"la lettera per {LETTERE[self.soggetto]}"
        return f"la canzone {con_di(CANZONI[self.soggetto])}"

    def uguale(self, altra: "Cosa") -> bool:
        """La stessa cosa per chi la cerca: lo stesso tipo e lo stesso soggetto (due foto di gatti vanno bene)."""
        return (self.tipo, self.soggetto) == (altra.tipo, altra.soggetto)


@dataclass(eq=False)
class Cartella:
    nome: str
    accetta: str | None = None     # che cosa ci va, per mettere in ordine: un tipo ("disegno") o un soggetto
    dentro: list = field(default_factory=list)
    madre: "Cartella | None" = None
    rett: pygame.Rect | None = None    # nella cameretta: dove sta la scatola
    salta: float = 0.0

    def metti(self, *cose) -> "Cartella":
        for cosa in cose:
            if cosa.madre is not None:
                cosa.madre.dentro.remove(cosa)
            cosa.madre = self
            self.dentro.append(cosa)
        return self

    def tutte(self):
        """Tutti i file qui e nelle cartelle dentro."""
        for elemento in self.dentro:
            if isinstance(elemento, Cartella):
                yield from elemento.tutte()
            else:
                yield elemento

    def percorso(self) -> list["Cartella"]:
        """Dalla cartella di partenza fino a questa."""
        return (self.madre.percorso() if self.madre else []) + [self]


def va_in(cosa: Cosa, cartella: Cartella) -> bool:
    return cartella.accetta in (cosa.tipo, cosa.soggetto)


def con_i_nomi(cose: list[Cosa]) -> list[Cosa]:
    """I nomi sotto le icone: il soggetto, e se ce n'è già uno uguale 'gatto 2', come fa il computer."""
    visti: dict[str, int] = {}
    for cosa in cose:
        visti[cosa.soggetto] = visti.get(cosa.soggetto, 0) + 1
        cosa.nome = cosa.soggetto if visti[cosa.soggetto] == 1 else f"{cosa.soggetto} {visti[cosa.soggetto]}"
    return cose


def cose_sparse(tipi: list[str], quante: int, caso: random.Random) -> list[Cosa]:
    """Le cose da mettere nelle scatole: almeno una per tipo, tutte diverse."""
    giocattoli = list(GIOCATTOLI)
    caso.shuffle(giocattoli)
    scelti = tipi + [caso.choice(tipi) for _ in range(quante - len(tipi))]
    cose = []
    for tipo in scelti:
        if tipo == "disegno":
            cose.append(Cosa(tipo, giocattoli.pop()))
        elif tipo == "foto":
            cose.append(Cosa(tipo, caso.choice(list(ANIMALI))))
        else:
            cose.append(Cosa(tipo, caso.choice(list(CANZONI if tipo == "musica" else LETTERE))))
    caso.shuffle(cose)
    return cose


def albero_trova(d: Livello, caso: random.Random) -> Cartella:
    """Le cartelle in cui cercare: Disegni e Foto (poi Lettere); con le cartelle dentro, Animali con Gatti, Cani
    e Pesci. Qualche file anche fuori dalle cartelle, come sempre sul computer."""
    giocattoli = list(GIOCATTOLI)
    caso.shuffle(giocattoli)
    radice = Cartella(RADICE)
    disegni = Cartella("Disegni", "disegno").metti(*con_i_nomi([Cosa("disegno", g) for g in giocattoli[:3]]))
    if d.dentro:
        animali = Cartella("Animali")
        for animale, (_chi, nome) in ANIMALI.items():
            quante = 1 if animale == "pesce" else 2
            animali.metti(Cartella(nome, animale).metti(*con_i_nomi([Cosa("foto", animale) for _ in range(quante)])))
        musica = Cartella("Musica", "musica").metti(
            *con_i_nomi([Cosa("musica", t) for t in caso.sample(list(CANZONI), 3)]))
        radice.metti(animali, disegni, musica)
    else:
        foto = Cartella("Foto", "foto").metti(*con_i_nomi([Cosa("foto", a) for a in ANIMALI]))
        radice.metti(disegni, foto)
        if d.tipi >= 3:
            radice.metti(Cartella("Lettere", "lettera").metti(
                *con_i_nomi([Cosa("lettera", n) for n in caso.sample(list(LETTERE), 3)])))
    if d.tipi >= 3:
        radice.metti(*con_i_nomi([Cosa("musica", caso.choice(list(CANZONI)))]))
    return radice


def albero_riordina(d: Livello, caso: random.Random) -> tuple[Cartella, Cartella]:
    """Le cartelle da mettere in ordine: dentro Animali le cartelle Gatti, Cani (e Pesci) e le foto sparse.
    Restituisce la cartella di partenza e quella da mettere in ordine."""
    animali = list(ANIMALI)[:d.tipi]
    radice = Cartella(RADICE)
    da_ordinare = Cartella("Animali")
    for animale in animali:
        da_ordinare.metti(Cartella(ANIMALI[animale][1], animale))
    scelti = animali + [caso.choice(animali) for _ in range(d.cose - len(animali))]
    caso.shuffle(scelti)
    da_ordinare.metti(*con_i_nomi([Cosa("foto", a) for a in scelti]))
    giocattoli = caso.sample(list(GIOCATTOLI), 3)
    radice.metti(da_ordinare, Cartella("Disegni", "disegno").metti(*con_i_nomi([Cosa("disegno", g) for g in giocattoli])))
    return radice, da_ordinare


def da_cercare(radice: Cartella, prima: Cosa | None, caso: random.Random) -> Cosa:
    """Una cosa da cercare (un disegno o una foto: si riconoscono dalla figura), diversa da quella di prima.
    Con le cartelle dentro le cartelle, più spesso una foto di Animali (è più in fondo)."""
    possibili = [cosa for cosa in radice.tutte() if cosa.tipo in ("disegno", "foto")
                 and not (prima and cosa.uguale(prima))]
    foto = [cosa for cosa in possibili if cosa.tipo == "foto" and cosa.madre.madre is not radice]
    if foto and caso.random() < 0.6:
        return caso.choice(foto)
    return caso.choice(possibili)


# --- le misure ---------------------------------------------------------------------------------------
def campo_stanza() -> pygame.Rect:
    """Nella cameretta, dove stanno sparse le cose (sopra le scatole, a destra di Pixellino)."""
    return pygame.Rect(c.z(240), c.z(160), c.LARGO - c.z(280), c.z(330))


def finestra() -> pygame.Rect:
    """La finestra con le cartelle (a destra di Pixellino, sotto la testata)."""
    return pygame.Rect(c.z(230), c.z(136), c.LARGO - c.z(230) - c.z(28), c.ALTO - c.z(136) - c.z(22))


TITOLO, BARRA = 46, 70


def rett_indietro() -> pygame.Rect:
    f = finestra()
    return pygame.Rect(f.left + c.z(14), f.top + c.z(TITOLO) + c.z(11), c.z(170), c.z(BARRA - 22))


def rett_percorso() -> pygame.Rect:
    f, indietro = finestra(), rett_indietro()
    return pygame.Rect(indietro.right + c.z(14), indietro.top, f.right - c.z(14) - indietro.right - c.z(14),
                       indietro.height)


def contenuto() -> pygame.Rect:
    f = finestra()
    alto = f.top + c.z(TITOLO + BARRA)
    return pygame.Rect(f.left + c.z(4), alto, f.width - c.z(8), f.bottom - c.z(4) - alto)


CELLA = 156


def posti_icone(quanti: int) -> list[pygame.Rect]:
    """Le celle delle icone nella finestra, in righe da sinistra, come sul computer."""
    area = contenuto().inflate(-c.z(24), -c.z(20))
    cella = c.z(CELLA)
    colonne = max(1, area.width // cella)
    return [pygame.Rect(area.left + (i % colonne) * cella, area.top + (i // colonne) * cella, cella, cella)
            for i in range(quanti)]


class Cartelle(c.Scena):
    GIOCO = "cartelle"   # la targhetta del livello apre la scelta del livello

    def __init__(self, *argomenti, caso: random.Random | None = None, sfida: bool = False,
                 livello: int | None = None):
        super().__init__(*argomenti)
        self.caso = caso or random.Random()
        self.sfida = c.Sfida(self, "cartelle") if sfida else None
        self.livello = LIVELLO_SFIDA if self.sfida else (livello or self.progressi.da_dove_ripartire("cartelle")) - 1
        self.tempo = 0.0
        self.ultimo_un_clic = -UN_CLIC_S
        self.giro = 0
        self.fatica = c.Fatica(2)
        self.piu_facile = False         # alla fine della festa si torna al livello prima
        self.cercata: Cosa | None = None
        if self.sfida:
            intro = [self.frasi.testo("sfida-inizio"), self.frasi.testo("cartelle-sfida")]
        else:
            intro = [self.frasi.testo("cartelle-inizio" if self.d.modo == "scatole" else "cartelle-inizio-finestra")]
            if FRASI_DEL_LIVELLO.get(self.livello):           # ripartendo da una cosa nuova, la spiega subito
                if self.livello == 2:                         # le cartelle, la prima volta: lo dice già lei
                    intro = []
                intro.append(self.frasi.testo(FRASI_DEL_LIVELLO[self.livello]))
        self.nuovo_livello()
        self.nuovo_giro(intro)

    # --- i giri --------------------------------------------------------------------------------------
    @property
    def d(self) -> Livello:
        return livello(self.livello)

    def nuovo_livello(self) -> None:
        """Le cartelle del livello: nella finestra restano le stesse per tutti i giri (si impara dove sono le
        cose, e per cercare la prossima bisogna tornare indietro)."""
        self.radice = Cartella(RADICE)
        if self.d.modo == "trova":
            self.radice = albero_trova(self.d, self.caso)
        self.qui = self.radice
        self.cercata = None

    def nuovo_giro(self, prima: list[str] | None = None) -> None:
        self.sbagli = 0
        self.festa = 0.0
        self.primo_clic: tuple[object, float, tuple[int, int]] | None = None    # che cosa, quando, dove
        self.premuto: tuple[Cosa, tuple[int, int], tuple[int, int]] | None = None   # cosa, dove, scarto
        self.presa: Cosa | None = None                  # la cosa che si sta trascinando
        self.dove_e_la_presa: tuple[int, int] | None = None
        self.sopra: Cartella | None = None              # la scatola o la cartella sotto la cosa trascinata
        self.selezionato = None
        self.anteprima: tuple[Cosa, float] | None = None
        self.cartelle_inutili = 0
        parti = list(prima or [])
        if self.d.modo == "scatole":
            self.prepara_scatole()
            if not prima:
                parti.append(self.frasi.testo("cartelle-altre-cose"))
        elif self.d.modo == "riordina":
            self.radice, self.da_ordinare = albero_riordina(self.d, self.caso)
            self.qui = self.radice
            parti.append(self.frasi.testo("cartelle-riordina", cartella=self.da_ordinare.nome))
        else:
            self.cercata = da_cercare(self.radice, self.cercata, self.caso)
            parti.append(self.frasi.testo("cartelle-cerca" if prima else "cartelle-cerca-ancora", cosa=self.cercata.chi()))
        self.voce.dici(" ".join(p for p in parti if p))

    def prepara_scatole(self) -> None:
        """La cameretta: le scatole in fila sul pavimento, le cose sparse sopra (senza toccarsi)."""
        tipi = self.caso.sample(list(TIPI), self.d.tipi)
        self.scatole = [Cartella(TIPI[t][2], t) for t in tipi]
        larghezza, altezza = self.risorse.griglia("scatola")
        g = c.pixel(5)
        w, h = larghezza * g, altezza * g
        spazio = (c.LARGO - c.z(250) - c.z(40) - len(self.scatole) * w) // (len(self.scatole) + 1)
        for i, scatola in enumerate(self.scatole):
            scatola.rett = pygame.Rect(c.z(250) + spazio + i * (w + spazio), c.ALTO - c.z(60) - h, w, h)
        self.sparse = cose_sparse(tipi, self.d.cose, self.caso)
        campo = campo_stanza()
        colonne = min(len(self.sparse), 4 if len(self.sparse) > 3 else 3)
        righe = -(-len(self.sparse) // colonne)
        cella_w, cella_h = campo.width // colonne, campo.height // righe
        for i, cosa in enumerate(self.sparse):
            riga, colonna = divmod(i, colonne)
            iw, ih = self.risorse.griglia(TIPI[cosa.tipo][0])
            r = pygame.Rect(0, 0, iw * self.g_stanza(), ih * self.g_stanza())
            scarto = (self.caso.randint(-c.z(30), c.z(30)), self.caso.randint(-c.z(16), c.z(16)))
            r.center = (campo.left + colonna * cella_w + cella_w // 2 + scarto[0],
                        campo.top + riga * cella_h + cella_h // 2 + scarto[1])
            cosa.rett, cosa.casa = r, r.copy()

    @staticmethod
    def g_stanza() -> int:
        return c.pixel(4)

    def giro_fatto(self) -> None:
        self.festa = GIRO_FATTO_S
        self.presa = self.premuto = None
        parti = [self.frasi.testo("brava")]
        if self.d.modo == "trova":
            parti.append(self.frasi.testo("cartelle-trovata", cosa=self.cercata.chi()))
        else:
            parti.append(self.frasi.testo("cartelle-in-ordine"))
        if self.sfida:
            parti.append(self.sfida.punto())
        else:
            self.giro += 1
            faticoso = self.sbagli >= SBAGLI_PER_AIUTO
            if self.giro >= self.d.giri:
                self.fatica.conta(faticoso)
                parti.append(self.premia("cartelle", self.progressi.livello_completato("cartelle", self.livello + 1)))
            elif self.fatica.prova(faticoso) and self.livello > 0:
                self.piu_facile = True
        self.voce.dici(" ".join(p for p in parti if p))

    def dopo_la_festa(self) -> None:
        if self.piu_facile:                        # due giri faticosi: il livello prima, poi si risale
            self.piu_facile = False
            self.livello -= 1
            self.giro = 0
            self.nuovo_livello()
            self.nuovo_giro([self.frasi.testo("piu-facile")])
        elif not self.sfida and self.giro >= self.d.giri:
            prima = self.d
            self.livello += 1
            self.giro = 0
            if self.d != prima:
                self.nuovo_livello()
            nuova = FRASI_DEL_LIVELLO.get(self.livello)
            self.nuovo_giro([self.frasi.testo(nuova or "cartelle-livello-nuovo")])
        else:
            self.nuovo_giro()

    # --- dove si tocca ---------------------------------------------------------------------------------
    def nella_finestra(self) -> bool:
        return self.d.modo != "scatole"

    def icone(self) -> list[tuple[object, pygame.Rect]]:
        """Gli elementi della cartella aperta e le loro celle."""
        return list(zip(self.qui.dentro, posti_icone(len(self.qui.dentro))))

    @staticmethod
    def centro_icona(cella: pygame.Rect) -> tuple[int, int]:
        return cella.centerx, cella.top + c.z(56)

    @staticmethod
    def rett_icona(cella: pygame.Rect) -> pygame.Rect:
        """La parte di una cella che si tocca: l'icona e il nome sotto."""
        return cella.inflate(-c.z(16), -c.z(8))

    def elemento_in(self, posizione) -> object | None:
        """Il file o la cartella sotto il mouse (la cosa trascinata non conta)."""
        if self.nella_finestra():
            if not contenuto().collidepoint(posizione):
                return None
            for elemento, cella in self.icone():
                if elemento is not self.presa and self.rett_icona(cella).collidepoint(posizione):
                    return elemento
            return None
        for cosa in reversed(self.sparse):
            if cosa is not self.presa and cosa.rett.collidepoint(posizione):
                return cosa
        return None

    def scatola_in(self, posizione) -> Cartella | None:
        """Dove si lascia una cosa trascinata: una scatola, o nella finestra una cartella."""
        if self.nella_finestra():
            elemento = self.elemento_in(posizione)
            return elemento if isinstance(elemento, Cartella) else None
        return next((s for s in self.scatole if s.rett.inflate(c.z(20), c.z(40)).collidepoint(posizione)), None)

    def segmenti_percorso(self) -> list[tuple[Cartella, pygame.Rect]]:
        """I nomi nel percorso ("Pixellino > Animali > Gatti"), ognuno con il suo riquadro da toccare."""
        barra = rett_percorso()
        carattere = self.risorse.carattere(24)
        x = barra.left + c.z(14)
        segmenti = []
        for cartella in self.qui.percorso():
            w = carattere.size(cartella.nome)[0]
            segmenti.append((cartella, pygame.Rect(x - c.z(6), barra.top + c.z(4), w + c.z(12), barra.height - c.z(8))))
            x += w + c.z(42)
        return segmenti

    # --- il mouse ------------------------------------------------------------------------------------
    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if self.fine or self.festa > 0:
            return
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_BACKSPACE and self.nella_finestra():
            self.indietro()
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            self.premi(evento.pos)
        elif evento.type == pygame.MOUSEMOTION:
            self.muovi(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            self.lascia(evento.pos)

    def premi(self, posizione) -> None:
        self.anteprima = None
        if self.nella_finestra():
            if rett_indietro().collidepoint(posizione):
                self.indietro()
                return
            for cartella, r in self.segmenti_percorso():
                if r.collidepoint(posizione):
                    self.vai(cartella)
                    return
        elemento = self.elemento_in(posizione)
        if elemento is None:
            self.selezionato = self.primo_clic = None
            return
        if not self.nella_finestra():               # nella cameretta si prendono le cose e basta
            self.prendi(elemento, posizione)
            return
        self.selezionato = elemento
        primo = self.primo_clic
        if primo and primo[0] is elemento and self.tempo - primo[1] <= DOPPIO_S and \
                math.dist(primo[2], posizione) <= c.z(MUOVERSI):
            self.primo_clic = None
            self.apri(elemento)
            return
        self.primo_clic = (elemento, self.tempo, posizione)
        if isinstance(elemento, Cosa) and self.d.modo == "riordina":    # tenendo premuto si trascina
            cella = next(r for e, r in self.icone() if e is elemento)
            centro = self.centro_icona(cella)
            self.premuto = (elemento, posizione, (posizione[0] - centro[0], posizione[1] - centro[1]))

    def prendi(self, cosa: Cosa, posizione) -> None:
        self.presa = cosa
        self.premuto = (cosa, posizione, (posizione[0] - cosa.rett.centerx, posizione[1] - cosa.rett.centery))
        self.sparse.remove(cosa)            # sopra le altre
        self.sparse.append(cosa)

    def muovi(self, posizione) -> None:
        if self.premuto is None:
            return
        cosa, da, _scarto = self.premuto
        if self.presa is None and math.dist(da, posizione) > c.z(MUOVERSI):
            self.presa = cosa                       # nella finestra: si è mosso tenendo premuto
            self.primo_clic = None
        if self.presa is not None:
            self.dove_e_la_presa = posizione
            if not self.nella_finestra():
                cosa.rett.center = (posizione[0] - self.premuto[2][0], posizione[1] - self.premuto[2][1])
            self.sopra = self.scatola_in(posizione)

    def lascia(self, posizione) -> None:
        cosa = self.presa
        self.premuto, self.presa, self.dove_e_la_presa = None, None, None
        self.sopra = None
        if cosa is None:
            return
        scatola = self.scatola_in(posizione)
        if scatola is not None:
            self.metti(cosa, scatola)
        elif not self.nella_finestra():             # lasciata sul pavimento: resta lì
            cosa.rett.clamp_ip(pygame.Rect(c.z(200), c.z(130), c.LARGO - c.z(200), c.ALTO - c.z(130)))
            cosa.casa = cosa.rett.copy()

    def metti(self, cosa: Cosa, scatola: Cartella) -> None:
        """Una cosa lasciata sopra una scatola o una cartella: se è la sua ci va, altrimenti torna fuori."""
        if va_in(cosa, scatola):
            scatola.salta = SALTA_S
            if self.nella_finestra():
                scatola.metti(cosa)
                rimaste = [e for e in self.da_ordinare.dentro if isinstance(e, Cosa)]
            else:
                self.sparse.remove(cosa)
                scatola.metti(cosa)
                rimaste = self.sparse
            if not rimaste:
                self.giro_fatto()
            return
        if not self.nella_finestra():
            cosa.rett = cosa.casa.copy()
        giusta = next((s for s in self.dove_si_mette() if va_in(cosa, s)), None)
        testo = self.frasi.testo("cartelle-sbagliata-scatola" if not self.nella_finestra() else "cartelle-sbagliata",
                                 cosa=cosa.chi().capitalize(),
                                 dove=(TIPI[cosa.tipo][3] if not self.nella_finestra() else giusta.nome if giusta else ""))
        self.sbaglia(testo)

    def dove_si_mette(self) -> list[Cartella]:
        if self.nella_finestra():
            return [e for e in self.da_ordinare.dentro if isinstance(e, Cartella)]
        return self.scatole

    def sbaglia(self, testo: str) -> None:
        self.sbagli += 1
        if self.sbagli == SBAGLI_PER_AIUTO and not self.sfida:
            testo += " " + self.frasi.testo("cartelle-aiuto")
        self.voce.dici(testo)

    def apri(self, elemento) -> None:
        """Il doppio clic: una cartella si apre (ci si entra), un file si apre e si vede grande."""
        if isinstance(elemento, Cartella):
            self.vai(elemento)
            return
        self.anteprima = (elemento, ANTEPRIMA_S)
        if self.d.modo != "trova":
            return
        if elemento.uguale(self.cercata):
            self.giro_fatto()
            return
        testo = self.frasi.testo("cartelle-non-e-questa", questa=elemento.chi(), cosa=self.cercata.chi())
        if self.sfida:
            if self.sfida.perdi():
                testo += " " + self.sfida.frase_persa()
                self.sfida.ricomincia()
                self.festa = GIRO_FATTO_S                  # poi si ricomincia, con cartelle nuove
                self.radice = albero_trova(self.d, self.caso)
                self.qui = self.radice
            else:
                testo += " " + self.frasi.testo("sfida-cuore")
            self.voce.dici(testo)
            return
        self.sbaglia(testo)

    def vai(self, cartella: Cartella) -> None:
        if cartella is self.qui:
            return
        self.qui = cartella
        self.selezionato = self.primo_clic = None
        self.anteprima = None
        if self.d.modo == "trova" and self.cercata and not any(x.uguale(self.cercata) for x in cartella.tutte()):
            self.cartelle_inutili += 1
            if self.cartelle_inutili % 2 == 0:     # due cartelle senza niente: conta come uno sbaglio
                self.sbagli += 1
                if self.sbagli == SBAGLI_PER_AIUTO and not self.sfida:
                    self.voce.dici(self.frasi.testo("cartelle-aiuto"))

    def indietro(self) -> None:
        if self.qui.madre is not None:
            self.vai(self.qui.madre)

    # --- l'aiuto ---------------------------------------------------------------------------------------
    def aiuto(self) -> object | None:
        """Dopo tre sbagli, quello da toccare salta: la scatola o la cartella giusta per la cosa presa; quando si
        cerca, la cartella (o il file) che porta alla cosa cercata, oppure la freccia Indietro. "indietro" per
        la freccia."""
        if self.sfida or self.sbagli < SBAGLI_PER_AIUTO or self.festa > 0:
            return None
        if self.d.modo == "trova":
            for elemento in self.qui.dentro:
                if isinstance(elemento, Cosa) and elemento.uguale(self.cercata):
                    return elemento
                if isinstance(elemento, Cartella) and any(x.uguale(self.cercata) for x in elemento.tutte()):
                    return elemento
            return "indietro"
        if self.d.modo == "riordina" and self.qui is not self.da_ordinare:
            if self.da_ordinare in self.qui.dentro:
                return self.da_ordinare
            return "indietro"
        if self.presa is not None:
            return next((s for s in self.dove_si_mette() if va_in(self.presa, s)), None)
        return None

    # --- il tempo ------------------------------------------------------------------------------------
    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        for scatola in (self.scatole if self.d.modo == "scatole" else
                        [e for e in self.qui.dentro if isinstance(e, Cartella)]):
            scatola.salta = max(0.0, scatola.salta - secondi)
        if self.anteprima:
            cosa, resta = self.anteprima
            self.anteprima = (cosa, resta - secondi) if resta > secondi else None
        if self.primo_clic and self.tempo - self.primo_clic[1] > DOPPIO_S and self.presa is None:
            # era un clic solo: va bene per scegliere, ma per aprire ne servono due (detto ogni tanto)
            self.primo_clic = None
            if self.premuto is None and self.tempo - self.ultimo_un_clic >= UN_CLIC_S:
                self.ultimo_un_clic = self.tempo
                self.voce.dici(self.frasi.testo("cartelle-un-clic"))
        if self.festa > 0:
            self.festa = self.scorri(self.festa, secondi)
            if self.festa <= 0:
                self.festa = 0.0
                self.dopo_la_festa()

    # --- il disegno ----------------------------------------------------------------------------------
    def disegna(self, schermo: pygame.Surface) -> None:
        if self.nella_finestra():
            schermo.fill(MURO)
            self._finestra(schermo)
        else:
            self._stanza(schermo)
        self._pixellino(schermo)
        self._testata(schermo)

    def salto(self, quanto: float, alto: int = 12) -> int:
        return abs(round(math.sin(self.tempo * 9) * c.z(alto))) if quanto else 0

    def icona(self, schermo: pygame.Surface, elemento, centro: tuple[int, int], g: int, aperta=False) -> pygame.Rect:
        """L'icona di un file o di una cartella; nei disegni e nelle foto, la figura dentro."""
        if isinstance(elemento, Cartella):
            figura = self.risorse.sprite("cartella-aperta" if aperta else "cartella", g)
            r = figura.get_rect(center=centro)
            schermo.blit(figura, r)
            return r
        nome = TIPI[elemento.tipo][0]
        figura = self.risorse.sprite(nome, g)
        r = figura.get_rect(center=centro)
        schermo.blit(figura, r)
        if elemento.tipo in ("disegno", "foto"):
            # lo spazio per la figura, in pixel del disegno (grafica/pixellino.py: foglio e foto)
            x0, y0, x1, y1 = (3, 4, 22, 26) if elemento.tipo == "disegno" else (4, 4, 23, 19)
            dentro = pygame.Rect(r.left + x0 * g, r.top + y0 * g, (x1 - x0 + 1) * g, (y1 - y0 + 1) * g)
            nome_figura = elemento.soggetto if elemento.soggetto in ANIMALI else f"regalo-{elemento.soggetto}"
            w, h = self.risorse.griglia(nome_figura)
            volte = max(1, min(dentro.width // w, dentro.height // h))
            piccola = self.risorse.sprite(nome_figura, volte)
            schermo.set_clip(dentro)
            schermo.blit(piccola, piccola.get_rect(center=dentro.center))
            schermo.set_clip(None)
        return r

    def _stanza(self, schermo: pygame.Surface) -> None:
        schermo.fill(MURO)
        alto = c.z(130)
        schermo.fill((236, 205, 160), (0, alto, c.LARGO, c.ALTO - alto))     # il pavimento a doghe
        for k, y in enumerate(range(alto, c.ALTO, c.z(48))):
            pygame.draw.line(schermo, (214, 178, 128), (0, y), (c.LARGO, y), max(1, c.z(3)))
            for x in range((k % 2) * c.z(160), c.LARGO, c.z(320)):
                pygame.draw.line(schermo, (214, 178, 128), (x, y), (x, y + c.z(48)), max(1, c.z(3)))
        aiuto = self.aiuto()
        g = c.pixel(5)
        for scatola in self.scatole:
            r = scatola.rett.copy()
            if scatola is aiuto or scatola.salta > 0:
                r.y -= self.salto(1)
            ombra = pygame.Rect(0, 0, round(r.width * 0.9), c.z(18))
            ombra.center = (scatola.rett.centerx, scatola.rett.bottom)
            pygame.draw.ellipse(schermo, (214, 178, 128), ombra)
            schermo.blit(self.risorse.sprite("scatola", g), r)
            if scatola is self.sopra:
                pygame.draw.rect(schermo, c.VERDE, r.inflate(c.z(12), c.z(12)), width=max(2, c.z(5)),
                                 border_radius=c.z(16))
            # sul cartellino il disegno di che cosa ci va, sotto la scatola il nome
            cartellino = pygame.Rect(r.left + 7 * g, r.top + 14 * g, 20 * g, 13 * g)
            tipo = TIPI[scatola.accetta][0]
            w, h = self.risorse.griglia(tipo)
            figura = self.risorse.sprite(tipo, max(1, min(cartellino.width // w, cartellino.height // h)))
            schermo.blit(figura, figura.get_rect(center=cartellino.center))
            c.scrivi(schermo, self.risorse, scatola.nome, 28, c.SCURO, (r.centerx, scatola.rett.bottom + c.z(26)),
                     bordo=(236, 205, 160))
        for cosa in self.sparse:
            r = cosa.rett
            if cosa is not self.presa:
                ombra = pygame.Rect(0, 0, round(r.width * 0.9), c.z(14))
                ombra.center = (r.centerx, r.bottom)
                pygame.draw.ellipse(schermo, (214, 178, 128), ombra)
            self.icona(schermo, cosa, r.center, self.g_stanza())

    def _finestra(self, schermo: pygame.Surface) -> None:
        f = finestra()
        ombra = f.move(c.z(8), c.z(8))
        pygame.draw.rect(schermo, (160, 190, 210), ombra, border_radius=c.z(18))
        pygame.draw.rect(schermo, c.BIANCO, f, border_radius=c.z(18))
        titolo = pygame.Rect(f.left, f.top, f.width, c.z(TITOLO))
        pygame.draw.rect(schermo, c.AZZURRO, titolo, border_top_left_radius=c.z(18), border_top_right_radius=c.z(18))
        cartellina = self.risorse.sprite("cartella", c.pixel(1))
        larga = cartellina.get_width() + c.z(10) + self.risorse.carattere(24).size(self.qui.nome)[0]
        x = titolo.centerx - larga // 2
        schermo.blit(cartellina, cartellina.get_rect(midleft=(x, titolo.centery)))
        c.scrivi(schermo, self.risorse, self.qui.nome, 24, c.SCURO,
                 (x + larga - self.risorse.carattere(24).size(self.qui.nome)[0] // 2, titolo.centery))
        barra = pygame.Rect(f.left, titolo.bottom, f.width, c.z(BARRA))
        pygame.draw.rect(schermo, (240, 243, 248), barra)
        pygame.draw.line(schermo, (200, 205, 215), barra.bottomleft, barra.bottomright, max(1, c.z(2)))
        self._indietro(schermo)
        self._percorso(schermo)
        pygame.draw.rect(schermo, c.SCURO, f, width=max(2, c.z(4)), border_radius=c.z(18))
        # le icone
        aiuto = self.aiuto()
        g = c.pixel(3)
        for elemento, cella in self.icone():
            if elemento is self.presa:
                continue
            centro = list(self.centro_icona(cella))
            if elemento is aiuto or (isinstance(elemento, Cartella) and elemento.salta > 0):
                centro[1] -= self.salto(1, 10)
            if elemento is self.selezionato or elemento is self.sopra:
                fondo = self.rett_icona(cella)
                pygame.draw.rect(schermo, SELEZIONE, fondo, border_radius=c.z(14))
                pygame.draw.rect(schermo, (76, 145, 220), fondo, width=max(1, c.z(2)), border_radius=c.z(14))
            self.icona(schermo, elemento, tuple(centro), g, aperta=elemento is self.sopra)
            nome = elemento.nome
            dimensione = c.dimensione_che_entra(self.risorse, nome, 22, cella.width - c.z(12))
            c.scrivi(schermo, self.risorse, nome, dimensione, c.SCURO, (cella.centerx, cella.top + c.z(122)))
        if self.presa is not None and self.premuto is not None:     # la cosa trascinata, sopra a tutto
            dove = self.dove_e_la_presa or self.premuto[1]
            self.icona(schermo, self.presa, (dove[0] - self.premuto[2][0], dove[1] - self.premuto[2][1]), g)
        if self.anteprima:
            self._anteprima(schermo, self.anteprima[0])

    def _indietro(self, schermo: pygame.Surface) -> None:
        """La freccia Indietro: grigia quando si è già nella cartella di partenza."""
        r = rett_indietro()
        attiva = self.qui.madre is not None
        if self.aiuto() == "indietro":
            r = r.move(0, -self.salto(1, 6))
        pygame.draw.rect(schermo, c.GIALLO if attiva else (228, 230, 236), r, border_radius=c.z(14))
        colore = c.SCURO if attiva else (170, 170, 180)
        pygame.draw.rect(schermo, colore, r, width=max(2, c.z(3)), border_radius=c.z(14))
        x, y, d = r.left + c.z(30), r.centery, c.z(13)
        pygame.draw.polygon(schermo, colore, [(x - d, y), (x, y - d), (x, y - d // 3), (x + d, y - d // 3),
                                              (x + d, y + d // 3), (x, y + d // 3), (x, y + d)])
        c.scrivi(schermo, self.risorse, "Indietro", 24, colore, (r.centerx + c.z(18), r.centery))

    def _percorso(self, schermo: pygame.Surface) -> None:
        """Dove si è: i nomi delle cartelle, dalla prima a questa, separati da una freccina."""
        barra = rett_percorso()
        pygame.draw.rect(schermo, c.BIANCO, barra, border_radius=c.z(12))
        pygame.draw.rect(schermo, (150, 155, 170), barra, width=max(1, c.z(2)), border_radius=c.z(12))
        segmenti = self.segmenti_percorso()
        for k, (cartella, r) in enumerate(segmenti):
            ultima = k == len(segmenti) - 1
            c.scrivi(schermo, self.risorse, cartella.nome, 24, c.SCURO if ultima else (60, 100, 190), r.center)
            if not ultima:
                x, y, d = r.right + c.z(14), r.centery, c.z(6)
                pygame.draw.polygon(schermo, (120, 125, 140), [(x - d // 2, y - d), (x + d // 2, y), (x - d // 2, y + d)])

    def _anteprima(self, schermo: pygame.Surface, cosa: Cosa) -> None:
        """Il file aperto, grande, in mezzo alla finestra, con il suo nome."""
        area = contenuto()
        scheda = pygame.Rect(0, 0, c.z(360), c.z(330))
        scheda.center = area.center
        pygame.draw.rect(schermo, c.CREMA, scheda, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, scheda, width=max(2, c.z(4)), border_radius=c.z(24))
        self.icona(schermo, cosa, (scheda.centerx, scheda.top + c.z(140)), c.pixel(7))
        testo = cosa.chi().capitalize()
        dimensione = c.dimensione_che_entra(self.risorse, testo, 28, scheda.width - c.z(30))
        c.scrivi(schermo, self.risorse, testo, dimensione, c.SCURO, (scheda.centerx, scheda.bottom - c.z(36)))

    def _pixellino(self, schermo: pygame.Surface) -> None:
        posa = ("salto" if int(self.tempo / 0.3) % 2 else "braccia-su") if self.festa > 0 else "normale"
        figura = self.risorse.sprite(f"pixellino-{posa}", c.pixel(4))
        schermo.blit(figura, figura.get_rect(midbottom=(c.z(115), c.ALTO - c.z(30))))

    def frase_cartello(self) -> str:
        if self.d.modo == "scatole":
            return "Metti ogni cosa nella sua scatola!"
        if self.d.modo == "riordina":
            return f"Metti in ordine la cartella {self.da_ordinare.nome}!"
        return f"Cerco: {self.cercata.chi()}"

    def _testata(self, schermo: pygame.Surface) -> None:
        self.casa.disegna(schermo, self.risorse)
        if self.sfida:
            self.sfida.disegna(schermo, self.risorse, (c.z(150), c.z(24)))
        sinistra, destra = (c.z(380) if self.sfida else c.z(140)), c.rett_targhetta().left - c.z(16)
        cartellino = pygame.Rect(sinistra, c.z(20), destra - sinistra, c.z(96))
        pygame.draw.rect(schermo, c.CREMA, cartellino, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, cartellino, width=max(2, c.z(4)), border_radius=c.z(24))
        testo = self.frase_cartello()
        if self.d.modo == "trova" and self.cercata:     # con il disegno della cosa cercata a sinistra
            figura_r = pygame.Rect(cartellino.left + c.z(16), cartellino.top, c.z(80), cartellino.height)
            self.icona(schermo, self.cercata, figura_r.center, c.pixel(2))
            spazio = pygame.Rect(figura_r.right, cartellino.top, cartellino.right - figura_r.right - c.z(10),
                                 cartellino.height)
            c.scrivi_dentro(schermo, self.risorse, testo, 30, c.SCURO, spazio, margine=c.z(10))
        else:
            c.scrivi_dentro(schermo, self.risorse, testo, 30, c.SCURO, cartellino)
        self.targhetta(schermo, "Sfida" if self.sfida else f"Livello {self.livello + 1}")
