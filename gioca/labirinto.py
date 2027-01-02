"""Labirinto: Pixellino parte in alto a sinistra e la bambina lo porta con le frecce alla casetta, in basso a
destra, raccogliendo i cuoricini. Ogni labirinto è nuovo e ha sempre una strada. La curva fino al livello 15
(progetto-giochi.md):

- livelli 1-6: labirinti sempre più grandi, con più cuoricini;
- livelli 7-9: la porta divide il labirinto in due parti, e la casetta è nella seconda: la chiave è nella
  prima, quindi si va prima alla chiave, poi alla porta, poi alla casetta (idea del genitore);
- livelli 10-12: tre parti e due porte, rossa e blu, ognuna con la sua chiave;
- livelli 13-15: una nuvola attraversa la strada, avanti e indietro: dove c'è lei non si passa, si aspetta che
  si sposti. Va di traverso alla strada giusta (vola sopra i muri) e può passare sopra Pixellino, così nessuna
  casella resta chiusa per sempre (1 gennaio 2027: prima andava lungo la strada e non entrava nella casella di
  Pixellino, e in un corridoio non si superava più). Sopra la strada si ferma NUVOLA_SOSTA_S secondi: si passa
  solo quando si sposta, per poco (sempre il 1 gennaio: senza fermarsi non era un ostacolo).

Nel gioco normale non si perde mai. Con tutte le stelline si apre la **sfida** (comune.Sfida): il labirinto
del livello 15 al buio, con la luce solo intorno a Pixellino, tutti i cuoricini da raccogliere prima della
casetta e i passi contati; finiti i passi si perde un cuore e si riprova. Si contano i labirinti di fila.
"""

from __future__ import annotations

import random
from collections import deque
from typing import NamedTuple

import pygame

import comune as c
import musica_giochi

DIREZIONI = {pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0)}
MISURE = [(5, 3), (7, 4), (9, 5), (11, 6), (13, 7), (15, 8)]
"""Colonne e righe dei primi sei livelli."""
MOLLEGGIO_S = 0.3
LIVELLO_SFIDA = 14
"""La sfida è il labirinto del livello 15 (contato da 0)."""
NUVOLA_PASSO_S = 0.75
"""Ogni quanto la nuvola si sposta di una casella."""
NUVOLA_SOSTA_S = 2.5
"""Quanto resta la nuvola sopra la strada giusta, prima di spostarsi: è un ostacolo vero, si passa solo nel
momento in cui si sposta (il genitore, 1 gennaio 2027: passando di lì senza fermarsi non bloccava quasi mai)."""
AVVISO_S = 2.5
"""Gli avvisi (porta chiusa, nuvola) non si ripetono più spesso di così."""

COLORI_PORTE = {"gialla": (238, 186, 70), "rossa": (239, 71, 111), "blu": (76, 201, 240)}
CHIAVI = {"gialla": "chiave", "rossa": "chiave-rossa", "blu": "chiave-blu"}


class Livello(NamedTuple):
    colonne: int
    righe: int
    porte: int                   # 0, 1 (gialla) o 2 (rossa e blu)
    nuvola: bool
    cuori: int                   # i cuoricini da raccogliere


def livello(numero: int) -> Livello:
    """Il livello (contato da 0); dal 16 resta come il 15."""
    n = max(numero, 0) + 1
    if n <= 6:
        colonne, righe = MISURE[n - 1]
        return Livello(colonne, righe, 0, False, min(6, 1 + n))
    porte = 1 if n <= 9 or n in (13, 14) else 2
    colonne, righe = MISURE[4] if n == 7 else MISURE[5]
    return Livello(colonne, righe, porte, n >= 13, 4)


FRASI_DEL_LIVELLO = {7: "labirinto-porta", 10: "labirinto-due-porte", 13: "labirinto-nuvola"}
"""Che cosa dice Pixellino arrivando a un livello (gli altri: labirinto-livello)."""


