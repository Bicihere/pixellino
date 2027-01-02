"""La modalità avventura (progetto-avventura.md, idea del genitore del 28 dicembre): una mappa vista dall'alto con un
sentiero a caselle; ogni casella è un gioco di Pixellino, che si alterna di casella in casella con la difficoltà
che cresce. Pixellino sta sulla casella a cui la bambina è arrivata: toccandola parte il gioco; superata la
casella (un livello del gioco), Pixellino cammina lungo la strada fino alla successiva. In fondo al sentiero il
castello del guardiano (guardiano.py): aiutato lui, il castello si illumina e sopra compare l'arcobaleno.

I mondi sono in avventura.toml (il sentiero e quali suoi punti sono caselle, i giochi in ordine, i livelli dalla
prima all'ultima casella); la mappa la disegna grafica/mappa_avventura.py leggendo lo stesso file. La mappa è a
grandezza vera rispetto a Pixellino, che resta grande come negli altri giochi (genitore, 28 dicembre: "è la mappa
che deve adattarsi a lui"): si vede da vicino, ingrandita come i disegni, e la vista lo segue mentre cammina.
La difficoltà è fissa, slegata dai livelli raggiunti in "Scegli il gioco" (deciso con il genitore), e le caselle
non cambiano i loro progressi.

Le stelle (genitore, 28 dicembre, "come in tanti giochi"): l'avventura ha tre stelle. La prima volta i giochi
vanno dal livello 1 al 5; finita l'avventura (aiutato il guardiano dell'ultimo mondo) si conquista la prima stella.
Allora, al posto del pulsante per ricominciare, ci sono le tre stelle: si tenta quella nuova (la seconda, livelli
5-10; la terza, 10-15) o se ne rigioca una già conquistata. Le stelle ancora chiuse si vedono grigie.
"""

from __future__ import annotations

import math
import tomllib
from collections import OrderedDict
from pathlib import Path

import pygame

import comune as c
import musica_giochi
import progressi
from acchiappa import Acchiappa
from guardiano import ARCOBALENO, Guardiano
from arcobaleno import Arcobaleno
from cartelle import Cartelle
from colonnina import Colonnina
from labirinto import Labirinto
from lettere import Lettere
from programma import Programma
from regali import Regali
from suoni import Suoni

FILE_MONDI = c.QUI / "avventura.toml"
QUALE = {1: "prima", 2: "seconda", 3: "terza"}
"""La stella detta da Pixellino: "la seconda stella"."""
CLASSI = {"acchiappa": Acchiappa, "arcobaleno": Arcobaleno, "cartelle": Cartelle, "colonnina": Colonnina,
          "labirinto": Labirinto, "lettere": Lettere, "programma": Programma, "regali": Regali, "suoni": Suoni}
"""I giochi che possono stare in una casella (tutti quelli di Pixellino tranne Esplora l'Italia)."""
DISEGNI = {"acchiappa": "pixellino-salto", "arcobaleno": "presa", "cartelle": "cartella", "colonnina": "pila",
           "labirinto": "casetta",
           "lettere": "A", "programma": "freccia", "regali": "pacco-rosso", "suoni": "Gn"}
