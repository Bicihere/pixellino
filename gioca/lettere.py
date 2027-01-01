"""Premi la lettera: compare una lettera (poi una sillaba, una parola, due parole), Pixellino la dice, la
bambina la scrive sulla tastiera. La curva fino al livello 15 (progetto-giochi.md):

- livelli 1-5: le lettere, prima le vocali, poi sempre più consonanti;
- livelli 6-7: maiuscole e minuscole mescolate (il tasto è lo stesso);
- livelli 8-9: le sillabe, prima semplici (MA, TO), poi difficili (CHE, GLI, SCI);
- livelli 10-12: le parole con la figura, sempre più lunghe;
- livelli 13-15: le lettere accentate (è, à...), l'apostrofo, due parole con lo spazio.

Sbagliare non toglie niente: Pixellino dice la lettera che manca. Spazio (o Invio) fa risentire, salvo
quando nella parola tocca proprio allo spazio. Con tutte le stelline si apre la **sfida**: il dettato,
Pixellino dice la parola senza mostrarla, un tasto sbagliato costa un cuore; si contano le parole di fila.
"""

from __future__ import annotations

import random
from typing import NamedTuple

import pygame

import comune as c

NOMI = {
    "a": "a", "b": "bi", "c": "ci", "d": "di", "e": "e", "f": "effe", "g": "gi", "h": "acca", "i": "i",
    "j": "i lunga", "k": "cappa", "l": "elle", "m": "emme", "n": "enne", "o": "o", "p": "pi", "q": "cu",
    "r": "erre", "s": "esse", "t": "ti", "u": "u", "v": "vu", "w": "doppia vu", "x": "ics", "y": "ipsilon",
    "z": "zeta",
    "è": "e con l'accento", "é": "e con l'accento", "à": "a con l'accento", "ì": "i con l'accento",
    "ò": "o con l'accento", "ù": "u con l'accento", "'": "l'apostrofo", " ": "lo spazio",
}
"""Come si chiamano le lettere (e gli altri tasti) in italiano: Pixellino dice il nome, non il suono."""
GRUPPI = ["aeiou", "bcdfg", "lmnprst", "hqvz", "jkwxy"]
"""Le lettere che si aggiungono nei primi cinque livelli: prima le vocali."""
ALFABETO = "".join(GRUPPI)
SILLABE = (["ma", "pa", "la", "to", "ne", "ri", "so", "bu", "fi", "de", "co", "gi", "lu", "ve"],
           ["che", "chi", "ghe", "ghi", "gli", "gno", "sci", "sce", "qua", "cia"])
PAROLE = (["casa", "cuore", "pino", "fiore", "monte"],
          ["stella", "albero", "chiave", "nuvola", "bosco"],
          ["medaglia", "montagne", "pixellino", "colonnina", "amica"])
ACCENTI = ["è", "più", "città", "papà", "perché", "però", "caffè", "virtù"]
APOSTROFI = ["l'albero", "l'amica", "l'ape", "c'è", "l'isola", "un'oca"]
DUE_PAROLE = ["la casa", "il pino", "un fiore", "c'è il sole", "la mia amica", "è bello"]
FIGURE = {"casa": "casetta", "cuore": "cuore", "pino": "pino", "fiore": "fiore", "monte": "montagna",
          "stella": "stellina", "albero": "albero", "chiave": "chiave", "nuvola": "nuvola", "bosco": "bosco",
          "medaglia": "medaglia", "montagne": "montagne", "pixellino": "pixellino-normale",
          "colonnina": "presa", "amica": "amica-normale"}
"""Le parole dei livelli 10-12 con il loro disegno."""
GIUSTE_PER_LIVELLO = 10
"""Le lettere di un livello (prima 6; le sillabe 6, prima 5) (progressione uniformata, 28 dicembre: circa un minuto per livello in tutti i giochi)."""
MOLLEGGIO_S = 0.32


class Livello(NamedTuple):
    tipo: str                    # lettere, maiuscole, sillabe, parole, accenti, apostrofi, due-parole, misto
    elementi: list
    quanti: int                  # quante giuste per finire il livello


