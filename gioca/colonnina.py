"""Ricarica la colonnina: la pila della colonnina di Pixellino ha la carica fatta di **decine** (barrette da
dieci) e **unità** (cubetti). Serve a imparare i numeri fino a 100, le addizioni e le sottrazioni
(progetto-giochi.md, gradino 2 di matematica).

La curva (12 livelli):

- livelli 1-2: si carica la pila fino a un numero, con i tasti +10 e +1 (prima fino a 40, poi fino a 99);
- livelli 3-4: la pila ha già un po' di carica e si aggiunge fino al numero giusto, prima senza e poi con il
  cambio (dieci unità fanno una decina);
- livelli 5-6: la pila è troppo carica e si toglie, prima senza e poi con il cambio (una decina si rompe in
  dieci unità);
- nei livelli 1-6 Pixellino guarda la carica solo quando si preme OK (o Invio): si può arrivare a 98 caricando
  dieci decine e togliendo due unità senza sentirsi dire che si è andati oltre (richiesta del genitore,
  27 dicembre);
- livelli 7-10: si scrive con la tastiera quante se ne aggiungono o se ne tolgono; la pila mostra dove si
  arriva con la risposta (troppo, poco, giusto);
- livelli 11-12: i problemi da leggere ("Pixellino ha 45 di carica e ne usa 18...").

Nei livelli con i tasti la pila aiuta (tratteggiati i cubetti che mancano, bordati di rosso quelli da togliere)
solo nei conti "guidati": i primi due del livello 1 e il primo di ogni altro livello. Negli altri conti la pila
non suggerisce niente: con l'aiuto sempre acceso la bambina guardava solo i riquadri colorati e non faceva il
conto (richiesta del genitore, 28 dicembre).

Non si perde mai: dopo tre risposte sbagliate Pixellino dice la soluzione e si va avanti. Con tutte le
stelline si apre la **sfida**: i conti scritti dei livelli più difficili, senza aiuti; una risposta
sbagliata costa un cuore; si contano i conti giusti di fila.
"""

from __future__ import annotations

import random
from typing import NamedTuple

import pygame

import comune as c

SFONDO = (226, 244, 234)
CARICA = (6, 214, 160)       # le decine: verdi
CARICA_SCURA = (4, 160, 120)
UNITA = (72, 149, 239)       # le unità: blu, per distinguerle dalle decine (richiesta del genitore, 27 dicembre)
DA_TOGLIERE = (239, 71, 111)
VUOTO = (250, 250, 245)

GIRO_FATTO_S = 2.2
MOSTRA_S = 1.2               # la pila che si riempie con la risposta scritta, prima di dire se va bene
SBAGLI_PER_SOLUZIONE = 3
CONTI_GUIDATI_PRIMO_LIVELLO, CONTI_GUIDATI = 2, 1    # i conti con l'aiuto sulla pila, all'inizio del livello
LIVELLO_SFIDA = 11

PROBLEMI = [
    # (testo, operazione): "+" la risposta è a + n, "-" è a - n, "manca" è b - a (b nel posto di n)
    ("Pixellino ha {a} di carica. Gioca e ne usa {n}. Quanta carica gli resta?", "-"),
    ("La pila ha {a} di carica. La colonnina ne aggiunge {n}. Quanta carica ha adesso?", "+"),
    ("L'amica ha {a} di carica. Pixellino ne ha {n} più di lei. Quanta carica ha Pixellino?", "+"),
    ("Nella scatola ci sono {a} cubetti. Pixellino ne regala {n} all'amica. Quanti cubetti restano?", "-"),
    ("Pixellino ha {a} di carica. Per andare dall'amica ne servono {n}. Quanta carica gli manca?", "manca"),
    ("Sul prato ci sono {a} fiori. Ne spuntano altri {n}. Quanti fiori ci sono adesso?", "+"),
]
"""I problemi dei livelli 11 e 12 (e della sfida)."""