def zona() -> pygame.Rect:
    return pygame.Rect(c.z(40), c.z(140), c.LARGO - c.z(80), c.ALTO - c.z(170))


def scava(passaggi: dict, celle: set, partenza: tuple[int, int], caso: random.Random) -> None:
    """Un labirinto "perfetto" dentro 'celle' (fra due caselle una e una sola strada), scavato a caso."""
    visitate = {partenza}
    pila = [partenza]
    while pila:
        x, y = pila[-1]
        vicine = [(x + dx, y + dy) for dx, dy in DIREZIONI.values()
                  if (x + dx, y + dy) in celle and (x + dx, y + dy) not in visitate]
        if not vicine:
            pila.pop()
            continue
        prossima = caso.choice(vicine)
        passaggi[(x, y)].add(prossima)
        passaggi[prossima].add((x, y))
        visitate.add(prossima)
        pila.append(prossima)


def genera(colonne: int, righe: int, caso: random.Random) -> dict[tuple[int, int], set[tuple[int, int]]]:
    """Un labirinto perfetto: per ogni casella, le caselle vicine raggiungibili senza muro."""
    passaggi: dict[tuple[int, int], set[tuple[int, int]]] = {(x, y): set() for x in range(colonne) for y in range(righe)}
    scava(passaggi, set(passaggi), (0, 0), caso)
    return passaggi


def genera_a_parti(colonne: int, righe: int, parti: int, caso: random.Random):
    """Un labirinto diviso in 'parti' (da sinistra a destra), ognuna un labirinto per conto suo, collegate da
    un solo passaggio: la porta. Restituisce i passaggi e le porte (coppie di caselle, da sinistra a destra)."""
    passaggi: dict[tuple[int, int], set[tuple[int, int]]] = {(x, y): set() for x in range(colonne) for y in range(righe)}
    confini = [round(colonne * i / parti) for i in range(parti + 1)]
    porte = []
    for i in range(parti):
        celle = {(x, y) for x in range(confini[i], confini[i + 1]) for y in range(righe)}
        scava(passaggi, celle, (confini[i], 0), caso)
        if i:
            riga = caso.randrange(righe)
            a, b = (confini[i] - 1, riga), (confini[i], riga)
            passaggi[a].add(b)
            passaggi[b].add(a)
            porte.append((a, b))
    return passaggi, porte


def casetta_in_un_cunicolo(passaggi, casetta, celle, caso: random.Random) -> None:
    """La casetta in fondo a un cunicolo tutto suo (una sola uscita): arrivandoci il livello finisce, e se stesse
    sulla strada verso altre caselle i cuoricini al di là non si potrebbero prendere (genitore, 28 dicembre).
    Si chiude un'uscita della casetta e si apre un passaggio fra le due metà che restano, altrove: il labirinto
    resta "perfetto" (una e una sola strada fra due caselle). Il passaggio nuovo è dentro 'celle' (la parte
    della casetta, quando le porte dividono il labirinto)."""
    while len(passaggi[casetta]) > 1:
        chiusa = caso.choice(sorted(passaggi[casetta]))
        passaggi[casetta].discard(chiusa)
        passaggi[chiusa].discard(casetta)
        di_qua = raggiungibili(passaggi, casetta)
        di_la = raggiungibili(passaggi, chiusa)
        nuovi = sorted((a, b) for a in di_qua - {casetta} if a in celle
                       for dx, dy in DIREZIONI.values() for b in [(a[0] + dx, a[1] + dy)]
                       if b in di_la and b in celle and b != casetta)
        if not nuovi:                          # non succede in una griglia: si rimette com'era e si smette
            passaggi[casetta].add(chiusa)
            passaggi[chiusa].add(casetta)
            return
        a, b = caso.choice(nuovi)
        passaggi[a].add(b)
        passaggi[b].add(a)


