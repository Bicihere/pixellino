"""Le cartelle di Pixellino: come si usano i file e le cartelle del computer (idea del genitore, 27 dicembre
2026: sviluppi-futuri.md). È il passo dopo i giochi del mouse: lì si impara il gesto (trascinare
nell'Arcobaleno, doppio clic nei Regali), qui a che cosa serve. Tutto è finto e sicuro: i file e le cartelle
sono disegnati dal gioco, non sono quelli veri del computer.

La curva (13 livelli):

- livelli 1-2, **le scatole**: nella cameretta di Pixellino ci sono cose sparse (disegni, foto, canzoni,
  lettere) e le scatole con il cartellino; si trascina ogni cosa nella sua scatola: è il **drag and drop**
  (trascina e lascia), e Pixellino lo chiama con il suo nome;
- livelli 3-4, **le cartelle**: le scatole diventano cartelle gialle in una finestra, come nel computer.
  Pixellino cerca una cosa: si apre la cartella giusta con il doppio clic, si apre la cosa con il doppio clic,
  e con la freccia **Indietro** si torna dove si era;
- livello 5, **le cartelle dentro le cartelle**: Animali, e dentro Gatti, Cani e Pesci. In alto il **percorso**
  dice dove si è; toccando un nome ci si torna;
- livello 6, **mettere in ordine**: dentro la cartella Animali le foto sono sparse; si trascinano nelle
  cartelle dentro (i gatti in Gatti...);
- livello 7, **copia e incolla** con il tasto destro: l'invito per la festa va copiato nella cartella di ogni
  amico (quello di prima resta dov'è);
- livello 8, **taglia e incolla**: le foto si spostano nell'Album (finché non si incolla la foto è trasparente);
- livello 9, **il cestino**: si buttano gli scarabocchi (drag and drop sul cestino, o Elimina) e si ripesca un
  disegno buttato per sbaglio (Ripristina);
- livello 10, **tanti file insieme**: Ctrl+clic, o il rettangolo sullo spazio bianco, poi un drag and drop solo;
- livello 11, **la tastiera**: Ctrl+C, Ctrl+X e Ctrl+V;
- livello 12, **la cartella nuova**: tasto destro, Nuova cartella, si scrive il nome e Invio;
- livello 13, **Rinomina**: si cambia il nome a una cartella e a un file.

I livelli in cui si scrive sono in fondo (servono le lettere della tastiera, dopo Premi la lettera).

**Pixellino guida** (richiesta del genitore, 31 dicembre): la funzione passo() sa sempre qual è la prossima
cosa da fare. Nel primo giro di ogni livello con una cosa nuova Pixellino lo dice a voce passo dopo passo e una
freccia indica dove toccare (al livello 3, il primo in cui si entra nelle cartelle, in tutti i giri); negli altri
giri spiega subito i passi che nel livello non aveva ancora spiegato (Indietro), il resto se la bambina resta
ferma (GUIDA_DOPO_S) o dopo tre sbagli. Con la barra spaziatrice Pixellino ripete che cosa fare e il passo.
Il fumetto sopra Pixellino scrive sempre il nome del comando che si sta usando (Drag & drop, Doppio clic, Copia,
Ctrl + V...), così la bambina impara anche le parole.

Non si perde mai: una cosa messa nel posto sbagliato torna fuori con un indizio. Le stelline vanno al talento
Mani svelte. Con tutte le stelline si apre la **sfida**: cercare nelle cartelle dentro le cartelle, e aprire
la cosa sbagliata costa un cuore.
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
ANIMALI = {
    # animale: (con l'articolo, la sua cartella, "le foto ...", "mettici ...")
    "gatto": ("il gatto", "Gatti", "dei gatti", "i gatti"),
    "cane": ("il cane", "Cani", "dei cani", "i cani"),
    "pesce": ("il pesce", "Pesci", "dei pesci", "i pesci"),
}
CANZONI = {"girotondo": "il girotondo", "ninna nanna": "la ninna nanna", "tamburo": "il tamburo",
           "trenino": "il trenino", "pioggia": "la pioggia", "farfalla": "la farfalla"}
LETTERE = {"nonna": "la nonna", "nonno": "il nonno", "zia": "la zia", "maestra": "la maestra", "amica": "l'amica",
           "papà": "il papà"}
"""Le canzoni e le lettere (si mettono nelle scatole, non si cercano): il titolo, con l'articolo."""
AMICI = ["Anna", "Marco", "Sara", "Luca", "Giulia"]
"""Gli amici di Pixellino che ricevono l'invito alla festa (una cartella ciascuno)."""
RADICE = "Pixellino"
"""La cartella da cui si parte nella finestra: come la cartella di casa sul computer, con il nome di chi la usa."""
NUOVA_CARTELLA = "Nuova cartella"

MURO = (205, 230, 245)
SELEZIONE = (189, 224, 254)
BLU_SCELTA = (76, 145, 220)

DOPPIO_S = 0.6             # quanto possono stare lontani i due clic del doppio clic
MUOVERSI = 12              # i due clic del doppio clic così vicini; oltre, tenendo premuto, si trascina
UN_CLIC_S = 8.0            # "ne servono due!" non più spesso di così
ANTEPRIMA_S = 1.6          # la cosa aperta, grande in mezzo alla finestra
GIRO_FATTO_S = 2.0         # la festa prima del giro dopo
SALTA_S = 0.5              # la scatola o la cartella che salta quando ci si mette una cosa
SBAGLI_PER_AIUTO = 3
GUIDA_DOPO_S = 8.0         # ferma da tanto: Pixellino ricorda che cosa fare e la freccia lo indica
PAUSA_GUIDA_S = 0.4        # la frase della guida aspetta che il mouse sia fermo un momento
NOME_MASSIMO = 16          # le lettere di un nome
LIVELLO_SFIDA = 4


class Livello(NamedTuple):
    modo: str              # scatole, trova, riordina, copia, taglia, cestino, insieme, tastiera, nuova, rinomina
    tipi: int              # scatole: quante scatole; trova: quante cartelle in cima; riordina: quante dentro
    cose: int              # scatole e riordina: quante cose da mettere a posto
    dentro: bool           # le cartelle dentro le cartelle
    giri: int              # quanti giri per finire il livello


LIVELLI = [
    Livello("scatole", 2, 3, False, 2),       # due scatole, poche cose: il drag and drop
    Livello("scatole", 3, 5, False, 2),
    Livello("trova", 2, 0, False, 3),         # la finestra: doppio clic e Indietro
    Livello("trova", 3, 0, False, 3),
    Livello("trova", 3, 0, True, 3),          # le cartelle dentro le cartelle, il percorso
    Livello("riordina", 3, 5, True, 2),       # mettere in ordine dentro una cartella
    Livello("copia", 0, 0, False, 2),         # il tasto destro: Copia e Incolla
    Livello("taglia", 0, 0, False, 2),        # Taglia e Incolla
    Livello("cestino", 0, 0, False, 2),       # buttare (un giro) e ripescare (l'altro)
    Livello("insieme", 0, 0, False, 2),       # Ctrl+clic e il rettangolo
    Livello("tastiera", 0, 0, False, 2),      # Ctrl+C e Ctrl+V (un giro), Ctrl+X e Ctrl+V (l'altro)
    Livello("nuova", 0, 0, False, 2),         # la cartella nuova, con il nome scritto
    Livello("rinomina", 0, 0, False, 2),      # Rinomina: una cartella, poi un file
]
"""I livelli (contati da 0); dopo il 13 resta come il 13."""
TRASCINA_DAL, MENU_DAL, TAGLIA_DAL, CESTINO_DAL, INSIEME_DAL, TASTI_DAL, NUOVA_DAL, RINOMINA_DAL = 5, 6, 7, 8, 9, 10, 11, 12
"""Da quale livello (contato da 0) c'è ogni comando: nella finestra e nel menu del tasto destro compare solo
quello che si è già imparato, più quello nuovo."""
FRASI_DEL_LIVELLO = {2: "cartelle-finestra-nuovo", 4: "cartelle-dentro-nuovo", 5: "cartelle-riordina-nuovo",
                     6: "cartelle-copia-nuovo", 7: "cartelle-taglia-nuovo", 8: "cartelle-cestino-nuovo",
                     9: "cartelle-insieme-nuovo", 10: "cartelle-tastiera-nuovo", 11: "cartelle-nuova-nuovo",
                     12: "cartelle-rinomina-nuovo"}
"""Quello che spiega Pixellino all'inizio di un livello con una cosa nuova (contato da 0)."""
GUIDATI = {0} | set(FRASI_DEL_LIVELLO)
"""I livelli in cui il primo giro è guidato passo passo: il primo e quelli con una cosa nuova. Negli altri giri
di questi livelli Pixellino spiega subito solo i passi che nel livello non ha ancora spiegato (Indietro, che al
livello 3 serve dal secondo giro), il resto se la bambina resta ferma o sbaglia."""
GUIDATI_SEMPRE = {2}
"""I livelli guidati passo passo in tutti i giri: il livello 3, il primo in cui si entra nelle cartelle (il
genitore, 1 gennaio 2027: dal secondo giro Pixellino aspettava troppo prima di spiegare)."""

DRAG = ("Drag & drop", "trascina e lascia")
TERMINI = {
    # i comandi del menu del tasto destro: (nome, che cosa fa), per il fumetto
    "Apri": ("Apri", "come il doppio clic"),
    "Copia": ("Copia", "ne fa un'altra uguale"),
    "Taglia": ("Taglia", "per spostare"),
    "Incolla": ("Incolla", "la mette qui"),
    "Elimina": ("Elimina", "va nel cestino"),
    "Ripristina": ("Ripristina", "torna al suo posto"),
    "Rinomina": ("Rinomina", "cambia il nome"),
    NUOVA_CARTELLA: (NUOVA_CARTELLA, "una cartella vuota"),
}
FRASI_APRIRE = ("cartelle-guida-apri", "cartelle-guida-apri-cestino", "cartelle-guida-apri-file")


def livello(numero: int) -> Livello:
    return LIVELLI[min(max(numero, 0), len(LIVELLI) - 1)]