def livello(numero: int) -> Livello:
    """Il livello (contato da 0). Dopo il 15 si mescolano parole, accenti, apostrofi e due parole."""
    n = max(numero, 0) + 1
    if n <= 5:
        return Livello("lettere", list(lettere_del_livello(numero)), GIUSTE_PER_LIVELLO)
    if n <= 7:
        return Livello("maiuscole", list(ALFABETO), GIUSTE_PER_LIVELLO)
    if n <= 9:
        return Livello("sillabe", SILLABE[n - 8], 6)
    if n <= 12:
        return Livello("parole", PAROLE[n - 10], 4)
    if n == 13:
        return Livello("accenti", ACCENTI, 4)
    if n == 14:
        return Livello("apostrofi", APOSTROFI, 4)
    if n == 15:
        return Livello("due-parole", DUE_PAROLE, 4)
    return Livello("misto", PAROLE[1] + PAROLE[2] + ACCENTI + APOSTROFI + DUE_PAROLE, 4)


def lettere_del_livello(livello_: int) -> str:
    """Le lettere dei primi cinque livelli (dopo, tutto l'alfabeto)."""
    return "".join(GRUPPI[: min(livello_, len(GRUPPI) - 1) + 1])


FRASI_DEL_LIVELLO = {6: "lettere-maiuscole", 8: "lettere-sillabe", 10: "lettere-parole", 13: "lettere-accenti",
                     14: "lettere-apostrofo", 15: "lettere-spazio"}
"""Che cosa dice Pixellino arrivando a un livello (2-5: lettere-livello, gli altri lettere-livello-nuovo)."""
DETTATO = PAROLE[0] + PAROLE[1] + PAROLE[2] + ACCENTI + APOSTROFI + DUE_PAROLE


def larghezza_disegnata(carattere: pygame.font.Font, mostrate: list[str], dettato: bool) -> int:
    """Quanto è larga la parola come la disegna il foglio: una lettera alla volta, lo spazio doppio, e nel
    dettato i trattini al posto delle lettere ancora da scrivere (si misura il più largo dei due)."""
    lettere = sum(carattere.size(ch if ch != " " else "  ")[0] for ch in mostrate)
    if not dettato:
        return lettere
    return max(lettere, sum(carattere.size("_" if ch != " " else "  ")[0] for ch in mostrate))


def dimensione_parola(risorse, mostrate: list[str], dettato: bool, larghezza: int) -> int:
    """120, o più piccola quanto basta perché la parola stia nel foglio (non meno di 40)."""
    dimensione = 120
    while dimensione > 40 and larghezza_disegnata(risorse.carattere(dimensione), mostrate, dettato) > larghezza:
        dimensione -= 4
    return dimensione


def uguali(premuto: str, atteso: str) -> bool:
    """Il tasto giusto: maiuscole e minuscole uguali, e anche è ed é (in "perché" il tasto è con Maiusc)."""
    premuto, atteso = premuto.lower(), atteso.lower()
    return premuto == atteso or {premuto, atteso} == {"è", "é"}