def raggiungibili(passaggi, partenza=(0, 0), bloccati=frozenset()) -> set[tuple[int, int]]:
    """Le caselle raggiungibili (senza passare dai passaggi 'bloccati', coppie di caselle)."""
    viste, da_vedere = {partenza}, [partenza]
    while da_vedere:
        casella = da_vedere.pop()
        for vicina in passaggi[casella]:
            if vicina not in viste and frozenset((casella, vicina)) not in bloccati:
                viste.add(vicina)
                da_vedere.append(vicina)
    return viste


def distanze(passaggi, partenza) -> dict[tuple[int, int], tuple[int, tuple | None]]:
    """Da una casella: per ogni casella, quanti passi e da quale casella si arriva (ricerca in ampiezza)."""
    risultato = {partenza: (0, None)}
    coda = deque([partenza])
    while coda:
        casella = coda.popleft()
        for vicina in passaggi[casella]:
            if vicina not in risultato:
                risultato[vicina] = (risultato[casella][0] + 1, casella)
                coda.append(vicina)
    return risultato


def strada(passaggi, da, a) -> list[tuple[int, int]]:
    """Le caselle della strada da 'da' ad 'a', comprese."""
    indietro = distanze(passaggi, da)
    caselle = [a]
    while caselle[-1] != da:
        caselle.append(indietro[caselle[-1]][1])
    return caselle[::-1]


def passi_minimi(passaggi, partenza, arrivo, tappe) -> int:
    """I passi della strada più corta che parte da 'partenza', tocca tutte le 'tappe' e finisce in 'arrivo'
    (il labirinto è un albero: il doppio dei passaggi da percorrere, meno la strada fino all'arrivo)."""
    da = distanze(passaggi, partenza)
    usati = set()
    for meta in list(tappe) + [arrivo]:
        casella = meta
        while casella != partenza:
            precedente = da[casella][1]
            usati.add(frozenset((casella, precedente)))
            casella = precedente
    return 2 * len(usati) - da[arrivo][0]