def con_di(con_articolo: str) -> str:
    """'la palla' -> 'della palla', 'il gatto' -> 'del gatto', "l'orsetto" -> "dell'orsetto"."""
    for articolo, preposizione in (("il ", "del "), ("lo ", "dello "), ("la ", "della "), ("l'", "dell'"),
                                   ("i ", "dei "), ("le ", "delle ")):
        if con_articolo.startswith(articolo):
            return preposizione + con_articolo[len(articolo):]
    return "di " + con_articolo


def elenco(nomi: list[str]) -> str:
    return nomi[0] if len(nomi) == 1 else ", ".join(nomi[:-1]) + " e " + nomi[-1]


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
    da_dove: "Cartella | None" = None  # nel cestino: la cartella in cui torna con Ripristina

    def chi(self) -> str:
        """Come la chiama Pixellino: 'il disegno della palla', 'la foto del gatto', 'la canzone del trenino'."""
        if self.soggetto == "scarabocchio":
            return "lo scarabocchio"
        if self.soggetto == "invito":
            return "l'invito alla festa"
        if self.tipo in ("disegno", "foto"):
            soggetto = ANIMALI[self.soggetto][0] if self.soggetto in ANIMALI else GIOCATTOLI[self.soggetto][0]
            return f"{TIPI[self.tipo][1]} {con_di(soggetto)}"
        if self.tipo == "lettera":
            return f"la lettera per {LETTERE[self.soggetto]}"
        return f"la canzone {con_di(CANZONI[self.soggetto])}"

    def uguale(self, altra: "Cosa") -> bool:
        """La stessa cosa per chi la cerca: lo stesso tipo e lo stesso soggetto (due foto di gatti vanno bene)."""
        return (self.tipo, self.soggetto) == (altra.tipo, altra.soggetto)

    def figura(self) -> str | None:
        """Il disegno dentro il foglio o la foto ('gatto', 'regalo-palla'), se c'è."""
        if self.tipo not in ("disegno", "foto"):
            return None
        if self.soggetto in ANIMALI or self.soggetto == "scarabocchio":
            return self.soggetto
        return f"regalo-{self.soggetto}"


@dataclass(eq=False)
class Cartella:
    nome: str
    accetta: str | None = None     # che cosa ci va, per mettere in ordine: un tipo ("disegno") o un soggetto
    dentro: list = field(default_factory=list)
    madre: "Cartella | None" = None
    rett: pygame.Rect | None = None    # nella cameretta: dove sta la scatola
    salta: float = 0.0
    cestino: bool = False

    def metti(self, *cose) -> "Cartella":
        for cosa in cose:
            if cosa.madre is not None:
                cosa.madre.dentro.remove(cosa)
            cosa.madre = self
            self.dentro.append(cosa)
        self.dentro.sort(key=lambda e: isinstance(e, Cartella) and e.cestino)    # il cestino sempre in fondo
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
    """Se la cosa va in quella cartella (o scatola). Gli scarabocchi non vanno da nessuna parte: nel cestino."""
    return cartella.accetta is not None and cartella.accetta in (cosa.tipo, cosa.soggetto) and \
        cosa.soggetto != "scarabocchio"


def sciolte(cartella: Cartella) -> list[Cosa]:
    """I file che stanno direttamente in una cartella (non nelle cartelle dentro)."""
    return [e for e in cartella.dentro if isinstance(e, Cosa)]


def sottocartelle(cartella: Cartella) -> list[Cartella]:
    return [e for e in cartella.dentro if isinstance(e, Cartella)]


def nome_libero(cartella: Cartella, nome: str, tranne=None) -> str:
    """Il nome, o se nella cartella ce n'è già uno uguale 'nome 2', 'nome 3', come fa il computer."""
    usati = {e.nome.lower() for e in cartella.dentro if e is not tranne}
    if nome.lower() not in usati:
        return nome
    k = 2
    while f"{nome} {k}".lower() in usati:
        k += 1
    return f"{nome} {k}"


def con_i_nomi(cose: list[Cosa]) -> list[Cosa]:
    """I nomi sotto le icone: il soggetto, e se ce n'è già uno uguale 'gatto 2'."""
    visti: dict[str, int] = {}
    for cosa in cose:
        visti[cosa.soggetto] = visti.get(cosa.soggetto, 0) + 1
        cosa.nome = cosa.soggetto if visti[cosa.soggetto] == 1 else f"{cosa.soggetto} {visti[cosa.soggetto]}"
    return cose


def foto(animale: str, quante: int = 1) -> list[Cosa]:
    return [Cosa("foto", animale) for _ in range(quante)]


def disegni(caso: random.Random, quanti: int = 3, tranne: tuple = ()) -> Cartella:
    nomi = [g for g in GIOCATTOLI if g not in tranne]
    return Cartella("Disegni", "disegno").metti(*con_i_nomi([Cosa("disegno", g) for g in caso.sample(nomi, quanti)]))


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
    radice = Cartella(RADICE)
    if d.dentro:
        animali = Cartella("Animali")
        for animale, (_chi, nome, _di, _i) in ANIMALI.items():
            animali.metti(Cartella(nome, animale).metti(*con_i_nomi(foto(animale, 1 if animale == "pesce" else 2))))
        musica = Cartella("Musica", "musica").metti(
            *con_i_nomi([Cosa("musica", t) for t in caso.sample(list(CANZONI), 3)]))
        radice.metti(animali, disegni(caso), musica)
    else:
        radice.metti(disegni(caso), Cartella("Foto", "foto").metti(*con_i_nomi([Cosa("foto", a) for a in ANIMALI])))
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
    radice.metti(da_ordinare, disegni(caso))
    return radice, da_ordinare


def da_cercare(radice: Cartella, prima: Cosa | None, caso: random.Random) -> Cosa:
    """Una cosa da cercare (un disegno o una foto: si riconoscono dalla figura), diversa da quella di prima.
    Con le cartelle dentro le cartelle, più spesso una foto di Animali (è più in fondo)."""
    possibili = [cosa for cosa in radice.tutte() if cosa.tipo in ("disegno", "foto")
                 and not (prima and cosa.uguale(prima))]
    in_fondo = [cosa for cosa in possibili if cosa.tipo == "foto" and cosa.madre.madre is not radice]
    if in_fondo and caso.random() < 0.6:
        return caso.choice(in_fondo)
    return caso.choice(possibili)


@dataclass
class Compito:
    """Quello che c'è da fare in un giro nella finestra, e le cartelle di quel giro."""
    tipo: str                      # scatole, trova, riordina, copia, taglia, butta, ripesca, insieme, nuova, rinomina
    radice: Cartella
    tastiera: bool = False         # copia e taglia con Ctrl+C, Ctrl+X e Ctrl+V
    da_ordinare: Cartella | None = None    # dove stanno le cose da mettere a posto
    obiettivi: list = field(default_factory=list)   # copia: le cartelle in cui va una copia
    originale: Cosa | None = None  # copia: la cosa da copiare
    meta: Cartella | None = None   # taglia: dove spostare; ripesca: dove torna la cosa ripescata
    elemento: object = None        # rinomina: che cosa rinominare; ripesca: la cosa da ripescare
    nome: str = ""                 # nuova e rinomina: il nome da scrivere
    accetta: str | None = None     # nuova e rinomina: che cosa va nella cartella, quando ha il nome giusto

    def cestino(self) -> Cartella | None:
        return next((e for e in self.radice.dentro if isinstance(e, Cartella) and e.cestino), None)


def prepara_compito(numero: int, giro: int, caso: random.Random) -> Compito:
    """Le cartelle e il compito di un giro (livelli da 6 in poi, contati da 0). Dal livello del cestino il
    cestino c'è sempre, in fondo alla cartella di partenza."""
    d = livello(numero)
    radice = Cartella(RADICE)
    secondo = giro % 2 == 1
    if d.modo == "riordina":
        radice, da_ordinare = albero_riordina(d, caso)
        return Compito("riordina", radice, da_ordinare=da_ordinare)
    tipo, tastiera = d.modo, False
    if d.modo == "cestino":
        tipo = "ripesca" if secondo else "butta"
    elif d.modo == "tastiera":
        tipo, tastiera = ("taglia" if secondo else "copia"), True
    k = Compito(tipo, radice, tastiera=tastiera, da_ordinare=radice)
    animali = list(ANIMALI)
    caso.shuffle(animali)
    if tipo == "copia":
        k.originale = Cosa("lettera", "invito", nome="invito")
        k.obiettivi = [Cartella(n) for n in caso.sample(AMICI, 2 if secondo and not tastiera else 1)]
        radice.metti(k.originale, *k.obiettivi, disegni(caso))
    elif tipo == "taglia":
        k.meta = Cartella("Album", "foto").metti(*con_i_nomi(foto(animali[0])))
        quante = 2 if secondo and not tastiera else 1
        radice.metti(k.meta, disegni(caso), *con_i_nomi([Cosa("foto", a) for a in animali[1:1 + quante]]))
    elif tipo == "butta":
        radice.metti(disegni(caso), Cartella("Foto", "foto").metti(*con_i_nomi([Cosa("foto", a) for a in animali[:2]])),
                     *con_i_nomi([Cosa("disegno", "scarabocchio") for _ in range(2)]))
    elif tipo == "ripesca":
        cartella = disegni(caso, 2)
        persa = Cosa("disegno", caso.choice([g for g in GIOCATTOLI if g not in {x.soggetto for x in cartella.dentro}]))
        persa.nome = persa.soggetto
        persa.da_dove = cartella
        brutto = Cosa("disegno", "scarabocchio", nome="scarabocchio", da_dove=radice)
        k.elemento, k.meta = persa, cartella
        radice.metti(cartella, Cartella("Foto", "foto").metti(*con_i_nomi([Cosa("foto", a) for a in animali[:2]])))
        radice.metti(Cartella("Cestino", cestino=True).metti(persa, brutto))
    elif tipo == "insieme":
        usati = ["gatto", "cane"] if secondo else ["gatto"]
        sparse = foto("gatto", 3) + (foto("cane", 2) if secondo else [])
        caso.shuffle(sparse)
        radice.metti(*[Cartella(ANIMALI[a][1], a) for a in usati], *con_i_nomi(sparse))
    elif tipo == "nuova":
        animale = "cane" if secondo else "pesce"
        k.nome, k.accetta = ANIMALI[animale][1], animale
        radice.metti(Cartella("Gatti", "gatto").metti(*con_i_nomi(foto("gatto", 2))), disegni(caso, 2),
                     *con_i_nomi(foto(animale, 2)))
    elif tipo == "rinomina":
        if secondo:
            k.elemento = Cosa("foto", "pesce", nome="foto")
            k.nome = "pesce"
            radice.metti(Cartella("Gatti", "gatto").metti(*con_i_nomi(foto("gatto", 2))), disegni(caso, 2), k.elemento)
        else:
            k.elemento = Cartella(NUOVA_CARTELLA).metti(*con_i_nomi(foto("cane", 2)))
            k.nome, k.accetta = "Cani", "cane"
            radice.metti(k.elemento, Cartella("Gatti", "gatto").metti(*con_i_nomi(foto("gatto", 2))), disegni(caso, 2))
    if numero >= CESTINO_DAL and k.cestino() is None:
        radice.metti(Cartella("Cestino", cestino=True))
    return k