class Livello(NamedTuple):
    tipo: str              # carica, aggiungi, togli, scrivi-aggiungi, scrivi-togli, problema
    cambio: bool | None    # con il cambio (passando la decina), senza, o tutti e due (None)
    giri: int
    numeri: tuple[int, int] = (11, 89)     # livelli "carica": fino a che numero


LIVELLI = [                         # 3 conti per livello (prima 4 o 5) (progressione uniformata, 28 dicembre: circa un minuto per livello in tutti i giochi)
    Livello("carica", None, 3, (11, 39)),
    Livello("carica", None, 3, (41, 99)),
    Livello("aggiungi", False, 3),
    Livello("aggiungi", True, 3),
    Livello("togli", False, 3),
    Livello("togli", True, 3),
    Livello("scrivi-aggiungi", False, 3),
    Livello("scrivi-aggiungi", True, 3),
    Livello("scrivi-togli", False, 3),
    Livello("scrivi-togli", True, 3),
    Livello("problema", False, 3),
    Livello("problema", True, 3),
]
"""I livelli (contati da 0); dopo il 12 resta come il 12."""
FRASI_DEL_LIVELLO = {2: "colonnina-aggiungi-nuovo", 4: "colonnina-togli-nuovo", 6: "colonnina-scrivi-nuovo",
                     10: "colonnina-problemi-nuovo"}


def livello(numero: int) -> Livello:
    return LIVELLI[min(max(numero, 0), len(LIVELLI) - 1)]


class Conto(NamedTuple):
    tipo: str
    a: int                 # la carica che c'è (o il primo numero del problema)
    b: int                 # la carica che serve (o il secondo numero del problema)
    testo: str = ""        # il problema
    operazione: str = ""   # del problema: +, -, manca

    @property
    def risposta(self) -> int:
        """Il numero da scrivere (o la carica a cui arrivare con i tasti)."""
        if self.tipo == "scrivi-aggiungi":
            return self.b - self.a
        if self.tipo == "scrivi-togli":
            return self.a - self.b
        if self.tipo == "problema":
            return {"+": self.a + self.b, "-": self.a - self.b, "manca": self.b - self.a}[self.operazione]
        return self.b


def con_cambio(a: int, b: int) -> bool:
    """Andando da a a b si passa una decina (le unità di b non bastano, o avanzano)."""
    return (b % 10 < a % 10) if b > a else (a % 10 < b % 10)


def nuovo_conto(d: Livello, caso: random.Random) -> Conto:
    """Un conto del livello: aggiungendo b > a, togliendo b < a; con o senza cambio come vuole il livello."""
    if d.tipo == "carica":
        return Conto("carica", 0, caso.randint(*d.numeri))
    giu = d.tipo in ("togli", "scrivi-togli")
    for _ in range(1000):
        a, b = caso.randint(11, 89), caso.randint(11, 89)
        if d.tipo == "problema":
            testo, operazione = caso.choice(PROBLEMI)
            if operazione == "+":
                a, b = caso.randint(11, 70), caso.randint(5, 29)
                ok = a + b <= 99 and (a % 10 + b % 10 >= 10) == bool(d.cambio)
            elif operazione == "-":
                a, b = caso.randint(25, 95), caso.randint(5, 29)
                ok = a - b >= 5 and (a % 10 < b % 10) == bool(d.cambio)
            else:
                ok = b - a >= 5 and con_cambio(a, b) == bool(d.cambio)
            if ok:
                return Conto("problema", a, b, testo.format(a=a, n=b), operazione)
            continue
        if (a > b) != giu or abs(a - b) < 5 or a // 10 == b // 10:
            continue
        if d.cambio is not None and con_cambio(a, b) != d.cambio:
            continue
        return Conto(d.tipo, a, b)
    raise RuntimeError("Colonnina: nessun conto")       # non succede: le prove lo provano