"""Il disegno del gioco sulla casella (lo stesso del menu, più piccolo): la bambina vede che cosa l'aspetta."""
GRANDEZZA = 3
"""I pixel della mappa, a 1280 x 800: gli stessi di Pixellino negli altri giochi (c.pixel(3))."""
CASELLA = (18, 8)
"""I due raggi della casella, in pixel della mappa: un disco steso sulla strada, visto di sbieco."""
VELOCITA = 60
"""Pixellino che cammina da una casella all'altra, in pixel della mappa al secondo."""
INSEGUE = 4.0
"""Quanto in fretta la vista raggiunge Pixellino (per secondo): scorre morbida, senza strappi."""
TESSERA = 64
"""La mappa ingrandita si tiene a tessere di TESSERA x TESSERA pixel della mappa: ognuna si ingrandisce una volta
sola, la prima volta che si vede, e poi si incolla (il genitore, 30 dicembre: lo scorrimento era a scatti, perché
a ogni passo si ingrandiva di nuovo tutto il pezzo di mappa visibile)."""
TESSERE_IN_MEMORIA = 160
"""Quante tessere ingrandite tenere (le meno usate si buttano): a 1280 x 800 sono circa 25 MB."""
CASTELLO = (152, 148, 8)
"""Il castello disegnato sulla mappa (grafica/mappa_avventura.py, castello_scuro): larghezza, altezza e di quanto
la sua base sta sotto il punto 'castello' di avventura.toml, in pixel della mappa. Toccandolo si entra."""


def leggi_mondi(file: Path = FILE_MONDI) -> list[dict]:
    return tomllib.loads(file.read_text(encoding="utf-8"))["mondo"]


def gioco_della_casella(mondo: dict, indice: int, stella: int = 1) -> tuple[str, int]:
    """Il gioco della casella 'indice' (contata da 0) e il suo livello (da 1): i giochi si alternano nell'ordine
    del mondo; il livello va dal primo all'ultimo dei 'livelli' della stella, crescendo con le caselle (con la
    seconda stella, 5-10 nelle 12 caselle: 5, 5, 6, 6, ... 10, 10). Un gioco con meno livelli si ferma al suo
    ultimo: la stessa salita, più corta (Colonnina con la terza stella: dal 10 al 12)."""
    giochi = mondo["giochi"]
    gioco = giochi[indice % len(giochi)]
    livelli = mondo["livelli"]
    primo, ultimo = livelli[min(max(stella, 1), len(livelli)) - 1]
    ultimo = min(ultimo, progressi.ultimo_livello(gioco) or ultimo)
    primo = min(primo, ultimo)
    quante = len(mondo["caselle"])
    return gioco, primo + indice * (ultimo - primo + 1) // quante


def curva_della_strada(mondo: dict, volte: int = 4) -> list[tuple[float, float]]:
    """La strada come la disegna grafica/mappa_avventura.py: la curva morbida (Chaikin) che passa vicino ai punti
    del sentiero e finisce al portone del castello. Pixellino cammina su questa curva."""
    punti = [tuple(map(float, p)) for p in mondo["sentiero"]] + [tuple(map(float, mondo["castello"]))]
    for _ in range(volte):
        nuovo = [punti[0]]
        for (a, b), (x, y) in zip(punti, punti[1:]):
            nuovo += [(0.75 * a + 0.25 * x, 0.75 * b + 0.25 * y), (0.25 * a + 0.75 * x, 0.25 * b + 0.75 * y)]
        punti = nuovo + [punti[-1]]
    return punti


def caselle_sulla_curva(mondo: dict, curva: list[tuple[float, float]]) -> list[int]:
    """Per ogni casella, il punto della curva più vicino al suo punto del sentiero: le caselle stanno sulla strada."""
    indici = []
    for k in mondo["caselle"]:
        x, y = mondo["sentiero"][k]
        indici.append(min(range(len(curva)), key=lambda i: math.dist(curva[i], (x, y))))
    return indici