class Passo(NamedTuple):
    """La prossima cosa da fare: la frase di Pixellino, dove indica la freccia ("indietro", "vuoto" per lo spazio
    bianco, "menu:Copia" per una riga del menu, o un file, una cartella, una scatola) e il fumetto."""
    frase: str
    valori: dict
    bersaglio: object
    termine: tuple[str, str]

    def chiave(self) -> tuple:
        return (self.frase, tuple(sorted(self.valori.items())))


@dataclass
class MenuTasto:
    """Il menu del tasto destro: le voci (nome, se si può scegliere) su un file, una cartella o lo spazio vuoto."""
    elemento: object               # None: lo spazio bianco della finestra
    voci: list[tuple[str, bool]]
    rett: pygame.Rect

    RIGA = 48

    def righe(self) -> list[tuple[str, bool, pygame.Rect]]:
        return [(nome, attiva, pygame.Rect(self.rett.left + c.z(6), self.rett.top + c.z(8) + i * c.z(self.RIGA),
                                           self.rett.width - c.z(12), c.z(self.RIGA)))
                for i, (nome, attiva) in enumerate(self.voci)]

    def voce_in(self, posizione) -> tuple[str, bool] | None:
        return next(((n, a) for n, a, r in self.righe() if r.collidepoint(posizione)), None)

    def riga(self, nome: str) -> pygame.Rect | None:
        return next((r for n, _a, r in self.righe() if n == nome), None)


@dataclass
class Modifica:
    """Il nome che si sta scrivendo (Rinomina, o la cartella appena fatta)."""
    elemento: object
    testo: str
    tutto: bool = True             # il nome di prima è tutto scelto: la prima lettera lo sostituisce
    nuova: bool = False            # una cartella appena fatta: con Esc si toglie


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