def decine_e_unita(numero: int) -> str:
    """"3 decine e 8 unità" detto bene: una decina, un'unità."""
    d, u = divmod(numero, 10)
    parti = []
    if d:
        parti.append("una decina" if d == 1 else f"{d} decine")
    if u:
        parti.append("un'unità" if u == 1 else f"{u} unità")
    return " e ".join(parti) or "zero"


class Tasto(NamedTuple):
    rett: pygame.Rect
    passo: int             # +10, +1, -10, -1


class Colonnina(c.Scena):
    GIOCO = "colonnina"    # la targhetta del livello apre la scelta del livello

    def __init__(self, *argomenti, caso: random.Random | None = None, sfida: bool = False,
                 livello: int | None = None):
        super().__init__(*argomenti)
        self.caso = caso or random.Random()
        self.sfida = c.Sfida(self, "colonnina") if sfida else None
        self.livello = LIVELLO_SFIDA if self.sfida else (livello or self.progressi.da_dove_ripartire("colonnina")) - 1
        self.tempo = 0.0
        self.giro = 0
        self.detto_cambio = False
        self.fatica = c.Fatica(2)
        self.piu_facile = False         # alla fine della festa si torna al livello prima
        if self.sfida:
            intro = [self.frasi.testo("sfida-inizio"), self.frasi.testo("colonnina-sfida")]
        else:
            intro = [self.frasi.testo("colonnina-inizio")]
            if FRASI_DEL_LIVELLO.get(self.livello):
                intro.append(self.frasi.testo(FRASI_DEL_LIVELLO[self.livello]))
        self.nuovo_giro(intro)

    @property
    def d(self) -> Livello:
        if self.sfida:          # nella sfida si mescolano i conti scritti più difficili
            return livello(self.caso_sfida)
        return livello(self.livello)

    @property
    def scritto(self) -> bool:
        return self.conto.tipo in ("scrivi-aggiungi", "scrivi-togli", "problema")

    # --- i giri --------------------------------------------------------------------------------------
    def nuovo_giro(self, prima: list[str] | None = None) -> None:
        self.caso_sfida = self.caso.choice((7, 9, 11)) if self.sfida else 0
        self.conto = nuovo_conto(self.d, self.caso)
        self.carica = self.conto.a          # la carica della pila (con i tasti, o dove arriva la risposta)
        self.mostrata = float(self.carica)  # quella disegnata: va verso self.carica a poco a poco
        self.scritta = ""                   # la risposta scritta con la tastiera
        self.sbagli = 0
        self.festa = 0.0
        self.mostra = 0.0                   # la pila si sta riempiendo con la risposta scritta
        self.provata: int | None = None     # la risposta che la pila sta mostrando
        guidati = CONTI_GUIDATI_PRIMO_LIVELLO if self.livello == 0 else CONTI_GUIDATI
        self.guidato = not self.sfida and not self.scritto and self.giro < guidati   # la pila aiuta
        self.voce.dici(" ".join(p for p in [*(prima or []), self.domanda()] if p))

    def domanda(self) -> str:
        k = self.conto
        if k.tipo == "carica":
            return self.frasi.testo("colonnina-carica", numero=str(k.b))
        if k.tipo == "aggiungi":
            return self.frasi.testo("colonnina-aggiungi", a=str(k.a), b=str(k.b))
        if k.tipo == "togli":
            return self.frasi.testo("colonnina-togli", a=str(k.a), b=str(k.b))
        if k.tipo == "scrivi-aggiungi":
            return self.frasi.testo("colonnina-domanda-aggiungi", a=str(k.a), b=str(k.b))
        if k.tipo == "scrivi-togli":
            return self.frasi.testo("colonnina-domanda-togli", a=str(k.a), b=str(k.b))
        return k.testo

    def testo_della_domanda(self) -> str:
        """La consegna scritta in alto."""
        k = self.conto
        return {"carica": f"Carica la pila fino a {k.b}!", "aggiungi": f"Ne hai {k.a}: carica fino a {k.b}!",
                "togli": f"Ne hai {k.a}, ne servono {k.b}: togli!",
                "scrivi-aggiungi": f"Ne hai {k.a}, ne servono {k.b}: quante ne aggiungi?",
                "scrivi-togli": f"Ne hai {k.a}, ne servono {k.b}: quante ne togli?"}.get(k.tipo, k.testo)

    def giusto(self, frase: str) -> None:
        self.festa = GIRO_FATTO_S
        parti = [self.frasi.testo("brava"), frase]
        if self.sfida:
            parti.append(self.sfida.punto())
        else:
            self.giro += 1
            if self.giro >= self.d.giri:
                self.fatica.conta(self.sbagli >= 2)
                parti.append(self.premia("colonnina",
                                         self.progressi.livello_completato("colonnina", self.livello + 1)))
            elif self.fatica.prova(self.sbagli >= 2) and self.livello > 0:
                self.piu_facile = True
        self.voce.dici(" ".join(p for p in parti if p))

    def frase_del_conto(self) -> str:
        """Il conto detto per intero: 38 più 14 fa 52."""
        k = self.conto
        if k.tipo in ("carica",):
            return self.frasi.testo("colonnina-fatto-carica", parti=decine_e_unita(k.b), numero=str(k.b))
        if k.tipo in ("aggiungi", "scrivi-aggiungi"):
            return self.frasi.testo("colonnina-fatto-aggiungi", a=str(k.a), n=str(k.b - k.a), b=str(k.b))
        if k.tipo in ("togli", "scrivi-togli"):
            return self.frasi.testo("colonnina-fatto-togli", a=str(k.a), n=str(k.a - k.b), b=str(k.b))
        segno = "meno" if k.operazione != "+" else "più"
        primo, secondo = (k.b, k.a) if k.operazione == "manca" else (k.a, k.b)
        return self.frasi.testo("colonnina-fatto-problema", a=str(primo), segno=segno, n=str(secondo),
                                risposta=str(k.risposta))

    def dopo_la_festa(self) -> None:
        if self.piu_facile:                        # due conti faticosi: il livello prima, poi si risale
            self.piu_facile = False
            self.livello -= 1
            self.giro = 0
            self.nuovo_giro([self.frasi.testo("piu-facile")])
        elif not self.sfida and self.giro >= self.d.giri:
            self.livello += 1
            self.giro = 0
            self.nuovo_giro([self.frasi.testo(FRASI_DEL_LIVELLO.get(self.livello, "colonnina-livello-nuovo"))])
        else:
            self.nuovo_giro()

    # --- i tasti +10, +1, -10, -1 ----------------------------------------------------------------------
    LARGHEZZA_TASTO, SPAZIO_TASTI, SPAZIO_OK = 150, 24, 56

    def tasti(self) -> list[Tasto]:
        larghezza, altezza, spazio = c.z(self.LARGHEZZA_TASTO), c.z(110), c.z(self.SPAZIO_TASTI)
        sinistra = c.LARGO // 2 - (5 * larghezza + 3 * spazio + c.z(self.SPAZIO_OK)) // 2 + c.z(40)
        return [Tasto(pygame.Rect(sinistra + i * (larghezza + spazio), c.ALTO - c.z(150), larghezza, altezza), passo)
                for i, passo in enumerate((10, 1, -10, -1))]

    def rett_conferma(self) -> pygame.Rect:
        """Il tasto OK, staccato dagli altri quattro: Pixellino guarda la carica solo quando si preme."""
        ultimo = self.tasti()[-1].rett
        return ultimo.move(ultimo.width + c.z(self.SPAZIO_OK), 0)

    def premi_tasto(self, passo: int) -> None:
        prima = self.carica
        self.carica = min(100, max(0, self.carica + passo))
        self.mostrata = float(self.carica)
        if self.carica == prima:
            return
        if not self.detto_cambio and prima // 10 != self.carica // 10 and abs(passo) == 1:
            self.detto_cambio = True       # la prima volta che si passa una decina con le unità
            self.voce.dici(self.frasi.testo("colonnina-cambio" if passo > 0 else "colonnina-rompi"))

    def conferma(self) -> None:
        """OK nei livelli con i tasti: giusto, oppure quanto c'è e se aggiungere o togliere (la pila resta
        com'è, così si corregge da lì). Dopo tre conferme sbagliate, la soluzione."""
        k = self.conto
        if self.carica == k.b:
            self.giusto(self.frase_del_conto())
            return
        self.sbagli += 1
        if self.sbagli >= SBAGLI_PER_SOLUZIONE:
            self.dopo_lo_sbaglio(self.carica)
            return
        id_frase = "colonnina-conferma-poco" if self.carica < k.b else "colonnina-conferma-troppo"
        self.voce.dici(self.frasi.testo(id_frase, carica=str(self.carica), numero=str(k.b)))

    # --- la risposta scritta ---------------------------------------------------------------------------
    def rett_risposta(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, c.z(240), c.z(100))
        r.midbottom = (c.LARGO // 2 - c.z(80), c.ALTO - c.z(40))
        return r

    def rett_ok(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, c.z(140), c.z(100))
        r.midleft = (self.rett_risposta().right + c.z(30), self.rett_risposta().centery)
        return r

    def rispondi(self) -> None:
        if not self.scritta:
            return
        numero = int(self.scritta)
        self.scritta = ""
        k = self.conto
        if numero == k.risposta:
            if k.tipo == "scrivi-aggiungi":
                self.carica = k.b
            elif k.tipo == "scrivi-togli":
                self.carica = k.b
            self.giusto(self.frase_del_conto())
            return
        if self.sfida:                     # nella sfida: un cuore, la soluzione, e il conto dopo
            testo = self.frasi.testo("colonnina-non-e", risposta=str(numero)) + " " + self.frase_del_conto()
            if self.sfida.perdi():
                testo += " " + self.sfida.frase_persa()
                self.sfida.ricomincia()
            else:
                testo += " " + self.frasi.testo("sfida-cuore")
            self.festa = GIRO_FATTO_S + 1.0
            self.voce.dici(testo)
            return
        self.sbagli += 1
        if k.tipo in ("scrivi-aggiungi", "scrivi-togli"):   # la pila mostra dove si arriva con quella risposta
            self.provata = numero
            self.carica = min(100, max(0, k.a + numero if k.tipo == "scrivi-aggiungi" else k.a - numero))
            self.mostra = MOSTRA_S
            return
        self.dopo_lo_sbaglio(numero)

    def dopo_lo_sbaglio(self, numero: int) -> None:
        """Che cosa dice Pixellino dopo una risposta sbagliata (dopo tre, la soluzione e il conto dopo)."""
        k = self.conto
        if self.sbagli >= SBAGLI_PER_SOLUZIONE:
            if k.tipo != "problema":
                self.carica = k.b                          # la pila mostra la carica giusta
            self.voce.dici(self.frasi.testo("colonnina-soluzione", conto=self.frase_del_conto()))
            self.festa = GIRO_FATTO_S + 1.5                # poi un conto nuovo, senza contarlo
            if self.fatica.prova(True) and self.livello > 0:
                self.piu_facile = True
            return
        if k.tipo == "problema":
            segno = "meno" if k.operazione != "+" else "più"
            primo, secondo = (k.b, k.a) if k.operazione == "manca" else (k.a, k.b)
            self.voce.dici(self.frasi.testo("colonnina-problema-aiuto", risposta=str(numero), segno=segno,
                                            a=str(primo), n=str(secondo)))
            return
        aggiunge = k.tipo == "scrivi-aggiungi"
        if (self.carica < k.b) == aggiunge:
            id_frase = "colonnina-poco" if aggiunge else "colonnina-poco-tolto"
        else:
            id_frase = "colonnina-troppo" if aggiunge else "colonnina-troppo-tolto"
        self.voce.dici(self.frasi.testo(id_frase, risposta=str(numero), arrivi=str(self.carica)))

    # --- eventi e tempo --------------------------------------------------------------------------------
    def spazio(self) -> bool:
        """La barra spaziatrice qui la usa già il gioco (ripete la domanda): il tasto arriva a gestisci()."""
        return False

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if self.fine or self.festa > 0 or self.mostra > 0:
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.scritto:
                if self.rett_ok().collidepoint(evento.pos):
                    self.rispondi()
            else:
                for tasto in self.tasti():
                    if tasto.rett.collidepoint(evento.pos):
                        self.premi_tasto(tasto.passo)
                if self.rett_conferma().collidepoint(evento.pos):
                    self.conferma()
        elif evento.type == pygame.KEYDOWN and not self.scritto:
            if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.conferma()
            elif evento.key == pygame.K_SPACE:
                self.voce.dici(self.domanda())
        elif evento.type == pygame.KEYDOWN and self.scritto:
            if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.rispondi()
            elif evento.key == pygame.K_BACKSPACE:
                self.scritta = self.scritta[:-1]
            elif evento.key == pygame.K_SPACE:
                self.voce.dici(self.domanda())
            elif evento.unicode and evento.unicode.isdigit() and len(self.scritta) < 3:
                self.scritta += evento.unicode

    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        passo = max(1.0, abs(self.carica - self.mostrata) * 4) * secondi * 6
        if abs(self.carica - self.mostrata) <= passo:
            self.mostrata = float(self.carica)
        else:
            self.mostrata += passo if self.carica > self.mostrata else -passo
        if self.mostra > 0:
            self.mostra -= secondi
            if self.mostra <= 0:
                self.mostra = 0.0
                self.dopo_lo_sbaglio(self.provata)
                if self.festa == 0:            # si riprova: la pila torna com'era
                    self.carica = self.conto.a
        if self.festa > 0:
            self.festa = self.scorri(self.festa, secondi)
            if self.festa <= 0:
                self.festa = 0.0
                self.dopo_la_festa()

    # --- il disegno ----------------------------------------------------------------------------------
    def rett_pila(self) -> pygame.Rect:
        r = pygame.Rect(0, 0, c.z(780), c.z(300))
        r.midtop = (c.LARGO // 2 - c.z(20), c.z(250))
        return r

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.fill(SFONDO)
        self._pila(schermo)
        self._numeri(schermo)
        if self.scritto:
            self._risposta(schermo)
        else:
            self._tasti(schermo)
        posa = ("salto" if int(self.tempo / 0.3) % 2 else "braccia-su") if self.festa > 0 and self.carica == \
            self.conto.b else "normale"
        figura = self.risorse.sprite(f"pixellino-{posa}", c.pixel(3))
        schermo.blit(figura, figura.get_rect(midbottom=(c.z(90), c.ALTO - c.z(30))))
        self._testata(schermo)

    def _pila(self, schermo: pygame.Surface) -> None:
        """La pila: dieci colonne da dieci cubetti. Le decine piene sono barrette verdi; le unità, cubetti blu.
        Nei conti guidati si vede anche quanto manca (tratteggiato) o quanto togliere (bordo rosso)."""
        r = self.rett_pila()
        pygame.draw.rect(schermo, c.SCURO, r.inflate(c.z(16), c.z(16)), border_radius=c.z(22))
        pygame.draw.rect(schermo, VUOTO, r, border_radius=c.z(14))
        polo = pygame.Rect(0, 0, c.z(30), c.z(110))
        polo.midleft = (r.right + c.z(8), r.centery)
        pygame.draw.rect(schermo, c.SCURO, polo, border_radius=c.z(8))
        colonna_w = r.width // 10
        cella_h = (r.height - c.z(20)) // 10
        valore = round(self.mostrata)
        k = self.conto
        aiuto = self.guidato
        for colonna in range(10):
            x = r.left + colonna * colonna_w + c.z(8)
            w = colonna_w - c.z(16)
            piena = (colonna + 1) * 10 <= valore
            if piena:                             # una decina: la barretta intera
                barra = pygame.Rect(x, r.bottom - c.z(10) - 10 * cella_h, w, 10 * cella_h)
                pygame.draw.rect(schermo, CARICA, barra, border_radius=c.z(6))
                for j in range(1, 10):
                    y = barra.bottom - j * cella_h
                    pygame.draw.line(schermo, CARICA_SCURA, (barra.left + c.z(4), y), (barra.right - c.z(5), y),
                                     max(1, c.z(2)))
                pygame.draw.rect(schermo, c.SCURO, barra, width=max(2, c.z(3)), border_radius=c.z(6))
            for j in range(10):
                n = colonna * 10 + j + 1          # il numero di questo cubetto
                cella = pygame.Rect(x + c.z(3), r.bottom - c.z(10) - (j + 1) * cella_h + c.z(2), w - c.z(6),
                                    cella_h - c.z(4))
                if piena:
                    if aiuto and k.tipo == "togli" and n > k.b:   # da togliere
                        pygame.draw.rect(schermo, DA_TOGLIERE, cella, width=max(2, c.z(3)), border_radius=c.z(4))
                    continue
                if n <= valore:                   # un'unità: il cubetto
                    pygame.draw.rect(schermo, UNITA, cella, border_radius=c.z(4))
                    pygame.draw.rect(schermo, c.SCURO, cella, width=max(2, c.z(3)), border_radius=c.z(4))
                    if aiuto and k.tipo == "togli" and n > k.b:
                        pygame.draw.rect(schermo, DA_TOGLIERE, cella, width=max(2, c.z(3)), border_radius=c.z(4))
                elif aiuto and k.b > k.a and n <= k.b:            # quanto manca, tratteggiato
                    self._tratteggio(schermo, cella)

    def _tratteggio(self, schermo: pygame.Surface, r: pygame.Rect) -> None:
        colore = (150, 200, 170)
        trattino = max(2, c.z(6))
        for x in range(r.left, r.right, trattino * 2):
            pygame.draw.line(schermo, colore, (x, r.top), (min(x + trattino, r.right), r.top), max(1, c.z(2)))
            pygame.draw.line(schermo, colore, (x, r.bottom), (min(x + trattino, r.right), r.bottom), max(1, c.z(2)))
        for y in (r.left, r.right):
            pygame.draw.line(schermo, colore, (y, r.top), (y, r.bottom), max(1, c.z(2)))

    def _numeri(self, schermo: pygame.Surface) -> None:
        """Sotto la pila: quanto c'è (decine e unità) e il conto mentre si fa."""
        r = self.rett_pila()
        valore = round(self.mostrata)
        k = self.conto
        y = r.bottom + c.z(40)
        if k.tipo == "problema":
            return
        testo = f"Carica: {valore}   ({decine_e_unita(valore)})" if not self.scritto or self.mostra > 0 \
            else f"Carica: {k.a}"
        c.scrivi(schermo, self.risorse, testo, 30, c.SCURO, (c.LARGO // 2, y))
        if k.tipo in ("aggiungi", "togli") and valore != k.a:
            segno, n = ("+", valore - k.a) if valore >= k.a else ("−", k.a - valore)
            c.scrivi(schermo, self.risorse, f"{k.a} {segno} {n} = {valore}", 30, (60, 110, 90), (c.LARGO // 2, y + c.z(44)))

    def _tasti(self, schermo: pygame.Surface) -> None:
        for tasto in self.tasti():
            r = tasto.rett
            pygame.draw.rect(schermo, c.GIALLO if tasto.passo > 0 else (255, 200, 200), r, border_radius=c.z(24))
            pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(4)), border_radius=c.z(24))
            segno = "+" if tasto.passo > 0 else "−"
            c.scrivi(schermo, self.risorse, f"{segno}{abs(tasto.passo)}", 40, c.SCURO, (r.centerx, r.top + c.z(42)))
            c.scrivi(schermo, self.risorse, "decina" if abs(tasto.passo) == 10 else "unità", 20, c.SCURO,
                     (r.centerx, r.bottom - c.z(24)))
        ok = self.rett_conferma()
        pygame.draw.rect(schermo, c.VERDE, ok, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, ok, width=max(2, c.z(4)), border_radius=c.z(24))
        c.scrivi(schermo, self.risorse, "OK", 40, c.SCURO, (ok.centerx, ok.top + c.z(42)))
        c.scrivi(schermo, self.risorse, "ho finito", 20, c.SCURO, (ok.centerx, ok.bottom - c.z(24)))

    def _risposta(self, schermo: pygame.Surface) -> None:
        r = self.rett_risposta()
        pygame.draw.rect(schermo, c.BIANCO, r, border_radius=c.z(20))
        pygame.draw.rect(schermo, c.SCURO, r, width=max(2, c.z(4)), border_radius=c.z(20))
        cursore = "|" if int(self.tempo * 2) % 2 == 0 and self.festa == 0 else " "
        c.scrivi(schermo, self.risorse, self.scritta + cursore, 56, c.SCURO, r.center)
        ok = self.rett_ok()
        pygame.draw.rect(schermo, c.VERDE, ok, border_radius=c.z(20))
        pygame.draw.rect(schermo, c.SCURO, ok, width=max(2, c.z(4)), border_radius=c.z(20))
        c.scrivi(schermo, self.risorse, "OK", 40, c.SCURO, ok.center)
        c.scrivi(schermo, self.risorse, "scrivi il numero e premi Invio", 20, c.SCURO,
                 (r.centerx + c.z(85), r.top - c.z(20)))

    def _testata(self, schermo: pygame.Surface) -> None:
        self.casa.disegna(schermo, self.risorse)
        if self.sfida:
            self.sfida.disegna(schermo, self.risorse, (c.z(150), c.z(24)))
        cartellino = pygame.Rect(c.z(140), c.z(130), c.LARGO - c.z(280), c.z(96))
        if self.sfida:
            cartellino.top = c.z(130)
        pygame.draw.rect(schermo, c.CREMA, cartellino, border_radius=c.z(24))
        pygame.draw.rect(schermo, c.SCURO, cartellino, width=max(2, c.z(4)), border_radius=c.z(24))
        righe = a_capo(self.testo_della_domanda(), self.risorse.carattere(28), cartellino.width - c.z(40))
        for i, riga in enumerate(righe):
            y = cartellino.centery + round((i - (len(righe) - 1) / 2) * c.z(36))
            c.scrivi(schermo, self.risorse, riga, 28, c.SCURO, (cartellino.centerx, y))
        if not self.sfida:
            c.scrivi(schermo, self.risorse, "Ricarica la colonnina", 40, c.SCURO, (c.LARGO // 2, c.z(68)), bordo=c.BIANCO)
        self.targhetta(schermo, "Sfida" if self.sfida else f"Livello {self.livello + 1}")


def a_capo(testo: str, carattere: pygame.font.Font, larghezza: int) -> list[str]:
    """Il testo spezzato in righe che stanno in 'larghezza'."""
    righe, riga = [], ""
    for parola in testo.split():
        prova = f"{riga} {parola}".strip()
        if riga and carattere.size(prova)[0] > larghezza:
            righe.append(riga)
            riga = parola
        else:
            riga = prova
    return righe + [riga] if riga else righe