class Avventura(c.Scena):
    MUSICA = musica_giochi.PIENA
    RADICE = True
    FPS = 60

    def __init__(self, *argomenti, mondi: list[dict] | None = None):
        super().__init__(*argomenti)
        self.mondi = mondi or leggi_mondi()
        numero, fatte = self.progressi.punto_avventura()
        self.numero = min(numero, len(self.mondi))           # il mondo (da 1)
        self.mondo = self.mondi[self.numero - 1]
        self.fatte = min(fatte, len(self.mondo["caselle"]))  # le caselle superate
        self.curva = curva_della_strada(self.mondo)
        self.sulla_curva = caselle_sulla_curva(self.mondo, self.curva)
        self.tempo = 0.0
        self.strada: list[tuple[float, float]] = []         # i punti della curva ancora da percorrere
        self.pixellino = self.posto_di_pixellino()          # i piedi, in pixel della mappa
        self.direzione = "giu"                               # dove guarda camminando: giu, su, destra, sinistra
        self.passi = 0.0
        self.da_annunciare = False                           # arrivato alla casella nuova, Pixellino la dice
        self.vista = self.vista_che_insegue()                # il centro della vista, in pixel della mappa
        self._tessere: OrderedDict = OrderedDict()          # (colonna, riga, grandezza) -> tessera ingrandita
        parti = [self.frasi.testo("avventura-benvenuto", mondo=self.mondo["nome"])]
        parti.append(self.frase_della_casella())
        self.voce.dici(" ".join(p for p in parti if p))

    # --- dove stanno le cose -----------------------------------------------------------------------------
    @staticmethod
    def grandezza() -> int:
        return c.pixel(GRANDEZZA)

    def misura_mappa(self) -> tuple[int, int]:
        return self.risorse.griglia(self.mondo["mappa"])

    def vista_che_insegue(self) -> tuple[float, float]:
        """Dove vuole stare la vista: Pixellino al centro, senza uscire dalla mappa."""
        g = self.grandezza()
        larga, alta = c.LARGO / g, c.ALTO / g
        w, h = self.misura_mappa()
        x = min(max(self.pixellino[0], larga / 2), max(larga / 2, w - larga / 2))
        y = min(max(self.pixellino[1] - 12, alta / 2), max(alta / 2, h - alta / 2))
        return x, y

    def origine(self) -> tuple[int, int]:
        """L'angolo in alto a sinistra della vista, in pixel dello schermo (sulla mappa ingrandita)."""
        g = self.grandezza()
        return round((self.vista[0] - c.LARGO / g / 2) * g), round((self.vista[1] - c.ALTO / g / 2) * g)

    def punto(self, punto) -> tuple[int, int]:
        """Un punto della mappa sullo schermo."""
        g, (ox, oy) = self.grandezza(), self.origine()
        return round(punto[0] * g) - ox, round(punto[1] * g) - oy

    def posto_casella(self, indice: int) -> tuple[float, float]:
        """Il centro della casella sulla mappa (sulla strada)."""
        return self.curva[self.sulla_curva[indice]]

    def centro_casella(self, indice: int) -> tuple[int, int]:
        return self.punto(self.posto_casella(indice))

    def strada_fino(self, indice: int) -> list[tuple[float, float]]:
        """I punti della curva dalla casella prima di 'indice' fino a 'indice' (o, dopo l'ultima, fino al
        castello): Pixellino li percorre uno dopo l'altro."""
        da = self.sulla_curva[indice - 1]
        a = self.sulla_curva[indice] if indice < len(self.sulla_curva) else len(self.curva) - 1
        return list(self.curva[da + 1:a + 1])

    def rett_casella(self, indice: int) -> pygame.Rect:
        g = self.grandezza()
        r = pygame.Rect(0, 0, 2 * CASELLA[0] * g, 2 * CASELLA[1] * g)
        r.center = self.centro_casella(indice)
        return r

    def rett_pixellino(self) -> pygame.Rect:
        larga, alta = self.risorse.griglia("pixellino-normale")
        g = self.grandezza()
        r = pygame.Rect(0, 0, larga * g, alta * g)
        r.midbottom = self.punto(self.pixellino)
        return r

    def finito(self) -> bool:
        """Tutte le caselle del mondo superate: Pixellino è al castello."""
        return self.fatte >= len(self.mondo["caselle"])

    def posto_di_pixellino(self) -> tuple[float, float]:
        return self.curva[-1] if self.finito() else self.posto_casella(self.fatte)

    def guardiano_aiutato(self) -> bool:
        return self.progressi.guardiano_aiutato(self.numero)

    def rett_castello(self) -> pygame.Rect:
        """Il castello sullo schermo."""
        larga, alta, sotto = CASTELLO
        x, y = self.mondo["castello"]
        g = self.grandezza()
        r = pygame.Rect(0, 0, larga * g, alta * g)
        r.midbottom = self.punto((x, y + sotto))
        return r

    def completato(self) -> bool:
        """Il mondo è completato (il guardiano aiutato): ci sono le stelle per ripartire."""
        return self.finito() and not self.strada and self.guardiano_aiutato()

    @property
    def stella(self) -> int:
        """La stella che si sta giocando (da 1): decide i livelli dei giochi."""
        return self.progressi.stella()

    def si_puo_giocare(self, stella: int) -> bool:
        """Una stella già conquistata (da rigiocare) o la prossima; quelle dopo sono chiuse."""
        return 1 <= stella <= min(self.progressi.stelle() + 1, progressi.STELLE_AVVENTURA)

    def rett_stella(self, stella: int) -> pygame.Rect:
        """I tre pulsanti grandi delle stelle, in fila sotto Pixellino (al posto del pulsante per ricominciare:
        richiesta del genitore, così la bambina sa come ripartire invece di uscire)."""
        larga, spazio = c.z(300), c.z(36)
        quante = progressi.STELLE_AVVENTURA
        sinistra = c.LARGO // 2 - (quante * larga + (quante - 1) * spazio) // 2
        r = pygame.Rect(sinistra + (stella - 1) * (larga + spazio), 0, larga, c.z(190))
        r.bottom = c.ALTO - c.z(60)
        return r

    def stella_toccata(self, posizione) -> int | None:
        return next((n for n in range(1, progressi.STELLE_AVVENTURA + 1)
                     if self.rett_stella(n).collidepoint(posizione)), None)

    def parti(self, stella: int) -> None:
        """Si riparte dal villaggio per la stella scelta: il primo mondo, la prima casella."""
        if not self.si_puo_giocare(stella):
            self.voce.dici(self.frasi.testo("avventura-stella-chiusa"))
            return
        nuova = stella > self.progressi.stelle()
        self.progressi.gioca_stella(stella)
        self.numero, self.mondo = 1, self.mondi[0]
        self.curva = curva_della_strada(self.mondo)
        self.sulla_curva = caselle_sulla_curva(self.mondo, self.curva)
        self.fatte = 0
        self.strada = []
        self.da_annunciare = False
        self.pixellino = self.posto_di_pixellino()
        self.vista = self.vista_che_insegue()
        frase = "avventura-stella-nuova" if nuova else "avventura-stella-rigioca"
        self.voce.dici(" ".join((self.frasi.testo(frase, quale=QUALE[stella]), self.frase_della_casella())))

    def frase_della_casella(self) -> str:
        if self.finito() and self.guardiano_aiutato():
            scegli = "avventura-tutte-le-stelle" if self.progressi.stelle() >= progressi.STELLE_AVVENTURA \
                else "avventura-scegli-stella"
            return " ".join((self.frasi.testo("avventura-completato", mondo=self.mondo["nome"]),
                             self.frasi.testo(scegli)))
        if self.finito():
            return self.frasi.testo("avventura-castello", drago=self.mondo["guardiano"]["nome"])
        gioco, _livello = gioco_della_casella(self.mondo, self.fatte, self.stella)
        return self.frasi.testo("avventura-casella", numero=str(self.fatte + 1),
                                gioco=self.frasi.testo(f"gioco-{gioco}").rstrip("!"))

    # --- giocare una casella ------------------------------------------------------------------------------
    def apri(self) -> None:
        """Il gioco della casella dove c'è Pixellino; al castello, il guardiano (se non è già stato aiutato)."""
        if self.strada:
            return
        if self.finito():
            if self.guardiano_aiutato():
                self.voce.dici(self.frase_della_casella())
                return
            risorse, voce, frasi, mondo, numero = self.risorse, self.voce, self.frasi, self.mondo, self.numero
            self.prossima = lambda: Guardiano(risorse, voce, frasi, mondo, numero)
            return
        gioco, livello = gioco_della_casella(self.mondo, self.fatte, self.stella)
        numero = self.fatte + 1
        risorse, voce, frasi = self.risorse, self.voce, self.frasi

        def gioco_nella_casella():
            scena = CLASSI[gioco](risorse, voce, frasi, livello=livello)
            scena.in_casella(numero)
            scena.mondo_e_casella = (self.numero, numero - 1)
            return scena
        self.prossima = gioco_nella_casella

    def bentornata(self, finita: c.Scena) -> None:
        """Tornati dal gioco: se la casella è superata, Pixellino cammina fino alla prossima (o al castello)."""
        if isinstance(finita, Guardiano):
            parti = []
            ultimo_mondo = self.numero >= len(self.mondi)
            if getattr(finita, "superato", False) and ultimo_mondo and self.progressi.stella_conquistata():
                parti.append(self.frasi.testo("avventura-stella-conquistata", quale=QUALE[self.progressi.stelle()]))
            self.voce.dici(" ".join(parti + [self.frase_della_casella()]))
            return
        if getattr(finita, "casella_superata", False) and \
                self.progressi.casella_superata(*getattr(finita, "mondo_e_casella", (0, -1))):
            self.fatte += 1
            self.strada = self.strada_fino(self.fatte)
            self.voce.dici(self.frasi.testo("avventura-avanti"))     # la casella nuova la dice quando ci arriva
            self.da_annunciare = True
        else:
            self.voce.dici(self.frase_della_casella())

    # --- eventi e tempo ---------------------------------------------------------------------------------
    def guida_da_ripetere(self) -> str | None:
        """La barra spaziatrice: dove si gioca adesso (prima entrava nella casella, come Invio)."""
        return self.frase_della_casella()

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if self.fine:
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.completato() and self.stella_toccata(evento.pos):
                self.parti(self.stella_toccata(evento.pos))
            elif self.finito() and not self.strada and \
                    self.rett_castello().union(self.rett_pixellino()).collidepoint(evento.pos):
                self.apri()                                      # il castello: il guardiano
            elif not self.finito() and not self.strada and (
                    self.rett_casella(self.fatte).inflate(self.grandezza() * 6, self.grandezza() * 6)
                    .union(self.rett_pixellino()).collidepoint(evento.pos)):
                self.apri()                                      # la casella, o Pixellino che ci sta sopra
            elif any(self.rett_casella(i).collidepoint(evento.pos) for i in range(len(self.mondo["caselle"]))):
                self.voce.dici(self.frase_della_casella())       # un'altra casella: dove si gioca adesso
        elif evento.type == pygame.KEYDOWN and evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.completato():                                # la stella nuova, o l'ultima
                self.parti(min(self.progressi.stelle() + 1, progressi.STELLE_AVVENTURA))
            else:
                self.apri()

    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        resto = VELOCITA * secondi                               # la strada da fare in questo momento
        while self.strada and resto > 0:
            meta = self.strada[0]
            dx, dy = meta[0] - self.pixellino[0], meta[1] - self.pixellino[1]
            distanza = math.hypot(dx, dy)
            if distanza > 0.01:
                if abs(dx) >= abs(dy) * 0.8:                     # di lato se va più di lato che su o giù
                    self.direzione = "sinistra" if dx < 0 else "destra"
                else:
                    self.direzione = "su" if dy < 0 else "giu"
            if distanza <= resto:
                self.pixellino = meta
                self.strada.pop(0)
                resto -= distanza
                self.passi += distanza
            else:
                self.pixellino = (self.pixellino[0] + dx / distanza * resto, self.pixellino[1] + dy / distanza * resto)
                self.passi += resto
                resto = 0
        if not self.strada:
            self.direzione = "giu"
            if self.da_annunciare:                               # arrivato: la casella nuova (o il castello)
                self.da_annunciare = False
                self.voce.dici(self.frase_della_casella())
        meta = self.vista_che_insegue()                          # la vista segue Pixellino, morbida
        k = min(1.0, INSEGUE * secondi)
        self.vista = (self.vista[0] + (meta[0] - self.vista[0]) * k, self.vista[1] + (meta[1] - self.vista[1]) * k)

    # --- il disegno --------------------------------------------------------------------------------------
    def disegna(self, schermo: pygame.Surface) -> None:
        self._mappa(schermo)
        self._castello(schermo)
        for indice in range(len(self.mondo["caselle"])):
            if schermo.get_rect().colliderect(self.rett_casella(indice)):
                self._casella(schermo, indice)
        self._pixellino(schermo)
        self._testata(schermo)
        if self.completato():
            self._pulsanti_stelle(schermo)

    def _mappa(self, schermo: pygame.Surface) -> None:
        """Il pezzo di mappa che si vede, ingrandito a pixel netti: le tessere già ingrandite si incollano."""
        g, (ox, oy) = self.grandezza(), self.origine()
        base = self.risorse._base(self.mondo["mappa"])
        larga, alta = base.get_size()
        lato = TESSERA * g
        if larga * g < c.LARGO or alta * g < c.ALTO:
            schermo.fill(c.SCURO)
        for riga in range(max(0, oy // lato), min(-(-alta // TESSERA), (oy + c.ALTO) // lato + 1)):
            for colonna in range(max(0, ox // lato), min(-(-larga // TESSERA), (ox + c.LARGO) // lato + 1)):
                schermo.blit(self._tessera(base, colonna, riga, g), (colonna * lato - ox, riga * lato - oy))

    def _tessera(self, base: pygame.Surface, colonna: int, riga: int, g: int) -> pygame.Surface:
        chiave = (colonna, riga, g)
        tessera = self._tessere.get(chiave)
        if tessera is None:
            pezzo = pygame.Rect(colonna * TESSERA, riga * TESSERA, TESSERA, TESSERA).clip(base.get_rect())
            tessera = pygame.transform.scale(base.subsurface(pezzo), (pezzo.width * g, pezzo.height * g))
            if pygame.display.get_surface():                   # opaca, nel formato dello schermo: si incolla prima
                tessera = tessera.convert()
            self._tessere[chiave] = tessera
            while len(self._tessere) > TESSERE_IN_MEMORIA:
                self._tessere.popitem(last=False)
        else:
            self._tessere.move_to_end(chiave)
        return tessera

    def _castello(self, schermo: pygame.Surface) -> None:
        """Le lanterne delle torri accese con il guardiano; aiutato il guardiano, tutte e tre accese (il castello
        illuminato) e sopra l'arcobaleno, segno che il mondo è completato (richiesta del genitore)."""
        if not schermo.get_rect().colliderect(self.rett_castello().inflate(self.grandezza() * 200, self.grandezza() * 200)):
            return
        aiutato = self.guardiano_aiutato()
        accese = len(self.mondo.get("lanterne", [])) if aiutato else self.progressi.torri_accese(self.numero)
        g = self.grandezza()
        if aiutato:
            self._arcobaleno(schermo)
        for punto in self.mondo.get("lanterne", [])[:accese]:
            centro = self.punto(punto)
            alone = pygame.Surface((g * 24, g * 24), pygame.SRCALPHA)
            pygame.draw.circle(alone, (255, 209, 102, 110), (g * 12, g * 12), g * 12)
            pygame.draw.circle(alone, (255, 236, 160, 200), (g * 12, g * 12), g * 6)
            schermo.blit(alone, alone.get_rect(center=centro))

    def _arcobaleno(self, schermo: pygame.Surface) -> None:
        """Un arcobaleno sopra il castello, in pixel della mappa (netti come il resto)."""
        g = self.grandezza()
        x, y = self.mondo["castello"]
        centro = self.punto((x, y - 60))
        for k, colore in enumerate(ARCOBALENO):
            raggio = (112 - k * 4) * g
            pygame.draw.circle(schermo, colore, centro, raggio, 4 * g + 1, draw_top_left=True, draw_top_right=True)

    def _casella(self, schermo: pygame.Surface, indice: int) -> None:
        r = self.rett_casella(indice)
        g = self.grandezza()
        attuale = indice == self.fatte and not self.strada
        if indice < self.fatte:
            colore = c.VERDE
        elif attuale:
            colore = c.GIALLO if int(self.tempo * 2.5) % 2 == 0 else (255, 236, 179)
        else:
            colore = c.BIANCO
        pygame.draw.ellipse(schermo, (60, 60, 75), r.move(0, g * 3))           # lo spessore del disco
        pygame.draw.ellipse(schermo, colore, r)
        pygame.draw.ellipse(schermo, c.SCURO, r, max(2, g if attuale else (2 * g) // 3))
        if indice < self.fatte:
            spunta = self.risorse.sprite("spunta", g)
            schermo.blit(spunta, spunta.get_rect(center=r.center))
            return
        gioco, _livello = gioco_della_casella(self.mondo, indice, self.stella)
        disegno = DISEGNI[gioco]
        if len(disegno) <= 2:                                   # "A", "Gn": le lettere
            c.scrivi(schermo, self.risorse, disegno, 30, c.SCURO, r.center)
        else:                                                   # pixel interi, dentro il disco
            larga, alta = self.risorse.griglia(disegno)
            grandezza = max(1, int(min(r.width * 0.5 / larga, r.height * 0.8 / alta)))
            figura = self.risorse.sprite(disegno, grandezza)
            schermo.blit(figura, figura.get_rect(center=r.center))
        numero = pygame.Rect(0, 0, c.z(26), c.z(26))
        numero.center = (r.right + c.z(8), r.top + c.z(2))     # fuori dalle braccia di Pixellino
        pygame.draw.circle(schermo, c.BIANCO, numero.center, numero.width // 2)
        pygame.draw.circle(schermo, c.SCURO, numero.center, numero.width // 2, max(1, c.z(2)))
        c.scrivi(schermo, self.risorse, str(indice + 1), 16, c.SCURO, numero.center)

    def _pixellino(self, schermo: pygame.Surface) -> None:
        piede = 1 if int(self.passi / 9) % 2 else 2              # un passo ogni 9 pixel di strada
        salto, specchiata = 0, False
        if self.strada:
            if self.direzione in ("destra", "sinistra"):
                posa, specchiata = f"lato-passo-{piede}", self.direzione == "sinistra"
            elif self.direzione == "su":
                posa = f"schiena-passo-{piede}"
            else:
                posa = f"passo-{piede}"
        else:
            posa = "normale" if self.finito() or int(self.tempo / 0.6) % 4 else "braccio-giu"
            salto = abs(round(math.sin(self.tempo * 4) * c.z(4)))
        figura = self.risorse.sprite(f"pixellino-{posa}", self.grandezza(), specchiata=specchiata)
        piedi = self.punto(self.pixellino)
        schermo.blit(figura, figura.get_rect(midbottom=(piedi[0], piedi[1] + self.grandezza() * 2 - salto)))

    def _pulsanti_stelle(self, schermo: pygame.Surface) -> None:
        """Le tre stelle: d'oro quelle conquistate ("Rigioca"), quella nuova che lampeggia, grigie le chiuse."""
        stelle = self.progressi.stelle()
        for n in range(1, progressi.STELLE_AVVENTURA + 1):
            r = self.rett_stella(n)
            aperta, nuova = self.si_puo_giocare(n), n == stelle + 1
            pygame.draw.rect(schermo, (60, 60, 75), r.move(0, c.z(8)), border_radius=c.z(36))      # l'ombra
            pygame.draw.rect(schermo, (255, 214, 196) if nuova else c.CREMA if aperta else (205, 205, 210), r,
                             border_radius=c.z(36))
            if nuova:
                bordo = c.GIALLO if int(self.tempo * 2) % 2 == 0 else c.SCURO
                pygame.draw.rect(schermo, bordo, r, width=max(3, c.z(8)), border_radius=c.z(36))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(3)), border_radius=c.z(36))
            figura = self._stella(c.z(76), accesa=n <= stelle)
            schermo.blit(figura, figura.get_rect(center=(r.centerx, r.top + c.z(56))))
            colore = c.SCURO if aperta else (120, 120, 130)
            c.scrivi(schermo, self.risorse, f"Stella {n}", 22, colore, (r.centerx, r.top + c.z(118)))
            testo = "Rigioca" if n <= stelle else "Nuova!" if nuova else "Chiusa"
            c.scrivi(schermo, self.risorse, testo, 30, colore, (r.centerx, r.bottom - c.z(32)))

    def _stella(self, alta: int, accesa: bool) -> pygame.Surface:
        """La stella d'oro a pixel interi, alta circa 'alta'; grigia se non è conquistata."""
        grandezza = max(1, alta // self.risorse.griglia("stella-oro")[1])
        figura = self.risorse.sprite("stella-oro", grandezza)
        return figura if accesa else pygame.transform.grayscale(figura)

    def _stelline(self, schermo: pygame.Surface, cartellino: pygame.Rect) -> None:
        """Accanto al cartellino, le stelle dell'avventura: d'oro quelle conquistate."""
        stelle = self.progressi.stelle()
        figura, spenta = self._stella(c.z(34), True), self._stella(c.z(34), False)
        x = cartellino.right + c.z(16)
        for n in range(1, progressi.STELLE_AVVENTURA + 1):
            immagine = figura if n <= stelle else spenta
            r = immagine.get_rect(midleft=(x, cartellino.centery))
            schermo.blit(immagine, r)
            x = r.right + c.z(6)

    def _testata(self, schermo: pygame.Surface) -> None:
        self.casa.disegna(schermo, self.risorse)
        quante = len(self.mondo["caselle"])
        if self.finito():
            sotto = "Mondo completato!" if self.guardiano_aiutato() else f"Aiuta {self.mondo['guardiano']['nome']}!"
        else:
            sotto = f"Casella {self.fatte + 1} di {quante}"
        sotto = f"Stella {self.stella} · {sotto}"
        titolo = self.mondo["nome"]
        larghezza = max(self.risorse.carattere(34).size(titolo)[0], self.risorse.carattere(22).size(sotto)[0]) + c.z(50)
        cartellino = pygame.Rect(c.TastoCasa.rett().right + c.z(20), c.z(20), larghezza, c.z(96))
        pygame.draw.rect(schermo, c.CREMA, cartellino, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, cartellino, width=max(2, c.z(4)), border_radius=c.z(24))
        c.scrivi(schermo, self.risorse, titolo, 34, c.SCURO, (cartellino.centerx, cartellino.top + c.z(36)))
        c.scrivi(schermo, self.risorse, sotto, 22, c.SCURO, (cartellino.centerx, cartellino.top + c.z(72)))
        self._stelline(schermo, cartellino)
        aiuto = None
        if not self.finito() and not self.strada:
            aiuto = "Tocca la casella con Pixellino per giocare!"
        elif self.finito() and not self.strada and not self.guardiano_aiutato():
            aiuto = "Tocca il castello per entrare!"
        if aiuto:
            c.scrivi(schermo, self.risorse, aiuto, 26, c.SCURO, (c.LARGO // 2, c.ALTO - c.z(30)), bordo=c.BIANCO)