class Labirinto(c.Scena):
    MUSICA = musica_giochi.PIENA
    GIOCO = "labirinto"    # la targhetta del livello apre la scelta del livello

    PASSO_S = 0.14

    def __init__(self, *argomenti, caso: random.Random | None = None, sfida: bool = False,
                 livello: int | None = None):
        super().__init__(*argomenti)
        self.caso = caso or random.Random()
        self.sfida = c.Sfida(self, "labirinto") if sfida else None
        if self.sfida:
            self.livello = LIVELLO_SFIDA
        else:
            self.livello = (livello or self.progressi.da_dove_ripartire("labirinto")) - 1     # riparte da dove era arrivata
        self.cuori_presi = 0
        self.tempo = 0.0
        self.passi = 0
        self.ultimo_avviso = -10.0
        self.voce.dici(self.frasi.testo("labirinto-buio" if self.sfida else "labirinto-inizio"))
        self.nuovo()

    # --- il labirinto ----------------------------------------------------------------------------------
    def nuovo(self) -> None:
        d = livello(self.livello)
        self.colonne, self.righe = d.colonne, d.righe
        self.casetta = (self.colonne - 1, self.righe - 1)
        if d.porte:
            self.passaggi, porte = genera_a_parti(self.colonne, self.righe, d.porte + 1, self.caso)
            colori = ["gialla"] if d.porte == 1 else ["rossa", "blu"]
        else:
            self.passaggi, porte, colori = genera(self.colonne, self.righe, self.caso), [], []
        self.porte = {frozenset(p): colore for p, colore in zip(porte, colori)}
        ultima_parte = raggiungibili(self.passaggi, self.casetta, frozenset(self.porte))
        casetta_in_un_cunicolo(self.passaggi, self.casetta, ultima_parte, self.caso)
        # la chiave di ogni porta nella parte prima della porta, nel punto più lontano dall'ingresso
        self.chiavi: dict[tuple[int, int], str] = {}
        ingresso = (0, 0)
        for (a, b), colore in zip(porte, colori):
            parte = raggiungibili(self.passaggi, ingresso, frozenset(self.porte))
            da = distanze(self.passaggi, ingresso)
            possibili = [k for k in parte if k not in (ingresso, a, self.casetta)]
            self.chiavi[max(possibili, key=lambda k: (da[k][0], k))] = colore
            ingresso = b
        speciali = {(0, 0), self.casetta, *self.chiavi}
        libere = [k for k in self.passaggi if k not in speciali]
        self.cuori = set(self.caso.sample(libere, min(len(libere), d.cuori)))
        self.prese: set[str] = set()           # i colori delle chiavi prese
        self.nuvola_strada = self._strada_della_nuvola(speciali) if d.nuvola else []
        giusta = set(strada(self.passaggi, (0, 0), self.casetta)) if self.nuvola_strada else set()
        self.nuvola_ferma = [i for i, k in enumerate(self.nuvola_strada) if k in giusta]   # sopra la strada
        self.nuvola_indice = self.nuvola_ferma[0] if self.nuvola_ferma else 0               # parte da lì
        self.nuvola_verso, self.nuvola_tempo = 1, 0.0
        self.iniziale = (set(self.cuori), dict(self.chiavi))
        self.casella = (0, 0)
        self.disegnata = [0.0, 0.0]               # dove si vede Pixellino (scivola verso la casella)
        self.arrivato = 0.0
        self.tenuto: tuple[int, int] | None = None
        self.attesa = 0.0
        self.verso = False
        if self.sfida:
            minimi = passi_minimi(self.passaggi, (0, 0), self.casetta, list(self.cuori) + list(self.chiavi))
            self.passi_concessi = round(minimi * 1.5) + 6
            self.passi_rimasti = self.passi_concessi
        z = zona()
        self.lato = min(z.width // self.colonne, z.height // self.righe)
        self.origine = (z.centerx - self.lato * self.colonne // 2, z.centery - self.lato * self.righe // 2)

    def _strada_della_nuvola(self, speciali: set) -> list[tuple[int, int]]:
        """Le caselle su cui va avanti e indietro la nuvola: una fila di traverso alla strada giusta, che la
        incrocia a metà strada. La nuvola vola sopra i muri, e la fila non tocca la partenza, la casetta e le
        chiavi. La casella incrociata sta dentro la fila, non in fondo: la nuvola ci passa due volte a ogni giro
        e poi la lascia libera. Si preferisce, in quest'ordine: una fila di 4 che incrocia la strada una volta
        sola dove va dritta; una fila di 4 qualsiasi; una fila di 3."""
        giusta = strada(self.passaggi, (0, 0), self.casetta)
        sulla_strada = set(giusta)
        scelte: list[list] = [[], [], []]
        for i in range(max(1, len(giusta) // 3), min(len(giusta) - 1, 2 * len(giusta) // 3 + 1)):
            prima, k, dopo = giusta[i - 1], giusta[i], giusta[i + 1]
            if k in speciali:
                continue
            dx, dy = k[0] - prima[0], k[1] - prima[1]
            dritta = (dopo[0] - k[0], dopo[1] - k[1]) == (dx, dy)
            ax, ay = abs(dy), abs(dx)                           # di traverso a dove arriva la strada
            for lunga, prime in ((4, (1, 2)), (3, (1,))):       # quante caselle ha k prima di sé nella fila
                for spostamento in prime:
                    fila = [(k[0] + (j - spostamento) * ax, k[1] + (j - spostamento) * ay) for j in range(lunga)]
                    if not all(0 <= x < self.colonne and 0 <= y < self.righe for x, y in fila) \
                            or any(f in speciali for f in fila):
                        continue
                    if lunga == 3:
                        scelte[2].append(fila)
                    elif dritta and all(f == k or f not in sulla_strada for f in fila):
                        scelte[0].append(fila)
                    else:
                        scelte[1].append(fila)
        migliori = next((f for f in scelte if f), [])
        return self.caso.choice(migliori) if migliori else []

    def riprova(self) -> None:
        """Sfida: lo stesso labirinto da capo (cuoricini e chiavi al loro posto, i passi di nuovo tutti)."""
        self.cuori, self.chiavi = set(self.iniziale[0]), dict(self.iniziale[1])
        self.prese = set()
        self.casella = (0, 0)
        self.disegnata = [0.0, 0.0]
        self.passi_rimasti = self.passi_concessi
        self.nuvola_indice = self.nuvola_ferma[0] if self.nuvola_ferma else 0
        self.nuvola_verso, self.nuvola_tempo = 1, 0.0

    @property
    def nuvola(self) -> tuple[int, int] | None:
        return self.nuvola_strada[self.nuvola_indice] if self.nuvola_strada else None

    def avvisa(self, id_frase: str, **valori) -> None:
        if self.tempo - self.ultimo_avviso >= AVVISO_S:
            self.ultimo_avviso = self.tempo
            self.voce.dici(self.frasi.testo(id_frase, **valori))

    # --- muoversi --------------------------------------------------------------------------------------
    def muovi(self, direzione: tuple[int, int]) -> bool:
        """Un passo nella direzione, se non c'è un muro, una porta chiusa o la nuvola: True se si è mosso."""
        if self.arrivato > 0:
            return False
        destinazione = (self.casella[0] + direzione[0], self.casella[1] + direzione[1])
        if destinazione not in self.passaggi[self.casella]:
            return False
        colore = self.porte.get(frozenset((self.casella, destinazione)))
        if colore is not None and colore not in self.prese:
            self.avvisa("labirinto-porta-chiusa" if len(self.porte) == 1 else "labirinto-porta-colore",
                        colore=colore)
            return False
        if destinazione == self.nuvola:
            self.avvisa("labirinto-nuvola-ferma")
            return False
        self.casella = destinazione
        self.passi += 1
        if direzione[0]:
            self.verso = direzione[0] < 0
        if destinazione in self.cuori:
            self.cuori.discard(destinazione)
            self.cuori_presi += 1
        if destinazione in self.chiavi:
            colore = self.chiavi.pop(destinazione)
            self.prese.add(colore)
            self.voce.dici(self.frasi.testo("labirinto-chiave-presa" if colore == "gialla" else "labirinto-chiave-colore",
                                            colore=colore))
        if self.sfida:
            self.passi_rimasti -= 1
        if destinazione == self.casetta:
            if self.sfida and self.cuori:
                self.avvisa("labirinto-mancano-cuori")
            else:
                self.arrivato_a_casa()
                return True
        if self.sfida and self.passi_rimasti <= 0:
            self.perdi()
        return True

    def arrivato_a_casa(self) -> None:
        self.arrivato = 2.5
        if self.sfida:
            dopo = self.sfida.punto()
            self.voce.dici(" ".join(t for t in (self.frasi.testo("labirinto-fine"), dopo) if t))
            return
        stelline = self.premia("labirinto", self.progressi.livello_completato("labirinto", self.livello + 1))
        self.voce.dici(f"{self.frasi.testo('labirinto-fine')} {stelline}".strip())

    def perdi(self) -> None:
        """Sfida: finiti i passi, un cuore in meno e si riprova; finiti i cuori, si ricomincia da capo."""
        self.tenuto = None
        if self.sfida.perdi():
            self.voce.dici(self.sfida.frase_persa())
            self.sfida.ricomincia()
            self.nuovo()
        else:
            self.voce.dici(self.frasi.testo("labirinto-passi-finiti") + " " + self.frasi.testo("sfida-cuore"))
            self.riprova()

    def guida_da_ripetere(self) -> str:
        """La barra spaziatrice: che cosa si fa, e la cosa nuova del livello (porta, nuvola) se c'è."""
        if self.sfida:
            return self.frasi.testo("labirinto-buio")
        nuova = FRASI_DEL_LIVELLO.get(self.livello + 1)
        return " ".join(self.frasi.testo(f) for f in ("labirinto-inizio", nuova) if f)

    def gestisci(self, evento: pygame.event.Event) -> None:
        super().gestisci(evento)                   # tasto casa ed Esc
        if evento.type == pygame.KEYDOWN and evento.key in DIREZIONI:
            self.tenuto = DIREZIONI[evento.key]
            self.muovi(self.tenuto)
            self.attesa = self.PASSO_S * 2         # tenendo premuto, continua a camminare
        elif evento.type == pygame.KEYUP and evento.key in DIREZIONI and DIREZIONI[evento.key] == self.tenuto:
            self.tenuto = None

    def aggiorna(self, secondi: float) -> None:
        self.tempo += secondi
        if self.tenuto is not None:
            self.attesa -= secondi
            if self.attesa <= 0:
                self.muovi(self.tenuto)
                self.attesa = self.PASSO_S
        for i in (0, 1):
            meta = float(self.casella[i])
            self.disegnata[i] += (meta - self.disegnata[i]) * min(1.0, secondi * 14)
        if self.nuvola_strada:
            self.nuvola_tempo += secondi
            ferma = NUVOLA_SOSTA_S if self.nuvola_indice in self.nuvola_ferma else NUVOLA_PASSO_S
            if self.nuvola_tempo >= ferma:
                self.nuvola_tempo = 0.0
                self._sposta_nuvola()
        if self.arrivato > 0:
            self.arrivato = self.scorri(self.arrivato, secondi)
            if self.arrivato <= 0:
                if not self.sfida:
                    self.livello += 1
                self.nuovo()
                frase = None if self.sfida else FRASI_DEL_LIVELLO.get(self.livello + 1)
                self.voce.dici(self.frasi.testo(frase or "labirinto-livello"))

    def _sposta_nuvola(self) -> None:
        """Avanti e indietro lungo la sua fila, anche sopra Pixellino (vola): così non chiude mai una casella per
        sempre, e da sotto la nuvola Pixellino può uscire."""
        prossimo = self.nuvola_indice + self.nuvola_verso
        if not 0 <= prossimo < len(self.nuvola_strada):
            self.nuvola_verso = -self.nuvola_verso
            prossimo = self.nuvola_indice + self.nuvola_verso
        self.nuvola_indice = prossimo

    # --- il disegno ------------------------------------------------------------------------------------
    def _centro(self, casella) -> tuple[int, int]:
        return (int(self.origine[0] + (casella[0] + 0.5) * self.lato),
                int(self.origine[1] + (casella[1] + 0.5) * self.lato))

    def _grandezza(self, nome: str, frazione: float) -> int:
        """La grandezza intera dei pixel perché il disegno occupi circa 'frazione' della casella."""
        return max(1, round(self.lato * frazione / max(self.risorse.griglia(nome))))

    def _posa(self) -> str:
        if self.arrivato > 0:
            return "braccia-su"
        vicino = abs(self.disegnata[0] - self.casella[0]) + abs(self.disegnata[1] - self.casella[1])
        if vicino > 0.05:                         # sta scivolando verso la casella: cammina
            return "passo-1" if self.passi % 2 else "passo-2"
        return "piegato" if int(self.tempo / MOLLEGGIO_S) % 2 else "normale"     # fermo: molleggia

    def disegna(self, schermo: pygame.Surface) -> None:
        schermo.blit(self.risorse.sfondo("sfondo-semplice"), (0, 0))
        ox, oy, l = self.origine[0], self.origine[1], self.lato
        pygame.draw.rect(schermo, c.CREMA, (ox, oy, l * self.colonne, l * self.righe), border_radius=c.z(12))
        spessore = max(3, l // 10)
        for (x, y), aperti in self.passaggi.items():
            if (x + 1, y) not in aperti:     # muro a destra
                pygame.draw.line(schermo, c.SCURO, (ox + (x + 1) * l, oy + y * l), (ox + (x + 1) * l, oy + (y + 1) * l), spessore)
            if (x, y + 1) not in aperti:     # muro sotto
                pygame.draw.line(schermo, c.SCURO, (ox + x * l, oy + (y + 1) * l), (ox + (x + 1) * l, oy + (y + 1) * l), spessore)
        pygame.draw.rect(schermo, c.SCURO, (ox, oy, l * self.colonne, l * self.righe), width=spessore, border_radius=c.z(12))
        self._disegna_porte(schermo)
        for casella, colore in self.chiavi.items():
            chiave = self.risorse.sprite(CHIAVI[colore], self._grandezza(CHIAVI[colore], 0.7))
            schermo.blit(chiave, chiave.get_rect(center=self._centro(casella)))
        cuore = self.risorse.sprite("cuore", self._grandezza("cuore", 0.45))
        for casella in self.cuori:
            schermo.blit(cuore, cuore.get_rect(center=self._centro(casella)))
        casetta = self.risorse.sprite("casetta", self._grandezza("casetta", 0.8))
        schermo.blit(casetta, casetta.get_rect(center=self._centro(self.casetta)))
        pixellino = self.risorse.sprite(f"pixellino-{self._posa()}", self._grandezza("pixellino-normale", 0.85),
                                        self.verso)
        schermo.blit(pixellino, pixellino.get_rect(center=self._centro(self.disegnata)))
        if self.nuvola is not None:                  # sopra Pixellino: vola
            nuvola = self.risorse.sprite("nuvola", self._grandezza("nuvola", 0.9))
            schermo.blit(nuvola, nuvola.get_rect(center=self._centro(self.nuvola)))
        if self.sfida:
            self._buio(schermo)
        self._testata(schermo)

    def _disegna_porte(self, schermo: pygame.Surface) -> None:
        """Le porte chiuse: una sbarra colorata fra le due caselle, con il buco della serratura."""
        l = self.lato
        for passaggio, colore in self.porte.items():
            if colore in self.prese:
                continue
            a, b = sorted(passaggio)
            x = self.origine[0] + b[0] * l
            sbarra = pygame.Rect(0, 0, max(6, l // 5), l - max(4, l // 8))
            sbarra.center = (x, self.origine[1] + int((a[1] + 0.5) * l))
            pygame.draw.rect(schermo, COLORI_PORTE[colore], sbarra, border_radius=max(2, l // 20))
            pygame.draw.rect(schermo, c.SCURO, sbarra, width=max(2, l // 30), border_radius=max(2, l // 20))
            buco = pygame.Rect(0, 0, max(2, l // 14), max(4, l // 7))
            buco.center = sbarra.center
            pygame.draw.rect(schermo, c.SCURO, buco)

    def _buio(self, schermo: pygame.Surface) -> None:
        """Sfida: tutto al buio, tranne un cerchio di luce intorno a Pixellino (sfumato)."""
        buio = pygame.Surface((c.LARGO, c.ALTO), pygame.SRCALPHA)
        buio.fill((14, 15, 28, 252))
        centro = self._centro(self.disegnata)
        raggio = int(self.lato * 2.2)
        for i, alfa in enumerate((210, 160, 110, 60, 20, 0)):
            pygame.draw.circle(buio, (14, 15, 28, alfa), centro, raggio - i * raggio // 9)
        schermo.blit(buio, (0, 0))

    def _testata(self, schermo: pygame.Surface) -> None:
        self.casa.disegna(schermo, self.risorse)
        if self.sfida:
            self.sfida.disegna(schermo, self.risorse, (c.z(150), c.z(24)), colore=c.BIANCO)
            c.scrivi(schermo, self.risorse, f"passi: {max(0, self.passi_rimasti)}", 28, c.BIANCO,
                     (c.LARGO // 2, c.z(64)), bordo=c.SCURO)
            testo = "Sfida"
        else:
            cuore_barra = self.risorse.sprite("cuore", c.pixel(4))
            for i in range(self.cuori_presi % 10):
                schermo.blit(cuore_barra, (c.z(150 + i * 40), c.z(52)))
            testo = f"Livello {self.livello + 1}"
        self.targhetta(schermo, testo)