def rett_fumetto() -> pygame.Rect:
    """Il fumetto sopra Pixellino, con il nome del comando."""
    return pygame.Rect(c.z(12), c.ALTO - c.z(330), c.z(208), c.z(112))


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
        self.primo_drag = False         # il primo drag and drop: Pixellino lo chiama per nome
        self.cercata: Cosa | None = None
        self.mouse = (0, 0)
        self._spiegate: tuple[int, set] = (self.livello, set())   # le frasi della guida già dette nel livello
        if self.sfida:
            intro = [self.frasi.testo("sfida-inizio"), self.frasi.testo("cartelle-sfida")]
        else:
            intro = [self.frasi.testo("cartelle-inizio" if self.d.modo == "scatole" else "cartelle-inizio-finestra")]
            if FRASI_DEL_LIVELLO.get(self.livello):           # ripartendo da una cosa nuova, la spiega subito
                if self.livello == 2:                         # le cartelle, la prima volta: lo dice già lei
                    intro = []
                intro.append(self.frasi.testo(FRASI_DEL_LIVELLO[self.livello]))
            elif self.livello == 3:                           # il solo livello senza una cosa nuova nella finestra
                intro.append(self.frasi.testo("cartelle-finestra-ricorda"))
        self.nuovo_livello()
        self.nuovo_giro(intro)

    # --- i giri --------------------------------------------------------------------------------------
    @property
    def d(self) -> Livello:
        return livello(self.livello)

    @property
    def radice(self) -> Cartella:
        return self.compito.radice

    def nuovo_livello(self) -> None:
        """Le cartelle in cui cercare restano le stesse per tutti i giri del livello (si impara dove sono le
        cose, e per cercare la prossima bisogna tornare indietro); negli altri livelli cambiano a ogni giro."""
        self.compito = Compito(self.d.modo, Cartella(RADICE))
        if self.d.modo == "trova":
            self.compito.radice = albero_trova(self.d, self.caso)
        self.qui = self.compito.radice
        self.cercata = None

    def nuovo_giro(self, prima: list[str] | None = None) -> None:
        self.sbagli = 0
        self.festa = 0.0
        self.primo_clic: tuple[object, float, tuple[int, int]] | None = None    # che cosa, quando, dove
        self.premuto: tuple[Cosa, tuple[int, int], tuple[int, int]] | None = None   # cosa, dove, scarto
        self.presa: Cosa | None = None                  # la cosa che si sta trascinando (con le altre scelte)
        self.trascinate: list[Cosa] = []
        self.dove_e_la_presa: tuple[int, int] | None = None
        self.sopra: Cartella | None = None              # la scatola o la cartella sotto le cose trascinate
        self.scelti: list = []                          # i file e le cartelle scelti (azzurri)
        self.solo_questo = None                         # lasciando il tasto senza trascinare, si sceglie solo lui
        self.rettangolo: list | None = None             # il rettangolo per sceglierne tanti: [inizio, fine]
        self.anteprima: tuple[Cosa, float] | None = None
        self.menu: MenuTasto | None = None
        self.modifica: Modifica | None = None
        self.appunti: tuple[str, list[Cosa]] | None = None     # ("copia" o "taglia", le cose)
        self.cartelle_inutili = 0
        self.ultima_azione = self.tempo                 # l'ultimo clic o tasto (per la guida, se resta ferma)
        self.ultimo_evento = self.tempo                 # anche il mouse che si muove
        self.frasi_dette: set = set()
        self.ferma_detta = False
        self.detti_una_volta: set = set()               # le spiegazioni da dire una volta per giro
        self.nuove_nel_giro: set = set()                # i passi spiegati per la prima volta in questo giro
        parti = list(prima or [])
        if self.d.modo == "scatole":
            self.prepara_scatole()
            if not prima:
                parti.append(self.frasi.testo("cartelle-altre-cose"))
        elif self.d.modo == "trova":
            self.cercata = da_cercare(self.radice, self.cercata, self.caso)
            parti.append(self.frasi.testo("cartelle-cerca" if prima else "cartelle-cerca-ancora", cosa=self.cercata.chi()))
        else:
            self.compito = prepara_compito(self.livello, self.giro, self.caso)
            self.qui = self.radice
            parti.append(self.frase_compito())
        passo = self.passo()
        if passo and self.guida_attiva(passo):          # il primo passo, in coda alla spiegazione
            parti.append(self.frasi.testo(passo.frase, **passo.valori))
            self.frasi_dette.add(passo.chiave())
            self.spiegato(passo)
        self.voce.dici(" ".join(p for p in parti if p))

    def frase_compito(self) -> str:
        k = self.compito
        if k.tipo == "riordina":
            return self.frasi.testo("cartelle-riordina", cartella=k.da_ordinare.nome)
        if k.tipo == "copia":
            nomi = [f.nome for f in k.obiettivi]
            dove = f"nella cartella di {nomi[0]}" + (f" e in quella di {nomi[1]}" if len(nomi) > 1 else "")
            return self.frasi.testo("cartelle-copia", dove=dove)
        if k.tipo == "taglia":
            return self.frasi.testo("cartelle-taglia")
        if k.tipo == "butta":
            return self.frasi.testo("cartelle-butta")
        if k.tipo == "ripesca":
            return self.frasi.testo("cartelle-ripesca", cosa=k.elemento.chi().capitalize())
        if k.tipo == "insieme":
            return self.frasi.testo("cartelle-insieme")
        if k.tipo == "nuova":
            return self.frasi.testo("cartelle-nuova", nome=k.nome, gruppo=ANIMALI[k.accetta][3])
        if k.tipo == "rinomina":
            quale = "La cartella dei cani" if isinstance(k.elemento, Cartella) else k.elemento.chi().capitalize()
            return self.frasi.testo("cartelle-rinomina", quale=quale, vecchio=k.elemento.nome, nome=k.nome)
        return ""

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
        self.presa = self.premuto = self.menu = self.modifica = None
        self.trascinate = []
        parti = [self.frasi.testo("brava")]
        if self.d.modo == "trova":
            parti.append(self.frasi.testo("cartelle-trovata", cosa=self.cercata.chi()))
        elif self.compito.tipo == "copia":
            parti.append(self.frasi.testo("cartelle-inviti-fatti"))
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

    def compito_finito(self) -> bool:
        k = self.compito
        if k.tipo == "riordina":
            return not sciolte(k.da_ordinare)
        if k.tipo == "copia":
            return all(any(x.uguale(k.originale) for x in sciolte(f)) for f in k.obiettivi)
        if k.tipo in ("taglia", "insieme"):
            return not sciolte(k.radice)
        if k.tipo == "butta":
            return all(x.madre.cestino for x in k.radice.tutte() if x.soggetto == "scarabocchio")
        if k.tipo == "ripesca":
            return k.elemento.madre is k.meta
        if k.tipo == "nuova":
            return not sciolte(k.radice) and self.cartella_voluta() is not None
        if k.tipo == "rinomina":
            return k.elemento.nome == k.nome
        return False

    def controlla(self) -> bool:
        """Dopo ogni cosa fatta nella finestra: se il compito è finito, la festa (True)."""
        if self.festa == 0 and self.compito_finito():
            self.giro_fatto()
            return True
        return False

    def cartella_voluta(self) -> Cartella | None:
        """Nella cartella nuova: quella con il nome giusto, se c'è già."""
        return next((e for e in sottocartelle(self.radice) if e.nome == self.compito.nome), None)

    # --- la guida di Pixellino -------------------------------------------------------------------------
    def spiegate(self) -> set:
        """Le frasi della guida già dette in questo livello (si ricomincia cambiando livello)."""
        if self._spiegate[0] != self.livello:
            self._spiegate = (self.livello, set())
        return self._spiegate[1]

    def spiegato(self, passo: Passo) -> None:
        """Pixellino ha detto il passo: se nel livello era nuovo, resta guidato (la freccia) per tutto il giro."""
        if passo.frase not in self.spiegate():
            self.spiegate().add(passo.frase)
            self.nuove_nel_giro.add(passo.frase)

    def guida_attiva(self, passo: Passo | None = None) -> bool:
        """Pixellino dice che cosa fare e la freccia lo indica: nel primo giro di un livello con una cosa nuova (e
        sempre nel primo giro di una casella dell'avventura, dove il livello può essere uno mai visto), in tutti i
        giri dei livelli GUIDATI_SEMPRE, in quei livelli anche per un passo che non ha ancora spiegato (passo: se
        manca, quello di adesso), se la bambina è ferma da un po', o dopo tre sbagli. Mai nella sfida."""
        if self.sfida or self.festa > 0:
            return False
        guidato = self.livello in GUIDATI or self.casella_avventura is not None
        if guidato and (self.giro == 0 or self.livello in GUIDATI_SEMPRE):
            return True
        if self.tempo - self.ultima_azione >= GUIDA_DOPO_S or self.sbagli >= SBAGLI_PER_AIUTO:
            return True
        passo = passo or self.passo()
        if not guidato or passo is None:
            return False
        return passo.frase not in self.spiegate() or passo.frase in self.nuove_nel_giro

    def aiuto(self) -> object | None:
        """Dove indica la freccia, quando la guida c'è."""
        passo = self.passo()
        return passo.bersaglio if passo and self.guida_attiva(passo) else None

    def verso(self, meta: Cartella) -> Passo | None:
        """Per arrivare nella cartella 'meta': aprire la prossima cartella della strada, o tornare indietro."""
        if self.qui is meta:
            return None
        strada = meta.percorso()
        if self.qui in strada:
            prossima = strada[strada.index(self.qui) + 1]
            if prossima.cestino:
                return Passo("cartelle-guida-apri-cestino", {}, prossima, ("Doppio clic", "apre il cestino"))
            return Passo("cartelle-guida-apri", {"cartella": prossima.nome}, prossima, ("Doppio clic", "apre la cartella"))
        return Passo("cartelle-guida-indietro", {}, "indietro", ("Indietro", "torna dove eri"))

    def passo_incolla(self) -> Passo:
        if self.compito.tastiera:
            return Passo("cartelle-guida-ctrl-v", {}, "vuoto", ("Ctrl + V", "Incolla"))
        return Passo("cartelle-guida-incolla", {}, "vuoto", ("Tasto destro", "sullo spazio bianco"))

    def passo_prendi(self, cosa: Cosa, tasto_x: bool = False) -> Passo:
        """Copiare (o tagliare) una cosa: con il tasto destro, o nei livelli della tastiera sceglierla e Ctrl+C."""
        if self.compito.tastiera:
            if cosa not in self.scelti:
                return Passo("cartelle-guida-scegli-file", {"cosa": cosa.chi()}, cosa, ("Un clic", "sceglie il file"))
            if tasto_x:
                return Passo("cartelle-guida-ctrl-x", {}, cosa, ("Ctrl + X", "Taglia"))
            return Passo("cartelle-guida-ctrl-c", {}, cosa, ("Ctrl + C", "Copia"))
        return Passo("cartelle-guida-tasto-destro", {"cosa": cosa.chi()}, cosa, ("Tasto destro", "apre il menu"))

    def voce_giusta(self) -> str | None:
        """Con il menu aperto: la voce che serve adesso (None se questo menu non serve)."""
        k, menu = self.compito, self.menu
        cosa = menu.elemento
        appunti = self.appunti[1] if self.appunti else []
        if k.tipo == "copia":
            if cosa is k.originale and not any(x.uguale(k.originale) for x in appunti):
                return "Copia"
            if cosa is None and appunti and self.qui in k.obiettivi:
                return "Incolla"
        elif k.tipo == "taglia":
            if isinstance(cosa, Cosa) and cosa.madre is k.radice:
                return "Taglia"
            if cosa is None and appunti and self.qui is k.meta:
                return "Incolla"
        elif k.tipo == "butta" and isinstance(cosa, Cosa) and cosa.soggetto == "scarabocchio" and not cosa.madre.cestino:
            return "Elimina"
        elif k.tipo == "ripesca" and cosa is k.elemento:
            return "Ripristina"
        elif k.tipo == "nuova" and cosa is None and self.cartella_voluta() is None:
            return NUOVA_CARTELLA
        elif k.tipo == "rinomina" and cosa is k.elemento:
            return "Rinomina"
        return None

    def passo(self) -> Passo | None:
        """La prossima cosa da fare, guardando com'è adesso il gioco (None se non c'è niente da dire)."""
        if self.festa > 0:
            return None
        k = self.compito
        if self.d.modo == "scatole":
            if self.presa is not None:
                giusta = next(s for s in self.scatole if va_in(self.presa, s))
                return Passo("cartelle-guida-lascia", {"dove": TIPI[self.presa.tipo][3]}, giusta, DRAG)
            if self.sparse:
                return Passo("cartelle-guida-prendi", {}, self.sparse[0], DRAG)
            return None
        if self.modifica is not None:
            return Passo("cartelle-guida-scrivi", {"nome": k.nome or self.modifica.testo}, self.modifica.elemento,
                         ("Invio", "conferma il nome"))
        if self.menu is not None:
            voce = self.voce_giusta()
            if voce:
                return Passo("cartelle-guida-scegli", {"voce": voce}, f"menu:{voce}", TERMINI[voce])
            return Passo("cartelle-guida-chiudi-menu", {}, None, ("Menu", "tocca fuori per chiuderlo"))
        if self.d.modo == "trova":
            qui = next((e for e in sciolte(self.qui) if e.uguale(self.cercata)), None)
            if qui is not None:
                return Passo("cartelle-guida-apri-file", {"cosa": self.cercata.chi()}, qui, ("Doppio clic", "apre il file"))
            return self.verso(next(x.madre for x in self.radice.tutte() if x.uguale(self.cercata)))
        if k.tipo == "riordina":
            if not sciolte(k.da_ordinare):
                return None
            if self.presa is not None and self.qui is k.da_ordinare:
                giusta = next(f for f in sottocartelle(k.da_ordinare) if va_in(self.presa, f))
                return Passo("cartelle-guida-lascia-cartella", {"cartella": giusta.nome}, giusta, DRAG)
            return self.verso(k.da_ordinare) or Passo("cartelle-guida-trascina", {}, sciolte(k.da_ordinare)[0], DRAG)
        if k.tipo == "copia":
            rimaste = [f for f in k.obiettivi if not any(x.uguale(k.originale) for x in sciolte(f))]
            if not rimaste:
                return None
            if self.appunti and any(x.uguale(k.originale) for x in self.appunti[1]):
                return self.passo_incolla() if self.qui in rimaste else self.verso(rimaste[0])
            return self.verso(k.originale.madre) or self.passo_prendi(k.originale)
        if k.tipo == "taglia":
            if self.appunti and self.appunti[0] == "taglia":
                return self.verso(k.meta) or self.passo_incolla()
            if not sciolte(k.radice):
                return None
            if self.presa is not None and self.qui is k.radice:
                return Passo("cartelle-guida-lascia-cartella", {"cartella": k.meta.nome}, k.meta, DRAG)
            return self.verso(k.radice) or self.passo_prendi(sciolte(k.radice)[0], tasto_x=True)
        if k.tipo == "butta":
            brutti = [x for x in k.radice.tutte() if x.soggetto == "scarabocchio" and not x.madre.cestino]
            if not brutti:
                return None
            if self.presa is not None and self.presa.soggetto == "scarabocchio":
                return Passo("cartelle-guida-lascia-cestino", {}, k.cestino(), DRAG)
            return self.verso(brutti[0].madre) or Passo("cartelle-guida-butta", {}, brutti[0], ("Drag & drop", "nel cestino"))
        if k.tipo == "ripesca":
            if k.elemento.madre is k.meta:
                return None
            return self.verso(k.elemento.madre) or Passo("cartelle-guida-tasto-destro", {"cosa": k.elemento.chi()},
                                                         k.elemento, ("Tasto destro", "apre il menu"))
        if k.tipo == "insieme":
            restano = sciolte(k.radice)
            if not restano:
                return None
            if self.presa is not None and self.qui is k.radice:
                giusta = next(f for f in sottocartelle(k.radice) if va_in(self.presa, f))
                return Passo("cartelle-guida-lascia-tutte", {"cartella": giusta.nome}, giusta, ("Drag & drop", "tutte insieme"))
            fuori = self.verso(k.radice)
            if fuori:
                return fuori
            animale = restano[0].soggetto
            gruppo = [x for x in restano if x.soggetto == animale]
            cartella = next(f for f in sottocartelle(k.radice) if f.accetta == animale)
            scelte = [x for x in gruppo if x in self.scelti]
            if len(scelte) < len(gruppo):
                altra = next(x for x in gruppo if x not in self.scelti)
                if not scelte:
                    return Passo("cartelle-guida-prima-foto", {"gruppo": ANIMALI[animale][2]}, altra,
                                 ("Un clic", "sceglie una foto"))
                return Passo("cartelle-guida-ctrl-clic", {"gruppo": ANIMALI[animale][2]}, altra,
                             ("Ctrl + clic", "ne sceglie tante"))
            return Passo("cartelle-guida-trascina-tutte", {"cartella": cartella.nome}, scelte[0],
                         ("Drag & drop", "tutte insieme"))
        if k.tipo == "nuova":
            cartella = self.cartella_voluta()
            if cartella is None:
                return self.verso(k.radice) or Passo("cartelle-guida-nuova", {}, "vuoto", ("Tasto destro", NUOVA_CARTELLA))
            if not sciolte(k.radice):
                return None
            if self.presa is not None and self.qui is k.radice:
                return Passo("cartelle-guida-lascia-cartella", {"cartella": cartella.nome}, cartella, DRAG)
            return self.verso(k.radice) or Passo("cartelle-guida-trascina-dentro", {"cartella": cartella.nome},
                                                 sciolte(k.radice)[0], DRAG)
        if k.tipo == "rinomina":
            if k.elemento.nome == k.nome:
                return None
            quale = f"la cartella {k.elemento.nome}" if isinstance(k.elemento, Cartella) else k.elemento.chi()
            return self.verso(k.elemento.madre) or Passo("cartelle-guida-rinomina", {"quale": quale}, k.elemento,
                                                         ("Tasto destro", "Rinomina"))
        return None

    def termine(self) -> tuple[str, str] | None:
        """Le parole nel fumetto: il comando che si sta usando, o quello che serve adesso."""
        if self.presa is not None:
            return ("Drag & drop", "tutte insieme" if len(self.trascinate) > 1 else "trascina e lascia")
        if self.rettangolo is not None:
            return ("Rettangolo", "ne sceglie tante")
        passo = self.passo()
        if passo:
            return passo.termine
        if self.d.modo == "trova":
            return ("Doppio clic", "apre")
        return None

    def guida(self) -> None:
        """Pixellino dice il passo nuovo (una volta per giro, o di nuovo se la bambina resta ferma), quando ha
        finito di parlare e il mouse è fermo da un momento."""
        if self.voce.sta_parlando() or self.tempo - self.ultimo_evento < PAUSA_GUIDA_S:
            return
        passo = self.passo()
        if passo is None or not self.guida_attiva(passo):
            return
        ferma = self.tempo - self.ultima_azione >= GUIDA_DOPO_S
        if passo.chiave() not in self.frasi_dette or (ferma and not self.ferma_detta):
            self.frasi_dette.add(passo.chiave())
            self.spiegato(passo)
            self.ferma_detta = self.ferma_detta or ferma
            self.voce.dici(self.frasi.testo(passo.frase, **passo.valori))

    def una_volta(self, id_frase: str, **valori) -> None:
        """Una spiegazione da dire solo la prima volta nel giro."""
        if id_frase not in self.detti_una_volta:
            self.detti_una_volta.add(id_frase)
            self.voce.dici(self.frasi.testo(id_frase, **valori))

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
        """Il file o la cartella sotto il mouse (le cose trascinate non contano)."""
        if self.nella_finestra():
            if not contenuto().collidepoint(posizione):
                return None
            for elemento, cella in self.icone():
                if elemento not in self.trascinate and self.rett_icona(cella).collidepoint(posizione):
                    return elemento
            return None
        for cosa in reversed(self.sparse):
            if cosa is not self.presa and cosa.rett.collidepoint(posizione):
                return cosa
        return None

    def scatola_in(self, posizione) -> Cartella | None:
        """Dove si lascia una cosa trascinata: una scatola, o nella finestra una cartella (o il cestino)."""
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

    def rett_bersaglio(self, bersaglio) -> pygame.Rect | None:
        """Il riquadro che indica la freccia della guida."""
        if bersaglio is None:
            return None
        if bersaglio == "indietro":
            return rett_indietro()
        if bersaglio == "vuoto":                  # la prima cella libera della finestra
            return self.rett_icona(posti_icone(len(self.qui.dentro) + 1)[-1])
        if isinstance(bersaglio, str) and bersaglio.startswith("menu:"):
            return self.menu.riga(bersaglio[5:]) if self.menu else None
        if not self.nella_finestra():
            return bersaglio.rett
        cella = next((r for e, r in self.icone() if e is bersaglio), None)
        return self.rett_icona(cella) if cella else None

    # --- il mouse e la tastiera ------------------------------------------------------------------------
    def guida_da_ripetere(self) -> str | None:
        """La barra spaziatrice: che cosa si deve fare (la cosa da cercare, o il compito) e il passo di adesso,
        come nella guida (niente passo nella sfida)."""
        if self.festa > 0:
            return super().guida_da_ripetere()
        if self.d.modo == "scatole":
            compito = ""
        elif self.d.modo == "trova":
            compito = self.frasi.testo("cartelle-cerca-ancora", cosa=self.cercata.chi())
        else:
            compito = self.frase_compito()
        passo = None if self.sfida else self.passo()
        parti = [compito, self.frasi.testo(passo.frase, **passo.valori) if passo else ""]
        return " ".join(p for p in parti if p) or super().guida_da_ripetere()

    def spazio(self) -> bool:
        """Mentre si scrive il nome di una cartella lo spazio è una lettera."""
        return self.modifica is None and super().spazio()

    def gestisci(self, evento: pygame.event.Event) -> None:
        if evento.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
            self.ultima_azione = self.ultimo_evento = self.tempo
            self.ferma_detta = False
        elif evento.type == pygame.MOUSEMOTION:
            self.ultimo_evento = self.tempo
            self.mouse = evento.pos
        if self.modifica is not None and self.festa == 0:      # si sta scrivendo un nome
            if evento.type == pygame.KEYDOWN:
                self.tasto_nome(evento)
                return
            if evento.type == pygame.MOUSEBUTTONDOWN:          # un clic fuori conferma il nome
                self.conferma_nome()
                if self.modifica is not None:
                    return
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE and self.menu is not None:
            self.menu = None                                   # Esc chiude il menu, non il gioco
            return
        super().gestisci(evento)
        if self.fine or self.festa > 0:
            return
        if evento.type == pygame.KEYDOWN and self.nella_finestra():
            self.tasto(evento)
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            self.premi(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 3 and self.nella_finestra():
            self.premi_destro(evento.pos)
        elif evento.type == pygame.MOUSEMOTION:
            self.muovi(evento.pos)
        elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            self.lascia(evento.pos)

    def tasto(self, evento: pygame.event.Event) -> None:
        """La tastiera nella finestra: Backspace torna indietro; dal livello della tastiera Ctrl+C, Ctrl+X e
        Ctrl+V; con il cestino Canc; con Rinomina F2."""
        ctrl = evento.mod & pygame.KMOD_CTRL
        if evento.key == pygame.K_BACKSPACE:
            self.indietro()
        elif ctrl and self.livello >= TASTI_DAL and evento.key in (pygame.K_c, pygame.K_x, pygame.K_v):
            if evento.key == pygame.K_v:
                self.incolla()
                return
            cose = [e for e in self.scelti if isinstance(e, Cosa)]
            if not cose:
                self.voce.dici(self.frasi.testo("cartelle-scegli-prima"))
            elif evento.key == pygame.K_c:
                self.copia(cose)
            else:
                self.taglia(cose)
        elif evento.key == pygame.K_DELETE and self.livello >= CESTINO_DAL:
            cose = [e for e in self.scelti if isinstance(e, Cosa)]
            if cose:
                self.elimina(cose)
        elif evento.key == pygame.K_F2 and self.livello >= RINOMINA_DAL and len(self.scelti) == 1:
            self.inizia_nome(self.scelti[0])

    def premi(self, posizione) -> None:
        self.anteprima = None
        if self.menu is not None:                  # con il menu aperto: una voce, o fuori lo chiude
            menu, self.menu = self.menu, None
            voce = menu.voce_in(posizione)
            if voce:
                self.scegli_voce(voce[0], voce[1], menu.elemento)
            return
        if self.nella_finestra():
            if rett_indietro().collidepoint(posizione):
                self.indietro()
                return
            for cartella, r in self.segmenti_percorso():
                if r.collidepoint(posizione):
                    self.vai(cartella)
                    return
        elemento = self.elemento_in(posizione)
        if not self.nella_finestra():               # nella cameretta si prendono le cose e basta
            if elemento is not None:
                self.prendi(elemento, posizione)
            return
        ctrl = bool(pygame.key.get_mods() & pygame.KMOD_CTRL) and self.livello >= INSIEME_DAL
        if elemento is None:
            if not ctrl:
                self.scelti = []
            self.primo_clic = None
            if self.livello >= INSIEME_DAL and contenuto().collidepoint(posizione):
                self.rettangolo = [posizione, posizione]
            return
        if ctrl:                                    # Ctrl+clic: si aggiunge o si toglie dalla scelta
            if elemento in self.scelti:
                self.scelti.remove(elemento)
            else:
                self.scelti.append(elemento)
            self.primo_clic = None
        else:
            if elemento in self.scelti and len(self.scelti) > 1:
                self.solo_questo = elemento         # forse le trascina tutte: si vede quando lascia il tasto
            else:
                self.scelti = [elemento]
            primo = self.primo_clic
            if primo and primo[0] is elemento and self.tempo - primo[1] <= DOPPIO_S and \
                    math.dist(primo[2], posizione) <= c.z(MUOVERSI):
                self.primo_clic = None
                self.apri(elemento)
                return
            self.primo_clic = (elemento, self.tempo, posizione)
        if isinstance(elemento, Cosa) and elemento in self.scelti and self.si_trascina():
            centro = self.centro_icona(next(r for e, r in self.icone() if e is elemento))
            self.premuto = (elemento, posizione, (posizione[0] - centro[0], posizione[1] - centro[1]))

    def si_trascina(self) -> bool:
        return self.livello >= TRASCINA_DAL and self.d.modo != "trova"

    def premi_destro(self, posizione) -> None:
        """Il tasto destro apre il menu (dal livello di Copia): su un file, una cartella o lo spazio bianco."""
        self.anteprima = None
        self.primo_clic = None
        if self.livello < MENU_DAL or not contenuto().collidepoint(posizione):
            self.menu = None
            return
        elemento = self.elemento_in(posizione)
        if elemento is not None and elemento not in self.scelti:
            self.scelti = [elemento]
        voci = self.voci_menu(elemento)
        r = pygame.Rect(posizione[0], posizione[1], c.z(250), c.z(16) + len(voci) * c.z(MenuTasto.RIGA))
        r.clamp_ip(contenuto())
        self.menu = MenuTasto(elemento, voci, r)

    def permesso(self, voce: str) -> bool:
        """In un giro per copiare non si taglia, e viceversa: così si impara la differenza."""
        tipo = self.compito.tipo
        return not (tipo == "copia" and voce == "Taglia" or tipo == "taglia" and voce == "Copia")

    def voci_menu(self, elemento) -> list[tuple[str, bool]]:
        if elemento is None:
            voci = [("Incolla", bool(self.appunti))]
            if self.livello >= NUOVA_DAL and not self.qui.cestino:
                voci.append((NUOVA_CARTELLA, True))
            return voci
        if isinstance(elemento, Cartella):
            if elemento.cestino or self.livello < RINOMINA_DAL:
                return [("Apri", True)]
            return [("Apri", True), ("Rinomina", True)]
        if elemento.madre.cestino:
            return [("Ripristina", True)]
        voci = [("Apri", True)]
        if self.livello >= TAGLIA_DAL:
            voci.append(("Taglia", self.permesso("Taglia")))
        voci.append(("Copia", self.permesso("Copia")))
        if self.livello >= CESTINO_DAL:
            voci.append(("Elimina", True))
        if self.livello >= RINOMINA_DAL:
            voci.append(("Rinomina", True))
        return voci

    def file_scelti(self, elemento) -> list[Cosa]:
        """I file su cui fare un comando: tutti quelli scelti, se 'elemento' è fra loro."""
        if elemento in self.scelti:
            return [e for e in self.scelti if isinstance(e, Cosa)]
        return [elemento] if isinstance(elemento, Cosa) else []

    def scegli_voce(self, voce: str, attiva: bool, elemento) -> None:
        if not attiva:                             # una voce grigia: perché non si può
            frase = {"Taglia": "cartelle-usa-copia", "Copia": "cartelle-usa-taglia"}.get(voce, "cartelle-niente-da-incollare")
            self.voce.dici(self.frasi.testo(frase))
            return
        if voce == "Apri":
            self.apri(elemento)
        elif voce == "Copia":
            self.copia(self.file_scelti(elemento))
        elif voce == "Taglia":
            self.taglia(self.file_scelti(elemento))
        elif voce == "Incolla":
            self.incolla()
        elif voce == "Elimina":
            self.elimina(self.file_scelti(elemento))
        elif voce == "Ripristina":
            self.ripristina(elemento)
        elif voce == "Rinomina":
            self.inizia_nome(elemento)
        elif voce == NUOVA_CARTELLA:
            self.nuova_cartella()

    def prendi(self, cosa: Cosa, posizione) -> None:
        self.presa = cosa
        self.trascinate = [cosa]
        self.premuto = (cosa, posizione, (posizione[0] - cosa.rett.centerx, posizione[1] - cosa.rett.centery))
        self.sparse.remove(cosa)            # sopra le altre
        self.sparse.append(cosa)

    def muovi(self, posizione) -> None:
        if self.rettangolo is not None:
            self.rettangolo[1] = posizione
            return
        if self.premuto is None:
            return
        cosa, da, _scarto = self.premuto
        if self.presa is None and math.dist(da, posizione) > c.z(MUOVERSI):
            self.presa = cosa                       # nella finestra: si è mosso tenendo premuto
            self.trascinate = [cosa] + [e for e in self.scelti if isinstance(e, Cosa) and e is not cosa]
            self.primo_clic = self.solo_questo = None
        if self.presa is not None:
            self.dove_e_la_presa = posizione
            if not self.nella_finestra():
                cosa.rett.center = (posizione[0] - self.premuto[2][0], posizione[1] - self.premuto[2][1])
            self.sopra = self.scatola_in(posizione)

    def lascia(self, posizione) -> None:
        if self.rettangolo is not None:            # il rettangolo: si scelgono le icone che tocca
            inizio, fine = self.rettangolo
            self.rettangolo = None
            area = pygame.Rect(min(inizio[0], fine[0]), min(inizio[1], fine[1]),
                               abs(fine[0] - inizio[0]), abs(fine[1] - inizio[1]))
            if area.width > c.z(6) or area.height > c.z(6):
                presi = [e for e, cella in self.icone() if self.rett_icona(cella).colliderect(area)]
                self.scelti = list(dict.fromkeys(self.scelti + presi))
            return
        cose, presa = self.trascinate, self.presa
        self.premuto, self.presa, self.dove_e_la_presa, self.sopra = None, None, None, None
        self.trascinate = []
        if presa is None:
            if self.solo_questo is not None:       # un clic su uno dei tanti scelti: adesso solo lui
                self.scelti = [self.solo_questo]
            self.solo_questo = None
            return
        scatola = self.scatola_in(posizione)
        if not self.nella_finestra():
            if scatola is not None:
                self.metti(presa, scatola)
            else:                                   # lasciata sul pavimento: resta lì
                presa.rett.clamp_ip(pygame.Rect(c.z(200), c.z(130), c.LARGO - c.z(200), c.ALTO - c.z(130)))
                presa.casa = presa.rett.copy()
            return
        if scatola is not None and scatola is not self.qui:
            self.metti_nella_cartella(cose, scatola)

    def metti(self, cosa: Cosa, scatola: Cartella) -> None:
        """Nella cameretta: una cosa lasciata sopra una scatola; se è la sua ci va, altrimenti torna fuori."""
        if va_in(cosa, scatola):
            scatola.salta = SALTA_S
            self.sparse.remove(cosa)
            scatola.metti(cosa)
            if not self.sparse:
                self.giro_fatto()
            else:
                self.primo_drag_fatto()
            return
        cosa.rett = cosa.casa.copy()
        self.sbaglia(self.frasi.testo("cartelle-sbagliata-scatola", cosa=cosa.chi().capitalize(),
                                      dove=TIPI[cosa.tipo][3]))

    def primo_drag_fatto(self) -> None:
        """Il primo drag and drop riuscito: Pixellino gli dà il suo nome (solo nella cameretta)."""
        if not self.primo_drag and self.livello < 2:
            self.primo_drag = True
            self.voce.dici(self.frasi.testo("cartelle-primo-drag"))

    def metti_nella_cartella(self, cose: list[Cosa], cartella: Cartella) -> None:
        """Nella finestra: le cose trascinate su una cartella. Ci vanno quelle che ci stanno; le altre restano
        dov'erano, con un indizio. Sul cestino si buttano."""
        if cartella.cestino:
            self.elimina(cose)
            return
        if self.compito.tipo == "copia":           # trascinando si sposta: qui si impara a copiare
            self.voce.dici(self.frasi.testo("cartelle-copia-non-trascinare"))
            return
        giuste = [x for x in cose if va_in(x, cartella)]
        sbagliate = [x for x in cose if not va_in(x, cartella)]
        for cosa in giuste:
            cosa.nome = nome_libero(cartella, cosa.nome)
            cartella.metti(cosa)
            if cosa in self.scelti:
                self.scelti.remove(cosa)
        if giuste:
            cartella.salta = SALTA_S
        if sbagliate:
            cosa = sbagliate[0]
            giusta = next((f for f in sottocartelle(self.qui) if va_in(cosa, f)), None)
            if giusta is not None:
                testo = self.frasi.testo("cartelle-sbagliata", cosa=cosa.chi().capitalize(), dove=giusta.nome)
            else:
                testo = self.frasi.testo("cartelle-non-va-qui", cosa=cosa.chi().capitalize(), dove=cartella.nome)
            self.sbaglia(testo)
            return
        if self.controlla():
            return
        k = self.compito
        if k.tipo == "insieme" and len(giuste) == 1 and any(x.soggetto == giuste[0].soggetto for x in sciolte(self.qui)):
            self.una_volta("cartelle-insieme-consiglio")

    def sbaglia(self, testo: str) -> None:
        self.sbagli += 1
        if self.sbagli == SBAGLI_PER_AIUTO and not self.sfida:
            testo += " " + self.frasi.testo("cartelle-aiuto")
        self.voce.dici(testo)

    # --- i comandi ---------------------------------------------------------------------------------------
    def apri(self, elemento) -> None:
        """Il doppio clic (o Apri): una cartella si apre (ci si entra), un file si apre e si vede grande."""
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
                self.compito.radice = albero_trova(self.d, self.caso)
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
        self.scelti, self.primo_clic, self.anteprima, self.menu = [], None, None, None
        if self.d.modo == "trova" and self.cercata and not any(x.uguale(self.cercata) for x in cartella.tutte()):
            self.cartelle_inutili += 1
            if self.cartelle_inutili % 2 == 0:     # due cartelle senza niente: conta come uno sbaglio
                self.sbagli += 1
                if self.sbagli == SBAGLI_PER_AIUTO and not self.sfida:
                    self.voce.dici(self.frasi.testo("cartelle-aiuto"))

    def indietro(self) -> None:
        if self.qui.madre is not None:
            self.vai(self.qui.madre)

    def copia(self, cose: list[Cosa]) -> None:
        if not cose:
            return
        if not self.permesso("Copia"):
            self.voce.dici(self.frasi.testo("cartelle-usa-taglia"))
            return
        self.appunti = ("copia", list(cose))
        self.una_volta("cartelle-copiato")

    def taglia(self, cose: list[Cosa]) -> None:
        if not cose:
            return
        if not self.permesso("Taglia"):
            self.voce.dici(self.frasi.testo("cartelle-usa-copia"))
            return
        self.appunti = ("taglia", list(cose))
        self.una_volta("cartelle-tagliato")

    def incolla(self) -> None:
        """Incolla nella cartella aperta: una copia nuova (e negli appunti resta), o la cosa tagliata che si
        sposta (e gli appunti si vuotano)."""
        if not self.appunti:
            self.voce.dici(self.frasi.testo("cartelle-niente-da-incollare"))
            return
        if self.qui.cestino:
            self.voce.dici(self.frasi.testo("cartelle-incolla-cestino"))
            return
        modo, cose = self.appunti
        dove = self.qui
        sbagliate = [x for x in cose if dove.accetta is not None and not va_in(x, dove)]
        if sbagliate:
            self.sbaglia(self.frasi.testo("cartelle-non-va-qui", cosa=sbagliate[0].chi().capitalize(), dove=dove.nome))
            return
        for cosa in cose:
            if modo == "copia":
                dove.metti(Cosa(cosa.tipo, cosa.soggetto, nome=nome_libero(dove, cosa.nome)))
            elif cosa.madre is not dove:
                cosa.nome = nome_libero(dove, cosa.nome)
                dove.metti(cosa)
        if modo == "taglia":
            self.appunti = None
        if not self.controlla():
            self.voce.dici(self.frasi.testo("cartelle-incollato-copia" if modo == "copia" else "cartelle-incollato-taglia"))

    def elimina(self, cose: list[Cosa]) -> None:
        """Nel cestino: solo gli scarabocchi (le altre cose servono)."""
        cestino = self.compito.cestino()
        cose = [x for x in cose if not x.madre.cestino]
        if cestino is None or not cose:
            return
        utile = next((x for x in cose if x.soggetto != "scarabocchio"), None)
        if utile is not None:
            self.sbaglia(self.frasi.testo("cartelle-non-buttare", cosa=utile.chi()))
            return
        for cosa in cose:
            cosa.da_dove = cosa.madre
            cestino.metti(cosa)
            if cosa in self.scelti:
                self.scelti.remove(cosa)
        cestino.salta = SALTA_S
        if not self.controlla():
            self.una_volta("cartelle-buttato")

    def ripristina(self, cosa: Cosa) -> None:
        dove = cosa.da_dove or self.radice
        cosa.da_dove = None
        cosa.nome = nome_libero(dove, cosa.nome)
        dove.metti(cosa)
        if cosa in self.scelti:
            self.scelti.remove(cosa)
        if not self.controlla():
            self.voce.dici(self.frasi.testo("cartelle-ripristinato"))

    def nuova_cartella(self) -> None:
        cartella = Cartella(nome_libero(self.qui, NUOVA_CARTELLA))
        self.qui.metti(cartella)
        self.scelti = [cartella]
        self.modifica = Modifica(cartella, cartella.nome, nuova=True)

    def inizia_nome(self, elemento) -> None:
        self.scelti = [elemento]
        self.modifica = Modifica(elemento, elemento.nome)

    def tasto_nome(self, evento: pygame.event.Event) -> None:
        """Mentre si scrive un nome: le lettere, Backspace, Invio per confermare, Esc per lasciare stare."""
        m = self.modifica
        if evento.key == pygame.K_ESCAPE:
            if m.nuova:                            # la cartella appena fatta non c'è più
                self.qui.dentro.remove(m.elemento)
                self.scelti = []
            self.modifica = None
        elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.conferma_nome()
        elif evento.key == pygame.K_BACKSPACE:
            m.testo = "" if m.tutto else m.testo[:-1]
            m.tutto = False
        elif evento.unicode and evento.unicode.isprintable() and not evento.mod & pygame.KMOD_CTRL:
            if m.tutto:
                m.testo, m.tutto = "", False
            if len(m.testo) < NOME_MASSIMO:
                m.testo += evento.unicode

    def conferma_nome(self) -> None:
        """Il nome scritto: se il compito ne vuole uno, deve essere quello (maiuscole o no fa lo stesso)."""
        m, k = self.modifica, self.compito
        testo = " ".join(m.testo.split())
        if not testo:
            self.voce.dici(self.frasi.testo("cartelle-nome-vuoto"))
            return
        voluto = None
        if k.tipo == "nuova" and m.nuova and self.cartella_voluta() is None or k.tipo == "rinomina" and m.elemento is k.elemento:
            voluto = k.nome
        if voluto and testo.lower() != voluto.lower():
            self.sbaglia(self.frasi.testo("cartelle-nome-diverso", scritto=testo, nome=voluto))
            return
        if nome_libero(m.elemento.madre, testo, tranne=m.elemento) != testo:
            self.voce.dici(self.frasi.testo("cartelle-nome-doppio"))
            return
        m.elemento.nome = voluto or testo
        if voluto and isinstance(m.elemento, Cartella) and k.accetta:
            m.elemento.accetta = k.accetta         # con il nome giusto ci vanno le sue foto
        self.modifica = None
        if not self.controlla():
            self.voce.dici(self.frasi.testo("cartelle-nome-fatto", nome=m.elemento.nome))

    # --- il tempo ------------------------------------------------------------------------------------
    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        for scatola in (self.scatole if self.d.modo == "scatole" else sottocartelle(self.qui)):
            scatola.salta = max(0.0, scatola.salta - secondi)
        if self.anteprima:
            cosa, resta = self.anteprima
            self.anteprima = (cosa, resta - secondi) if resta > secondi else None
        if self.primo_clic and self.tempo - self.primo_clic[1] > DOPPIO_S and self.presa is None:
            # era un clic solo: va bene per scegliere; ma se c'era da aprire, Pixellino ricorda i due clic
            toccato, self.primo_clic = self.primo_clic[0], None
            passo = self.passo()
            if passo and passo.frase in FRASI_APRIRE and passo.bersaglio is toccato and \
                    self.tempo - self.ultimo_un_clic >= UN_CLIC_S:
                self.ultimo_un_clic = self.tempo
                self.voce.dici(self.frasi.testo("cartelle-un-clic"))
        if self.festa > 0:
            self.festa = self.scorri(self.festa, secondi)
            if self.festa <= 0:
                self.festa = 0.0
                self.dopo_la_festa()
        else:
            self.guida()

    # --- il disegno ----------------------------------------------------------------------------------
    def disegna(self, schermo: pygame.Surface) -> None:
        if self.nella_finestra():
            schermo.fill(MURO)
            self._finestra(schermo)
        else:
            self._stanza(schermo)
        self._freccia(schermo)
        self._pixellino(schermo)
        self._fumetto(schermo)
        self._testata(schermo)

    def salto(self, alto: int = 12) -> int:
        return abs(round(math.sin(self.tempo * 9) * c.z(alto)))

    def icona(self, schermo: pygame.Surface, elemento, centro: tuple[int, int], g: int, aperta=False) -> pygame.Rect:
        """L'icona di un file o di una cartella; nei disegni e nelle foto, la figura dentro."""
        if isinstance(elemento, Cartella):
            if elemento.cestino:
                nome = "cestino-pieno" if elemento.dentro else "cestino"
            else:
                nome = "cartella-aperta" if aperta else "cartella"
            figura = self.risorse.sprite(nome, g)
            r = figura.get_rect(center=centro)
            schermo.blit(figura, r)
            return r
        figura = self.risorse.sprite(TIPI[elemento.tipo][0], g)
        r = figura.get_rect(center=centro)
        schermo.blit(figura, r)
        nome_figura = elemento.figura()
        if nome_figura:
            # lo spazio per la figura, in pixel del disegno (grafica/pixellino.py: foglio e foto)
            x0, y0, x1, y1 = (3, 4, 22, 26) if elemento.tipo == "disegno" else (4, 4, 23, 19)
            dentro = pygame.Rect(r.left + x0 * g, r.top + y0 * g, (x1 - x0 + 1) * g, (y1 - y0 + 1) * g)
            w, h = self.risorse.griglia(nome_figura)
            volte = max(1, min(dentro.width // w, dentro.height // h))
            piccola = self.risorse.sprite(nome_figura, volte)
            vecchia = schermo.get_clip()
            schermo.set_clip(dentro.clip(vecchia) if vecchia else dentro)
            schermo.blit(piccola, piccola.get_rect(center=dentro.center))
            schermo.set_clip(vecchia)
        return r

    def _stanza(self, schermo: pygame.Surface) -> None:
        schermo.fill(MURO)
        alto = c.z(130)
        schermo.fill((236, 205, 160), (0, alto, c.LARGO, c.ALTO - alto))     # il pavimento a doghe
        for k, y in enumerate(range(alto, c.ALTO, c.z(48))):
            pygame.draw.line(schermo, (214, 178, 128), (0, y), (c.LARGO, y), max(1, c.z(3)))
            for x in range((k % 2) * c.z(160), c.LARGO, c.z(320)):
                pygame.draw.line(schermo, (214, 178, 128), (x, y), (x, y + c.z(48)), max(1, c.z(3)))
        g = c.pixel(5)
        for scatola in self.scatole:
            r = scatola.rett.copy()
            if scatola.salta > 0:
                r.y -= self.salto()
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
        pygame.draw.rect(schermo, (160, 190, 210), f.move(c.z(8), c.z(8)), border_radius=c.z(18))
        pygame.draw.rect(schermo, c.BIANCO, f, border_radius=c.z(18))
        titolo = pygame.Rect(f.left, f.top, f.width, c.z(TITOLO))
        pygame.draw.rect(schermo, c.AZZURRO, titolo, border_top_left_radius=c.z(18), border_top_right_radius=c.z(18))
        piccola = self.risorse.sprite("cestino" if self.qui.cestino else "cartella", c.pixel(1))
        larga_nome = self.risorse.carattere(24).size(self.qui.nome)[0]
        larga = piccola.get_width() + c.z(10) + larga_nome
        x = titolo.centerx - larga // 2
        schermo.blit(piccola, piccola.get_rect(midleft=(x, titolo.centery)))
        c.scrivi(schermo, self.risorse, self.qui.nome, 24, c.SCURO, (x + larga - larga_nome // 2, titolo.centery))
        barra = pygame.Rect(f.left, titolo.bottom, f.width, c.z(BARRA))
        pygame.draw.rect(schermo, (240, 243, 248), barra)
        pygame.draw.line(schermo, (200, 205, 215), barra.bottomleft, barra.bottomright, max(1, c.z(2)))
        self._indietro(schermo)
        self._percorso(schermo)
        pygame.draw.rect(schermo, c.SCURO, f, width=max(2, c.z(4)), border_radius=c.z(18))
        g = c.pixel(3)
        tagliate = self.appunti[1] if self.appunti and self.appunti[0] == "taglia" else []
        for elemento, cella in self.icone():
            if elemento in self.trascinate:
                continue
            centro = list(self.centro_icona(cella))
            if isinstance(elemento, Cartella) and elemento.salta > 0:
                centro[1] -= self.salto(10)
            if elemento in self.scelti or elemento is self.sopra:
                fondo = self.rett_icona(cella)
                pygame.draw.rect(schermo, SELEZIONE, fondo, border_radius=c.z(14))
                pygame.draw.rect(schermo, BLU_SCELTA, fondo, width=max(1, c.z(2)), border_radius=c.z(14))
            r = self.icona(schermo, elemento, tuple(centro), g, aperta=elemento is self.sopra)
            if elemento in tagliate:               # tagliata: trasparente finché non si incolla
                velo = pygame.Surface(r.size, pygame.SRCALPHA)
                velo.fill((255, 255, 255, 150) if elemento not in self.scelti else (*SELEZIONE, 150))
                schermo.blit(velo, r)
            if self.modifica is not None and elemento is self.modifica.elemento:
                self._campo_nome(schermo, cella)
            else:
                nome = elemento.nome
                dimensione = c.dimensione_che_entra(self.risorse, nome, 22, cella.width - c.z(12))
                c.scrivi(schermo, self.risorse, nome, dimensione, c.SCURO, (cella.centerx, cella.top + c.z(122)))
        if self.rettangolo is not None:
            (x0, y0), (x1, y1) = self.rettangolo
            area = pygame.Rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
            velo = pygame.Surface(area.size, pygame.SRCALPHA)
            velo.fill((*SELEZIONE, 110))
            schermo.blit(velo, area)
            pygame.draw.rect(schermo, BLU_SCELTA, area, width=max(1, c.z(2)))
        if self.presa is not None and self.premuto is not None:     # le cose trascinate, sopra a tutto
            dove = self.dove_e_la_presa or self.premuto[1]
            centro = (dove[0] - self.premuto[2][0], dove[1] - self.premuto[2][1])
            for k, cosa in reversed(list(enumerate(self.trascinate))):
                self.icona(schermo, cosa, (centro[0] + k * c.z(12), centro[1] + k * c.z(12)), g)
            if len(self.trascinate) > 1:           # quante sono
                tondo = (centro[0] + c.z(44), centro[1] - c.z(40))
                pygame.draw.circle(schermo, c.ROSA, tondo, c.z(20))
                pygame.draw.circle(schermo, c.SCURO, tondo, c.z(20), max(2, c.z(3)))
                c.scrivi(schermo, self.risorse, str(len(self.trascinate)), 24, c.SCURO, tondo)
        if self.anteprima:
            self._anteprima(schermo, self.anteprima[0])
        if self.menu is not None:
            self._menu(schermo)

    def _campo_nome(self, schermo: pygame.Surface, cella: pygame.Rect) -> None:
        """Il nome che si sta scrivendo: all'inizio tutto scelto (azzurro), poi con il cursore che lampeggia."""
        m = self.modifica
        r = pygame.Rect(0, 0, cella.width - c.z(4), c.z(36))
        r.center = (cella.centerx, cella.top + c.z(122))
        pygame.draw.rect(schermo, c.BIANCO, r)
        pygame.draw.rect(schermo, BLU_SCELTA, r, width=max(2, c.z(3)))
        dimensione = c.dimensione_che_entra(self.risorse, m.testo + "|", 22, r.width - c.z(10))
        carattere = self.risorse.carattere(dimensione)
        if m.tutto:
            testo = carattere.render(m.testo, True, c.BIANCO)
            fondo = testo.get_rect(center=r.center).inflate(c.z(6), c.z(2))
            pygame.draw.rect(schermo, BLU_SCELTA, fondo)
            schermo.blit(testo, testo.get_rect(center=r.center))
            return
        testo = carattere.render(m.testo, True, c.SCURO)
        dove = testo.get_rect(center=r.center)
        schermo.blit(testo, dove)
        if int(self.tempo * 2) % 2 == 0:
            x = dove.right + c.z(2)
            pygame.draw.line(schermo, c.SCURO, (x, r.top + c.z(6)), (x, r.bottom - c.z(6)), max(2, c.z(2)))

    def _menu(self, schermo: pygame.Surface) -> None:
        """Il menu del tasto destro: le voci, grigie quelle che adesso non si possono scegliere."""
        menu = self.menu
        pygame.draw.rect(schermo, (150, 160, 180), menu.rett.move(c.z(5), c.z(5)), border_radius=c.z(10))
        pygame.draw.rect(schermo, c.BIANCO, menu.rett, border_radius=c.z(10))
        pygame.draw.rect(schermo, c.SCURO, menu.rett, width=max(2, c.z(3)), border_radius=c.z(10))
        for nome, attiva, r in menu.righe():
            if attiva and r.collidepoint(self.mouse):
                pygame.draw.rect(schermo, SELEZIONE, r, border_radius=c.z(8))
            colore = c.SCURO if attiva else (175, 178, 190)
            testo = self.risorse.carattere(24).render(nome, True, colore)
            schermo.blit(testo, testo.get_rect(midleft=(r.left + c.z(16), r.centery)))

    def _indietro(self, schermo: pygame.Surface) -> None:
        """La freccia Indietro: grigia quando si è già nella cartella di partenza."""
        r = rett_indietro()
        attiva = self.qui.madre is not None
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

    def _freccia(self, schermo: pygame.Surface) -> None:
        """La freccia della guida, che salta: sopra quello da toccare (a destra, puntata a sinistra, per le
        voci del menu)."""
        bersaglio = self.aiuto()
        r = self.rett_bersaglio(bersaglio)
        if r is None:
            return
        d, salto = c.z(22), self.salto(10)
        if isinstance(bersaglio, str) and bersaglio.startswith("menu:"):
            x, y = r.right + c.z(10) + salto, r.centery
            punti = [(x, y), (x + d, y - d), (x + d, y - d // 2), (x + 2 * d, y - d // 2), (x + 2 * d, y + d // 2),
                     (x + d, y + d // 2), (x + d, y + d)]
        elif self.nella_finestra() and bersaglio != "indietro" and r.top - 2 * d - c.z(14) < contenuto().top:
            # in alto coprirebbe la barra con Indietro: sotto, puntata in su
            x, y = r.centerx, r.bottom + c.z(4) + salto
            punti = [(x, y), (x - d, y + d), (x - d // 2, y + d), (x - d // 2, y + 2 * d), (x + d // 2, y + 2 * d),
                     (x + d // 2, y + d), (x + d, y + d)]
        else:
            x, y = r.centerx, max(r.top - c.z(4) - salto, c.z(20) + 2 * d)
            punti = [(x, y), (x - d, y - d), (x - d // 2, y - d), (x - d // 2, y - 2 * d), (x + d // 2, y - 2 * d),
                     (x + d // 2, y - d), (x + d, y - d)]
        pygame.draw.polygon(schermo, c.ROSA, punti)
        pygame.draw.polygon(schermo, c.SCURO, punti, max(2, c.z(3)))

    def _pixellino(self, schermo: pygame.Surface) -> None:
        posa = ("salto" if int(self.tempo / 0.3) % 2 else "braccia-su") if self.festa > 0 else "normale"
        figura = self.risorse.sprite(f"pixellino-{posa}", c.pixel(4))
        schermo.blit(figura, figura.get_rect(midbottom=(c.z(115), c.ALTO - c.z(30))))

    def _fumetto(self, schermo: pygame.Surface) -> None:
        """Il fumetto sopra Pixellino: il nome del comando (grande) e che cosa fa (piccolo)."""
        termine = self.termine()
        if termine is None or self.festa > 0:
            return
        r = rett_fumetto()
        punta = [(r.centerx - c.z(14), r.bottom - c.z(2)), (r.centerx + c.z(14), r.bottom - c.z(2)),
                 (r.centerx - c.z(4), r.bottom + c.z(24))]
        pygame.draw.polygon(schermo, c.BIANCO, punta)
        pygame.draw.lines(schermo, c.SCURO, False, [punta[0], punta[2], punta[1]], max(2, c.z(3)))
        pygame.draw.rect(schermo, c.BIANCO, r, border_radius=c.z(22))
        pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(3)), border_radius=c.z(22))
        pygame.draw.polygon(schermo, c.BIANCO, [(punta[0][0] + c.z(3), r.bottom - c.z(3)),
                                                (punta[1][0] - c.z(3), r.bottom - c.z(3)), punta[2]])
        nome, spiegazione = termine
        grande = c.dimensione_che_entra(self.risorse, nome, 28, r.width - c.z(20))
        c.scrivi(schermo, self.risorse, nome, grande, (190, 40, 90), (r.centerx, r.top + c.z(38)))
        piccola = c.dimensione_che_entra(self.risorse, spiegazione, 18, r.width - c.z(20))
        c.scrivi(schermo, self.risorse, spiegazione, piccola, c.SCURO, (r.centerx, r.top + c.z(80)))

    def frase_cartello(self) -> str:
        k = self.compito
        if self.d.modo == "scatole":
            return "Metti ogni cosa nella sua scatola!"
        if self.d.modo == "trova":
            return f"Cerco: {self.cercata.chi()}"
        if k.tipo == "riordina":
            return f"Metti in ordine la cartella {k.da_ordinare.nome}!"
        if k.tipo == "copia":
            return "Una copia dell'invito per " + elenco([f.nome for f in k.obiettivi])
        if k.tipo == "ripesca":
            return f"Ripesca dal cestino {k.elemento.chi()}!"
        if k.tipo in ("nuova", "rinomina"):
            return f"{'Una cartella nuova' if k.tipo == 'nuova' else 'Il nome nuovo'}: {k.nome}"
        return {"taglia": "Sposta le foto nella cartella Album!", "butta": "Butta gli scarabocchi nel cestino!",
                "insieme": "Le foto nelle loro cartelle, tante insieme!"}.get(k.tipo, "")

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