class Lettere(c.Scena):
    GIOCO = "lettere"    # la targhetta del livello apre la scelta del livello

    def __init__(self, *argomenti, caso: random.Random | None = None, sfida: bool = False,
                 livello: int | None = None):
        super().__init__(*argomenti)
        self.caso = caso or random.Random()
        self.sfida = c.Sfida(self, "lettere") if sfida else None
        self.livello = 0 if self.sfida else (livello or self.progressi.da_dove_ripartire("lettere")) - 1
        self.giuste = 0
        self.fatica = c.Fatica(2)
        self.errori_qui = 0             # i tasti sbagliati in quella da scrivere adesso
        self.lettera = ""         # quello da scrivere: una lettera, una sillaba, una parola, due parole
        self.scritte = 0          # quante lettere sono già scritte
        self.maiuscola = False    # livelli 6-7: la lettera si vede maiuscola
        self.festa = 0.0          # secondi di festa dopo la parola giusta
        self.scossa = 0.0         # secondi in cui trema dopo un tasto sbagliato
        self.tempo = 0.0
        if self.sfida:
            self.voce.dici(self.frasi.testo("sfida-inizio"))
        self.nuova()

    @property
    def tipo(self) -> str:
        return "dettato" if self.sfida else livello(self.livello).tipo

    def nuova(self) -> None:
        self.errori_qui = 0
        elementi = DETTATO if self.sfida else livello(self.livello).elementi
        possibili = [e for e in elementi if e != self.lettera] or elementi
        self.lettera = self.caso.choice(possibili)
        self.scritte = 0
        self.maiuscola = self.tipo == "maiuscole" and self.caso.random() < 0.5
        self.di_la_consegna()

    def di_la_consegna(self) -> None:
        if self.tipo in ("lettere", "maiuscole"):
            testo = self.frasi.testo("premi-lettera", lettera=NOMI[self.lettera])
        elif self.tipo == "sillabe":
            testo = self.frasi.testo("scrivi-sillaba", sillaba=self.lettera)
        elif self.tipo == "parole":
            testo = self.frasi.testo("scrivi-parola", parola=self.lettera)
        elif self.tipo == "dettato":
            testo = self.frasi.testo("dettato", parola=self.lettera)
        else:
            testo = self.frasi.testo("scrivi-frase", parola=self.lettera)
        self.voce.dici(testo)

    def atteso(self) -> str:
        """La prossima lettera da scrivere."""
        return self.lettera[self.scritte] if self.scritte < len(self.lettera) else ""

    def tasto(self, carattere: str) -> bool:
        """Un tasto premuto: True se è quello giusto."""
        if self.festa > 0 or not carattere or not self.lettera:
            return False
        if uguali(carattere, self.atteso()):
            self.scritte += 1
            if self.scritte == len(self.lettera):
                self.finita()
            return True
        if carattere.isalpha() or carattere == "'":
            self.sbagliato()
        return False

    def finita(self) -> None:
        """Scritta tutta: festa, e magari un livello nuovo."""
        self.giuste += 1
        self.festa = 1.2
        if self.sfida:
            dopo = self.sfida.punto()
            self.voce.dici(" ".join(t for t in (self.frasi.testo("brava"), dopo) if t))
            return
        if self.giuste % livello(self.livello).quanti:
            if self.fatica.prova(self.errori_qui >= 2) and self.livello > 0:   # due faticose: il livello prima
                self.livello -= 1
                self.giuste = 0
                self.voce.dici(f"{self.frasi.testo('brava')} {self.frasi.testo('piu-facile')}")
                return
            self.voce.dici(self.frasi.testo("brava"))
            return
        stelline = self.premia("lettere", self.progressi.livello_completato("lettere", self.livello + 1))
        self.fatica.conta(self.errori_qui >= 2)
        self.livello += 1
        self.giuste = 0
        n = self.livello + 1
        frase = FRASI_DEL_LIVELLO.get(n, "lettere-livello" if n <= 5 else "lettere-livello-nuovo")
        self.voce.dici(f"{self.frasi.testo(frase)} {stelline}".strip())

    def sbagliato(self) -> None:
        self.scossa = 0.4
        self.errori_qui += 1
        if self.sfida:
            if self.sfida.perdi():
                self.voce.dici(self.sfida.frase_persa())
                self.sfida.ricomincia()
                self.lettera = ""
                self.festa = 1.5                    # un attimo, poi una parola nuova
            else:
                self.voce.dici(self.frasi.testo("sfida-cuore") + " "
                               + self.frasi.testo("dettato", parola=self.lettera))
            return
        nome = NOMI.get(self.atteso().lower(), self.atteso())
        self.voce.dici(self.frasi.testo("lettera-sbagliata", lettera=nome))

    def spazio(self) -> bool:
        """La barra spaziatrice qui la usa già il gioco (ripete la consegna, o scrive lo spazio quando tocca a lui): il tasto arriva a gestisci()."""
        return False

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)
        if evento.type != pygame.KEYDOWN:
            return
        if evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.di_la_consegna()                  # Invio: Pixellino ripete
        elif evento.key == pygame.K_SPACE and self.atteso() != " ":
            self.di_la_consegna()                  # spazio: ripete, salvo quando tocca allo spazio
        else:
            self.tasto(evento.unicode)

    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        self.scossa = max(0.0, self.scossa - secondi)
        if self.festa > 0:
            self.festa = self.scorri(self.festa, secondi)
            if self.festa <= 0:
                self.nuova()

    # --- il disegno ------------------------------------------------------------------------------------
    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.risorse.sfondo("sfondo-semplice"), (0, 0))
        self.casa.disegna(schermo, self.risorse)
        stellina = self.risorse.sprite("stellina", c.pixel(4))
        if self.sfida:
            self.sfida.disegna(schermo, self.risorse, (c.z(150), c.z(24)))
        else:
            for i in range(self.giuste % livello(self.livello).quanti):
                schermo.blit(stellina, (c.z(150 + i * 56), c.z(40)))
        self.targhetta(schermo, "Dettato" if self.sfida else f"Livello {self.livello + 1}")
        foglio = self._foglio(schermo)
        suggerimento = "spazio o Invio: risenti" if " " not in self.lettera else "Invio: risenti"
        c.scrivi(schermo, self.risorse, suggerimento, 26, c.SCURO, (c.LARGO // 2, c.ALTO - c.z(40)), bordo=c.BIANCO)
        if self.festa > 0.5:
            posa = "salto"
        else:
            posa = "piegato" if int(self.tempo / MOLLEGGIO_S) % 2 else "normale"
        pixellino = self.risorse.sprite(f"pixellino-{posa}", c.pixel(4))
        schermo.blit(pixellino, pixellino.get_rect(bottomright=(c.LARGO - c.z(40), c.ALTO - c.z(70))))
        if self.festa > 0:
            for i in range(5):
                schermo.blit(stellina, stellina.get_rect(center=(foglio.centerx + c.z(-240 + i * 120),
                                                               foglio.top - c.z(30 + 40 * self.festa))))

    def _foglio(self, schermo: pygame.Surface) -> pygame.Rect:
        """Il foglio bianco con quello da scrivere: le lettere già scritte in verde, la prossima sottolineata
        (nel dettato non si vede quello che manca: solo i trattini)."""
        una = len(self.lettera) <= 1 and self.tipo != "dettato"
        figura = FIGURE.get(self.lettera) if self.tipo == "parole" else None
        foglio = pygame.Rect(0, 0, c.z(420) if una else c.z(1000), c.z(420) if una else c.z(360))
        dx = c.z(12) if self.scossa and int(self.scossa * 30) % 2 else 0
        foglio.center = (c.LARGO // 2 + dx, c.ALTO // 2 + c.z(10))
        colore = c.VERDE if self.festa > 0 else c.SCURO
        pygame.draw.rect(schermo, c.BIANCO, foglio, border_radius=c.z(40))
        pygame.draw.rect(schermo, colore, foglio, width=max(3, c.z(8)), border_radius=c.z(40))
        if una:
            testo = self.lettera.upper() if self.tipo == "lettere" or self.maiuscola else self.lettera
            c.scrivi(schermo, self.risorse, testo, 300, colore, foglio.center)
            return foglio
        if figura:                                   # tutte alte più o meno uguali (il cuore è piccolo)
            altezza = self.risorse.griglia(figura)[1]
            disegno = self.risorse.sprite(figura, c.pixel(min(10, max(2, round(110 / altezza)))))
            schermo.blit(disegno, disegno.get_rect(midtop=(foglio.centerx, foglio.top + c.z(24))))
        mostrate = [ch.upper() if ch.isalpha() and self.tipo in ("sillabe", "parole") else ch for ch in self.lettera]
        dimensione = dimensione_parola(self.risorse, mostrate, self.tipo == "dettato", foglio.width - 2 * c.z(40))
        carattere = self.risorse.carattere(dimensione)
        larghezze = [carattere.size(ch if ch != " " else "  ")[0] for ch in mostrate]
        x = foglio.centerx - sum(larghezze) // 2
        y = foglio.bottom - c.z(110) if figura else foglio.centery
        for i, (ch, largo) in enumerate(zip(mostrate, larghezze)):
            if i < self.scritte:
                superficie = carattere.render(ch, True, c.VERDE)
            elif self.tipo == "dettato":
                superficie = carattere.render("_" if ch != " " else " ", True, c.SCURO)
            else:
                superficie = carattere.render(ch, True, c.SCURO)
            schermo.blit(superficie, superficie.get_rect(midleft=(x, y)))
            if i == self.scritte and self.festa <= 0:          # la prossima: sottolineata
                pygame.draw.rect(schermo, c.ROSA, (x, y + carattere.get_height() // 2, largo, max(3, c.z(6))))
            x += largo
        return foglio
