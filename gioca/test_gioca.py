"""Test di "Gioca con Pixellino". Senza finestre (SDL_VIDEODRIVER=dummy), da questa cartella:

    python3 -m unittest -v test_gioca

"Sofia", nelle prove, è un nome di fantasia: il nome vero della bambina lo sceglie il genitore
quando installa Pixellino e resta solo sul suo computer.
"""

import json
import math
import os
import pwd
import random
import sys
import tempfile
import re
import time
import tomllib
import unittest
import unittest.mock
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ["PIXELLINO_GENERE"] = "bambina"   # i test sono scritti per le frasi al femminile
import pygame  # noqa: E402

import acchiappa  # noqa: E402
import arcobaleno  # noqa: E402
import cartelle  # noqa: E402
import colonnina  # noqa: E402
import comune  # noqa: E402
import esplora  # noqa: E402
import avventura  # noqa: E402
import gioca  # noqa: E402
import guardiano  # noqa: E402
import labirinto  # noqa: E402
import musica_giochi  # noqa: E402
import lettere  # noqa: E402
import programma  # noqa: E402
import progressi  # noqa: E402
import regali  # noqa: E402
import suoni  # noqa: E402

CARTELLA_PROVE = tempfile.TemporaryDirectory()
progressi.FILE = Path(CARTELLA_PROVE.name) / "progressi.json"     # mai i progressi veri della bambina


class VoceFinta:
    def __init__(self):
        self.dette = []
        self.parla = False          # le prove la mettono a True per far "parlare" Pixellino

    def dici(self, testo):
        self.dette.append(testo)

    def sta_parlando(self):
        return self.parla


def progressi_vuoti():
    """Ogni prova parte da zero: senza file dei progressi."""
    progressi.FILE.unlink(missing_ok=True)
    return progressi.condivisi(nuovi=True)


def scena(classe, tieni_progressi=False, **opzioni):
    if not tieni_progressi:
        progressi_vuoti()
    voce = VoceFinta()
    return classe(comune.Risorse(), voce, comune.Frasi(nome="Sofia"), **opzioni), voce


def tasto(chiave, carattere=""):
    return pygame.event.Event(pygame.KEYDOWN, key=chiave, unicode=carattere, mod=0)


def setUpModule():
    pygame.init()
    pygame.display.set_mode((1280, 800))
    comune.imposta_schermo(1280, 800)


def tearDownModule():
    pygame.quit()


class Frasi(unittest.TestCase):
    def test_segnaposto_e_nome(self):
        frasi = comune.Frasi(nome="Sofia")
        self.assertEqual(frasi.testo("premi-lettera", lettera="bi"), "Premi la lettera [pausa] bi!")
        self.assertEqual(frasi.testo("brava"), "Bravissima!")
        self.assertEqual(frasi.testo("frase-che-non-esiste"), "")

    def test_per_un_bambino_le_frasi_al_maschile(self):
        frasi = comune.Frasi(nome="Luca", maschile=True)
        self.assertEqual(frasi.testo("brava"), "Bravissimo!")
        self.assertEqual(frasi.testo("bentornata"), "Bentornato Luca! Vuoi fare un altro gioco?")
        self.assertEqual(frasi.testo("premi-lettera", lettera="bi"), "Premi la lettera [pausa] bi!")  # uguale per tutti

    def test_il_genere_dal_file_o_dalla_variabile(self):
        with tempfile.TemporaryDirectory() as cartella:
            file = Path(cartella) / f"genere-{pwd.getpwuid(os.getuid()).pw_name}"      # quello di questo account
            (Path(cartella) / "genere-un-altro-account").write_text("bambino\n", encoding="utf-8")
            with unittest.mock.patch.object(comune, "CARTELLA_GENERE", Path(cartella)), \
                    unittest.mock.patch.dict(os.environ, clear=False) as ambiente:
                ambiente.pop("PIXELLINO_GENERE", None)
                self.assertFalse(comune.gioca_un_bambino())          # senza il file: bambina
                file.write_text("bambino\n", encoding="utf-8")
                self.assertTrue(comune.gioca_un_bambino())
                file.write_text("bambina\n", encoding="utf-8")
                self.assertFalse(comune.gioca_un_bambino())
                ambiente["PIXELLINO_GENERE"] = "bambino"
                self.assertTrue(comune.gioca_un_bambino())

    def test_ogni_frase_al_femminile_ha_il_maschile(self):
        """Le parole al femminile rivolte a chi gioca: ogni frase che ne ha una deve avere il testo maschile,
        diverso, senza più parole al femminile."""
        femminile = re.compile(r"\b(brava|bravissima|bentornata|benvenuta|attenta|fermata|pronta|arrivata|"
                               r"riuscita|stata|stanca|sicura|contenta|campionessa)\b", re.IGNORECASE)
        with comune.FILE_FRASI.open("rb") as file:
            frasi = tomllib.load(file)["frase"]
        for frase in frasi:
            if femminile.search(frase["testo"]):
                self.assertIn("maschile", frase, frase["id"])
            if "maschile" in frase:
                self.assertNotEqual(frase["maschile"], frase["testo"], frase["id"])
                self.assertIsNone(femminile.search(frase["maschile"]), frase["id"])

    def test_immagini_dei_giochi(self):
        risorse = comune.Risorse()
        self.assertEqual(risorse.griglia("sfondo"), (320, 180))
        self.assertEqual(risorse.griglia("casetta"), (16, 13))
        for posa in ("normale", "piegato", "salto", "braccia-su", "passo-1", "passo-2"):
            self.assertEqual(risorse.griglia(f"pixellino-{posa}"), (35, 30), posa)
        # ingrandite di un numero intero di volte: pixel netti
        self.assertEqual(risorse.sprite("pixellino-normale", 5).get_size(), (175, 150))
        self.assertEqual(risorse.sfondo("sfondo").get_size(), (1280, 800))


class VoceVera(unittest.TestCase):
    def test_sa_quando_pixellino_ha_finito_di_parlare(self):
        """Con un parla.py finto che risponde "fatto" dopo un attimo, come quello vero a frase finita."""
        with tempfile.TemporaryDirectory() as cartella:
            cartella = Path(cartella)
            (cartella / "venv" / "bin").mkdir(parents=True)
            (cartella / "venv" / "bin" / "python").symlink_to(sys.executable)
            (cartella / "parla.py").write_text(
                "import sys, time\n"
                "print('ascolto', flush=True)\n"
                "for riga in sys.stdin:\n"
                "    time.sleep(0.3)\n"
                "    print('fatto', flush=True)\n")
            voce = comune.Voce(cartella)
            self.assertFalse(voce.sta_parlando())
            voce.dici("Ciao!")
            voce.dici("Come stai?")
            for _ in range(50):                  # appena partito dice "ascolto"
                if voce.sta_parlando():
                    break
                time.sleep(0.02)
            self.assertTrue(voce.sta_parlando())
            for _ in range(50):
                if not voce.sta_parlando():
                    break
                time.sleep(0.05)
            self.assertFalse(voce.sta_parlando())
            voce.chiudi()
            voce._processo.wait(timeout=5)
            voce._processo.stdout.close()

    def test_con_un_parla_vecchio_non_si_aspetta(self):
        """Un parla.py che non dice "ascolto" (installato prima): i giochi non aspettano la voce."""
        with tempfile.TemporaryDirectory() as cartella:
            cartella = Path(cartella)
            (cartella / "venv" / "bin").mkdir(parents=True)
            (cartella / "venv" / "bin" / "python").symlink_to(sys.executable)
            (cartella / "parla.py").write_text("import sys\nfor riga in sys.stdin:\n    pass\n")
            voce = comune.Voce(cartella)
            voce.dici("Ciao!")
            time.sleep(0.3)
            self.assertFalse(voce.sta_parlando())
            voce.chiudi()
            voce._processo.wait(timeout=5)
            voce._processo.stdout.close()


class SceltaLivello(unittest.TestCase):
    GIOCHI = (acchiappa.Acchiappa, arcobaleno.Arcobaleno, cartelle.Cartelle, colonnina.Colonnina, labirinto.Labirinto,
              lettere.Lettere, programma.Programma, regali.Regali, suoni.Suoni)

    def test_la_targhetta_si_tocca_solo_con_un_livello_finito(self):
        gioco, _voce = scena(regali.Regali, caso=random.Random(1))
        clic = premi(comune.rett_targhetta().center)
        self.assertFalse(gioco.tocca_targhetta(clic))             # nessun livello finito: niente da scegliere
        gioco.disegna(pygame.display.get_surface())
        progressi.condivisi().livello_completato("regali", 4)
        gioco, _voce = scena(regali.Regali, tieni_progressi=True, caso=random.Random(1))
        self.assertEqual(gioco.livello, 4)                        # riparte dal 5
        self.assertFalse(gioco.tocca_targhetta(premi((10, 400))))  # un clic altrove è del gioco
        self.assertTrue(gioco.tocca_targhetta(clic))
        gioco.disegna(pygame.display.get_surface())
        self.assertIsInstance(gioco.prossima(), comune.SceltaLivello)
        # nella sfida la targhetta dice "Sfida" e non si tocca
        sfida, _voce = scena(regali.Regali, tieni_progressi=True, caso=random.Random(1), sfida=True)
        self.assertFalse(sfida.tocca_targhetta(clic))

    def test_si_rifà_un_livello_finito_e_si_torna_indietro(self):
        progressi_vuoti().livello_completato("arcobaleno", 6)
        gioco, voce = scena(arcobaleno.Arcobaleno, tieni_progressi=True, caso=random.Random(4),
                            impostazioni=Path(CARTELLA_PROVE.name) / "arcobaleno.json")
        gioco.tocca_targhetta(premi(comune.rett_targhetta().center))
        scelta = gioco.prossima()
        self.assertEqual(voce.dette[-1], comune.Frasi(nome="Sofia").testo("livelli-scegli"))
        self.assertEqual((scelta.aperti, scelta.quanti, scelta.attuale), (7, 20, 7))
        scelta.disegna(pygame.display.get_surface())
        self.assertIsNone(scelta.livello_in(scelta.riquadri[7].center))     # l'8 non c'è ancora
        scelta.gestisci(premi(scelta.riquadri[7].center))
        self.assertIsNone(scelta.prossima)
        scelta.gestisci(premi(comune.TastoCasa.rett().center))   # la casetta torna al gioco com'era
        self.assertIs(scelta.prossima(), gioco)
        scelta.prossima = None
        scelta.gestisci(premi(scelta.riquadri[1].center))        # il livello 2
        rifatto = scelta.prossima()
        self.assertIsInstance(rifatto, arcobaleno.Arcobaleno)
        self.assertEqual(rifatto.livello, 1)
        # finito il livello 2 non si perde nulla: si riparte ancora dal 7
        progressi.condivisi().livello_completato("arcobaleno", 2)
        self.assertEqual(progressi.condivisi().da_dove_ripartire("arcobaleno"), 7)

    def test_tutti_i_giochi_a_livelli_partono_dal_livello_scelto(self):
        for classe in self.GIOCHI:
            with self.subTest(classe.__name__):
                progressi_vuoti().livello_completato(classe.GIOCO, 5)
                gioco, _voce = scena(classe, tieni_progressi=True, caso=random.Random(2), livello=3)
                self.assertEqual(gioco.livello, 2)
                self.assertTrue(gioco.si_sceglie_il_livello())
                gioco.aggiorna(0.05)
                gioco.disegna(pygame.display.get_surface())
                scelta = comune.SceltaLivello(gioco.risorse, gioco.voce, gioco.frasi, gioco=gioco)
                scelta.disegna(pygame.display.get_surface())
                self.assertEqual(scelta.aperti, 6)


class Labirinto(unittest.TestCase):
    def test_labirinto_perfetto(self):
        for seme in range(20):
            for colonne, righe in labirinto.MISURE:
                passaggi = labirinto.genera(colonne, righe, random.Random(seme))
                self.assertEqual(labirinto.raggiungibili(passaggi), set(passaggi))           # tutto raggiungibile
                self.assertEqual(sum(len(v) for v in passaggi.values()) // 2, len(passaggi) - 1)  # una sola strada
                for casella, vicine in passaggi.items():
                    for vicina in vicine:
                        self.assertIn(casella, passaggi[vicina])                             # nei due sensi

    def test_la_casetta_e_in_un_cunicolo(self):
        """La casetta ha una sola uscita: tutte le altre caselle (cuoricini e chiavi compresi) si raggiungono senza
        passarci, perché arrivandoci il livello finisce (genitore, 28 dicembre)."""
        for numero in range(15):
            for seme in range(25):
                gioco, _voce = scena(labirinto.Labirinto, caso=random.Random(seme), livello=numero + 1)
                passaggi, casetta = gioco.passaggi, gioco.casetta
                self.assertEqual(len(passaggi[casetta]), 1, (numero, seme))
                self.assertEqual(sum(len(v) for v in passaggi.values()) // 2, len(passaggi) - 1)  # una sola strada
                senza = {k: {v for v in vicine if v != casetta} for k, vicine in passaggi.items() if k != casetta}
                self.assertEqual(labirinto.raggiungibili(senza), set(passaggi) - {casetta}, (numero, seme))
                if gioco.porte:                  # le porte dividono ancora il labirinto in parti
                    prima = labirinto.raggiungibili(passaggi, (0, 0), frozenset(gioco.porte))
                    self.assertNotIn(casetta, prima)

    def test_i_muri_fermano_e_la_casetta_porta_avanti(self):
        gioco, voce = scena(labirinto.Labirinto, caso=random.Random(3))
        self.assertIn("Portami a casa", voce.dette[0])
        bloccate = [d for d in labirinto.DIREZIONI.values() if (d[0], d[1]) not in gioco.passaggi[(0, 0)]]
        for d in bloccate:
            self.assertFalse(gioco.muovi(d))
            self.assertEqual(gioco.casella, (0, 0))
        # segue la strada fino alla casetta (ricerca in ampiezza sui passaggi)
        da, coda = {(0, 0): None}, [(0, 0)]
        while coda:
            c = coda.pop(0)
            for v in gioco.passaggi[c]:
                if v not in da:
                    da[v] = c
                    coda.append(v)
        strada, c = [], gioco.casetta
        while c != (0, 0):
            strada.append(c)
            c = da[c]
        prima = len(gioco.passaggi)
        for c in reversed(strada):
            self.assertTrue(gioco.muovi((c[0] - gioco.casella[0], c[1] - gioco.casella[1])))
        self.assertGreater(gioco.arrivato, 0)
        self.assertIn("siamo a casa", voce.dette[-1])
        gioco.aggiorna(3.0)
        self.assertEqual(gioco.livello, 1)
        self.assertGreater(len(gioco.passaggi), prima)                                     # più grande


class Lettere(unittest.TestCase):
    def test_tutto_sta_nel_foglio(self):
        """Lettere, sillabe, parole e frasi stanno nel loro foglio (controllato su richiesta del genitore,
        28 dicembre): le lettere singole a 300, le parole a 120 o rimpicciolite quanto basta."""
        risorse = comune.Risorse()
        for ch in lettere.ALFABETO:
            for testo in (ch, ch.upper()):
                self.assertLess(risorse.carattere(300).size(testo)[0], comune.z(420) - 2 * comune.z(8), testo)
        utile = comune.z(1000) - 2 * comune.z(40)
        voci = [(p, "sillabe") for g in lettere.SILLABE for p in g] + [(p, "parole") for g in lettere.PAROLE for p in g]
        voci += [(p, "altre") for p in lettere.ACCENTI + lettere.APOSTROFI + lettere.DUE_PAROLE]
        voci += [(p, "dettato") for p in lettere.DETTATO]
        for parola, tipo in voci:
            mostrate = [ch.upper() if ch.isalpha() and tipo in ("sillabe", "parole") else ch for ch in parola]
            dimensione = lettere.dimensione_parola(risorse, mostrate, tipo == "dettato", utile)
            self.assertLessEqual(lettere.larghezza_disegnata(risorse.carattere(dimensione), mostrate,
                                                             tipo == "dettato"), utile, parola)
            self.assertGreaterEqual(dimensione, 100, parola)             # e resta grande

    def test_lettere_crescono_con_i_livelli(self):
        self.assertEqual(lettere.lettere_del_livello(0), "aeiou")
        self.assertTrue(set("aeiou") < set(lettere.lettere_del_livello(1)))
        self.assertEqual(set(lettere.lettere_del_livello(99)), set("abcdefghijklmnopqrstuvwxyz"))
        self.assertTrue(set(lettere.NOMI) >= set(lettere.lettere_del_livello(99)))

    def test_giusta_sbagliata_e_livello(self):
        gioco, voce = scena(lettere.Lettere, caso=random.Random(5))
        self.assertIn("Premi la lettera", voce.dette[0])
        sbagliata = next(c for c in "aeiou" if c != gioco.lettera)
        self.assertFalse(gioco.tasto(sbagliata))
        self.assertIn("Quasi", voce.dette[-1])
        self.assertEqual(gioco.giuste, 0)                                                  # niente tolto
        for _ in range(lettere.GIUSTE_PER_LIVELLO):
            self.assertTrue(gioco.tasto(gioco.lettera.upper()))                            # anche maiuscola
            gioco.aggiorna(2.0)                                                            # finita la festa
        self.assertEqual(gioco.livello, 1)

    def test_spazio_ripete_la_lettera(self):
        gioco, voce = scena(lettere.Lettere, caso=random.Random(5))
        gioco.gestisci(tasto(pygame.K_SPACE, " "))
        self.assertEqual(voce.dette[-1], voce.dette[0])


class Acchiappa(unittest.TestCase):
    def test_presa_e_difficolta(self):
        gioco, voce = scena(acchiappa.Acchiappa, caso=random.Random(2))
        self.assertIn("Acchiappami", voce.dette[0])
        self.assertEqual(acchiappa.difficolta(0)[0], 4)
        self.assertGreater(acchiappa.difficolta(0)[1], acchiappa.difficolta(4)[1])
        fuori = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(1, comune.ALTO - 1))
        gioco.gestisci(fuori)
        self.assertEqual(gioco.prese, 0)
        for _ in range(acchiappa.PRESE_PER_LIVELLO):
            clic = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=gioco.rett().center)
            gioco.gestisci(clic)
            gioco.aggiorna(1.0)                                                            # salta e si sposta
        self.assertEqual(gioco.prese, acchiappa.PRESE_PER_LIVELLO)
        self.assertEqual(gioco.livello, 1)
        self.assertTrue(acchiappa.zona().contains(gioco.rett()))

    def test_molleggia_mentre_aspetta(self):
        gioco, _voce = scena(acchiappa.Acchiappa, caso=random.Random(2))
        pose = set()
        for _ in range(8):
            gioco.aggiorna(0.15)
            pose.add(gioco.posa())
        self.assertEqual(pose, {"normale", "piegato"})

    def test_se_non_lo_prendi_si_sposta(self):
        gioco, _voce = scena(acchiappa.Acchiappa, caso=random.Random(2))
        prima = (gioco.x, gioco.y)
        gioco.aggiorna(5.0)
        self.assertNotEqual((gioco.x, gioco.y), prima)


class LabirintoCurvaESfida(unittest.TestCase):
    def test_i_livelli(self):
        liv = [labirinto.livello(n) for n in range(16)]
        self.assertEqual([(l.colonne, l.righe) for l in liv[:6]], labirinto.MISURE)
        self.assertEqual([l.porte for l in liv], [0] * 6 + [1, 1, 1, 2, 2, 2, 1, 1, 2, 2])
        self.assertEqual([l.nuvola for l in liv], [False] * 12 + [True] * 4)

    def test_porte_e_chiavi_sempre_raggiungibili(self):
        for seme in range(30):
            for numero in (6, 9, 12, 14):
                progressi_vuoti().livello_completato("labirinto", numero)
                gioco, _voce = scena(labirinto.Labirinto, tieni_progressi=True, caso=random.Random(seme))
                passaggi = gioco.passaggi
                self.assertEqual(sum(len(v) for v in passaggi.values()) // 2, len(passaggi) - 1)  # perfetto
                self.assertEqual(labirinto.raggiungibili(passaggi), set(passaggi))
                chiuse = frozenset(gioco.porte)
                # senza le porte, dalla partenza non si arriva a casa: si passa per forza dalle porte
                self.assertNotIn(gioco.casetta, labirinto.raggiungibili(passaggi, (0, 0), chiuse))
                # ogni chiave si raggiunge aprendo solo le porte prima della sua
                aperte = set()
                for colore in (["gialla"] if len(gioco.porte) == 1 else ["rossa", "blu"]):
                    chiave = next(k for k, v in gioco.chiavi.items() if v == colore)
                    bloccati = frozenset(p for p, col in gioco.porte.items() if col not in aperte)
                    self.assertIn(chiave, labirinto.raggiungibili(passaggi, (0, 0), bloccati), (seme, numero))
                    aperte.add(colore)
                if numero >= 12:                  # la nuvola: una fila dritta che attraversa la strada giusta
                    fila = gioco.nuvola_strada
                    self.assertGreaterEqual(len(fila), 3, (seme, numero))
                    passi = {(b[0] - a[0], b[1] - a[1]) for a, b in zip(fila, fila[1:])}
                    self.assertEqual(len(passi), 1)
                    self.assertIn(passi.pop(), [(1, 0), (0, 1)])
                    giusta = labirinto.strada(passaggi, (0, 0), gioco.casetta)
                    self.assertTrue(set(fila) & set(giusta))
                    self.assertFalse(set(fila) & {(0, 0), gioco.casetta, *gioco.chiavi})
        progressi_vuoti()

    def vai(self, gioco, meta, si_ferma_alla_porta=False):
        """Porta Pixellino fino a 'meta' lungo la strada; restituisce False se una porta lo ferma."""
        for casella in labirinto.strada(gioco.passaggi, gioco.casella, meta)[1:]:
            gioco.nuvola_strada = []
            if not gioco.muovi((casella[0] - gioco.casella[0], casella[1] - gioco.casella[1])):
                return False
        return True

    def test_la_porta_si_apre_con_la_chiave(self):
        progressi_vuoti().livello_completato("labirinto", 6)                  # il livello 7
        gioco, voce = scena(labirinto.Labirinto, tieni_progressi=True, caso=random.Random(2))
        self.assertEqual(len(gioco.porte), 1)
        self.assertFalse(self.vai(gioco, gioco.casetta))                       # senza chiave: la porta ferma
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("labirinto-porta-chiusa"))
        chiave = next(iter(gioco.chiavi))
        self.assertTrue(self.vai(gioco, chiave))
        self.assertEqual(gioco.prese, {"gialla"})
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("labirinto-chiave-presa"))
        self.assertTrue(self.vai(gioco, gioco.casetta))
        self.assertGreater(gioco.arrivato, 0)
        gioco.aggiorna(3.0)
        self.assertEqual(gioco.livello, 7)
        gioco.disegna(pygame.display.get_surface())

    def test_la_nuvola_non_si_attraversa(self):
        progressi_vuoti().livello_completato("labirinto", 12)                 # il livello 13
        gioco, voce = scena(labirinto.Labirinto, tieni_progressi=True, caso=random.Random(4))
        self.assertTrue(gioco.nuvola_strada)
        nuvola = gioco.nuvola
        vicina = next(iter(gioco.passaggi[nuvola]))
        gioco.casella = vicina
        self.assertFalse(gioco.muovi((nuvola[0] - vicina[0], nuvola[1] - vicina[1])))
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("labirinto-nuvola-ferma"))
        self.assertIn(nuvola, labirinto.strada(gioco.passaggi, (0, 0), gioco.casetta))   # parte sopra la strada
        gioco.aggiorna(labirinto.NUVOLA_SOSTA_S - 0.1)                        # e ci resta un po'
        self.assertEqual(gioco.nuvola, nuvola)
        gioco.aggiorna(0.2)                                                    # poi si sposta e la lascia libera
        self.assertNotEqual(gioco.nuvola, nuvola)
        self.assertTrue(gioco.muovi((nuvola[0] - vicina[0], nuvola[1] - vicina[1])))
        gioco.casella = nuvola                          # può passare sopra Pixellino, che da sotto esce
        visitate = set()
        for _ in range(60):
            gioco.aggiorna(0.25)
            visitate.add(gioco.nuvola)
        self.assertEqual(visitate, set(gioco.nuvola_strada))
        gioco.disegna(pygame.display.get_surface())

    def test_la_nuvola_e_un_ostacolo_vero(self):
        """Il genitore, 1 gennaio 2027: passando di lì la nuvola non bloccava quasi mai. Sopra la strada giusta
        ci sta almeno metà del tempo."""
        for seme in range(20):
            progressi_vuoti().livello_completato("labirinto", 12)
            gioco, _voce = scena(labirinto.Labirinto, tieni_progressi=True, caso=random.Random(seme))
            giusta = set(labirinto.strada(gioco.passaggi, (0, 0), gioco.casetta))
            sopra = 0
            for _ in range(400):                                              # 40 secondi
                gioco.aggiorna(0.1)
                sopra += gioco.nuvola in giusta
            self.assertGreaterEqual(sopra, 200, seme)

    def test_aspettando_la_nuvola_si_arriva_sempre(self):
        """Chi segue la strada e, contro la nuvola o una porta, aspetta, arriva sempre a casa (prima la nuvola
        andava lungo un corridoio senza entrare nella casella di Pixellino, e lo bloccava per sempre)."""
        for seme in range(25):
            for numero in (12, 13, 14):
                progressi_vuoti().livello_completato("labirinto", numero)
                gioco, _voce = scena(labirinto.Labirinto, tieni_progressi=True, caso=random.Random(seme))
                for _ in range(3000):                                              # al massimo 5 minuti
                    if gioco.arrivato > 0:
                        break
                    chiuse = frozenset(p for p, col in gioco.porte.items() if col not in gioco.prese)
                    vicine = labirinto.raggiungibili(gioco.passaggi, gioco.casella, chiuse)
                    chiavi = [k for k in gioco.chiavi if k in vicine]
                    meta = min(chiavi, key=lambda k: len(labirinto.strada(gioco.passaggi, gioco.casella, k))) \
                        if chiavi else gioco.casetta
                    passo = labirinto.strada(gioco.passaggi, gioco.casella, meta)[1]
                    gioco.muovi((passo[0] - gioco.casella[0], passo[1] - gioco.casella[1]))
                    gioco.aggiorna(0.1)
                self.assertGreater(gioco.arrivato, 0, (seme, numero))
        progressi_vuoti()

    def test_la_sfida_al_buio(self):
        gioco, voce = scena(labirinto.Labirinto, caso=random.Random(5), sfida=True)
        self.assertEqual(voce.dette[0], gioco.frasi.testo("labirinto-buio"))
        minimi = labirinto.passi_minimi(gioco.passaggi, (0, 0), gioco.casetta,
                                        list(gioco.cuori) + list(gioco.chiavi))
        self.assertEqual(gioco.passi_concessi, round(minimi * 1.5) + 6)
        gioco.disegna(pygame.display.get_surface())
        # a casa senza tutti i cuoricini non vale (si passa prima dalle chiavi)
        for chiave in sorted(gioco.chiavi, key=lambda k: k[0]):
            self.vai(gioco, chiave)
        gioco.passi_rimasti = 999
        self.vai(gioco, gioco.casetta)
        self.assertEqual(gioco.arrivato, 0)
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("labirinto-mancano-cuori"))
        # finiti i passi: un cuore in meno e si riprova lo stesso labirinto
        prima = dict(gioco.passaggi)
        gioco.passi_rimasti = 1
        indietro = next(iter(gioco.passaggi[gioco.casella]))
        gioco.muovi((indietro[0] - gioco.casella[0], indietro[1] - gioco.casella[1]))
        self.assertEqual((gioco.sfida.cuori, gioco.casella), (2, (0, 0)))
        self.assertEqual(gioco.passaggi, prima)
        self.assertEqual(gioco.passi_rimasti, gioco.passi_concessi)
        # raccolto tutto, la casetta vale un punto
        for meta in sorted(gioco.chiavi, key=lambda k: k[0]) + sorted(gioco.cuori):
            gioco.passi_rimasti = 999
            self.vai(gioco, meta)
        gioco.passi_rimasti = 999
        self.vai(gioco, gioco.casetta)
        self.assertGreater(gioco.arrivato, 0)
        self.assertEqual((gioco.sfida.punti, gioco.progressi.record("labirinto")), (1, 1))


class LettereCurvaESfida(unittest.TestCase):
    def test_i_livelli(self):
        tipi = [lettere.livello(n).tipo for n in range(16)]
        self.assertEqual(tipi, ["lettere"] * 5 + ["maiuscole"] * 2 + ["sillabe"] * 2 + ["parole"] * 3
                         + ["accenti", "apostrofi", "due-parole", "misto"])
        for parola in lettere.PAROLE[0] + lettere.PAROLE[1] + lettere.PAROLE[2]:
            self.assertIn(parola, lettere.FIGURE)
            self.assertGreater(comune.Risorse().griglia(lettere.FIGURE[parola])[0], 5, parola)
        for parola in lettere.DETTATO:                       # ogni tasto ha un nome che Pixellino sa dire
            self.assertTrue(all(ch.lower() in lettere.NOMI for ch in parola), parola)

    def scrivi(self, gioco, testo):
        for ch in testo:
            if ch == " ":
                gioco.gestisci(tasto(pygame.K_SPACE, " "))
            else:
                gioco.gestisci(tasto(0, ch))

    def test_parole_con_lo_spazio_e_gli_accenti(self):
        progressi_vuoti().livello_completato("lettere", 14)                  # il livello 15: due parole
        gioco, voce = scena(lettere.Lettere, tieni_progressi=True, caso=random.Random(1))
        self.assertEqual(gioco.tipo, "due-parole")
        while " " not in gioco.lettera:
            gioco.nuova()
        prima, resto = gioco.lettera.split(" ", 1)
        self.scrivi(gioco, prima)
        self.assertEqual(gioco.atteso(), " ")
        gioco.gestisci(tasto(pygame.K_SPACE, " "))                          # qui lo spazio scrive
        self.assertEqual(gioco.scritte, len(prima) + 1)
        gioco.gestisci(tasto(0, "#"))                                         # un simbolo: niente
        sbagliato = "z" if resto[0] != "z" else "y"
        gioco.gestisci(tasto(0, sbagliato))
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("lettera-sbagliata",
                                                           lettera=lettere.NOMI[resto[0].lower()]))
        self.scrivi(gioco, resto)
        self.assertGreater(gioco.festa, 0)
        gioco.disegna(pygame.display.get_surface())
        self.assertTrue(lettere.uguali("é", "è") and lettere.uguali("A", "a") and not lettere.uguali("e", "è"))

    def test_spazio_ripete_quando_non_serve(self):
        progressi_vuoti().livello_completato("lettere", 9)                   # il livello 10: parole
        gioco, voce = scena(lettere.Lettere, tieni_progressi=True, caso=random.Random(2))
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("scrivi-parola", parola=gioco.lettera))
        voce.dette.clear()
        gioco.gestisci(tasto(pygame.K_SPACE, " "))
        gioco.gestisci(tasto(pygame.K_RETURN, "\r"))
        self.assertEqual(len(voce.dette), 2)
        self.assertEqual(gioco.scritte, 0)
        gioco.disegna(pygame.display.get_surface())                          # con la figura

    def test_il_dettato(self):
        gioco, voce = scena(lettere.Lettere, caso=random.Random(3), sfida=True)
        self.assertEqual(gioco.tipo, "dettato")
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("dettato", parola=gioco.lettera))
        gioco.disegna(pygame.display.get_surface())
        parola = gioco.lettera
        self.scrivi(gioco, parola)
        self.assertEqual(gioco.sfida.punti, 1)
        gioco.aggiorna(2.0)
        for perso in range(3):
            sbagliato = next(ch for ch in "qwzxy" if not lettere.uguali(ch, gioco.atteso()))
            gioco.gestisci(tasto(0, sbagliato))
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("sfida-finita", punti="1", unita="parole"))
        self.assertEqual((gioco.sfida.cuori, gioco.sfida.punti, gioco.progressi.record("lettere")), (3, 0, 1))
        gioco.aggiorna(2.0)
        self.assertTrue(gioco.lettera)                                       # una parola nuova


class AcchiappaCurvaESfida(unittest.TestCase):
    def test_curva_fino_al_livello_15(self):
        d = acchiappa.difficolta
        self.assertEqual([d(n).scala for n in range(16)], [4, 4] + [3] * 14)       # smette di rimpicciolire
        self.assertEqual(d(14).secondi, 1.0)
        self.assertEqual((d(5).tipi_amici, d(6).tipi_amici, d(7).tipi_amici, d(8).tipi_amici),
                         ((), ("amica",), ("presa",), ("amica", "presa")))
        self.assertEqual((d(10).cammina, d(11).cammina, d(12).camminano_amici), (0.0, 90.0, 60.0))
        self.assertEqual(d(30), d(14))                                          # dal 16 come il 15

    def test_amici_da_non_cliccare(self):
        progressi_vuoti().livello_completato("acchiappa", 6)                # riparte dal livello 7
        gioco, voce = scena(acchiappa.Acchiappa, tieni_progressi=True, caso=random.Random(3))
        self.assertEqual([a.tipo for a in gioco.amici], ["amica"])
        amica = gioco.amici[0]
        self.assertFalse(gioco.rett_amico(amica).colliderect(gioco.rett()))
        gioco.gestisci(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=gioco.rett_amico(amica).center))
        self.assertEqual(gioco.prese, 0)                                         # non conta come presa
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("acchiappa-non-amica"))
        gioco.disegna(pygame.display.get_surface())

    def test_pixellino_cammina(self):
        progressi_vuoti().livello_completato("acchiappa", 11)               # il livello 12
        gioco, _voce = scena(acchiappa.Acchiappa, tieni_progressi=True, caso=random.Random(4))
        self.assertNotEqual(gioco.vx, 0)
        prima = gioco.x
        gioco.aggiorna(0.3)
        self.assertNotEqual(gioco.x, prima)
        self.assertTrue(gioco.immagine() is gioco.risorse.sprite(
            f"pixellino-lato-passo-{1 + int(gioco.tempo / acchiappa.PASSO_S) % 2}", gioco.grandezza, gioco.vx < 0))
        for _ in range(200):                                                    # resta sempre nella zona
            gioco.aggiorna(0.05)
            self.assertTrue(acchiappa.zona().contains(gioco.rett()) or gioco.allegro > 0)

    def test_la_sfida(self):
        gioco, voce = scena(acchiappa.Acchiappa, caso=random.Random(5), sfida=True)
        self.assertEqual(voce.dette[0], gioco.frasi.testo("sfida-inizio"))
        self.assertEqual((gioco.livello, len(gioco.amici), gioco.sfida.cuori), (14, 2, 3))
        vuoto = next((x, y) for x in range(80, 1200, 40) for y in range(200, 700, 40)
                     if not gioco.rett().collidepoint(x, y)
                     and not any(gioco.rett_amico(a).collidepoint(x, y) for a in gioco.amici))
        gioco.gestisci(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=vuoto))
        self.assertEqual((gioco.sfida.cuori, voce.dette[-1]), (2, gioco.frasi.testo("sfida-cuore")))
        gioco.gestisci(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=vuoto))
        self.assertEqual(gioco.sfida.cuori, 2)                                   # subito dopo: non conta
        # dieci prese di fila: la prima stella d'oro
        for _ in range(10):
            gioco.presa()
            gioco.allegro = 0
        self.assertIn(gioco.frasi.testo("stella-oro", talento="Mani svelte"), voce.dette[-1])
        self.assertEqual((gioco.progressi.oro("acchiappa"), gioco.progressi.record("acchiappa")), ((1, 3), 10))
        # due cuori ancora: finiti, si ricomincia da capo (il record resta)
        for _ in range(2):
            gioco.pausa = 0
            amico = gioco.amici[0]
            gioco.gestisci(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=gioco.rett_amico(amico).center))
        self.assertTrue(voce.dette[-1].endswith(gioco.frasi.testo("sfida-finita", punti="10", unita="prese")))
        self.assertEqual((gioco.sfida.cuori, gioco.sfida.punti, gioco.progressi.record("acchiappa")), (3, 0, 10))
        # superare il record: "Nuovo record!" una volta sola
        for _ in range(11):
            gioco.presa()
        self.assertIn(gioco.frasi.testo("sfida-record"), voce.dette[-1])
        self.assertEqual(gioco.progressi.record("acchiappa"), 11)
        gioco.disegna(pygame.display.get_surface())
        gioco.premio.disegna(pygame.display.get_surface(), gioco.risorse)

    def test_medaglia_e_scelta_della_sfida(self):
        p = progressi_vuoti()
        p.livello_completato("acchiappa", 14)
        gioco, voce = scena(acchiappa.Acchiappa, tieni_progressi=True, caso=random.Random(6))
        for _ in range(acchiappa.PRESE_PER_LIVELLO):                          # il livello 15: l'ultima stellina
            gioco.presa()
        self.assertTrue(voce.dette[-1].endswith(gioco.frasi.testo("medaglia")))
        self.assertEqual(gioco.premio.coda[-1], ("La medaglia!", "e adesso c'è la sfida", "medaglia"))
        # dal menu, con la medaglia: prima la scelta
        menu, _voce = scena(gioca.Menu, tieni_progressi=True)
        menu.disegna(pygame.display.get_surface())
        scelta = gioca.apri_gioco(0, comune.Risorse(), voce, comune.Frasi(nome="Sofia"))
        self.assertIsInstance(scelta, gioca.SceltaModo)
        self.assertEqual(voce.dette[-1], scelta.frasi.testo("sfida-scelta"))
        scelta.disegna(pygame.display.get_surface())
        scelta.gestisci(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=scelta.riquadri[1].center))
        sfida = scelta.prossima()
        self.assertIsInstance(sfida, acchiappa.Acchiappa)
        self.assertIsNotNone(sfida.sfida)
        scelta.gestisci(tasto(pygame.K_LEFT))
        scelta.gestisci(tasto(pygame.K_RETURN, "\r"))
        self.assertIsNone(scelta.prossima().sfida)                               # come sempre


class Menu(unittest.TestCase):
    def test_frecce_invio_e_casetta(self):
        menu, voce = scena(gioca.Menu)
        self.assertEqual(voce.dette[0], "Scegli un gioco!")
        menu.gestisci(tasto(pygame.K_RIGHT))
        self.assertEqual((menu.scelto, voce.dette[-1]), (1, "Premi la lettera!"))
        menu.gestisci(tasto(pygame.K_RETURN, "\r"))
        self.assertEqual(menu.da_aprire, 1)
        casa = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=comune.TastoCasa.rett().center)
        menu.gestisci(casa)
        self.assertTrue(menu.fine)

    def test_ogni_scena_si_disegna(self):
        schermo = pygame.display.get_surface()
        for classe in (gioca.Menu, acchiappa.Acchiappa, lettere.Lettere, labirinto.Labirinto, esplora.Esplora,
                       arcobaleno.Arcobaleno, cartelle.Cartelle):
            gioco, _voce = scena(classe)
            for _ in range(5):
                gioco.aggiorna(0.2)
                gioco.disegna(schermo)

    def test_schermo_full_hd(self):
        try:
            schermo = pygame.Surface((1920, 1080))
            comune.imposta_schermo(1920, 1080)
            self.assertEqual(comune.pixel(4), 5)                     # 4 * 1,35 arrotondato: intero
            self.assertEqual(comune.Risorse().sfondo("sfondo").get_size(), (1920, 1080))
            for classe in (gioca.Menu, acchiappa.Acchiappa, lettere.Lettere, labirinto.Labirinto, esplora.Esplora,
                       arcobaleno.Arcobaleno, cartelle.Cartelle):
                gioco, _voce = scena(classe)
                gioco.aggiorna(0.2)
                gioco.disegna(schermo)
            gioco, _voce = scena(acchiappa.Acchiappa, caso=random.Random(1))
            self.assertTrue(acchiappa.zona().contains(gioco.rett()))
            self.assertTrue(pygame.Rect(0, 0, 1920, 1080).contains(acchiappa.zona()))
        finally:
            comune.imposta_schermo(1280, 800)

    def test_ogni_gioco_si_installa(self):
        """Ogni file dei giochi è fra quelli che sistema/installa.sh copia in /opt/pixellino-gioca: un gioco nuovo
        dimenticato lì non si aprirebbe sul computer della bambina."""
        installa = (Path(__file__).resolve().parent.parent / "sistema" / "installa.sh").read_text(encoding="utf-8")
        for file in sorted(Path(__file__).resolve().parent.glob("*.py")):
            if not file.name.startswith("test_"):
                self.assertIn(f"../gioca/{file.name}", installa, file.name)

    def test_riquadri_sempre_dentro_lo_schermo(self):
        """Con tanti giochi i riquadri vanno su due righe, senza uscire dallo schermo e senza toccarsi."""
        try:
            for larghezza, altezza in ((1280, 800), (1920, 1080), (1024, 768)):
                comune.imposta_schermo(larghezza, altezza)
                for quanti in range(1, 9):
                    riquadri = gioca.disposizione(quanti)
                    self.assertEqual(len(riquadri), quanti)
                    for i, r in enumerate(riquadri):
                        self.assertTrue(pygame.Rect(0, comune.z(130), larghezza, altezza).contains(r), (quanti, r))
                        self.assertEqual(r.collidelist(riquadri[:i]), -1)
        finally:
            comune.imposta_schermo(1280, 800)


def premi(posizione):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(int(posizione[0]), int(posizione[1])))


def muovi(posizione):
    return pygame.event.Event(pygame.MOUSEMOTION, pos=(int(posizione[0]), int(posizione[1])), buttons=(1, 0, 0))


def lascia(posizione):
    return pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(int(posizione[0]), int(posizione[1])))


class Arcobaleno(unittest.TestCase):
    def setUp(self):
        self.cartella = tempfile.TemporaryDirectory()
        self.impostazioni = Path(self.cartella.name) / "arcobaleno.json"
        self.gioco, self.voce = scena(arcobaleno.Arcobaleno, caso=random.Random(4), impostazioni=self.impostazioni)
        self.frasi = comune.Frasi(nome="Sofia")

    def tearDown(self):
        self.cartella.cleanup()

    def test_spunta_senza_tenere_premuto(self):
        gioco = self.gioco
        self.assertFalse(gioco.senza_premere)
        self.assertEqual(self.voce.dette[0], self.frasi.testo("arcobaleno-inizio"))
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(premi(gioco.rett_spunta().center))
        self.assertTrue(gioco.senza_premere)
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("arcobaleno-facile-si"))
        self.assertFalse(gioco.disegnando)                       # il clic sulla spunta non disegna
        gioco.disegna(pygame.display.get_surface())
        # riaprendo il gioco la spunta resta, e Pixellino spiega il modo facile
        di_nuovo, voce = scena(arcobaleno.Arcobaleno, caso=random.Random(4), impostazioni=self.impostazioni)
        self.assertTrue(di_nuovo.senza_premere)
        self.assertEqual(voce.dette[0], self.frasi.testo("arcobaleno-inizio-facile"))
        di_nuovo.gestisci(premi(di_nuovo.rett_spunta().center))
        self.assertFalse(di_nuovo.senza_premere)
        self.assertFalse(arcobaleno.leggi_senza_premere(self.impostazioni))

    def test_senza_tenere_premuto_si_disegna_muovendo(self):
        gioco = self.gioco
        gioco.cambia_spunta()
        strada = gioco.prato.strada
        gioco.gestisci(premi(gioco.centro_pixellino()))          # un clic su Pixellino...
        gioco.gestisci(lascia(gioco.centro_pixellino()))         # ...e il tasto si lascia subito
        for punto in strada[: len(strada) // 2]:
            gioco.gestisci(pygame.event.Event(pygame.MOUSEMOTION, pos=punto, buttons=(0, 0, 0)))
        self.assertGreater(len(gioco.punti), 5)
        gioco.gestisci(premi(strada[len(strada) // 2]))           # un clic lo ferma
        self.assertFalse(gioco.disegnando)
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("arcobaleno-continua-facile"))
        lunghezza = len(gioco.punti)
        gioco.gestisci(pygame.event.Event(pygame.MOUSEMOTION, pos=strada[-1], buttons=(0, 0, 0)))
        self.assertEqual(len(gioco.punti), lunghezza)            # fermo: muovere non disegna
        gioco.gestisci(premi((comune.LARGO // 2, comune.ALTO - comune.z(20))))
        self.assertFalse(gioco.disegnando)                       # lontano dalla punta non riparte
        gioco.gestisci(premi(gioco.punti[-1]))                   # dalla stellina riparte
        for punto in strada[len(strada) // 2:] + [gioco.prato.arrivo]:
            gioco.gestisci(pygame.event.Event(pygame.MOUSEMOTION, pos=punto, buttons=(0, 0, 0)))
        self.assertEqual(gioco.stato, "cammina")

    def disegna_lungo(self, punti):
        gioco = self.gioco
        gioco.gestisci(premi(gioco.centro_pixellino()))
        for punto in punti:
            gioco.gestisci(muovi(punto))

    def test_ogni_prato_ha_una_strada(self):
        """Tanti prati, a tutti i livelli e su schermi diversi: c'è sempre una strada, e niente ostacoli vicino a
        Pixellino o all'arrivo."""
        risorse = comune.Risorse()
        try:
            for larghezza, altezza in ((1280, 800), (1920, 1080), (1024, 768)):
                comune.imposta_schermo(larghezza, altezza)
                for livello in range(21):
                    for seme in range(3):
                        prato = arcobaleno.genera(livello, random.Random(seme * 100 + livello), risorse)
                        d = arcobaleno.difficolta(livello)
                        self.assertTrue(prato.strada, (livello, seme))
                        self.assertEqual(len(prato.fiumi), d["fiumi"])
                        for fiume in prato.fiumi:
                            self.assertEqual(len(fiume.ponti), d["ponti"])
                        self.assertEqual((bool(prato.chiave), len(prato.fiori), len(prato.nuvole), prato.levatoio),
                                         (d["chiave"], d["fiori"], d["nuvole"], d["levatoio"]))
                        carta = arcobaleno.carta_ostacoli(prato, risorse)
                        for x, y in (prato.partenza, prato.arrivo):
                            self.assertEqual(carta.get_at((x, y - comune.z(20)))[3], 0)
                        if prato.recinto:       # con il cancello chiuso all'arrivo non si arriva
                            chiusa = pygame.mask.from_surface(carta)
                            cancello = prato.recinto.cancello
                            chiusa.draw(pygame.mask.Mask(cancello.size, fill=True), cancello.topleft)
                            self.assertLess(prato.chiave[0], prato.recinto.x)
                            self.assertFalse(arcobaleno.cerca_strada(chiusa, prato.strada[0], prato.arrivo,
                                                                     comune.z(arcobaleno.RAGGIO_TOCCO)))
        finally:
            comune.imposta_schermo(1280, 800)

    def test_la_prima_montagna_sta_in_mezzo(self):
        prato = self.gioco.prato
        self.assertEqual([o.tipo for o in prato.ostacoli], ["montagna"])
        # la strada dritta da Pixellino all'arrivo tocca la montagna
        a, b = self.gioco.inizio_arcobaleno(), prato.arrivo
        dritta = [(a[0] + (b[0] - a[0]) * i / 100, a[1] + (b[1] - a[1]) * i / 100) for i in range(101)]
        self.assertTrue(any(prato.ostacoli[0].rett.collidepoint(p) for p in dritta))

    def test_seguendo_la_strada_si_arriva_e_pixellino_cammina(self):
        gioco = self.gioco
        gioco.prati_fatti = arcobaleno.PRATI_PER_LIVELLO - 1          # l'ultimo prato del livello
        self.disegna_lungo(gioco.prato.strada + [gioco.prato.arrivo])
        self.assertEqual(gioco.stato, "cammina")
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("arcobaleno-fatto"))
        direzioni = set()
        for _ in range(400):
            gioco.aggiorna(0.05)
            if gioco.stato != "cammina":
                break
            direzioni.add(gioco.direzione)
            gioco.disegna(pygame.display.get_surface())
        self.assertEqual(gioco.stato, "festa")
        self.assertTrue(direzioni)
        self.assertEqual(self.voce.dette[-1], "Bravissima! " + self.frasi.testo("arcobaleno-arrivato"))
        # alla colonnina la pila si ricarica, una tacca alla volta
        tacche = []
        for _ in range(12):
            tacche.append(gioco.tacche())
            gioco.disegna(pygame.display.get_surface())
            gioco.aggiorna(0.15)
        self.assertEqual((tacche[0], tacche[-1]), (1, 4))
        self.assertEqual(tacche, sorted(tacche))
        self.voce.parla = True                                   # Pixellino sta ancora parlando:
        for _ in range(60):                                      # il prato nuovo aspetta
            gioco.aggiorna(0.1)
        self.assertEqual((gioco.livello, gioco.stato), (0, "festa"))
        self.voce.parla = False
        gioco.aggiorna(0.05)                                     # ha finito: un prato nuovo
        self.assertEqual((gioco.livello, gioco.stato, gioco.punti), (1, "disegna", []))
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("arcobaleno-nuovo"))

    def test_due_prati_per_livello(self):
        """Il primo prato porta a un altro prato dello stesso livello, senza stelline (28 dicembre)."""
        gioco = self.gioco
        self.disegna_lungo(gioco.prato.strada + [gioco.prato.arrivo])
        while gioco.stato == "cammina":
            gioco.aggiorna(0.05)
        self.assertEqual(self.voce.dette[-1], "Bravissima! " + self.frasi.testo("arcobaleno-arrivato"))
        self.assertEqual(gioco.progressi.livello("arcobaleno"), 0)
        gioco.aggiorna(arcobaleno.FESTA_S + 0.1)
        self.assertEqual((gioco.livello, gioco.prati_fatti, gioco.stato), (0, 1, "disegna"))

    def test_se_la_voce_si_incanta_il_prato_nuovo_arriva_lo_stesso(self):
        gioco = self.gioco
        gioco.prati_fatti = arcobaleno.PRATI_PER_LIVELLO - 1
        self.disegna_lungo(gioco.prato.strada + [gioco.prato.arrivo])
        while gioco.stato == "cammina":
            gioco.aggiorna(0.05)
        self.voce.parla = True
        for _ in range(round((arcobaleno.FESTA_S + comune.VOCE_AL_MASSIMO_S) / 0.1) + 5):
            gioco.aggiorna(0.1)
        self.assertEqual((gioco.livello, gioco.stato), (1, "disegna"))

    def test_ogni_cinque_livelli_c_e_l_amica(self):
        self.assertEqual([lv + 1 for lv in range(16) if arcobaleno.con_amica(lv)], [5, 10, 15])
        gioco = self.gioco
        self.assertFalse(gioco.amica)
        gioco.livello = 4
        gioco.prati_fatti = arcobaleno.PRATI_PER_LIVELLO - 1
        gioco.nuovo_livello()
        self.assertTrue(gioco.amica)
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("arcobaleno-amica"))
        gioco.disegna(pygame.display.get_surface())
        self.disegna_lungo(gioco.prato.strada + [gioco.prato.arrivo])
        for _ in range(400):
            gioco.aggiorna(0.05)
            if gioco.stato != "cammina":
                break
        self.assertEqual(gioco.stato, "festa")
        # partendo dal livello 5, arrivano insieme le stelline delle tappe 2 e 5
        self.assertEqual(self.voce.dette[-1], "Bravissima! " + self.frasi.testo("arcobaleno-amica-arrivato") + " "
                         + self.frasi.testo("stelline-nuove", talento="Mani svelte", quante="2"))
        self.assertEqual(len(gioco.premio.coda), 2)
        self.assertEqual(gioco.posa_amica(), "braccia-su")
        # Pixellino si ferma accanto all'amica, non sopra
        self.assertGreater(math.dist(gioco.pixellino, gioco.prato.arrivo), comune.z(90))
        for _ in range(10):
            gioco.aggiorna(0.1)
            gioco.disegna(pygame.display.get_surface())
        self.assertTrue(gioco.cuori)                              # volano i cuoricini
        gioco.aggiorna(arcobaleno.FESTA_AMICA_S)
        self.assertEqual((gioco.livello, gioco.amica), (5, False))
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("arcobaleno-nuovo"))

    def test_l_acqua_rompe_il_ponte_no(self):
        gioco = self.gioco
        gioco.livello = 2
        gioco.nuovo_livello()
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("arcobaleno-ponte"))   # il primo fiume
        fiume = gioco.prato.fiumi[0]
        y, altezza = fiume.ponti[0]
        ponte = fiume.rett_ponte(y, altezza)
        # sul ponte, da una sponda all'altra: non si rompe
        a = (ponte.left - comune.z(30), ponte.centery)
        b = (ponte.right + comune.z(30), ponte.centery)
        gioco.punti = [a]
        gioco.disegnando = True
        gioco.aggiungi(b)
        self.assertEqual(gioco.stato, "disegna")
        # nell'acqua, lontano dai ponti: si rompe e Pixellino dice che cosa si è toccato
        lontano = max(range(comune.z(150), comune.ALTO - comune.z(30), comune.z(10)),
                      key=lambda yy: min(abs(yy - p[0]) for p in fiume.ponti))
        gioco.punti = [(round(fiume.x(lontano) - fiume.largo / 2 - comune.z(30)), lontano)]
        gioco.aggiungi((round(fiume.x(lontano) + fiume.largo / 2 + comune.z(30)), lontano))
        self.assertEqual(gioco.stato, "rotto")
        self.assertTrue(self.voce.dette[-1].startswith(self.frasi.testo("arcobaleno-acqua")))
        gioco.aggiorna(arcobaleno.ROTTO_S + 0.1)
        self.assertEqual((gioco.stato, gioco.punti), ("disegna", []))

    def test_montagna_e_aiuto_dopo_tre_rotture(self):
        gioco = self.gioco
        montagna = gioco.prato.ostacoli[0].rett
        for volta in range(3):
            self.disegna_lungo([(montagna.left - comune.z(20), montagna.bottom - comune.z(8)), montagna.center])
            self.assertEqual(gioco.stato, "rotto")
            self.assertTrue(self.voce.dette[-1].startswith(self.frasi.testo("arcobaleno-montagna")))
            gioco.aggiorna(arcobaleno.ROTTO_S + 0.1)
        self.assertGreater(gioco.aiuto, 0)                       # la strada con le stelline
        self.assertTrue(self.voce.dette[-1].endswith(self.frasi.testo("arcobaleno-aiuto")))

    def test_si_comincia_da_pixellino_e_si_continua_dalla_punta(self):
        gioco = self.gioco
        gioco.gestisci(premi((comune.LARGO // 2, comune.ALTO - comune.z(20))))
        self.assertFalse(gioco.disegnando)
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("arcobaleno-da-me"))
        strada = gioco.prato.strada
        self.disegna_lungo(strada[: len(strada) // 2])
        gioco.gestisci(lascia(strada[len(strada) // 2]))
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("arcobaleno-continua"))
        lunghezza = len(gioco.punti)
        gioco.gestisci(muovi(strada[-1]))                        # senza tasto premuto non disegna
        self.assertEqual(len(gioco.punti), lunghezza)
        gioco.gestisci(premi(gioco.punti[-1]))                   # dalla punta si continua
        for punto in strada[len(strada) // 2:] + [gioco.prato.arrivo]:
            gioco.gestisci(muovi(punto))
        self.assertEqual(gioco.stato, "cammina")
        self.assertEqual(gioco.punti[0], gioco.inizio_arcobaleno())

    def test_versi_di_pixellino(self):
        self.assertEqual(arcobaleno.verso(10, 2), "destra")
        self.assertEqual(arcobaleno.verso(-10, 2), "sinistra")
        self.assertEqual(arcobaleno.verso(1, -10), "su")
        self.assertEqual(arcobaleno.verso(1, 10), "giu")
        risorse = comune.Risorse()
        for nome in ("pixellino-schiena-passo-1", "pixellino-schiena-passo-2", "pixellino-lato-passo-1",
                     "pixellino-lato-passo-2", "pixellino-passo-1", "pixellino-passo-2"):
            self.assertEqual(risorse.griglia(nome), risorse.griglia("pixellino-normale"), nome)
        disegni = [nome for nomi in arcobaleno.DISEGNI.values() for nome in nomi] + [
            "presa", "amica-normale", "amica-braccio-giu", "amica-braccia-su", "cuore"]
        for nome in disegni:
            self.assertGreater(risorse.griglia(nome)[0], 5, nome)

    def test_ostacoli_disegnati(self):
        """Ogni montagna e albero ha uno dei suoi disegni, ogni laghetto la sua forma; il prato si disegna."""
        visti = set()
        for livello in range(12):
            self.gioco.livello = livello
            self.gioco.nuovo_livello(annuncia=False)
            for ostacolo in self.gioco.prato.ostacoli:
                if ostacolo.tipo == "lago":
                    self.assertTrue(ostacolo.forma)
                    self.assertTrue(all(ostacolo.rett.collidepoint(x, y) for x, y in ostacolo.forma))
                else:
                    self.assertIn(ostacolo.disegno, arcobaleno.DISEGNI[ostacolo.tipo])
                    visti.add(ostacolo.disegno)
            self.gioco.disegna(pygame.display.get_surface())
        self.assertGreater(len(visti), 2)


class ArcobalenoCurvaESfida(unittest.TestCase):
    """Dal livello 11 al 20: la chiave e il cancello, i fiori, le nuvole, il ponte levatoio; poi la sfida."""

    def setUp(self):
        self.cartella = tempfile.TemporaryDirectory()
        self.impostazioni = Path(self.cartella.name) / "arcobaleno.json"
        self.frasi = comune.Frasi(nome="Sofia")

    def tearDown(self):
        self.cartella.cleanup()

    def al_livello(self, livello, seme=1):
        gioco, voce = scena(arcobaleno.Arcobaleno, caso=random.Random(seme), impostazioni=self.impostazioni)
        gioco.livello = livello
        gioco.nuovo_livello()
        return gioco, voce

    def disegna(self, gioco, punti):
        gioco.da_capo()
        gioco.disegnando = True
        for punto in punti:
            if gioco.stato != "disegna":
                break
            gioco.aggiungi(punto)

    def test_la_curva(self):
        d = arcobaleno.difficolta
        self.assertTrue(d(10)["chiave"] and not d(9)["chiave"])
        self.assertEqual((d(12)["fiori"], d(13)["fiori"]), (0, 3))
        self.assertEqual((d(14)["nuvole"], d(15)["nuvole"]), (0, 1))
        self.assertTrue(d(16)["levatoio"] and not d(15)["levatoio"])
        self.assertTrue(d(19)["chiave"] and d(19)["fiori"] and d(19)["nuvole"])
        self.assertTrue(d(15)["nuotano"] and not d(14)["nuotano"])
        self.assertEqual(d(30), d(19))                           # dopo il 20 resta così
        self.assertEqual([lv + 1 for lv in range(20) if arcobaleno.con_amica(lv)], [5, 10, 15, 20])

    def test_ripartendo_dalla_chiave_pixellino_la_spiega(self):
        progressi_vuoti().livello_completato("arcobaleno", 10)
        gioco, voce = scena(arcobaleno.Arcobaleno, tieni_progressi=True, caso=random.Random(1),
                            impostazioni=self.impostazioni)
        self.assertEqual(gioco.livello, 10)
        self.assertEqual(voce.dette[0], self.frasi.testo("arcobaleno-inizio") + " "
                         + self.frasi.testo("arcobaleno-chiave"))

    def test_chiave_cancello_e_staccionata(self):
        gioco, voce = self.al_livello(10)
        self.assertEqual(voce.dette[-1], self.frasi.testo("arcobaleno-chiave"))
        recinto = gioco.prato.recinto
        # dritti al cancello, senza la chiave: si rompe
        gioco.punti = [(recinto.cancello.left - comune.z(60), recinto.cancello.centery)]
        gioco.disegnando = True
        gioco.aggiungi(recinto.cancello.center)
        self.assertEqual(gioco.stato, "rotto")
        self.assertTrue(voce.dette[-1].startswith(self.frasi.testo("arcobaleno-cancello")))
        gioco.aggiorna(arcobaleno.ROTTO_S + 0.1)
        # la staccionata, lontano dal cancello
        y = recinto.cancello.centery + (comune.z(250) if recinto.cancello.centery < comune.ALTO // 2 else -comune.z(250))
        gioco.punti = [(recinto.x - comune.z(40), y)]
        gioco.disegnando = True
        gioco.aggiungi((recinto.x + comune.z(40), y))
        self.assertTrue(voce.dette[-1].startswith(self.frasi.testo("arcobaleno-staccionata")))
        gioco.aggiorna(arcobaleno.ROTTO_S + 0.1)
        # seguendo la strada si tocca la chiave; se poi l'arcobaleno si rompe, la chiave torna al suo posto
        strada = gioco.prato.strada
        presa = next(i for i, punto in enumerate(strada) if math.dist(punto, gioco.prato.chiave) <= comune.z(40))
        self.disegna(gioco, strada[:presa + 1])
        self.assertTrue(gioco.chiave_presa)
        self.assertEqual(voce.dette[-1], self.frasi.testo("arcobaleno-chiave-presa"))
        gioco.disegna(pygame.display.get_surface())              # il cancello aperto
        gioco.rompi(strada[presa], tipo="montagna")
        gioco.aggiorna(arcobaleno.ROTTO_S + 0.1)
        self.assertFalse(gioco.chiave_presa)
        gioco.disegna(pygame.display.get_surface())              # il cancello chiuso
        # tutta la strada: chiave, cancello aperto, colonnina
        self.disegna(gioco, strada + [gioco.prato.arrivo])
        self.assertEqual(gioco.stato, "cammina")

    def test_fiori(self):
        gioco, voce = self.al_livello(13)
        self.assertEqual(voce.dette[-1], self.frasi.testo("arcobaleno-fiori"))
        arrivo = gioco.prato.arrivo
        gioco.punti = [(arrivo[0] - comune.z(90), arrivo[1])]
        gioco.disegnando = True
        gioco.aggiungi(arrivo)                                   # senza i fiori non si arriva
        self.assertEqual(gioco.stato, "disegna")
        self.assertEqual(voce.dette[-1], self.frasi.testo("arcobaleno-fiori-mancano", quanti="tre"))
        self.disegna(gioco, gioco.prato.strada + [arrivo])
        self.assertEqual(gioco.fiori_toccati, {0, 1, 2})
        self.assertIn(self.frasi.testo("arcobaleno-fiori-tutti"), voce.dette)
        self.assertEqual(gioco.stato, "cammina")
        gioco.disegna(pygame.display.get_surface())

    def test_la_nuvola_si_sposta_e_rompe_la_punta(self):
        gioco, voce = self.al_livello(15)
        self.assertEqual(voce.dette[-1], self.frasi.testo("arcobaleno-nuvole"))
        nuvola = gioco.prato.nuvole[0]
        self.assertGreater(math.dist(nuvola.centro(0), nuvola.centro(2)), comune.z(50))
        cx, cy = nuvola.centro(gioco.tempo)
        self.assertEqual(gioco.ostacolo_mobile((cx, cy)), "nuvola")
        gioco.disegna(pygame.display.get_surface())
        # la punta ferma dove arriva la nuvola: si rompe anche senza muovere il mouse
        gioco.punti = [gioco.inizio_arcobaleno(), (round(cx), round(cy))]
        gioco.aggiorna(0.0)
        self.assertEqual(gioco.stato, "rotto")
        self.assertTrue(voce.dette[-1].startswith(self.frasi.testo("arcobaleno-nuvola")))

    def test_ponte_levatoio(self):
        gioco, voce = self.al_livello(16)
        self.assertEqual(voce.dette[-1], self.frasi.testo("arcobaleno-levatoio-nuovo"))
        fiume, ponte = gioco.prato.ponte_levatoio()
        a, b = (ponte.left - comune.z(30), ponte.centery), (ponte.right + comune.z(30), ponte.centery)
        self.assertFalse(gioco.ponte_alzato())
        gioco.aggiorna(arcobaleno.PONTE_GIU_S + 0.1)
        self.assertTrue(gioco.ponte_alzato())
        gioco.disegna(pygame.display.get_surface())
        gioco.punti = [a]
        gioco.disegnando = True
        gioco.aggiungi(b)                                        # alzato: si rompe
        self.assertEqual(gioco.stato, "rotto")
        self.assertTrue(voce.dette[-1].startswith(self.frasi.testo("arcobaleno-levatoio")))
        gioco.aggiorna(arcobaleno.ROTTO_S + 0.1)
        gioco.aggiorna(arcobaleno.PONTE_SU_S)
        self.assertFalse(gioco.ponte_alzato())
        gioco.punti = [a]
        gioco.disegnando = True
        gioco.aggiungi(b)                                        # giù: si passa
        self.assertEqual(gioco.stato, "disegna")
        prima = gioco.tempo_ponte
        gioco.aggiorna(10.0)                                     # l'arcobaleno sopra lo tiene giù
        self.assertEqual((gioco.tempo_ponte, gioco.ponte_alzato()), (prima, False))

    def test_sfida(self):
        gioco, voce = scena(arcobaleno.Arcobaleno, caso=random.Random(3), impostazioni=self.impostazioni, sfida=True)
        self.assertEqual((gioco.livello, gioco.amica), (arcobaleno.LIVELLO_SFIDA, False))
        self.assertEqual(voce.dette[0], self.frasi.testo("sfida-inizio") + " " + self.frasi.testo("arcobaleno-sfida"))
        gioco.disegna(pygame.display.get_surface())
        # toccare qualcosa costa un cuore, e niente stelline d'aiuto
        for _ in range(arcobaleno.ROTTURE_PER_AIUTO - 1):
            gioco.rompi(gioco.inizio_arcobaleno(), tipo="staccionata")
            gioco.aggiorna(arcobaleno.ROTTO_S + 0.1)
        self.assertEqual((gioco.sfida.cuori, gioco.aiuto), (1, 0))
        self.assertTrue(voce.dette[-1].endswith(self.frasi.testo("sfida-cuore")))
        # finito il colore, si rompe; e con l'ultimo cuore si ricomincia con un prato nuovo
        prato = gioco.prato
        gioco.prato.nuvole = []
        gioco.colore_massimo = comune.z(60)
        self.disegna(gioco, gioco.prato.strada)
        self.assertEqual(gioco.stato, "rotto")
        self.assertTrue(voce.dette[-1].startswith(self.frasi.testo("arcobaleno-colore")))
        self.assertIn(self.frasi.testo("sfida-finita", punti="0", unita="prati"), voce.dette[-1])
        gioco.aggiorna(arcobaleno.ROTTO_S + 0.1)
        self.assertIsNot(gioco.prato, prato)
        self.assertEqual((gioco.sfida.cuori, gioco.stato), (3, "disegna"))
        self.assertGreater(gioco.colore_rimasto(), 0.99)
        # un prato fatto: un punto, il record, e un altro prato dello stesso livello
        gioco.prato.nuvole = []
        self.disegna(gioco, gioco.prato.strada + [gioco.prato.arrivo])
        self.assertEqual(gioco.stato, "cammina")
        self.assertGreater(gioco.colore_rimasto(), 0)
        for _ in range(800):
            gioco.aggiorna(0.05)
            if gioco.stato != "cammina":
                break
        self.assertEqual(gioco.stato, "festa")
        self.assertEqual((gioco.sfida.punti, gioco.progressi.record("arcobaleno")), (1, 1))
        gioco.disegna(pygame.display.get_surface())
        gioco.aggiorna(arcobaleno.FESTA_S + 0.1)
        self.assertEqual((gioco.livello, gioco.stato), (arcobaleno.LIVELLO_SFIDA, "disegna"))



def destro(posizione):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(int(posizione[0]), int(posizione[1])))


class Regali(unittest.TestCase):
    def setUp(self):
        self.frasi = comune.Frasi(nome="Sofia")

    def al_livello(self, livello, seme=1):
        gioco, voce = scena(regali.Regali, caso=random.Random(seme))
        gioco.livello = livello
        gioco.nuovo_giro()
        return gioco, voce

    def doppio(self, gioco, pacco):
        gioco.gestisci(premi(pacco.rett.center))
        gioco.gestisci(premi(pacco.rett.center))

    def test_la_curva(self):
        self.assertEqual((regali.livello(0).pacchi, regali.livello(0).cerca), (1, 0))
        self.assertEqual(regali.livello(3).cerca, 1)
        self.assertEqual(regali.livello(6).cerca, 2)
        self.assertTrue(regali.livello(9).scritto and not regali.livello(8).scritto)
        self.assertTrue(regali.livello(12).dentro and not regali.livello(11).dentro)
        self.assertEqual(regali.livello(30), regali.livello(14))
        tempi = [regali.livello(n).doppio_s for n in range(15)]
        self.assertEqual(tempi, sorted(tempi, reverse=True))            # il doppio clic sempre più veloce
        elfi = [regali.livello(n).elfi for n in range(15)]               # gli elfetti dal livello 8, sempre più svelti
        self.assertEqual((elfi[:7], elfi[7]), ([0] * 7, 1))
        self.assertEqual(elfi, sorted(elfi))
        velocita = [regali.ELFI[v] for v in sorted(regali.ELFI)]
        self.assertEqual(velocita, sorted(velocita))
        risorse = comune.Risorse()
        for quanti in (1, 3, 4, 5, 6, 8):                                # i pacchi stanno nella zona, staccati
            posti = regali.disponi(quanti, risorse)
            self.assertTrue(all(regali.zona().contains(r) for r in posti), quanti)
            self.assertFalse(any(a.colliderect(b) for i, a in enumerate(posti) for b in posti[i + 1:]), quanti)

    def test_doppio_clic(self):
        gioco, voce = scena(regali.Regali, caso=random.Random(2))
        self.assertEqual(voce.dette[0], self.frasi.testo("regali-inizio"))
        pacco = gioco.pacchi[0]
        gioco.gestisci(premi(pacco.rett.center))                        # un clic solo
        gioco.aggiorna(1.0)
        self.assertFalse(pacco.aperto)
        self.assertEqual(voce.dette[-1], self.frasi.testo("regali-un-clic"))
        gioco.gestisci(premi(pacco.rett.center))                        # due clic troppo lontani
        gioco.aggiorna(0.8)
        gioco.gestisci(premi(pacco.rett.center))
        self.assertFalse(pacco.aperto)
        gioco.gestisci(premi(pacco.rett.center))                        # due clic veloci: si apre
        self.assertTrue(pacco.aperto)
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo("regali-tutti-aperti"))
        gioco.disegna(pygame.display.get_surface())
        for _ in range(2):                                              # tre giri: il livello è finito
            gioco.aggiorna(regali.GIRO_FATTO_S + 0.1)
            self.doppio(gioco, gioco.pacchi[0])
        self.assertEqual(gioco.progressi.livello("regali"), 1)
        gioco.aggiorna(regali.GIRO_FATTO_S + 0.1)
        self.assertEqual((gioco.livello, len(gioco.pacchi)), (1, 3))
        self.assertEqual(voce.dette[-1], self.frasi.testo("regali-livello-nuovo"))

    def test_tasto_destro_e_pacco_sbagliato(self):
        gioco, voce = self.al_livello(5)
        cercato = gioco.cercati[0]
        self.assertEqual(voce.dette[-1], self.frasi.testo("regali-cerca", cosa=regali.GIOCATTOLI[cercato][0]))
        giusto = next(p for p in gioco.pacchi if p.contenuto == cercato)
        sbagliati = [p for p in gioco.pacchi if p is not giusto]
        gioco.gestisci(destro(sbagliati[0].rett.center))               # guardare dentro non apre
        self.assertGreater(sbagliati[0].sbircia, 0)
        self.assertFalse(sbagliati[0].aperto)
        gioco.disegna(pygame.display.get_surface())
        gioco.aggiorna(regali.SBIRCIA_S + 0.1)
        self.assertEqual(sbagliati[0].sbircia, 0)
        for k, pacco in enumerate(sbagliati[:3]):
            self.doppio(gioco, pacco)
            self.assertTrue(voce.dette[-1].startswith(self.frasi.testo(
                "regali-sbagliato", questo=regali.GIOCATTOLI[pacco.contenuto][0], cosa=regali.GIOCATTOLI[cercato][0])))
        self.assertTrue(voce.dette[-1].endswith(self.frasi.testo("regali-aiuto")))
        self.assertIs(gioco.pacco_dell_aiuto(), giusto)                # dopo tre sbagli il pacco giusto salta
        gioco.disegna(pygame.display.get_surface())
        self.doppio(gioco, giusto)
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo("regali-giro-fatto"))

    def test_pacchi_dentro_i_pacchi(self):
        gioco, voce = self.al_livello(12)
        cercato = gioco.cercati[0]
        giusto = next(p for p in gioco.pacchi if p.contenuto == cercato)
        self.assertTrue(giusto.dentro_un_pacco)
        self.assertEqual(giusto.guardato(), "pacco")
        gioco.gestisci(destro(giusto.rett.center))
        gioco.disegna(pygame.display.get_surface())                    # nella nuvoletta, un altro pacco
        self.doppio(gioco, giusto)
        self.assertFalse(giusto.aperto)
        self.assertEqual(voce.dette[-1], self.frasi.testo("regali-altro-pacco"))
        self.assertEqual(giusto.guardato(), cercato)
        self.doppio(gioco, giusto)
        self.assertTrue(giusto.aperto)
        self.assertEqual(gioco.trovati, {cercato})

    def test_due_giocattoli_e_livello_da_leggere(self):
        gioco, voce = self.al_livello(10)
        self.assertEqual(len(gioco.cercati), 2)
        self.assertEqual(voce.dette[-1], self.frasi.testo("regali-leggi"))
        gioco.disegna(pygame.display.get_surface())
        primo, secondo = (next(p for p in gioco.pacchi if p.contenuto == n) for n in gioco.cercati)
        self.doppio(gioco, primo)
        self.assertEqual(voce.dette[-1], self.frasi.testo("regali-trovato", cosa=regali.GIOCATTOLI[primo.contenuto][0]))
        self.doppio(gioco, secondo)
        self.assertGreater(gioco.festa, 0)

    def test_gli_elfetti(self):
        progressi_vuoti().livello_completato("regali", 7)
        gioco, voce = scena(regali.Regali, tieni_progressi=True, caso=random.Random(4))
        self.assertEqual(gioco.livello, 7)
        self.assertIn(self.frasi.testo("regali-elfi-nuovo"), voce.dette[0])
        self.assertEqual(len(gioco.elfi), len(gioco.pacchi))             # un elfetto sotto ogni pacco
        self.assertLess(gioco.g(), regali.grandezza_pacchi(len(gioco.pacchi)))   # più piccoli
        prima = [p.rett.copy() for p in gioco.pacchi]
        gioco.aggiorna(regali.SBUCA_S / 2)
        gioco.disegna(pygame.display.get_surface())                      # mentre sbucano dal pavimento
        for _ in range(60):
            gioco.aggiorna(0.05)
        self.assertTrue(all(p.portato for p in gioco.pacchi))
        self.assertTrue(all(p.rett != r for p, r in zip(gioco.pacchi, prima)))   # si muovono già
        area = gioco.area_degli_elfi()
        for _ in range(600):                                             # girano sempre dentro la zona
            gioco.aggiorna(0.05)
            self.assertTrue(all(area.collidepoint(round(e.x), round(e.y)) for e in gioco.elfi))
            self.assertTrue(all(regali.campo_degli_elfi().inflate(4, 4).contains(p.rett) for p in gioco.pacchi))
        gioco.disegna(pygame.display.get_surface())
        # il tasto destro e il doppio clic su un pacco che si muove: il mouse lo segue fra un clic e l'altro
        pacco = next(p for p in gioco.pacchi if p.contenuto not in gioco.cercati)
        gioco.gestisci(destro(pacco.rett.center))
        self.assertGreater(pacco.sbircia, 0)
        gioco.gestisci(premi(pacco.rett.center))
        gioco.aggiorna(0.2)
        gioco.gestisci(premi(pacco.rett.center))
        self.assertTrue(pacco.aperto)
        self.assertFalse(pacco.portato)                                  # l'elfetto lo posa
        posato = pacco.rett.copy()
        gioco.aggiorna(regali.SBUCA_S / 2)
        gioco.disegna(pygame.display.get_surface())                      # mentre rientra nel pavimento
        for _ in range(40):
            gioco.aggiorna(0.05)
        self.assertEqual(pacco.rett, posato)                             # e il pacco aperto resta lì
        self.assertEqual(len(gioco.elfi), len(gioco.pacchi) - 1)         # l'elfetto è rientrato
        giusto = next(p for p in gioco.pacchi if p.contenuto in gioco.cercati)
        gioco.gestisci(premi(giusto.rett.center))
        gioco.aggiorna(0.2)
        gioco.gestisci(premi(giusto.rett.center))
        self.assertTrue(giusto.aperto)
        self.assertGreater(gioco.festa, 0)

    def test_si_prende_anche_l_elfetto(self):
        gioco, _voce = self.al_livello(8)
        for _ in range(30):
            gioco.aggiorna(0.05)
        elfo = gioco.elfi[0]
        self.assertEqual(gioco.pacco_in(gioco.rett_elfo(elfo).center), elfo.pacco)

    def test_sfida(self):
        gioco, voce = scena(regali.Regali, caso=random.Random(3), sfida=True)
        self.assertEqual(gioco.livello, regali.LIVELLO_SFIDA)
        self.assertEqual(voce.dette[0], self.frasi.testo("sfida-inizio") + " " + self.frasi.testo("regali-sfida") + " "
                         + self.frasi.testo("regali-leggi"))
        cercati = set(gioco.cercati)
        sbagliato = next(p for p in gioco.pacchi if p.contenuto not in cercati and not p.dentro_un_pacco)
        self.doppio(gioco, sbagliato)
        self.assertEqual(gioco.sfida.cuori, 2)
        self.assertTrue(voce.dette[-1].endswith(self.frasi.testo("sfida-cuore")))
        self.assertIsNone(gioco.pacco_dell_aiuto())
        for nome in gioco.cercati:
            pacco = next(p for p in gioco.pacchi if p.contenuto == nome)
            for _ in range(2):                                          # anche se è dentro un altro pacco
                if not pacco.aperto:
                    self.doppio(gioco, pacco)
        self.assertEqual((gioco.sfida.punti, gioco.progressi.record("regali")), (1, 1))
        gioco.disegna(pygame.display.get_surface())


def ctrl(chiave, carattere=""):
    return pygame.event.Event(pygame.KEYDOWN, key=chiave, unicode=carattere, mod=pygame.KMOD_CTRL)


class Cartelle(unittest.TestCase):
    def setUp(self):
        self.frasi = comune.Frasi(nome="Sofia")

    def tearDown(self):
        pygame.key.set_mods(0)

    def al_livello(self, numero, seme=1, **opzioni):
        """Il gioco partito dal livello 'numero' (da 1), come dalla scelta del livello."""
        progressi_vuoti().livello_completato("cartelle", numero - 1)
        return scena(cartelle.Cartelle, tieni_progressi=True, caso=random.Random(seme), livello=numero, **opzioni)

    @staticmethod
    def trascina(gioco, da, a):
        gioco.gestisci(premi(da))
        gioco.gestisci(muovi(((da[0] + a[0]) // 2, (da[1] + a[1]) // 2)))
        gioco.gestisci(muovi(a))
        gioco.gestisci(lascia(a))

    @staticmethod
    def cella(gioco, elemento):
        return next(r for e, r in gioco.icone() if e is elemento)

    def dove(self, gioco, elemento):
        return gioco.centro_icona(self.cella(gioco, elemento))

    def doppio(self, gioco, elemento):
        gioco.gestisci(premi(self.dove(gioco, elemento)))
        gioco.gestisci(premi(self.dove(gioco, elemento)))

    def uno(self, gioco, elemento):
        """Un clic solo: sceglie."""
        gioco.gestisci(premi(self.dove(gioco, elemento)))
        gioco.gestisci(lascia(self.dove(gioco, elemento)))

    def menu(self, gioco, elemento, voce):
        """Il tasto destro su un elemento (None: lo spazio bianco) e poi la voce del menu."""
        punto = gioco.rett_bersaglio("vuoto").center if elemento is None else self.dove(gioco, elemento)
        gioco.gestisci(destro(punto))
        self.assertIsNotNone(gioco.menu)
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(premi(gioco.menu.riga(voce).center))
        self.assertIsNone(gioco.menu)

    def scrivi_nome(self, gioco, testo):
        for carattere in testo:
            gioco.gestisci(tasto(getattr(pygame, f"K_{carattere.lower()}"), carattere))
        gioco.gestisci(tasto(pygame.K_RETURN, "\r"))

    def festa_finita(self, gioco):
        gioco.aggiorna(cartelle.GIRO_FATTO_S + 0.1)

    def test_la_curva(self):
        modi = [cartelle.livello(n).modo for n in range(13)]
        self.assertEqual(modi, ["scatole", "scatole", "trova", "trova", "trova", "riordina", "copia", "taglia",
                                "cestino", "insieme", "tastiera", "nuova", "rinomina"])
        self.assertTrue(cartelle.livello(4).dentro and not cartelle.livello(3).dentro)
        self.assertEqual(cartelle.livello(30), cartelle.livello(12))
        self.assertEqual(progressi.ultimo_livello("cartelle"), 13)
        self.assertEqual(set(cartelle.FRASI_DEL_LIVELLO), set(range(2, 13)) - {3})
        self.assertEqual([cartelle.con_di(p) for p in ("la palla", "il gatto", "l'orsetto")],
                         ["della palla", "del gatto", "dell'orsetto"])
        self.assertEqual(cartelle.Cosa("disegno", "aquilone").chi(), "il disegno dell'aquilone")
        self.assertEqual(cartelle.Cosa("foto", "cane").chi(), "la foto del cane")
        self.assertEqual(cartelle.Cosa("musica", "pioggia").chi(), "la canzone della pioggia")
        self.assertEqual(cartelle.Cosa("lettera", "nonno").chi(), "la lettera per il nonno")
        self.assertEqual(cartelle.Cosa("lettera", "invito").chi(), "l'invito alla festa")
        self.assertEqual([c.nome for c in cartelle.con_i_nomi([cartelle.Cosa("foto", "gatto") for _ in range(3)])],
                         ["gatto", "gatto 2", "gatto 3"])
        for seme in range(5):                     # le cartelle in cui cercare: tutto ha la sua figura
            for numero in (2, 3, 4):
                radice = cartelle.albero_trova(cartelle.livello(numero), random.Random(seme))
                cercata = cartelle.da_cercare(radice, None, random.Random(seme))
                self.assertIn(cercata.tipo, ("disegno", "foto"))
                self.assertTrue(any(c is cercata for c in radice.tutte()))
        radice = cartelle.albero_trova(cartelle.livello(4), random.Random(1))
        self.assertEqual([x.nome for x in radice.dentro[0].dentro], ["Gatti", "Cani", "Pesci"])
        for numero in range(5, 13):               # i compiti: tutti da fare, il cestino in fondo dal livello 9
            for giro in (0, 1):
                k = cartelle.prepara_compito(numero, giro, random.Random(numero + giro))
                gioco, _voce = self.al_livello(numero + 1, seme=numero)
                gioco.compito, gioco.qui = k, k.radice
                self.assertFalse(gioco.compito_finito(), (numero, giro))
                self.assertEqual(k.cestino() is not None, numero >= cartelle.CESTINO_DAL, (numero, giro))
                if k.cestino():
                    self.assertIs(k.radice.dentro[-1], k.cestino())
                self.assertLessEqual(len(k.radice.dentro), 8)
                self.assertIsNotNone(gioco.passo(), (numero, giro))
                gioco.disegna(pygame.display.get_surface())

    def test_le_scatole(self):
        gioco, voce = scena(cartelle.Cartelle, caso=random.Random(2))
        self.assertTrue(voce.dette[0].startswith(self.frasi.testo("cartelle-inizio")))
        self.assertIn("[en] drag and drop [it]", voce.dette[0])
        self.assertTrue(voce.dette[0].endswith(self.frasi.testo("cartelle-guida-prendi")))   # Pixellino guida
        self.assertEqual(gioco.termine(), cartelle.DRAG)
        self.assertEqual((len(gioco.scatole), len(gioco.sparse)), (2, 3))
        self.assertIs(gioco.aiuto(), gioco.sparse[0])          # la freccia sulla prima cosa
        campo = pygame.Rect(0, comune.z(130), 1280, 800 - comune.z(130))
        self.assertTrue(all(campo.contains(c.rett) for c in gioco.sparse))
        self.assertFalse(any(s.rett.colliderect(c.rett) for s in gioco.scatole for c in gioco.sparse))
        cosa = gioco.sparse[0]
        giusta = next(s for s in gioco.scatole if cartelle.va_in(cosa, s))
        sbagliata = next(s for s in gioco.scatole if s is not giusta)
        partenza = cosa.rett.copy()
        gioco.gestisci(premi(cosa.rett.center))                # presa: la freccia va sulla scatola giusta
        gioco.gestisci(muovi((cosa.rett.centerx + 40, cosa.rett.centery)))
        self.assertIs(gioco.aiuto(), giusta)
        gioco.aggiorna(cartelle.PAUSA_GUIDA_S + 0.1)           # mouse fermo: Pixellino dice dove lasciarla
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-guida-lascia", dove=cartelle.TIPI[cosa.tipo][3]))
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(lascia(sbagliata.rett.center))          # nella scatola sbagliata: torna fuori
        self.assertEqual(cosa.rett, partenza)
        self.assertIn(cosa, gioco.sparse)
        self.assertEqual(voce.dette[-1], self.frasi.testo(
            "cartelle-sbagliata-scatola", cosa=cosa.chi().capitalize(), dove=cartelle.TIPI[cosa.tipo][3]))
        self.trascina(gioco, cosa.rett.center, (cosa.rett.centerx + 100, cosa.rett.centery + 20))   # sul pavimento
        self.assertEqual(cosa.rett.center, (partenza.centerx + 100, partenza.centery + 20))
        self.trascina(gioco, cosa.rett.center, sbagliata.rett.center)
        self.trascina(gioco, cosa.rett.center, sbagliata.rett.center)
        self.assertTrue(voce.dette[-1].endswith(self.frasi.testo("cartelle-aiuto")))
        self.trascina(gioco, cosa.rett.center, giusta.rett.center)
        self.assertNotIn(cosa, gioco.sparse)
        self.assertIn(cosa, giusta.dentro)
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-primo-drag"))   # il drag and drop ha un nome
        for altra in list(gioco.sparse):
            scatola = next(s for s in gioco.scatole if cartelle.va_in(altra, s))
            self.trascina(gioco, altra.rett.center, scatola.rett.center)
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo("cartelle-in-ordine"))
        self.assertGreater(gioco.festa, 0)
        self.festa_finita(gioco)
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-altre-cose"))
        self.assertIsNone(gioco.aiuto())                       # nel secondo giro la guida solo se serve
        for altra in list(gioco.sparse):                       # il secondo giro: il livello è finito
            scatola = next(s for s in gioco.scatole if cartelle.va_in(altra, s))
            self.trascina(gioco, altra.rett.center, scatola.rett.center)
        self.assertEqual(gioco.progressi.livello("cartelle"), 1)
        self.festa_finita(gioco)
        self.assertEqual((gioco.livello, len(gioco.scatole), len(gioco.sparse)), (1, 3, 5))
        gioco.disegna(pygame.display.get_surface())

    def test_cercare_nelle_cartelle(self):
        gioco, voce = self.al_livello(3, seme=4)
        self.assertTrue(voce.dette[0].startswith(self.frasi.testo("cartelle-finestra-nuovo")))
        cercata = gioco.cercata
        giusta = cercata.madre
        self.assertIn(self.frasi.testo("cartelle-cerca", cosa=cercata.chi()), voce.dette[0])
        self.assertTrue(voce.dette[0].endswith(self.frasi.testo("cartelle-guida-apri", cartella=giusta.nome)))
        self.assertEqual(gioco.termine(), ("Doppio clic", "apre la cartella"))
        sbagliata = next(e for e in gioco.radice.dentro if e is not giusta)
        gioco.gestisci(premi(self.dove(gioco, giusta)))       # un clic solo: sceglie
        self.assertEqual(gioco.scelti, [giusta])
        gioco.aggiorna(1.0)
        self.assertIs(gioco.qui, gioco.radice)
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-un-clic"))
        self.doppio(gioco, sbagliata)                         # due clic veloci: si entra
        self.assertIs(gioco.qui, sbagliata)
        self.assertEqual(gioco.aiuto(), "indietro")
        gioco.disegna(pygame.display.get_surface())
        altra = sbagliata.dentro[0]
        self.doppio(gioco, altra)                             # aperto il file sbagliato
        self.assertIsNotNone(gioco.anteprima)
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-non-e-questa", questa=altra.chi(),
                                                          cosa=cercata.chi()))
        gioco.disegna(pygame.display.get_surface())
        gioco.aggiorna(cartelle.PAUSA_GUIDA_S + 0.1)          # Pixellino: torna indietro
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-guida-indietro"))
        gioco.gestisci(premi(cartelle.rett_indietro().center))
        self.assertIs(gioco.qui, gioco.radice)
        gioco.gestisci(premi(cartelle.rett_indietro().center))   # nella prima cartella non fa niente
        self.assertIs(gioco.qui, gioco.radice)
        self.doppio(gioco, giusta)
        gioco.aggiorna(0.1)
        self.doppio(gioco, cercata)
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo("cartelle-trovata", cosa=cercata.chi()))
        self.festa_finita(gioco)                              # un'altra cosa, nelle stesse cartelle
        self.assertFalse(gioco.cercata.uguale(cercata))
        self.assertIs(gioco.qui, giusta)                      # il livello 3 è guidato anche nei giri dopo:
        passo = gioco.passo()                                 # il primo passo subito, senza aspettare
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-cerca-ancora", cosa=gioco.cercata.chi()) + " "
                         + self.frasi.testo(passo.frase, **passo.valori))
        self.assertIs(gioco.aiuto(), passo.bersaglio)
        gioco.gestisci(tasto(pygame.K_BACKSPACE))             # anche con il tasto Backspace si torna indietro
        self.assertIs(gioco.qui, gioco.radice)

    def giro_senza_sbagli(self, gioco):
        """Fa il giro seguendo i passi di Pixellino, senza sbagli, fino al giro dopo."""
        giro = gioco.giro
        for _ in range(12):
            if gioco.giro != giro or gioco.festa > 0 or gioco.anteprima is not None:
                for _ in range(20):                           # l'anteprima, poi la festa, poi il giro nuovo
                    if gioco.giro != giro and gioco.festa == 0:
                        return
                    gioco.aggiorna(0.5)
                self.fail("la festa non finisce")
            passo = gioco.passo()
            if passo.bersaglio == "indietro":
                gioco.gestisci(premi(cartelle.rett_indietro().center))
            else:
                self.doppio(gioco, passo.bersaglio)
            gioco.aggiorna(cartelle.PAUSA_GUIDA_S + 0.1)      # il tempo di dire il passo dopo
        self.fail("il giro non finisce")

    def test_un_passo_mai_spiegato_si_spiega_subito(self):
        """Nei livelli con una cosa nuova, dopo il primo giro, un passo che Pixellino non ha ancora spiegato nel
        livello (qui Indietro, al livello 5) lo spiega subito; quelli già spiegati aspettano che la bambina resti
        ferma."""
        provati = 0
        for seme in range(30):
            gioco, voce = self.al_livello(5, seme=seme)
            self.giro_senza_sbagli(gioco)
            passo = gioco.passo()
            if passo.frase == "cartelle-guida-indietro":
                self.assertTrue(voce.dette[-1].endswith(self.frasi.testo("cartelle-guida-indietro")), seme)
                self.assertEqual(gioco.aiuto(), "indietro")
                provati += 1
            else:                                              # un passo già spiegato: aspetta
                self.assertIsNone(gioco.aiuto(), seme)
        self.assertGreater(provati, 0)

    def test_l_aiuto_e_le_cartelle_dentro(self):
        gioco, voce = self.al_livello(5, seme=3)
        self.assertIn(self.frasi.testo("cartelle-dentro-nuovo"), voce.dette[0])
        cercata = gioco.cercata
        strada = cercata.madre.percorso()                     # dalla prima cartella fino a quella con la cosa
        fuori = next(e for e in gioco.radice.dentro if isinstance(e, cartelle.Cartella) and e is not strada[1])
        for _ in range(3):                                    # tre file sbagliati
            self.doppio(gioco, fuori)
            sbagliato = next(x for x in fuori.tutte())
            while sbagliato not in gioco.qui.dentro:
                self.doppio(gioco, next(e for e in gioco.qui.dentro if isinstance(e, cartelle.Cartella)
                                        and sbagliato in list(e.tutte())))
            gioco.aggiorna(0.1)
            self.doppio(gioco, sbagliato)
            gioco.gestisci(premi(gioco.segmenti_percorso()[0][1].center))   # il percorso: si torna all'inizio
            self.assertIs(gioco.qui, gioco.radice)
        self.assertGreaterEqual(gioco.sbagli, 3)
        self.assertIs(gioco.aiuto(), strada[1])               # la freccia sulla cartella che porta alla cosa
        self.doppio(gioco, fuori)
        self.assertEqual(gioco.aiuto(), "indietro")           # o sulla freccia, se si è fuori strada
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(premi(cartelle.rett_indietro().center))
        for cartella in strada[1:]:
            self.doppio(gioco, cartella)
            gioco.aggiorna(0.1)
        self.assertEqual([s[0] for s in gioco.segmenti_percorso()], strada)
        gioco.disegna(pygame.display.get_surface())
        self.assertIs(gioco.aiuto(), next(e for e in gioco.qui.dentro if e.uguale(cercata)))
        self.doppio(gioco, next(e for e in gioco.qui.dentro if e.uguale(cercata)))
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))

    def test_mettere_in_ordine_dentro_una_cartella(self):
        gioco, voce = self.al_livello(6, seme=5)
        self.assertIn(self.frasi.testo("cartelle-riordina", cartella="Animali"), voce.dette[0])
        self.assertIs(gioco.aiuto(), gioco.compito.da_ordinare)
        self.doppio(gioco, gioco.compito.da_ordinare)
        self.assertIs(gioco.qui, gioco.compito.da_ordinare)
        foto = cartelle.sciolte(gioco.qui)
        self.assertEqual(len(foto), 5)
        prima = foto[0]
        giusta = next(e for e in cartelle.sottocartelle(gioco.qui) if cartelle.va_in(prima, e))
        sbagliata = next(e for e in cartelle.sottocartelle(gioco.qui) if e is not giusta)
        self.trascina(gioco, self.dove(gioco, prima), self.cella(gioco, sbagliata).center)
        self.assertIs(prima.madre, gioco.compito.da_ordinare)  # nella cartella sbagliata: resta fuori
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-sbagliata", cosa=prima.chi().capitalize(),
                                                          dove=giusta.nome))
        gioco.gestisci(premi(self.dove(gioco, prima)))        # mentre si trascina, la cartella sotto si apre
        gioco.gestisci(muovi(self.cella(gioco, giusta).center))
        self.assertIs(gioco.sopra, giusta)
        self.assertIs(gioco.aiuto(), giusta)
        self.assertEqual(gioco.termine(), cartelle.DRAG)
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(lascia(self.cella(gioco, giusta).center))
        self.assertIs(prima.madre, giusta)
        for cosa in foto[1:]:
            cartella = next(e for e in cartelle.sottocartelle(gioco.qui) if cartelle.va_in(cosa, e))
            self.trascina(gioco, self.dove(gioco, cosa), self.cella(gioco, cartella).center)
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo("cartelle-in-ordine"))
        self.assertTrue(all(cartelle.va_in(x, x.madre) for x in gioco.compito.da_ordinare.tutte()))

    def test_copia_e_incolla(self):
        gioco, voce = self.al_livello(7, seme=2)
        k = gioco.compito
        invito, amico = k.originale, k.obiettivi[0]
        self.assertIn(self.frasi.testo("cartelle-copia-nuovo"), voce.dette[0])
        self.assertTrue(voce.dette[0].endswith(self.frasi.testo("cartelle-guida-tasto-destro", cosa=invito.chi())))
        self.assertIs(gioco.aiuto(), invito)
        self.assertEqual(gioco.termine()[0], "Tasto destro")
        gioco.gestisci(destro(self.dove(gioco, invito)))      # il menu: Apri e Copia (Taglia non c'è ancora)
        self.assertEqual(gioco.menu.voci, [("Apri", True), ("Copia", True)])
        self.assertEqual(gioco.aiuto(), "menu:Copia")
        self.assertIsNotNone(gioco.rett_bersaglio("menu:Copia"))
        self.assertEqual(gioco.termine(), cartelle.TERMINI["Copia"])
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(premi(gioco.menu.riga("Copia").center))
        self.assertEqual(gioco.appunti, ("copia", [invito]))
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-copiato"))
        self.trascina(gioco, self.dove(gioco, invito), self.cella(gioco, amico).center)   # trascinare sposta: no
        self.assertIs(invito.madre, gioco.radice)
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-copia-non-trascinare"))
        self.assertIs(gioco.aiuto(), amico)
        self.doppio(gioco, amico)
        self.assertEqual(gioco.aiuto(), "vuoto")
        self.menu(gioco, None, "Incolla")
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo("cartelle-inviti-fatti"))
        self.assertIs(invito.madre, gioco.radice)              # quello di prima resta dov'era
        self.assertEqual([x.chi() for x in amico.dentro], [invito.chi()])
        self.festa_finita(gioco)                               # il secondo giro: due amici, senza guida
        k = gioco.compito
        self.assertEqual(len(k.obiettivi), 2)
        self.assertEqual(voce.dette[-1], self.frasi.testo(
            "cartelle-copia", dove=f"nella cartella di {k.obiettivi[0].nome} e in quella di {k.obiettivi[1].nome}"))
        self.assertIsNone(gioco.aiuto())
        self.menu(gioco, None, "Incolla")                      # gli appunti sono vuoti: Incolla è grigio
        self.assertEqual(gioco.menu, None)
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-niente-da-incollare"))
        gioco.aggiorna(cartelle.GUIDA_DOPO_S + 0.1)            # ferma: Pixellino ricorda che cosa fare
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-guida-tasto-destro", cosa=k.originale.chi()))
        self.menu(gioco, k.originale, "Copia")
        for amico in k.obiettivi:
            self.doppio(gioco, amico)
            self.menu(gioco, None, "Incolla")
            if gioco.festa == 0:
                self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-incollato-copia"))
                gioco.gestisci(premi(cartelle.rett_indietro().center))
        self.assertGreater(gioco.festa, 0)
        self.assertEqual(gioco.progressi.livello("cartelle"), 7)

    def test_taglia_e_incolla(self):
        gioco, voce = self.al_livello(8, seme=3)
        k = gioco.compito
        foto = cartelle.sciolte(gioco.radice)[0]
        self.assertIn(self.frasi.testo("cartelle-taglia-nuovo"), voce.dette[0])
        gioco.gestisci(destro(self.dove(gioco, foto)))
        self.assertEqual(gioco.menu.voci, [("Apri", True), ("Taglia", True), ("Copia", False)])
        gioco.gestisci(premi(gioco.menu.riga("Copia").center))   # qui si sposta: Copia è grigio
        self.assertIsNone(gioco.appunti)
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-usa-taglia"))
        self.menu(gioco, foto, "Taglia")
        self.assertEqual(gioco.appunti, ("taglia", [foto]))
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-tagliato"))
        gioco.disegna(pygame.display.get_surface())            # trasparente
        self.assertIs(gioco.aiuto(), k.meta)
        self.doppio(gioco, k.meta)
        self.menu(gioco, None, "Incolla")
        self.assertIs(foto.madre, k.meta)
        self.assertIsNone(gioco.appunti)
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))
        self.festa_finita(gioco)                               # due foto: una con il drag and drop, va bene uguale
        k = gioco.compito
        prima, seconda = cartelle.sciolte(gioco.radice)
        self.trascina(gioco, self.dove(gioco, prima), self.cella(gioco, k.meta).center)
        self.assertIs(prima.madre, k.meta)
        cartella = next(e for e in cartelle.sottocartelle(gioco.radice) if e.nome == "Disegni")
        self.trascina(gioco, self.dove(gioco, seconda), self.cella(gioco, cartella).center)   # non nei disegni
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-sbagliata", cosa=seconda.chi().capitalize(),
                                                          dove="Album"))
        self.menu(gioco, seconda, "Taglia")
        self.doppio(gioco, cartella)
        self.menu(gioco, None, "Incolla")                      # incollata nei disegni: non va
        self.assertIs(seconda.madre, gioco.radice)
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-non-va-qui", cosa=seconda.chi().capitalize(),
                                                          dove="Disegni"))
        gioco.gestisci(premi(cartelle.rett_indietro().center))
        self.doppio(gioco, k.meta)
        self.menu(gioco, None, "Incolla")
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))

    def test_il_cestino(self):
        gioco, voce = self.al_livello(9, seme=4)
        k = gioco.compito
        self.assertEqual(k.tipo, "butta")
        cestino = k.cestino()
        primo, secondo = [x for x in cartelle.sciolte(gioco.radice) if x.soggetto == "scarabocchio"]
        self.assertIs(gioco.aiuto(), primo)
        self.assertEqual(gioco.termine(), ("Drag & drop", "nel cestino"))
        cartella = next(e for e in cartelle.sottocartelle(gioco.radice) if e.nome == "Foto")
        self.doppio(gioco, cartella)                           # una foto bella non si butta
        bella = cartella.dentro[0]
        self.menu(gioco, bella, "Elimina")
        self.assertIs(bella.madre, cartella)
        self.assertTrue(voce.dette[-1].startswith(self.frasi.testo("cartelle-non-buttare", cosa=bella.chi())))
        gioco.gestisci(premi(cartelle.rett_indietro().center))
        self.trascina(gioco, self.dove(gioco, primo), self.cella(gioco, primo).center)   # lasciato dov'era: niente
        self.assertIs(primo.madre, gioco.radice)
        self.trascina(gioco, self.dove(gioco, primo), self.cella(gioco, cestino).center)
        self.assertIs(primo.madre, cestino)
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-buttato"))
        gioco.disegna(pygame.display.get_surface())            # il cestino pieno
        self.menu(gioco, secondo, "Elimina")
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))
        self.festa_finita(gioco)                               # il secondo giro: ripescare
        k = gioco.compito
        self.assertEqual(k.tipo, "ripesca")
        persa = k.elemento
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-ripesca", cosa=persa.chi().capitalize()) + " "
                         + self.frasi.testo("cartelle-guida-apri-cestino"))   # mai spiegato: subito
        self.doppio(gioco, k.cestino())
        self.assertEqual(gioco.voci_menu(persa), [("Ripristina", True)])
        self.menu(gioco, persa, "Ripristina")
        self.assertIs(persa.madre, k.meta)
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))

    def test_tanti_file_insieme(self):
        gioco, voce = self.al_livello(10, seme=5)
        gatti = cartelle.sottocartelle(gioco.radice)[0]
        foto = cartelle.sciolte(gioco.radice)
        self.assertEqual(len(foto), 3)
        self.assertEqual(gioco.aiuto(), foto[0])
        self.uno(gioco, foto[0])
        self.assertEqual(gioco.scelti, [foto[0]])
        self.assertEqual(gioco.termine(), ("Ctrl + clic", "ne sceglie tante"))
        pygame.key.set_mods(pygame.KMOD_CTRL)                  # Ctrl+clic sulle altre
        for altra in foto[1:]:
            self.uno(gioco, altra)
        pygame.key.set_mods(0)
        self.assertEqual(gioco.scelti, foto)
        gioco.gestisci(premi(self.dove(gioco, foto[1])))      # se ne trascina una: vengono tutte
        gioco.gestisci(muovi(self.cella(gioco, gatti).center))
        self.assertEqual(gioco.trascinate, [foto[1], foto[0], foto[2]])
        self.assertEqual(gioco.termine(), ("Drag & drop", "tutte insieme"))
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(lascia(self.cella(gioco, gatti).center))
        self.assertTrue(all(x.madre is gatti for x in foto))
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))
        self.festa_finita(gioco)                               # il rettangolo sullo spazio bianco
        area = cartelle.contenuto()
        gioco.gestisci(premi((area.right - 20, area.bottom - 20)))
        gioco.gestisci(muovi((area.left + 30, area.top + 30)))
        self.assertEqual(gioco.termine(), ("Rettangolo", "ne sceglie tante"))
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(lascia((area.left + 30, area.top + 30)))
        foto = cartelle.sciolte(gioco.radice)
        self.assertTrue(all(x in gioco.scelti for x in foto))
        gatti, cani, cestino = cartelle.sottocartelle(gioco.radice)
        self.assertTrue(cestino.cestino)
        self.trascina(gioco, self.dove(gioco, foto[0]), self.cella(gioco, gatti).center)
        self.assertEqual(sorted(x.soggetto for x in cartelle.sciolte(gioco.radice)), ["cane", "cane"])
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-sbagliata", cosa="La foto del cane", dove="Cani"))
        resto = cartelle.sciolte(gioco.radice)
        self.trascina(gioco, self.dove(gioco, resto[0]), self.cella(gioco, cani).center)
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))

    def test_la_tastiera(self):
        gioco, voce = self.al_livello(11, seme=6)
        k = gioco.compito
        self.assertTrue(k.tastiera and k.tipo == "copia")
        self.assertTrue(voce.dette[0].endswith(self.frasi.testo("cartelle-guida-scegli-file", cosa=k.originale.chi())))
        gioco.gestisci(ctrl(pygame.K_c, "c"))                  # niente di scelto
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-scegli-prima"))
        self.uno(gioco, k.originale)
        self.assertEqual(gioco.termine(), ("Ctrl + C", "Copia"))
        gioco.gestisci(ctrl(pygame.K_c, "c"))
        self.assertEqual(gioco.appunti, ("copia", [k.originale]))
        self.assertEqual(gioco.termine(), ("Doppio clic", "apre la cartella"))
        self.doppio(gioco, k.obiettivi[0])
        self.assertEqual(gioco.termine(), ("Ctrl + V", "Incolla"))
        gioco.gestisci(ctrl(pygame.K_v, "v"))
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))
        self.festa_finita(gioco)                               # il secondo giro: Ctrl+X
        k = gioco.compito
        self.assertTrue(k.tastiera and k.tipo == "taglia")
        foto = cartelle.sciolte(gioco.radice)[0]
        self.uno(gioco, foto)
        gioco.gestisci(ctrl(pygame.K_c, "c"))                  # si sposta: Ctrl+C non va
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-usa-taglia"))
        gioco.gestisci(ctrl(pygame.K_x, "x"))
        self.doppio(gioco, k.meta)
        gioco.gestisci(ctrl(pygame.K_v, "v"))
        self.assertIs(foto.madre, k.meta)
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))

    def test_la_cartella_nuova(self):
        gioco, voce = self.al_livello(12, seme=7)
        k = gioco.compito
        self.assertEqual((k.tipo, k.nome), ("nuova", "Pesci"))
        self.assertEqual(gioco.aiuto(), "vuoto")
        gioco.gestisci(destro(gioco.rett_bersaglio("vuoto").center))
        self.assertEqual(gioco.menu.voci, [("Incolla", False), (cartelle.NUOVA_CARTELLA, True)])
        gioco.gestisci(premi(gioco.menu.riga(cartelle.NUOVA_CARTELLA).center))
        nuova = gioco.modifica.elemento
        self.assertIn(nuova, gioco.radice.dentro)
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(tasto(pygame.K_ESCAPE))                 # Esc: la cartella non c'è più (e il gioco resta)
        self.assertNotIn(nuova, gioco.radice.dentro)
        self.assertFalse(gioco.fine)
        self.menu(gioco, None, cartelle.NUOVA_CARTELLA)
        self.assertEqual(gioco.termine(), ("Invio", "conferma il nome"))
        self.scrivi_nome(gioco, "gatti")                       # il nome sbagliato: si riscrive
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-nome-diverso", scritto="gatti", nome="Pesci"))
        self.assertIsNotNone(gioco.modifica)
        gioco.disegna(pygame.display.get_surface())
        for _ in range(5):
            gioco.gestisci(tasto(pygame.K_BACKSPACE, "\b"))
        self.scrivi_nome(gioco, "pesci")
        self.assertIsNone(gioco.modifica)
        cartella = gioco.cartella_voluta()
        self.assertEqual((cartella.nome, cartella.accetta), ("Pesci", "pesce"))
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-nome-fatto", nome="Pesci"))
        for foto in cartelle.sciolte(gioco.radice):
            self.trascina(gioco, self.dove(gioco, foto), self.cella(gioco, cartella).center)
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))

    def test_rinomina(self):
        gioco, voce = self.al_livello(13, seme=8)
        k = gioco.compito
        self.assertEqual(k.elemento.nome, cartelle.NUOVA_CARTELLA)
        self.menu(gioco, k.elemento, "Rinomina")
        self.assertEqual(gioco.modifica.testo, cartelle.NUOVA_CARTELLA)
        self.scrivi_nome(gioco, "Cani")                        # la prima lettera sostituisce il nome scelto
        self.assertEqual((k.elemento.nome, k.elemento.accetta), ("Cani", "cane"))
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))
        self.festa_finita(gioco)                               # il file, con F2
        k = gioco.compito
        self.assertEqual(voce.dette[-1], self.frasi.testo("cartelle-rinomina", quale="La foto del pesce",
                                                          vecchio="foto", nome="pesce"))
        self.uno(gioco, k.elemento)
        gioco.gestisci(tasto(pygame.K_F2))
        self.assertIsNotNone(gioco.modifica)
        self.scrivi_nome(gioco, "pesce")
        self.assertEqual(k.elemento.nome, "pesce")
        self.assertTrue(voce.dette[-1].startswith("Bravissima!"))

    def segui_la_guida(self, gioco):
        """Fa quello che dice la guida di Pixellino (il passo di adesso)."""
        passo = gioco.passo()
        if passo is None:
            self.assertGreater(gioco.festa, 0, "niente da fare, ma il giro non è finito")
            self.festa_finita(gioco)
            return
        frase, b = passo.frase.removeprefix("cartelle-guida-"), passo.bersaglio
        punto = gioco.rett_bersaglio(b).center if b is not None else None
        if frase in ("prendi", "trascina", "butta", "trascina-dentro", "trascina-tutte"):
            gioco.gestisci(premi(punto))
            gioco.gestisci(muovi((punto[0] + 40, punto[1] + 40)))
        elif frase.startswith("lascia"):
            gioco.gestisci(muovi(punto))
            gioco.gestisci(lascia(punto))
        elif frase.startswith("apri"):
            gioco.gestisci(premi(punto))
            gioco.gestisci(premi(punto))
        elif frase in ("indietro", "scegli"):
            gioco.gestisci(premi(punto))
        elif frase in ("tasto-destro", "rinomina", "incolla", "nuova"):
            gioco.gestisci(destro(punto))
        elif frase in ("scegli-file", "prima-foto", "ctrl-clic"):
            pygame.key.set_mods(pygame.KMOD_CTRL if frase == "ctrl-clic" else 0)
            gioco.gestisci(premi(punto))
            gioco.gestisci(lascia(punto))
            pygame.key.set_mods(0)
        elif frase in ("ctrl-c", "ctrl-x", "ctrl-v"):
            gioco.gestisci(ctrl(getattr(pygame, f"K_{frase[-1]}"), frase[-1]))
        elif frase == "scrivi":
            self.scrivi_nome(gioco, passo.valori["nome"])
        else:
            self.fail(f"passo sconosciuto: {passo.frase}")
        gioco.aggiorna(1.0)

    def test_seguendo_pixellino_si_arriva_in_fondo(self):
        """Facendo solo quello che dice la guida si finiscono tutti i 13 livelli, senza sbagli."""
        for seme in (1, 2):
            with self.subTest(seme=seme):
                gioco, _voce = scena(cartelle.Cartelle, caso=random.Random(seme))
                for _ in range(1500):
                    if gioco.progressi.livello("cartelle") == 13:
                        break
                    self.segui_la_guida(gioco)
                    self.assertEqual(gioco.sbagli, 0, (gioco.livello, gioco.compito.tipo))
                self.assertEqual(gioco.progressi.livello("cartelle"), 13)
                self.assertEqual(gioco.progressi.stelline("cartelle"), (7, 7))

    def test_in_una_casella_dell_avventura(self):
        """Nell'avventura il gioco parte da un livello forse mai visto: Pixellino ricorda i comandi e guida
        sempre il primo giro; finito il livello la casella è superata, e i progressi del gioco non cambiano."""
        mondo = avventura.leggi_mondi()[0]
        self.assertIn("cartelle", mondo["giochi"])
        self.assertEqual(mondo["giochi"][:8], ["regali", "arcobaleno", "colonnina", "labirinto", "suoni",
                                               "acchiappa", "programma", "lettere"])   # le caselle di prima restano
        self.assertEqual(set(avventura.DISEGNI), set(avventura.CLASSI))
        casella = mondo["giochi"].index("cartelle")
        self.assertEqual([avventura.gioco_della_casella(mondo, casella, stella) for stella in (1, 2, 3)],
                         [("cartelle", 4), ("cartelle", 9), ("cartelle", 12)])
        progressi_vuoti()
        gioco = avventura.CLASSI["cartelle"](comune.Risorse(), VoceFinta(), comune.Frasi(nome="Sofia"), livello=4)
        gioco.in_casella(casella + 1)
        voce = gioco.voce
        self.assertTrue(voce.dette[0].startswith(self.frasi.testo("cartelle-inizio-finestra") + " "
                                                 + self.frasi.testo("cartelle-finestra-ricorda")))
        self.assertNotIn(4 - 1, cartelle.GUIDATI)
        self.assertTrue(gioco.guida_attiva())                  # guidato anche se il livello non ha cose nuove
        gioco.aggiorna(1.0)                                    # finita la spiegazione, il primo passo
        self.assertTrue(voce.dette[-1].startswith("Apri la cartella"))
        gioco.disegna(pygame.display.get_surface())
        self.assertEqual(gioco.frase_cartello()[:6], "Cerco:")
        for _ in range(100):
            if gioco.casella_superata:
                break
            self.segui_la_guida(gioco)
        self.assertTrue(gioco.casella_superata)
        self.assertEqual(progressi.condivisi().livello("cartelle"), 0)

    def test_la_sfida(self):
        gioco, voce = scena(cartelle.Cartelle, caso=random.Random(3), sfida=True)
        self.assertEqual(gioco.livello, cartelle.LIVELLO_SFIDA)
        self.assertTrue(voce.dette[0].startswith(self.frasi.testo("sfida-inizio") + " " + self.frasi.testo("cartelle-sfida")))
        cercata = gioco.cercata
        sbagliato = next(x for x in gioco.radice.tutte() if not x.uguale(cercata))
        for cartella in sbagliato.madre.percorso()[1:]:
            self.doppio(gioco, cartella)
            gioco.aggiorna(0.1)
        self.doppio(gioco, sbagliato)
        self.assertEqual(gioco.sfida.cuori, 2)
        self.assertTrue(voce.dette[-1].endswith(self.frasi.testo("sfida-cuore")))
        self.assertIsNone(gioco.aiuto())                      # nella sfida niente guida
        gioco.gestisci(premi(gioco.segmenti_percorso()[0][1].center))
        for cartella in cercata.madre.percorso()[1:]:
            self.doppio(gioco, cartella)
            gioco.aggiorna(0.1)
        self.doppio(gioco, cercata)
        self.assertEqual((gioco.sfida.punti, gioco.progressi.record("cartelle")), (1, 1))
        gioco.disegna(pygame.display.get_surface())


def scrivi(gioco, testo):
    for carattere in testo:
        gioco.gestisci(tasto(pygame.K_0 + int(carattere), carattere))
    gioco.gestisci(tasto(pygame.K_RETURN))


class Colonnina(unittest.TestCase):
    def setUp(self):
        self.frasi = comune.Frasi(nome="Sofia")

    def al_livello(self, livello, seme=1):
        gioco, voce = scena(colonnina.Colonnina, caso=random.Random(seme))
        gioco.livello = livello
        gioco.giro = 0
        gioco.nuovo_giro()
        return gioco, voce

    def test_i_conti_di_ogni_livello(self):
        for numero in range(13):
            d = colonnina.livello(numero)
            for seme in range(60):
                k = colonnina.nuovo_conto(d, random.Random(seme))
                self.assertTrue(0 < k.risposta < 100, (numero, k))
                if d.tipo in ("aggiungi", "scrivi-aggiungi"):
                    self.assertGreater(k.b, k.a)
                if d.tipo in ("togli", "scrivi-togli"):
                    self.assertLess(k.b, k.a)
                if d.tipo not in ("carica", "problema") and d.cambio is not None:
                    self.assertEqual(colonnina.con_cambio(k.a, k.b), d.cambio, (numero, k))
        self.assertEqual(colonnina.decine_e_unita(38), "3 decine e 8 unità")
        self.assertEqual(colonnina.decine_e_unita(11), "una decina e un'unità")
        self.assertEqual(colonnina.decine_e_unita(40), "4 decine")

    def test_caricare_con_i_tasti(self):
        gioco, voce = self.al_livello(0)
        b = gioco.conto.b
        self.assertEqual(voce.dette[-1], self.frasi.testo("colonnina-carica", numero=str(b)))
        tasti = {t.passo: t.rett.center for t in gioco.tasti()}
        for _ in range(b // 10):
            gioco.gestisci(premi(tasti[10]))
        gioco.disegna(pygame.display.get_surface())
        for _ in range(b % 10):
            gioco.gestisci(premi(tasti[1]))
        self.assertEqual(gioco.carica, b)
        self.assertEqual(gioco.festa, 0)                                  # Pixellino aspetta OK
        gioco.gestisci(premi(gioco.rett_conferma().center))
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo(
            "colonnina-fatto-carica", parti=colonnina.decine_e_unita(b), numero=str(b)))
        gioco.gestisci(premi(tasti[1]))                                  # durante la festa i tasti non vanno
        self.assertEqual(gioco.carica, b)

    def test_aggiungere_con_il_cambio_e_troppo(self):
        gioco, voce = self.al_livello(3)
        k = gioco.conto
        self.assertTrue(colonnina.con_cambio(k.a, k.b))
        unita = next(t.rett.center for t in gioco.tasti() if t.passo == 1)
        while gioco.carica % 10:
            gioco.gestisci(premi(unita))
        self.assertIn(self.frasi.testo("colonnina-cambio"), voce.dette)    # dieci unità fanno una decina
        decina = next(t.rett.center for t in gioco.tasti() if t.passo == 10)
        dette = len(voce.dette)
        while gioco.carica <= k.b:                                         # oltre il numero: nessun avviso
            gioco.gestisci(premi(decina))
        self.assertEqual(len(voce.dette), dette)
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(tasto(pygame.K_RETURN))                             # OK con la tastiera: troppa
        self.assertEqual(voce.dette[-1], self.frasi.testo("colonnina-conferma-troppo", carica=str(gioco.carica),
                                                          numero=str(k.b)))
        meno = next(t.rett.center for t in gioco.tasti() if t.passo == -1)
        while gioco.carica > k.b:                                          # si corregge da lì
            gioco.gestisci(premi(meno))
        gioco.gestisci(tasto(pygame.K_RETURN))
        self.assertTrue(voce.dette[-1].startswith("Bravissima! "))

    def test_novantotto_con_dieci_decine_meno_due(self):
        """L'esempio del genitore: 98 caricando dieci decine e togliendo due unità."""
        gioco, voce = self.al_livello(1)
        gioco.conto = colonnina.Conto("carica", 0, 98)
        gioco.carica = 0
        tasti = {t.passo: t.rett.center for t in gioco.tasti()}
        dette = len(voce.dette)
        for _ in range(10):
            gioco.gestisci(premi(tasti[10]))
        for _ in range(2):
            gioco.gestisci(premi(tasti[-1]))
        self.assertEqual(voce.dette[dette:], [self.frasi.testo("colonnina-rompi")])  # solo il cambio
        gioco.gestisci(premi(gioco.rett_conferma().center))
        self.assertTrue(voce.dette[-1].startswith("Bravissima! "))

    def test_ok_sbagliato_tre_volte_la_soluzione(self):
        gioco, voce = self.al_livello(0)
        k = gioco.conto
        ok = gioco.rett_conferma().center
        gioco.gestisci(premi(ok))                                          # pila vuota: non basta
        self.assertEqual(voce.dette[-1], self.frasi.testo("colonnina-conferma-poco", carica="0", numero=str(k.b)))
        self.assertEqual(gioco.carica, 0)
        gioco.gestisci(premi(ok))
        gioco.gestisci(premi(ok))
        self.assertTrue(voce.dette[-1].startswith(self.frasi.testo("colonnina-soluzione", conto="")[:10]))
        self.assertEqual(gioco.carica, k.b)
        gioco.aggiorna(colonnina.GIRO_FATTO_S + 2)
        self.assertEqual((gioco.giro, gioco.sbagli), (0, 0))              # un conto nuovo, non contato

    def test_togliere(self):
        gioco, voce = self.al_livello(5)
        k = gioco.conto
        gioco.disegna(pygame.display.get_surface())                       # il rosso da togliere
        meno = {t.passo: t.rett.center for t in gioco.tasti()}
        for _ in range((k.a - k.b) // 10):
            gioco.gestisci(premi(meno[-10]))
        for _ in range((k.a - k.b) % 10):
            gioco.gestisci(premi(meno[-1]))
        gioco.gestisci(premi(gioco.rett_conferma().center))
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo(
            "colonnina-fatto-togli", a=str(k.a), n=str(k.a - k.b), b=str(k.b)))

    def test_aiuto_sulla_pila_solo_nei_conti_guidati(self):
        """Tratteggio e bordo rosso: i primi due conti del livello 1, poi solo il primo di ogni livello."""
        def colori(gioco):
            schermo = pygame.display.get_surface()
            gioco.disegna(schermo)
            pila = schermo.subsurface(gioco.rett_pila())
            return {tuple(pila.get_at((x, y)))[:3] for x in range(0, pila.get_width(), 2)
                    for y in range(0, pila.get_height(), 2)}
        for livello, guidati in ((0, 2), (2, 1), (4, 1), (5, 1)):
            for giro in range(3):
                gioco, _ = self.al_livello(livello)
                gioco.giro = giro
                gioco.nuovo_giro()
                self.assertEqual(gioco.guidato, giro < guidati, (livello, giro))
                if gioco.conto.tipo == "togli":
                    self.assertEqual(colonnina.DA_TOGLIERE in colori(gioco), giro < guidati, (livello, giro))
                else:
                    self.assertEqual((150, 200, 170) in colori(gioco), giro < guidati, (livello, giro))
        gioco, _ = self.al_livello(6)                                     # risposta scritta: mai
        self.assertFalse(gioco.guidato)

    def test_scrivere_la_risposta(self):
        gioco, voce = self.al_livello(6)
        k = gioco.conto
        self.assertEqual(voce.dette[-1], self.frasi.testo("colonnina-domanda-aggiungi", a=str(k.a), b=str(k.b)))
        scrivi(gioco, str(k.risposta - 1))                               # troppo poco: la pila lo mostra
        self.assertEqual(gioco.carica, k.b - 1)
        gioco.disegna(pygame.display.get_surface())
        gioco.aggiorna(colonnina.MOSTRA_S + 0.1)
        self.assertEqual(voce.dette[-1], self.frasi.testo("colonnina-poco", risposta=str(k.risposta - 1),
                                                          arrivi=str(k.b - 1)))
        self.assertEqual(gioco.carica, k.a)                               # si riprova
        gioco.gestisci(tasto(pygame.K_5, "5"))
        gioco.gestisci(tasto(pygame.K_BACKSPACE))
        self.assertEqual(gioco.scritta, "")
        scrivi(gioco, str(k.risposta))
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo(
            "colonnina-fatto-aggiungi", a=str(k.a), n=str(k.risposta), b=str(k.b)))

    def test_tre_sbagli_la_soluzione(self):
        gioco, voce = self.al_livello(8)
        k = gioco.conto
        for _ in range(3):
            scrivi(gioco, str(k.risposta + 1))
            gioco.aggiorna(colonnina.MOSTRA_S + 0.1)
        self.assertEqual(voce.dette[-1], self.frasi.testo("colonnina-soluzione", conto=self.frasi.testo(
            "colonnina-fatto-togli", a=str(k.a), n=str(k.risposta), b=str(k.b))))
        self.assertEqual(gioco.carica, k.b)
        gioco.aggiorna(colonnina.GIRO_FATTO_S + 2)
        self.assertEqual((gioco.giro, gioco.sbagli), (0, 0))              # un conto nuovo, non contato
        self.assertIsNot(gioco.conto, k)

    def test_problemi(self):
        gioco, voce = self.al_livello(10)
        k = gioco.conto
        self.assertEqual(voce.dette[-1], k.testo)
        gioco.disegna(pygame.display.get_surface())
        scrivi(gioco, str(k.risposta + 10))
        self.assertTrue(voce.dette[-1].startswith(f"Non è {k.risposta + 10}."))
        scrivi(gioco, str(k.risposta))
        self.assertTrue(voce.dette[-1].endswith(f"fa {k.risposta}!"))

    def test_livello_finito(self):
        gioco, voce = self.al_livello(6)
        for _ in range(colonnina.livello(6).giri):
            scrivi(gioco, str(gioco.conto.risposta))
            gioco.aggiorna(colonnina.GIRO_FATTO_S + 0.1)
        self.assertEqual((gioco.livello, gioco.progressi.livello("colonnina")), (7, 7))

    def test_sfida(self):
        gioco, voce = scena(colonnina.Colonnina, caso=random.Random(3), sfida=True)
        self.assertTrue(voce.dette[0].startswith(self.frasi.testo("sfida-inizio") + " "
                                                 + self.frasi.testo("colonnina-sfida")))
        self.assertTrue(gioco.scritto)
        scrivi(gioco, str(gioco.conto.risposta + 1))
        self.assertEqual(gioco.sfida.cuori, 2)
        self.assertTrue(voce.dette[-1].endswith(self.frasi.testo("sfida-cuore")))
        gioco.aggiorna(colonnina.GIRO_FATTO_S + 1.1)
        scrivi(gioco, str(gioco.conto.risposta))
        self.assertEqual((gioco.sfida.punti, gioco.progressi.record("colonnina")), (1, 1))
        gioco.disegna(pygame.display.get_surface())


class Suoni(unittest.TestCase):
    def setUp(self):
        self.frasi = comune.Frasi(nome="Sofia")

    def al_livello(self, livello, seme=1):
        gioco, voce = scena(suoni.Suoni, caso=random.Random(seme))
        gioco.livello = livello
        gioco.nuovo_livello([])
        return gioco, voce

    def scegli(self, gioco, giusta):
        voluta = gioco.parola.giusta if giusta else gioco.parola.sbagliata
        gioco.gestisci(premi(gioco.rett_scelte()[gioco.scelte.index(voluta)].center))

    def test_le_parole_stanno_nei_riquadri(self):
        """Ogni scelta entra nel suo riquadro e ogni frase nel cartellino, senza rimpicciolire il carattere
        ("formaggio" usciva: genitore, 28 dicembre)."""
        gioco, _voce = self.al_livello(0)
        risorse = gioco.risorse
        larghezza_scelta = gioco.rett_scelte()[0].width - 2 * comune.z(24)
        larghezza_frase = comune.LARGO - comune.z(220) - 2 * comune.z(30)
        for p in {p for numero in range(12) for p in suoni.livello(numero)}:
            for scelta in (p.giusta, p.sbagliata):
                testo = scelta.upper() if p.prima or p.dopo else scelta
                self.assertEqual(comune.dimensione_che_entra(risorse, testo, 64, larghezza_scelta), 64, testo)
            inizio = p.frase.index(p.parola)
            for buco in (p.prima + "__" * max(2, len(p.giusta)) + p.dopo, "_" * max(len(p.parola), 5)):
                frase = p.frase[:inizio] + buco + p.frase[inizio + len(p.parola):]
                self.assertEqual(comune.dimensione_che_entra(risorse, frase, 44, larghezza_frase), 44, frase)
        # una parola troppo lunga si rimpicciolisce (ma non oltre poco più di metà)
        lunga = "precipitevolissimevolmente"
        self.assertLess(comune.dimensione_che_entra(risorse, lunga, 64, larghezza_scelta), 64)
        self.assertGreaterEqual(comune.dimensione_che_entra(risorse, lunga, 64, 10), 64 * 3 // 5 - 1)
        gioco.scelte = ["formaggio", "formagio"]
        gioco.disegna(pygame.display.get_surface())

    def test_le_parole(self):
        for numero in range(12):
            parole = suoni.livello(numero)
            self.assertGreaterEqual(len({p.parola for p in parole}), suoni.GIUSTE_PER_LIVELLO, numero)
            for p in parole:
                self.assertIn(p.parola, p.frase)
                self.assertNotEqual(p.giusta, p.sbagliata)
                self.assertTrue(self.frasi.testo(f"suoni-regola-{p.regola}"), p.regola)
        self.assertTrue(all(p.parola.islower() for p in suoni.DETTATO))
        self.assertNotIn("Daniele", {p.parola for p in suoni.DETTATO})

    def test_giusta_e_sbagliata(self):
        gioco, voce = self.al_livello(2)
        parola = gioco.parola
        self.assertEqual(voce.dette[-1], parola.frase)
        gioco.disegna(pygame.display.get_surface())
        self.scegli(gioco, giusta=False)
        self.assertEqual(gioco.stato, "sbagliato")
        self.assertEqual(voce.dette[-1], self.frasi.testo("suoni-regola-gn", parola=parola.parola))
        self.assertIn(parola, gioco.mazzo[:3])                         # la parola torna presto
        gioco.disegna(pygame.display.get_surface())
        gioco.aggiorna(suoni.SBAGLIATO_S + 0.1)
        self.assertEqual(gioco.giuste, 0)
        self.scegli(gioco, giusta=True)
        self.assertEqual(voce.dette[-1], "Bravissima! " + self.frasi.testo("suoni-giusto", parola=gioco.parola.parola))
        self.assertEqual(gioco.giuste, 1)
        gioco.gestisci(tasto(pygame.K_SPACE, " "))                     # durante la festa niente
        gioco.aggiorna(suoni.GIUSTO_S + 0.1)
        gioco.gestisci(tasto(pygame.K_SPACE, " "))                     # lo spazio rilegge la frase
        self.assertEqual(voce.dette[-1], gioco.parola.frase)

    def test_livello_finito(self):
        gioco, voce = self.al_livello(0)
        for _ in range(suoni.GIUSTE_PER_LIVELLO):
            self.scegli(gioco, giusta=True)
            gioco.aggiorna(suoni.GIUSTO_S + 0.1)
        self.assertEqual((gioco.livello, gioco.progressi.livello("suoni")), (1, 1))
        self.assertEqual(voce.dette[-1], self.frasi.testo("suoni-livello-nuovo") + " " + gioco.parola.frase)

    def test_sfida_dettato(self):
        gioco, voce = scena(suoni.Suoni, caso=random.Random(3), sfida=True)
        self.assertEqual(voce.dette[0], " ".join((self.frasi.testo("sfida-inizio"), self.frasi.testo("suoni-sfida"),
                                                  gioco.parola.frase)))
        for lettera in gioco.parola.parola:
            gioco.gestisci(tasto(pygame.K_a, lettera))
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(tasto(pygame.K_RETURN))
        self.assertEqual(gioco.sfida.punti, 1)
        gioco.aggiorna(suoni.GIUSTO_S + 0.1)
        for lettera in gioco.parola.sbagliata + "x":
            gioco.gestisci(tasto(pygame.K_a, lettera))
        gioco.gestisci(premi(gioco.rett_ok().center))
        self.assertEqual(gioco.sfida.cuori, 2)
        self.assertTrue(voce.dette[-1].endswith(self.frasi.testo("sfida-cuore")))
        self.assertEqual(gioco.progressi.record("suoni"), 1)


class Programma(unittest.TestCase):
    VERSO = {(1, 0): "destra", (-1, 0): "sinistra", (0, 1): "giu", (0, -1): "su"}
    TASTO = {"destra": pygame.K_RIGHT, "sinistra": pygame.K_LEFT, "su": pygame.K_UP, "giu": pygame.K_DOWN}

    def setUp(self):
        self.frasi = comune.Frasi(nome="Sofia")

    def al_livello(self, livello, seme=1):
        gioco, voce = scena(programma.Programma, caso=random.Random(seme))
        gioco.livello = livello
        gioco.nuovo_prato()
        return gioco, voce

    def passi(self, strada):
        return [self.VERSO[(b[0] - a[0], b[1] - a[1])] for a, b in zip(strada, strada[1:])]

    def esegui(self, gioco):
        gioco.gestisci(tasto(pygame.K_RETURN))
        for _ in range(200):
            if gioco.stato != "cammina":
                break
            gioco.aggiorna(programma.PASSO_S)
        return gioco.stato

    def test_ogni_prato_ha_la_sua_strada(self):
        for numero in range(16):
            d = programma.livello(numero)
            for seme in range(25):
                prato = programma.genera(d, random.Random(seme))
                self.assertEqual((prato.strada[0], prato.strada[-1]), (prato.partenza, prato.arrivo))
                self.assertFalse(set(prato.strada) & set(prato.ostacoli))
                self.assertTrue(prato.stelline <= set(prato.strada))
                self.assertEqual((len(prato.ostacoli) >= d.ostacoli, len(prato.stelline)), (True, d.stelline))
                frecce, _ = programma.strada_piu_corta(prato)
                if d.ripeti:                                             # senza Ripeti non basta
                    self.assertGreater(frecce, d.caselle, (numero, seme))
                else:
                    self.assertLessEqual(frecce, programma.caselle_che_servono(d, prato))

    def test_un_programma_giusto(self):
        gioco, voce = scena(programma.Programma, caso=random.Random(2))
        self.assertEqual(voce.dette[0], self.frasi.testo("programma-inizio"))
        for direzione in self.passi(gioco.prato.strada):
            gioco.gestisci(tasto(self.TASTO[direzione]))
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(tasto(pygame.K_RETURN))
        gioco.aggiorna(programma.PASSO_S / 2)
        gioco.disegna(pygame.display.get_surface())                      # a metà di un passo
        self.assertEqual(self.esegui(gioco), "festa")
        self.assertTrue(voce.dette[-1].startswith("Bravissima! " + self.frasi.testo("programma-arrivato")))
        self.assertEqual(gioco.progressi.livello("programma"), 1)
        gioco.aggiorna(programma.FESTA_S + 0.1)
        self.assertEqual((gioco.livello, gioco.programma), (1, []))

    def test_errori_e_aiuto(self):
        gioco, voce = self.al_livello(3)
        gioco.prato = programma.Prato((0, 0), (3, 0), {(1, 0): "albero"}, frozenset(), [(0, 0), (0, 1), (1, 1),
                                                                                       (2, 1), (3, 1), (3, 0)])
        gioco.torna_all_inizio()
        gioco.gestisci(tasto(pygame.K_RIGHT))
        self.assertEqual(self.esegui(gioco), "fermo")
        self.assertEqual(voce.dette[-1], self.frasi.testo("programma-ostacolo"))
        gioco.aggiorna(programma.FERMO_S + 0.1)
        self.assertEqual((gioco.stato, gioco.casella, len(gioco.programma)), ("scrivi", (0, 0), 1))   # resta
        gioco.gestisci(tasto(pygame.K_BACKSPACE))
        gioco.gestisci(tasto(pygame.K_UP))
        self.assertEqual(self.esegui(gioco), "fermo")
        self.assertEqual(voce.dette[-1], self.frasi.testo("programma-fuori"))
        gioco.aggiorna(programma.FERMO_S + 0.1)
        gioco.gestisci(premi(gioco.rett_caselle()[0].center))           # un clic sulla casella la toglie
        self.assertEqual(gioco.programma, [])
        gioco.gestisci(premi(gioco.rett_vai().center))
        self.assertEqual(voce.dette[-1], self.frasi.testo("programma-vuoto"))
        gioco.gestisci(premi(gioco.rett_frecce()["giu"].center))
        self.assertEqual(self.esegui(gioco), "fermo")
        self.assertEqual(voce.dette[-1], self.frasi.testo("programma-finito") + " " + self.frasi.testo("programma-aiuto"))
        self.assertGreater(gioco.aiuto, 0)
        gioco.disegna(pygame.display.get_surface())

    def test_le_stelline(self):
        gioco, voce = self.al_livello(6)
        gioco.prato = programma.Prato((0, 0), (2, 0), {}, frozenset({(1, 1)}), [(0, 0), (0, 1), (1, 1), (2, 1), (2, 0)])
        gioco.torna_all_inizio()
        for direzione in ("destra", "destra"):
            gioco.aggiungi(direzione)
        self.assertEqual(self.esegui(gioco), "fermo")
        self.assertEqual(voce.dette[-1], self.frasi.testo("programma-stelline-mancano"))
        gioco.aggiorna(programma.FERMO_S + 0.1)
        gioco.programma = []
        for direzione in ("giu", "destra", "destra", "su"):
            gioco.aggiungi(direzione)
        self.assertEqual(self.esegui(gioco), "festa")

    def test_i_numeri(self):
        gioco, voce = self.al_livello(9)
        self.assertEqual(gioco.caselle, 4)
        for direzione in ("destra", "destra", "destra"):
            gioco.aggiungi(direzione)
        self.assertEqual(gioco.programma, [["destra", 3]])               # tre volte la stessa: ×3
        gioco.disegna(pygame.display.get_surface())
        gioco.togli_ultima()
        self.assertEqual(gioco.programma, [["destra", 2]])
        for direzione in ("su", "destra", "giu", "sinistra"):
            gioco.aggiungi(direzione)
        self.assertEqual(len(gioco.programma), 4)
        self.assertEqual(voce.dette[-1], self.frasi.testo("programma-pieno-numeri"))
        # con i numeri si fa la strada giusta in poche caselle
        gioco.programma = []
        for direzione in self.passi(gioco.prato.strada):
            gioco.aggiungi(direzione)
        self.assertLessEqual(len(gioco.programma), gioco.caselle)
        self.assertEqual(self.esegui(gioco), "festa")

    def test_ripeti(self):
        gioco, voce = self.al_livello(12)
        d = programma.livello(12)
        passi = self.passi(gioco.prato.strada)
        for direzione in passi[: len(passi) // d.ripeti]:                # il disegno della strada, una volta
            gioco.aggiungi(direzione)
        self.assertEqual(len(gioco.programma), d.caselle)
        for _ in range(d.ripeti - 1):
            gioco.gestisci(premi(gioco.rett_ripeti_piu().center))
        gioco.gestisci(premi(gioco.rett_ripeti_piu().center))
        gioco.gestisci(premi(gioco.rett_ripeti_meno().center))
        self.assertEqual(gioco.ripeti, d.ripeti)
        gioco.disegna(pygame.display.get_surface())
        self.assertEqual(self.esegui(gioco), "festa")

    def test_sfida(self):
        gioco, voce = scena(programma.Programma, caso=random.Random(4), sfida=True)
        self.assertEqual(voce.dette[0], self.frasi.testo("sfida-inizio") + " " + self.frasi.testo("programma-sfida"))
        gioco.aggiungi("sinistra")
        gioco.programma[0][1] = 5
        self.assertEqual(self.esegui(gioco), "fermo")
        self.assertEqual(gioco.sfida.cuori, 2)
        self.assertEqual(gioco.aiuto, 0)
        gioco.aggiorna(programma.FERMO_S + 0.1)
        d = gioco.d
        passi = self.passi(gioco.prato.strada)
        gioco.programma = []
        for direzione in passi[: len(passi) // max(1, d.ripeti)]:
            gioco.aggiungi(direzione)
        gioco.ripeti = max(1, d.ripeti)
        self.assertEqual(self.esegui(gioco), "festa")
        self.assertEqual((gioco.sfida.punti, gioco.progressi.record("programma")), (1, 1))


def clic(posizione):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(int(posizione[0]), int(posizione[1])))


class Progressi(unittest.TestCase):
    def setUp(self):
        self.p = progressi_vuoti()

    def test_tappe_una_volta_sola(self):
        p = self.p
        self.assertEqual((p.livello("acchiappa"), p.da_dove_ripartire("acchiappa")), (0, 1))
        self.assertEqual(p.livello_completato("acchiappa", 2), [])
        nuove = p.livello_completato("acchiappa", 3)
        self.assertEqual([t.id for t in nuove], ["livello-3"])
        self.assertEqual(p.livello_completato("acchiappa", 3), [])           # la seconda volta niente
        self.assertEqual(p.stelline("acchiappa"), (1, 5))
        self.assertEqual(p.da_dove_ripartire("acchiappa"), 4)
        # partendo più avanti, le tappe saltate arrivano tutte insieme
        self.assertEqual([t.id for t in p.livello_completato("arcobaleno", 6)], ["livello-2", "livello-5", "livello-6"])
        self.assertEqual(p.talenti()["computer"], 4)
        self.assertEqual(p.totale(), 4)
        self.assertFalse(p.completato("acchiappa"))
        p.livello_completato("acchiappa", 15)
        self.assertTrue(p.completato("acchiappa"))
        # non si torna indietro: un livello più basso non cambia da dove ripartire
        p.livello_completato("acchiappa", 4)
        self.assertEqual(p.da_dove_ripartire("acchiappa"), 16)

    def test_sfida_record_e_stelle_d_oro(self):
        p = self.p
        self.assertEqual((p.oro("acchiappa"), p.record("acchiappa")), ((0, 3), 0))
        self.assertEqual(p.punti_sfida("acchiappa", 9), [])
        self.assertEqual(p.record("acchiappa"), 9)
        self.assertEqual([t.id for t in p.punti_sfida("acchiappa", 26)], ["oro-10", "oro-25"])
        self.assertEqual(p.punti_sfida("acchiappa", 12), [])                    # il record resta il più alto
        self.assertEqual(p.record("acchiappa"), 26)
        self.assertFalse(p.medaglia_oro("acchiappa"))
        p.punti_sfida("acchiappa", 50)
        self.assertTrue(p.medaglia_oro("acchiappa"))
        self.assertEqual(p.talenti()["computer"], 3)                           # le stelle d'oro contano
        riletti = progressi.Progressi()
        self.assertEqual((riletti.oro("acchiappa"), riletti.record("acchiappa")), ((3, 3), 50))

    def test_salvati_e_riletti(self):
        self.p.livello_completato("labirinto", 6)
        self.p.segna("esplora", "regione:Piemonte", "regione:Sardegna", "tappa-che-non-esiste")
        riletti = progressi.Progressi()
        self.assertEqual(riletti.stelline("labirinto"), (2, 6))
        self.assertEqual([t.id for t in riletti.raggiunte("esplora")], ["regione:Piemonte", "regione:Sardegna"])
        self.assertEqual(riletti.talenti()["mondo"], 2)
        self.assertEqual(progressi.talento_di("esplora"), "Occhi curiosi")

    def test_file_rovinato(self):
        progressi.FILE.write_text("{non è json", encoding="utf-8")
        p = progressi.Progressi()
        self.assertEqual(p.totale(), 0)
        self.assertTrue(progressi.FILE.with_suffix(".rovinato").exists())
        p.livello_completato("lettere", 3)                                      # e si riparte normalmente
        self.assertEqual(progressi.Progressi().stelline("lettere"), (1, 6))
        progressi.FILE.with_suffix(".rovinato").unlink()

    def test_i_giochi_ripartono_da_dove_era_arrivata(self):
        self.p.livello_completato("acchiappa", 3)
        self.p.livello_completato("lettere", 9)
        self.p.livello_completato("labirinto", 2)
        self.p.livello_completato("arcobaleno", 4)
        self.assertEqual(scena(acchiappa.Acchiappa, tieni_progressi=True)[0].livello, 3)     # il livello 4
        self.assertEqual(scena(lettere.Lettere, tieni_progressi=True)[0].livello, 9)          # il livello 10
        self.assertEqual(scena(labirinto.Labirinto, tieni_progressi=True)[0].livello, 2)
        gioco = scena(arcobaleno.Arcobaleno, tieni_progressi=True,
                      impostazioni=Path(CARTELLA_PROVE.name) / "arcobaleno.json")[0]
        self.assertEqual((gioco.livello, gioco.amica), (4, True))           # il livello 5, con l'amica

    def test_stellina_in_acchiappa(self):
        gioco, voce = scena(acchiappa.Acchiappa, caso=random.Random(1))
        for _ in range(acchiappa.PRESE_PER_LIVELLO * 2):
            gioco.presa()
        self.assertEqual(gioco.premio.coda, [])
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("acchiappa-livello"))
        for _ in range(acchiappa.PRESE_PER_LIVELLO):                         # il livello 3 completato
            gioco.presa()
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("acchiappa-veloce") + " "
                         + gioco.frasi.testo("stellina-nuova", talento="Mani svelte"))
        self.assertEqual(gioco.premio.coda, [("Una stellina per Mani svelte!", "Pixellino più piccolo", "stellina")])
        gioco.premio.disegna(pygame.display.get_surface(), gioco.risorse)
        gioco.premio.aggiorna(comune.Premio.DURATA_S + 0.1)
        self.assertEqual(gioco.premio.coda, [])
        self.assertEqual(gioco.progressi.stelline("acchiappa"), (1, 5))

    def test_stelline_in_lettere_e_labirinto(self):
        gioco, voce = scena(lettere.Lettere, caso=random.Random(2))
        for _ in range(lettere.GIUSTE_PER_LIVELLO * 3):                     # fino al livello 3 completato
            gioco.festa = 0
            gioco.tasto(gioco.lettera)
            detta = voce.dette[-1]
            gioco.nuova()
        self.assertEqual(detta, gioco.frasi.testo("lettere-livello") + " "
                         + gioco.frasi.testo("stellina-nuova", talento="Mani svelte"))
        self.assertEqual(gioco.progressi.stelline("lettere"), (1, 6))
        gioco, voce = scena(labirinto.Labirinto, caso=random.Random(2))
        gioco.livello = 2                                                    # il livello 3
        gioco.nuovo()
        # arriva alla casetta da una casella accanto
        vicina = next(iter(gioco.passaggi[gioco.casetta]))
        gioco.casella = vicina
        self.assertTrue(gioco.muovi((gioco.casetta[0] - vicina[0], gioco.casetta[1] - vicina[1])))
        self.assertEqual(voce.dette[-1], gioco.frasi.testo("labirinto-fine") + " "
                         + gioco.frasi.testo("stellina-nuova", talento="Mani svelte"))
        self.assertEqual(gioco.progressi.stelline("labirinto"), (1, 6))

    def test_menu_con_le_stelline(self):
        menu, _voce = scena(gioca.Menu)
        menu.progressi.livello_completato("arcobaleno", 5)
        menu.disegna(pygame.display.get_surface())
        self.assertEqual(menu.progressi.stelline("arcobaleno"), (2, 8))


class Avventura(unittest.TestCase):
    """La modalità avventura, passo A del piano (progetto-avventura.md)."""

    def setUp(self):
        self.frasi = comune.Frasi(nome="Sofia")
        self.mondo = avventura.leggi_mondi()[0]

    def test_i_giochi_e_i_livelli_delle_caselle(self):
        caselle = [avventura.gioco_della_casella(self.mondo, i) for i in range(len(self.mondo["caselle"]))]
        livelli = [livello for _gioco, livello in caselle]
        self.assertEqual(livelli, [1, 1, 1, 2, 2, 3, 3, 3, 4, 4, 5, 5])   # la prima stella: dal 1 al 5
        self.assertEqual(livelli, sorted(livelli))                       # la difficoltà cresce
        giochi = [gioco for gioco, _livello in caselle]
        self.assertEqual(giochi[:len(self.mondo["giochi"])], self.mondo["giochi"])   # si alternano, in ordine
        self.assertTrue(set(giochi) <= set(avventura.CLASSI))
        self.assertNotIn("esplora", avventura.CLASSI)

    def test_i_livelli_di_ogni_stella(self):
        """Seconda stella 5-10, terza 10-15; un gioco con meno livelli si ferma al suo ultimo (genitore, 28 dic.)."""
        quante = len(self.mondo["caselle"])
        for stella, (primo, ultimo) in ((1, (1, 5)), (2, (5, 10)), (3, (10, 15))):
            for gioco in self.mondo["giochi"]:
                mondo = dict(self.mondo, giochi=[gioco])                 # tutte le caselle con questo gioco
                livelli = [avventura.gioco_della_casella(mondo, i, stella)[1] for i in range(quante)]
                fine = min(ultimo, progressi.ultimo_livello(gioco))
                self.assertEqual((livelli[0], livelli[-1]), (primo, fine), (stella, gioco))
                self.assertEqual(livelli, sorted(livelli))
                self.assertEqual(set(livelli), set(range(primo, fine + 1)), (stella, gioco))   # nessuno saltato
        self.assertEqual({g: progressi.ultimo_livello(g) for g in ("colonnina", "suoni", "regali")},
                         {"colonnina": 12, "suoni": 12, "regali": 15})
        mondo = dict(self.mondo, giochi=["regali"])
        self.assertEqual([avventura.gioco_della_casella(mondo, i, 2)[1] for i in range(quante)],
                         [5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10])

    def test_le_stelle_nei_progressi(self):
        p = progressi_vuoti()
        self.assertEqual((p.stelle(), p.stella(), p.avventura_iniziata()), (0, 1, False))
        self.assertTrue(p.stella_conquistata())                          # finita la prima volta: la prima stella
        self.assertFalse(p.stella_conquistata())                         # la stessa, rifinita: niente di nuovo
        p.gioca_stella(3)                                                # la terza è ancora chiusa: la seconda
        self.assertEqual((p.stelle(), p.stella(), p.punto_avventura()), (1, 2, (1, 0)))
        p.gioca_stella(1)                                                # rigiocare la prima
        self.assertFalse(p.stella_conquistata())
        self.assertEqual(progressi.Progressi(progressi.FILE).stelle(), 1)   # salvate
        p.ricomincia_avventura()                                         # il genitore cancella: anche le stelle
        self.assertEqual((p.stelle(), p.stella()), (0, 1))
        # progressi di prima delle stelle, con l'avventura già finita: la prima stella è sua
        progressi.FILE.write_text(json.dumps({"versione": 1, "giochi": {}, "avventura": {
            "mondo": 1, "caselle": 12, "torri": 0, "guardiani": [1]}}), encoding="utf-8")
        vecchi = progressi.Progressi(progressi.FILE)
        self.assertEqual((vecchi.stelle(), vecchi.stella()), (1, 1))

    def test_la_vista_segue_pixellino_grande_come_negli_altri_giochi(self):
        """Il genitore, 28 dicembre: Pixellino resta sempre lo stesso, è la mappa che si adatta a lui."""
        gioco, _voce = scena(avventura.Avventura)
        larga, alta = gioco.risorse.griglia("pixellino-normale")
        self.assertEqual(gioco.rett_pixellino().size, (larga * comune.pixel(3), alta * comune.pixel(3)))
        schermo = pygame.Rect(0, 0, comune.LARGO, comune.ALTO)
        titolo = pygame.Rect(0, 0, comune.z(540), comune.z(130))         # casetta e titolo in alto a sinistra
        orologio = pygame.Rect(comune.LARGO - comune.z(comune.ANGOLO_OROLOGIO), 0, comune.z(comune.ANGOLO_OROLOGIO),
                               comune.z(comune.ANGOLO_OROLOGIO))
        w, h = gioco.misura_mappa()
        quante = len(self.mondo["caselle"])
        for i in range(quante):                                          # caselle sulla mappa, una dopo l'altra
            x, y = gioco.posto_casella(i)
            self.assertTrue(0 <= x < w and 0 <= y < h, i)
            if i:
                self.assertGreater(gioco.sulla_curva[i], gioco.sulla_curva[i - 1])
                self.assertGreater(math.dist(gioco.posto_casella(i), gioco.posto_casella(i - 1)),
                                   2 * avventura.CASELLA[0] + 4, i)      # i dischi non si toccano
        for fatte in range(quante):                                      # su ogni casella: lei e Pixellino in vista
            gioco.fatte = fatte
            gioco.pixellino = gioco.posto_di_pixellino()
            gioco.vista = gioco.vista_che_insegue()
            r = gioco.rett_casella(fatte)
            for cosa in (r, gioco.rett_pixellino()):
                self.assertTrue(schermo.contains(cosa), fatte)
                self.assertFalse(cosa.colliderect(titolo) or cosa.colliderect(orologio), fatte)
            gioco.disegna(pygame.display.get_surface())

    def test_una_casella_dall_inizio_alla_fine(self):
        mappa, voce = scena(avventura.Avventura)
        self.assertIn("Il regno incantato", voce.dette[0])
        self.assertEqual(mappa.fatte, 0)
        mappa.gestisci(premi(mappa.centro_casella(0)))
        nuova = mappa.prossima()
        regali_ = avventura.CLASSI[self.mondo["giochi"][0]]
        self.assertIsInstance(nuova, regali_)
        self.assertEqual((nuova.casella_avventura, nuova.livello), (1, 0))   # la prima stella: livello 1
        self.assertFalse(nuova.si_sceglie_il_livello())                  # la targhetta dice "Casella 1"
        nuova.disegna(pygame.display.get_surface())
        nuova.progressi.livello_completato(nuova.GIOCO, 1)               # il gioco finisce il livello...
        self.assertTrue(nuova.casella_superata)
        self.assertEqual(progressi.condivisi().livello(nuova.GIOCO), 0)  # ...ma "Scegli il gioco" non cambia
        nuova.aggiorna_casella(comune.USCITA_CASELLA_S + 0.1)
        self.assertTrue(nuova.fine)
        mappa.bentornata(nuova)
        self.assertEqual((mappa.fatte, progressi.condivisi().punto_avventura()), (1, (1, 1)))
        self.assertEqual(voce.dette[-1], self.frasi.testo("avventura-avanti"))   # prima solo "andiamo avanti"
        self.assertEqual(mappa.strada[-1], mappa.posto_casella(1))
        pose = set()
        for _ in range(400):                                             # Pixellino cammina alla casella 2
            if not mappa.strada:
                break
            mappa.aggiorna(0.05)
            pose.add(mappa.direzione)
            mappa.disegna(pygame.display.get_surface())
        self.assertEqual(mappa.pixellino, mappa.posto_casella(1))
        self.assertIn("destra", pose)                                    # verso destra, di profilo
        self.assertEqual(voce.dette[-1], mappa.frase_della_casella())    # la casella, solo una volta arrivato
        for _ in range(40):                                              # e la vista lo raggiunge
            mappa.aggiorna(0.05)
        self.assertLess(math.dist(mappa.vista, mappa.vista_che_insegue()), 1)
        self.assertTrue(pygame.Rect(0, 0, comune.LARGO, comune.ALTO).contains(mappa.rett_casella(1)))
        mappa.bentornata(nuova)                                          # la stessa casella non conta due volte
        self.assertEqual(mappa.fatte, 1)
        # un gioco lasciato a metà (la casetta) non fa andare avanti
        mappa.gestisci(tasto(pygame.K_RETURN))
        a_meta = mappa.prossima()
        a_meta.fine = True
        mappa.bentornata(a_meta)
        self.assertEqual(mappa.fatte, 1)

    def test_a_casella_superata_il_livello_dopo_non_comincia(self):
        """Il genitore, 28 dicembre: la casella finiva mentre cominciava il livello dopo, interrotto."""
        progressi_vuoti()
        voce = VoceFinta()
        risorse = comune.Risorse()
        mappa = avventura.Avventura(risorse, voce, self.frasi)
        nav = gioca.Navigazione(mappa, risorse, voce, self.frasi)
        nav.evento(premi(mappa.centro_casella(0)))
        nav.avanti(0.01)
        gioco = nav.scena
        self.assertIsInstance(gioco, regali.Regali)
        livello = gioco.livello
        for _ in range(int(60 / 0.1)):                                   # i giri del livello, uno dopo l'altro
            if gioco.casella_superata:
                break
            chiusi = [p for p in gioco.pacchi if not p.aperto]
            if gioco.festa <= 0 and chiusi:                               # si apre il pacco con quel che si cerca
                manca = [n for n in gioco.cercati if n not in gioco.trovati]
                pacco = next((p for p in chiusi if p.contenuto in manca), chiusi[0])
                nav.evento(premi(pacco.rett.center)); nav.evento(premi(pacco.rett.center))
            nav.avanti(0.1)
        self.assertTrue(gioco.casella_superata)
        self.assertEqual(voce.dette[-1], self.frasi.testo("casella-superata"))
        dette = len(voce.dette)
        nav.avanti(0.5)
        self.assertEqual((gioco.livello, len(voce.dette)), (livello, dette))   # fermo e zitto
        for _ in range(10):
            nav.avanti(0.3)
        self.assertIs(nav.scena, mappa)                                  # e si torna alla mappa
        self.assertEqual(mappa.fatte, 1)

    def test_si_riparte_da_dove_era_arrivata_e_il_castello(self):
        p = progressi_vuoti()
        for k in range(3):
            self.assertTrue(p.casella_superata(1, k))
        self.assertFalse(p.casella_superata(1, 1))                       # già fatta
        self.assertEqual(progressi.Progressi().punto_avventura(), (1, 3))   # salvato
        mappa, _voce = scena(avventura.Avventura, tieni_progressi=True)
        self.assertEqual(mappa.fatte, 3)
        p.avventura["caselle"] = len(self.mondo["caselle"])
        mappa, voce = scena(avventura.Avventura, tieni_progressi=True)
        self.assertTrue(mappa.finito())
        self.assertEqual(mappa.pixellino, tuple(map(float, self.mondo["castello"])))   # al portone del castello
        self.assertEqual(mappa.strada_fino(len(self.mondo["caselle"]))[-1], mappa.pixellino)
        self.assertIn(self.frasi.testo("avventura-castello", drago="Sbuffo"), voce.dette[0])
        mappa.apri()
        self.assertIsInstance(mappa.prossima(), guardiano.Guardiano)     # al castello: il guardiano
        mappa.disegna(pygame.display.get_surface())

    def test_la_navigazione(self):
        progressi_vuoti()
        voce = VoceFinta()
        risorse = comune.Risorse()
        inizio = gioca.Inizio(risorse, voce, self.frasi)
        nav = gioca.Navigazione(inizio, risorse, voce, self.frasi)
        inizio.disegna(pygame.display.get_surface())
        nav.evento(premi(inizio.riquadri[0].center))                     # Avventura
        self.assertTrue(nav.avanti(0.01))
        self.assertIsInstance(nav.scena, avventura.Avventura)
        nav.evento(premi(nav.scena.centro_casella(0)))                   # la casella 1
        nav.avanti(0.01)
        self.assertEqual(nav.scena.casella_avventura, 1)
        nav.scena.progressi.livello_completato(nav.scena.GIOCO, 1)
        nav.evento(premi(nav.scena.casa.rett().center))                  # durante la festa i clic non vanno
        self.assertFalse(nav.scena.fine)
        for _ in range(10):
            nav.avanti(0.5)
        self.assertIsInstance(nav.scena, avventura.Avventura)            # tornati alla mappa, una casella avanti
        self.assertEqual(nav.scena.fatte, 1)
        nav.evento(premi(nav.scena.casa.rett().center))                  # la casetta: all'inizio
        nav.avanti(0.01)
        self.assertIs(nav.scena, inizio)
        nav.evento(premi(inizio.riquadri[1].center))                     # Scegli il gioco: il menu
        nav.avanti(0.01)
        self.assertIsInstance(nav.scena, gioca.Menu)
        nav.scena.da_aprire = 0
        nav.avanti(0.01)
        self.assertIsInstance(nav.scena, gioca.GIOCHI[0][3])
        nav.scena.fine = True
        nav.avanti(0.01)
        self.assertIsInstance(nav.scena, gioca.Menu)                     # dal gioco si torna al menu
        nav.scena.fine = True
        nav.avanti(0.01)
        self.assertIs(nav.scena, inizio)
        inizio.fine = True
        self.assertFalse(nav.avanti(0.01))                               # dall'inizio si esce


class DifficoltaCheScende(unittest.TestCase):
    """Dopo un po' di fatica il gioco torna al livello prima, senza dirlo come un voto (28 dicembre)."""

    def setUp(self):
        self.frasi = comune.Frasi(nome="Sofia")
        self.piu_facile = self.frasi.testo("piu-facile")

    def test_il_conto_della_fatica(self):
        fatica = comune.Fatica(2)
        self.assertFalse(fatica.prova(True))
        self.assertFalse(fatica.prova(False))                           # una prova facile azzera
        self.assertFalse(fatica.prova(True))
        self.assertTrue(fatica.prova(True))
        self.assertEqual(fatica.di_fila, 0)

    def test_regali(self):
        gioco, voce = scena(regali.Regali, caso=random.Random(5), livello=5)
        # due giri con l'aiuto completano il livello 5 (si sale lo stesso); il terzo, faticoso anche lui,
        # riporta al livello appena finito
        for _ in range(3):
            cercato = gioco.cercati[0]
            sbagliati = [p for p in gioco.pacchi if p.contenuto != cercato][:3]
            for pacco in sbagliati:
                gioco.gestisci(premi(pacco.rett.center)); gioco.gestisci(premi(pacco.rett.center))
            giusto = next(p for p in gioco.pacchi if p.contenuto == cercato)
            gioco.gestisci(premi(giusto.rett.center)); gioco.gestisci(premi(giusto.rett.center))
            gioco.aggiorna(regali.GIRO_FATTO_S + 0.1)
        self.assertEqual(gioco.livello, 4)                               # di nuovo al livello 5 (contato da 1)
        self.assertIn(self.piu_facile, voce.dette[-1])
        self.assertEqual(gioco.progressi.livello("regali"), 5)          # il livello 5 resta finito

    def test_colonnina(self):
        gioco, voce = scena(colonnina.Colonnina, caso=random.Random(1), livello=2)
        for _ in range(2):                                               # due conti con la soluzione
            for _ in range(colonnina.SBAGLI_PER_SOLUZIONE):
                gioco.gestisci(premi(gioco.rett_conferma().center))
            gioco.aggiorna(colonnina.GIRO_FATTO_S + 2)
        self.assertEqual(gioco.livello, 0)
        self.assertIn(self.piu_facile, voce.dette[-1])
        for _ in range(2):                                               # dal primo livello non si scende
            for _ in range(colonnina.SBAGLI_PER_SOLUZIONE):
                gioco.gestisci(premi(gioco.rett_conferma().center))
            gioco.aggiorna(colonnina.GIRO_FATTO_S + 2)
        self.assertEqual(gioco.livello, 0)

    def test_suoni(self):
        gioco, voce = scena(suoni.Suoni, caso=random.Random(1), livello=4)
        for _ in range(3):                                               # tre parole sbagliate di fila
            sbagliata = gioco.parola.sbagliata
            gioco.gestisci(premi(gioco.rett_scelte()[gioco.scelte.index(sbagliata)].center))
            gioco.aggiorna(suoni.SBAGLIATO_S + 0.1)
        self.assertEqual(gioco.livello, 2)
        self.assertIn(self.piu_facile, voce.dette[-1])

    def test_lettere(self):
        gioco, voce = scena(lettere.Lettere, caso=random.Random(1), livello=3)
        for _ in range(2):                                               # due lettere con due tasti sbagliati
            giusta = gioco.lettera
            sbagliata = next(ch for ch in "abcdefghilmnopqrstuvz" if not lettere.uguali(ch, giusta))
            for _ in range(2):
                gioco.gestisci(tasto(pygame.K_a, sbagliata))
            gioco.gestisci(tasto(pygame.K_a, giusta))
            gioco.aggiorna(1.5)
        self.assertEqual(gioco.livello, 1)
        self.assertIn(self.piu_facile, " ".join(voce.dette[-3:]))

    def test_acchiappa(self):
        gioco, voce = scena(acchiappa.Acchiappa, caso=random.Random(2), livello=4)
        for _ in range(3):                                               # tre prese dopo due fughe
            for _ in range(2):
                gioco.aggiorna(acchiappa.difficolta(gioco.livello).secondi + 0.1)
            gioco.gestisci(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=gioco.rett().center))
            gioco.aggiorna(1.0)
        self.assertEqual(gioco.livello, 2)
        self.assertIn(self.piu_facile, " ".join(voce.dette[-2:]))

    def test_arcobaleno_e_programma(self):
        gioco, voce = scena(arcobaleno.Arcobaleno, caso=random.Random(4), livello=4,
                            impostazioni=Path(CARTELLA_PROVE.name) / "arcobaleno.json")
        for _ in range(arcobaleno.ROTTURE_PER_PIU_FACILE):
            gioco.rompi((100, 100), tipo="montagna")
            gioco.aggiorna(arcobaleno.ROTTO_S + 0.1)
        self.assertEqual(gioco.livello, 2)                               # un prato del livello prima
        self.assertEqual(gioco.rotture, 0)
        gioco, voce = scena(programma.Programma, caso=random.Random(1), livello=5)
        for _ in range(programma.TENTATIVI_PER_PIU_FACILE):
            gioco.sbaglia("programma-ostacolo")
            gioco.aggiorna(programma.FERMO_S + 0.1)
        self.assertEqual((gioco.livello, gioco.livello_del_prato, gioco.tentativi), (3, 3, 0))
        self.assertIn(self.piu_facile, " ".join(voce.dette[-2:]))


class ScritteNeiRiquadri(unittest.TestCase):
    """Le scritte che cambiano stanno nei loro riquadri (controllo di tutti i giochi, 28 dicembre)."""

    def setUp(self):
        self.risorse = comune.Risorse()

    def larga(self, testo, dimensione):
        return self.risorse.carattere(dimensione).size(testo)[0]

    def test_i_nomi_dei_giochi_nel_menu(self):
        menu, _voce = scena(gioca.Menu)
        frasi = comune.Frasi(nome="Sofia")
        for i, (id_nome, *_resto) in enumerate(gioca.GIOCHI):
            spazio = menu.riquadri[i].width - comune.z(30)
            righe, dimensione = gioca.righe_del_nome(self.risorse, frasi.testo(id_nome).rstrip("!"), spazio)
            self.assertTrue(all(self.larga(riga, dimensione) <= spazio for riga in righe), righe)
            self.assertGreaterEqual(dimensione, 22, righe)                # e si legge bene
        menu.disegna(pygame.display.get_surface())

    def test_le_feste(self):
        premio = comune.Premio()
        spazio = premio.spazio_scritte().width
        titoli, sotto = {"La medaglia!", "La medaglia d'oro!", "Nuovo record: 1000!"}, set()
        for gioco, (talento, tappe) in progressi.GIOCHI.items():
            nome = progressi.TALENTI[talento]
            titoli |= {f"Una stellina per {nome}!", f"Una stella d'oro per {nome}!"}
            sotto |= {t.descrizione for t in tappe} | {t.descrizione for t in progressi.tappe_della_sfida(gioco)}
        sotto |= {f"1000 {unita} di fila" for unita, _soglie in progressi.SFIDE.values()}
        for testo, dimensione in [(t, 30) for t in titoli] + [(t, 22) for t in sotto]:
            adatta = comune.dimensione_che_entra(self.risorse, testo, dimensione, spazio)
            self.assertLessEqual(self.larga(testo, adatta), spazio, testo)
            self.assertGreaterEqual(adatta, dimensione - 6, testo)       # appena un po' più piccola
        premio.mostra("Una stella d'oro per Occhi curiosi!", "la sfida più lunga che ci sia", "stella-oro")
        premio.disegna(pygame.display.get_surface(), self.risorse)

    def test_il_cartello_dei_regali(self):
        for sfida in (False, True):
            gioco, _voce = scena(regali.Regali, caso=random.Random(1), sfida=sfida)
            # due giocattoli, con e senza disegni (la sfida è sempre il livello 15: solo scritti)
            for livello in ((regali.LIVELLO_SFIDA,) if sfida else (6, 10, 14)):
                gioco.livello = livello
                for a in regali.GIOCATTOLI:
                    for b in regali.GIOCATTOLI:
                        if a == b:
                            continue
                        gioco.cercati = [a, b]
                        cartellino, dimensione = gioco.cartello()
                        self.assertLessEqual(gioco.larghezza_cerco(dimensione), cartellino.width - comune.z(40),
                                             (sfida, livello, a, b))
                        self.assertGreater(cartellino.left, comune.TastoCasa.rett().right)
                        self.assertLess(cartellino.right, comune.rett_targhetta().left)
                        self.assertGreaterEqual(dimensione, 22 if sfida else 24)   # nella sfida c'è meno posto
            gioco.disegna(pygame.display.get_surface())

    def test_la_targhetta(self):
        for testo in ("Livello 15", "Livello 20", "Sfida", "Dettato"):
            comune.disegna_targhetta(pygame.display.get_surface(), self.risorse, testo, si_sceglie=True)
        spazio = comune.rett_targhetta().width - comune.z(48)
        self.assertLessEqual(self.larga("Livello 20", comune.dimensione_che_entra(self.risorse, "Livello 20", 22,
                                                                                   spazio)), spazio)

    def test_il_fumetto_non_taglia(self):
        gioco, _voce = scena(esplora.Esplora)
        parole = " ".join(f"parola{n}" for n in range(50))               # più lunga di ogni frase vera
        gioco.di(parole, solo_fumetto=True)
        superficie = gioco._superficie_fumetto()
        self.assertLessEqual(superficie.get_height(), gioco.altezza_fumetto())
        # le curiosità vere, con "Brava!" davanti e la stellina dopo, stanno con il carattere normale (20)
        stellina = gioco.frasi.testo("stellina-nuova", talento="Occhi curiosi")
        for luogo in list(gioco.carta.regioni) + list(gioco.carta.cartoline):
            for racconto in getattr(luogo, "racconti", None) or [getattr(luogo, "racconto", "")]:
                testo = " ".join((gioco.frasi.testo("brava"), racconto, stellina))
                righe = esplora.a_capo(testo, self.risorse.carattere(20), comune.z(272) - comune.z(36))
                alto = len(righe) * self.risorse.carattere(20).get_linesize() + comune.z(50)
                self.assertLessEqual(alto, gioco.altezza_fumetto(), testo)
        self.assertEqual(" ".join(esplora.a_capo(parole, self.risorse.carattere(12), comune.z(236))).split(),
                         parole.split())                                # nessuna parola persa
        gioco.disegna(pygame.display.get_surface())


class Esplora(unittest.TestCase):
    def setUp(self):
        self.cartella = tempfile.TemporaryDirectory()
        self.ricordi = Path(self.cartella.name) / "esplora.json"
        self.gioco, self.voce = scena(esplora.Esplora, ricordi=self.ricordi, caso=random.Random(3))
        self.carta = self.gioco.carta

    def tearDown(self):
        self.cartella.cleanup()

    def test_carta_completa(self):
        self.assertEqual(len(self.carta.regioni), 20)
        self.assertEqual(len(self.carta.province), 110)
        for regione in self.carta.regioni:
            self.assertTrue(regione.detto and regione.capoluogo and regione.racconto, regione.nome)
            self.assertTrue(self.carta.province_di(regione), regione.nome)
        for provincia in self.carta.province:
            self.assertTrue(provincia.capoluoghi, provincia.nome)
        # ogni capoluogo di regione è il capoluogo di una sua provincia
        for regione in self.carta.regioni:
            capoluoghi = [q[0] for p in self.carta.province_di(regione) for q in p.capoluoghi if q[3]]
            self.assertEqual(capoluoghi, [regione.capoluogo], regione.nome)
        nomi_laghi = {l.nome for l in self.carta.laghi}
        self.assertTrue({"Lago di Garda", "Lago Maggiore", "Lago di Como", "Lago Trasimeno"} <= nomi_laghi)
        self.assertIn("Po", {f.nome for f in self.carta.fiumi})

    def test_il_clic_trova_ogni_regione_e_provincia(self):
        """Il nome di ogni regione e provincia è scritto dentro di lei: cliccando lì si tocca proprio lei."""
        vista = self.gioco.vista()
        for regione in self.carta.regioni:
            self.assertIs(self.gioco.luogo_in(vista(*regione.punto)), regione, regione.nome)
        for regione in self.carta.regioni:
            self.gioco.entra(regione)
            vista = self.gioco.vista()
            province = self.carta.province_di(regione)
            for provincia in province if len(province) > 1 else []:
                toccato = self.gioco.luogo_in(vista(*provincia.punto))
                # sopra la provincia può esserci un lago, un fiume, una città o un francobollo, ma non un'altra
                # provincia
                self.assertTrue(toccato is provincia or toccato.tipo in ("lago", "fiume", "monte", "citta", "cartolina"),
                                provincia.nome)

    def test_entrare_racconta_e_si_ricorda(self):
        toscana = self.carta.regione("Toscana")
        self.gioco.gestisci(clic(self.gioco.vista()(*toscana.punto)))
        self.assertIs(self.gioco.regione, toscana)
        self.assertIn("La Toscana!", self.voce.dette[-1])
        self.assertIn("Il capoluogo è Firenze.", self.voce.dette[-1])
        self.assertEqual(esplora.leggi_visitate(self.ricordi), {"Toscana"})
        # Esc torna all'Italia; la regione resta visitata anche riaprendo il gioco
        self.gioco.gestisci(tasto(pygame.K_ESCAPE))
        self.assertIsNone(self.gioco.regione)
        self.assertFalse(self.gioco.fine)
        di_nuovo, _voce = scena(esplora.Esplora, ricordi=self.ricordi)
        self.assertEqual(di_nuovo.visitate, {"Toscana"})

    def test_racconti_di_laghi_monti_e_province(self):
        self.gioco.racconta(next(l for l in self.carta.laghi if l.nome == "Lago di Garda"))
        self.assertEqual(self.voce.dette[-1], "Il lago di Garda! È il lago più grande d'Italia.")
        self.gioco.racconta(next(m for m in self.carta.monti if m.nome == "Monte Bianco"))
        self.assertEqual(self.voce.dette[-1],
                         "Il Monte Bianco! Arriva a 4805 metri. È la montagna più alta d'Italia e di tutte le Alpi.")
        self.gioco.racconta(next(p for p in self.carta.province if p.nome == "Forlì-Cesena"))
        self.assertEqual(self.voce.dette[-1], "La provincia di Forlì-Cesena! I capoluoghi sono Forlì e Cesena. "
                                              "Clicca sul pallino della città per scoprire com'è!")
        self.gioco.racconta(next(p for p in self.carta.province if p.nome == "Siena"))
        self.assertEqual(self.voce.dette[-1], "La provincia di Siena!")    # il pallino si spiega una volta

    def test_curiosita_a_turno(self):
        """Ogni clic sullo stesso posto dice la curiosità dopo; finite, si ricomincia."""
        garda = next(l for l in self.carta.laghi if l.nome == "Lago di Garda")
        dette = []
        for _ in range(len(garda.racconti) + 1):
            self.gioco.racconta(garda)
            dette.append(self.voce.dette[-1])
        self.assertEqual(len(set(dette)), len(garda.racconti))
        self.assertEqual(dette[0], dette[-1])
        self.assertIn(garda.racconti[1], dette[1])

    def test_tutti_i_posti_hanno_curiosita(self):
        for luogo in self.carta.regioni + self.carta.fiumi + self.carta.monti + self.carta.citta:
            self.assertTrue(luogo.racconti, f"{luogo.tipo} {luogo.nome}")
        for lago in self.carta.laghi:
            self.assertTrue(lago.racconti, lago.nome)
        for regione in self.carta.regioni:
            self.assertGreaterEqual(len(regione.racconti), 2, regione.nome)

    def test_citta_complete(self):
        citta = self.carta.citta
        self.assertEqual(len(citta), 119)
        for regione in self.carta.regioni:
            self.assertTrue(self.carta.citta_di(regione), regione.nome)
            self.assertIn(regione.capoluogo, {k.nome for k in self.carta.citta_di(regione) if k.quota})
        for k in citta:
            self.assertTrue(k.codice, f"{k.nome}: manca la foto")
            self.assertTrue((self.carta.cartella_citta / f"{k.codice}.jpg").is_file(), k.nome)
            self.assertRegex(k.credito, r"^Foto: .+, (CC BY|CC0|Public domain|Copyrighted free use)", k.nome)
            self.assertNotIn("sconosciuto", k.credito, k.nome)
        self.assertEqual(esplora.codice_citta("Reggio di Calabria"), "reggio-di-calabria")
        self.assertEqual(esplora.codice_citta("Forlì"), "forli")
        self.assertEqual(esplora.codice_citta("L'Aquila"), "l-aquila")

    def test_clic_su_una_citta(self):
        gioco = self.gioco
        gioco.entra(self.carta.regione("Toscana"))
        firenze = next(k for k in self.carta.citta if k.nome == "Firenze")
        posto = gioco.vista()(*firenze.punto)
        self.assertIs(gioco.luogo_in(posto), firenze)
        gioco.gestisci(clic(posto))
        self.assertIs(gioco.aperta, firenze)                     # la foto in grande
        self.assertEqual(self.voce.dette[-1], f"Firenze! È il capoluogo della regione. {firenze.racconti[0]}")
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(clic((5, 400)))                           # un clic la chiude
        self.assertIsNone(gioco.aperta)
        gioco.gestisci(clic(posto))                              # di nuovo: un'altra curiosità
        self.assertEqual(self.voce.dette[-1], f"Firenze! È il capoluogo della regione. {firenze.racconti[1]}")
        gioco.gestisci(clic((5, 400)))
        pisa = next(k for k in self.carta.citta if k.nome == "Pisa")
        gioco.gestisci(clic(gioco.vista()(*pisa.punto)))
        self.assertEqual(self.voce.dette[-1], f"Pisa! {pisa.racconti[0]}")

    def test_ogni_citta_si_clicca(self):
        """Il pallino di ogni città si tocca (non lo copre un francobollo o un monte)."""
        for regione in self.carta.regioni:
            self.gioco.entra(regione)
            vista = self.gioco.vista()
            for k in self.carta.citta_di(regione):
                self.assertIs(self.gioco.luogo_in(vista(*k.punto)), k, k.nome)

    def sblocca_tutto(self):
        """Come se la bambina avesse già aperto tutti i posti (le domande sono solo su quelli aperti)."""
        gioco = self.gioco
        gioco.visitate |= {r.nome for r in self.carta.regioni}
        gioco.viste |= {k.codice for k in self.carta.cartoline}
        for regione in self.carta.regioni:
            for luogo in (self.carta.province_di(regione) + self.carta.laghi_di(regione)
                          + self.carta.citta_di(regione)):
                gioco.aperti.add(esplora.chiave(luogo))

    def test_domande_solo_sui_posti_aperti(self):
        gioco = self.gioco
        gioco.cambia_quiz()                                       # niente visitato: prima si esplora
        self.assertFalse(gioco.quiz)
        self.assertEqual(self.voce.dette[-1], gioco.frasi.testo("esplora-prima-scopri"))
        umbria = self.carta.regione("Umbria")
        gioco.entra(umbria)
        gioco.cambia_quiz()                                       # in Umbria: ancora niente di aperto
        self.assertFalse(gioco.quiz)
        terni = next(k for k in self.carta.citta if k.nome == "Terni")
        gioco.apri(terni)                                         # aprire Terni ne sblocca la domanda
        gioco.aperta = None
        gioco.cambia_quiz()
        self.assertTrue(gioco.quiz)
        self.assertEqual(gioco.domande_possibili(), [terni])
        self.assertIs(gioco.domanda, terni)
        # i posti aperti si ricordano
        self.assertIn(esplora.chiave(terni), esplora.leggi_ricordi(self.ricordi)["aperti"])

    def test_una_stellina_per_regione(self):
        gioco = self.gioco
        molise = self.carta.regione("Molise")
        self.assertEqual(gioco.domande_della_regione(molise), 7)         # lei, 2 province, 2 città, 2 cartoline
        gioco.entra(molise)
        posti = self.carta.province_di(molise) + self.carta.citta_di(molise)
        for luogo in posti:
            gioco.aperti.add(esplora.chiave(luogo))
        gioco.cambia_quiz()
        # 4 giuste al primo tentativo: non bastano (servono 5 domande diverse)
        for luogo in posti:
            gioco.domanda, gioco.sbagli, gioco.festa = luogo, 0, 0
            gioco.risposta(luogo)
        self.assertEqual(gioco.progressi.stelline("esplora"), (0, 20))
        # la quinta, "Dov'è il Molise?" dalla carta dell'Italia, sbagliata una volta: 4 su 5 = 80%, basta
        gioco.entra(None)
        gioco.cambia_quiz()
        gioco.domanda, gioco.sbagli, gioco.festa = molise, 1, 0
        gioco.risposta(molise)
        self.assertEqual(gioco.progressi.stelline("esplora"), (1, 20))
        self.assertIn(gioco.frasi.testo("stellina-nuova", talento="Occhi curiosi"), self.voce.dette[-1])
        self.assertEqual(gioco.premio.coda, [("Una stellina per Occhi curiosi!", "le domande sul Molise", "stellina")])
        # le risposte si ricordano
        self.assertEqual(len(esplora.leggi_ricordi(self.ricordi)["risposte"]["Molise"]), 5)
        gioco.disegna(pygame.display.get_surface())               # la stella sulla carta

    def test_stellina_con_poche_domande_e_troppi_errori(self):
        gioco = self.gioco
        aosta = self.carta.regione("Valle d'Aosta")
        self.assertEqual(gioco.domande_della_regione(aosta), 4)          # meno di 5: servono tutte
        gioco.risposte["Valle d'Aosta"] = {"regione:Valle d'Aosta": True, "citta:Aosta": True,
                                            "cartolina:x": True}
        self.assertFalse(gioco.stellina_della_regione(aosta))
        gioco.risposte["Valle d'Aosta"]["cartolina:y"] = False             # 3 su 4 = 75%: no
        self.assertFalse(gioco.stellina_della_regione(aosta))
        gioco.risposte["Valle d'Aosta"]["cartolina:y"] = True              # rifatta bene: sì
        self.assertTrue(gioco.stellina_della_regione(aosta))

    def test_domande_sulle_citta(self):
        self.sblocca_tutto()
        gioco = self.gioco
        gioco.entra(self.carta.regione("Umbria"))
        gioco.cambia_quiz()
        terni = next(k for k in self.carta.citta if k.nome == "Terni")
        self.assertIn(terni, gioco.domande_possibili())
        gioco.domanda = terni
        gioco.gestisci(clic(gioco.vista()(*terni.punto)))
        self.assertEqual(self.voce.dette[-1], "Bravissima! Hai trovato Terni!")
        self.assertIsNone(gioco.aperta)                          # durante le domande la foto non si apre

    def test_domande_giusta_sbagliata_aiuto(self):
        self.sblocca_tutto()
        gioco = self.gioco
        gioco.cambia_quiz()
        domanda = gioco.domanda
        self.assertEqual(self.voce.dette[-1], f"Dov'è {domanda.detto}?")
        altra = next(r for r in self.carta.regioni if r is not domanda)
        gioco.gestisci(clic(gioco.vista()(*altra.punto)))
        self.assertIsNone(gioco.regione)                         # durante le domande non si entra
        self.assertEqual(self.voce.dette[-1], f"Hai cliccato {altra.detto}. Prova ancora!")
        self.assertEqual(gioco.lampeggio, 0)
        gioco.gestisci(clic(gioco.vista()(*altra.punto)))
        self.assertGreater(gioco.lampeggio, 0)                   # dopo due errori il posto giusto lampeggia
        self.assertTrue(self.voce.dette[-1].endswith("Guarda dove lampeggia!"))
        gioco.gestisci(clic(gioco.vista()(*domanda.punto)))
        self.assertEqual((gioco.giuste, self.voce.dette[-1]), (1, f"Bravissima! Hai trovato {domanda.detto}!"))
        gioco.aggiorna(esplora.FESTA_S + 0.1)
        self.assertIsNot(gioco.domanda, domanda)                 # dopo la festa, un'altra domanda
        self.assertEqual(self.voce.dette[-1], f"Dov'è {gioco.domanda.detto}?")

    def test_sfida(self):
        """Domande su tutta l'Italia senza aiuti: sbagliare costa un cuore e mostra quella giusta."""
        frasi = comune.Frasi(nome="Sofia")
        gioco, voce = scena(esplora.Esplora, ricordi=self.ricordi, caso=random.Random(5), sfida=True)
        self.assertEqual((gioco.quiz, gioco.modo), (True, "dove"))      # nessuna cartolina vista: le regioni
        self.assertEqual(voce.dette[0], " ".join((frasi.testo("sfida-inizio"), frasi.testo("esplora-sfida"),
                                                  f"Dov'è {gioco.domanda.detto}?")))
        gioco.disegna(pygame.display.get_surface())
        domanda = gioco.domanda
        gioco.gestisci(clic(gioco.vista()(*domanda.punto)))
        self.assertEqual(gioco.sfida.punti, 1)
        gioco.aggiorna(esplora.FESTA_S + 0.1)
        domanda = gioco.domanda
        altra = next(r for r in self.carta.regioni if r is not domanda)
        gioco.gestisci(clic(gioco.vista()(*altra.punto)))
        self.assertIsNone(gioco.regione)
        self.assertEqual(gioco.sfida.cuori, 2)
        self.assertGreater(gioco.lampeggio, 0)                   # subito la giusta, che lampeggia
        self.assertEqual(voce.dette[-1], f"Quella è {altra.detto}. {esplora.maiuscola(domanda.detto)} è dove "
                                         f"lampeggia! {frasi.testo('sfida-cuore')}")
        gioco.gestisci(clic(gioco.vista()(*domanda.punto)))       # ormai non conta più
        self.assertEqual(gioco.sfida.punti, 1)
        gioco.disegna(pygame.display.get_surface())
        gioco.aggiorna(esplora.MOSTRA_S + 0.1)                   # poi la domanda dopo
        self.assertEqual(voce.dette[-1], f"Dov'è {gioco.domanda.detto}?")
        for _ in range(2):                                       # finiti i cuori, si ricomincia a contare
            altra = next(r for r in self.carta.regioni if r is not gioco.domanda)
            gioco.gestisci(clic(gioco.vista()(*altra.punto)))
            gioco.aggiorna(esplora.MOSTRA_S + 0.1)
        self.assertIn(frasi.testo("sfida-finita", punti="1", unita="risposte"), voce.dette[-2])
        self.assertEqual((gioco.sfida.cuori, gioco.sfida.punti, gioco.progressi.record("esplora")), (3, 0, 1))
        # con le cartoline viste, ci sono anche le loro domande
        gioco.viste = {k.codice for k in self.carta.cartoline}
        modi = set()
        for _ in range(30):
            gioco.nuova_domanda(annuncia=False)
            modi.add(gioco.modo)
        self.assertEqual(modi, {"dove", "cartoline"})

    def test_domande_dentro_una_regione(self):
        self.sblocca_tutto()
        gioco = self.gioco
        gioco.entra(self.carta.regione("Lombardia"))
        gioco.cambia_quiz()
        self.assertIn(gioco.domanda.tipo, ("provincia", "lago", "citta"))
        self.assertTrue(gioco.domanda.tipo == "lago" or gioco.domanda.regione == "Lombardia")
        gioco.entra(self.carta.regione("Valle d'Aosta"))        # niente province e niente laghi: si cerca Aosta
        self.assertTrue(gioco.quiz)
        self.assertEqual(gioco.domanda.nome, "Aosta")
        self.assertTrue(self.voce.dette[-1].endswith("Dov'è Aosta?"))
        gioco.cambia_quiz()
        self.assertIn("Clicca sulla città, sulle montagne e sui fiumi!", self.voce.dette[-1])

    def test_cartoline_complete(self):
        cartoline = self.carta.cartoline
        self.assertEqual(len(cartoline), 40)
        for regione in self.carta.regioni:
            self.assertEqual(len(self.carta.cartoline_di(regione)), 2, regione.nome)
        for cartolina in cartoline:
            self.assertTrue((self.carta.cartella_cartoline / f"{cartolina.codice}.jpg").is_file(), cartolina.codice)
            self.assertRegex(cartolina.credito, r"^Foto: .+, (CC BY|CC0|Public domain)", cartolina.codice)
            self.assertTrue(cartolina.racconto, cartolina.codice)

    def test_ogni_francobollo_apre_la_sua_cartolina(self):
        for regione in self.carta.regioni:
            self.gioco.entra(regione)
            vista = self.gioco.vista()
            for cartolina in self.carta.cartoline_di(regione):
                posto = self.gioco.posto_francobollo(cartolina, vista)
                self.assertTrue(self.gioco.rett_carta.inflate(200, 200).collidepoint(posto), cartolina.codice)
                self.assertIs(self.gioco.luogo_in(posto), cartolina, cartolina.codice)

    def test_aprire_e_chiudere_una_cartolina(self):
        gioco = self.gioco
        gioco.entra(self.carta.regione("Lazio"))
        colosseo = next(k for k in self.carta.cartoline if k.codice == "colosseo")
        gioco.gestisci(clic(gioco.posto_francobollo(colosseo, gioco.vista())))
        self.assertIs(gioco.aperta, colosseo)
        self.assertEqual(self.voce.dette[-1],
                         "Il Colosseo, a Roma! Quasi duemila anni fa, qui si andavano a vedere i gladiatori.")
        self.assertEqual(esplora.leggi_ricordi(self.ricordi)["cartoline"], {"colosseo"})
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(clic((5, 400)))                           # un clic qualsiasi la chiude
        self.assertIsNone(gioco.aperta)
        self.assertIs(gioco.regione, self.carta.regione("Lazio"))

    def test_domande_delle_cartoline(self):
        self.sblocca_tutto()
        gioco = self.gioco
        gioco.gestisci(clic(gioco.pulsante_cartoline.rett.center))
        cartolina = gioco.cartolina
        self.assertIs(gioco.aperta, cartolina)                   # prima si vede in grande
        self.assertEqual(self.voce.dette[-1], "In che regione è questo posto? Clicca sulla carta!")
        gioco.gestisci(clic((5, 400)))
        self.assertIsNone(gioco.aperta)
        gioco.gestisci(clic(gioco.rett_miniatura().center))       # la miniatura la riapre
        self.assertIs(gioco.aperta, cartolina)
        gioco.gestisci(clic((5, 400)))
        giusta = self.carta.regione(cartolina.regione)
        sbagliata = next(r for r in self.carta.regioni if r is not giusta)
        gioco.gestisci(clic(gioco.vista()(*sbagliata.punto)))
        self.assertEqual(self.voce.dette[-1], f"Hai cliccato {sbagliata.detto}. Prova ancora!")
        gioco.gestisci(clic(gioco.vista()(*giusta.punto)))
        self.assertEqual(self.voce.dette[-1], f"Bravissima! {cartolina.nome}: è {giusta.dentro}!")
        self.assertIn(cartolina.codice, gioco.viste)
        gioco.aggiorna(esplora.FESTA_S + 0.1)
        self.assertIsNot(gioco.cartolina, cartolina)             # poi un'altra cartolina
        gioco.disegna(pygame.display.get_surface())
        self.assertEqual(self.carta.regione("Lazio").dentro, "nel Lazio")
        self.assertEqual(self.carta.regione("Toscana").dentro, "in Toscana")

    def test_carta_dal_satellite(self):
        gioco = self.gioco
        self.assertTrue(gioco.sat.c_e("italia"))
        self.assertFalse(gioco.satellite)
        gioco.disegna(pygame.display.get_surface())
        gioco.gestisci(clic(gioco.pulsante_satellite.rett.center))
        self.assertTrue(gioco.satellite)
        self.assertEqual(self.voce.dette[-1], comune.Frasi(nome="Sofia").testo("esplora-satellite"))
        self.assertTrue(esplora.leggi_ricordi(self.ricordi)["satellite"])
        sfondo = gioco.sfondo()
        self.assertNotEqual(sfondo.get_at((640, 400))[:3], esplora.MARE)
        # i posti si toccano come prima
        toscana = self.carta.regione("Toscana")
        self.assertIs(gioco.luogo_in(gioco.vista()(*toscana.punto)), toscana)
        gioco.sopra = toscana
        gioco.disegna(pygame.display.get_surface())
        # riaprendo il gioco la carta resta quella dal satellite
        di_nuovo, _voce = scena(esplora.Esplora, ricordi=self.ricordi)
        self.assertTrue(di_nuovo.satellite)
        di_nuovo.gestisci(clic(di_nuovo.pulsante_satellite.rett.center))
        self.assertFalse(di_nuovo.satellite)

    def test_le_foto_dal_satellite_coprono_lo_schermo(self):
        """Su schermi 16:10, 16:9 e 4:3 la foto della vista arriva fino ai bordi (niente strisce vuote)."""
        try:
            for larghezza, altezza in ((1280, 800), (1920, 1080), (1024, 768)):
                comune.imposta_schermo(larghezza, altezza)
                gioco, _voce = scena(esplora.Esplora, ricordi=self.ricordi)
                for regione in [None] + gioco.carta.regioni:
                    gioco.entra(regione)
                    vista = gioco.vista()
                    lon0, lat0, lon1, lat1 = gioco.sat.viste[gioco.codice_vista()]
                    (a, b), (c, d) = vista.inversa(0, 0), vista.inversa(larghezza, altezza)
                    self.assertTrue(lon0 <= a and c <= lon1 and lat0 <= d and b <= lat1,
                                    f"{gioco.codice_vista()} a {larghezza}x{altezza}")
        finally:
            comune.imposta_schermo(1280, 800)

    def test_senza_foto_dal_satellite(self):
        with tempfile.TemporaryDirectory() as vuota:
            gioco, _voce = scena(esplora.Esplora, ricordi=self.ricordi, satellite=esplora.Satellite(Path(vuota)))
            self.assertFalse(gioco.sat.c_e("italia"))
            gioco.gestisci(clic(gioco.pulsante_satellite.rett.center))
            self.assertFalse(gioco.satellite)
            gioco.disegna(pygame.display.get_surface())

    def test_ogni_regione_si_disegna_a_full_hd(self):
        try:
            comune.imposta_schermo(1920, 1080)
            gioco, _voce = scena(esplora.Esplora, ricordi=self.ricordi)
            schermo = pygame.Surface((1920, 1080))
            for satellite in (False, True):
                gioco.satellite = satellite
                for regione in self.carta.regioni:
                    gioco.entra(gioco.carta.regione(regione.nome))
                    gioco.sopra = gioco.luoghi_attivi()[-1]
                    gioco.aggiorna(0.1)
                    gioco.disegna(schermo)
        finally:
            comune.imposta_schermo(1280, 800)


if __name__ == "__main__":
    unittest.main()


class Guardiano(unittest.TestCase):
    """Il guardiano del mondo 1, Sbuffo (progetto-avventura.md, punto 8)."""

    def setUp(self):
        progressi_vuoti()
        self.frasi = comune.Frasi(nome="Sofia")
        self.mondo = avventura.leggi_mondi()[0]
        self.voce = VoceFinta()

    def guardiano(self, indovinelli=None, domande=None):
        mondo = dict(self.mondo)
        if domande:
            mondo["guardiano"] = dict(mondo["guardiano"], domande=domande)
        g = guardiano.Guardiano(comune.Risorse(), self.voce, self.frasi, mondo, 1, indovinelli=indovinelli,
                                caso=random.Random(3))
        for _ in range(10):                                              # il racconto, poi l'indovinello
            g.aggiorna(0.1)
        self.assertEqual(g.stato, "domanda")
        return g

    def scrivi(self, g, testo):
        for carattere in testo:
            g.gestisci(tasto(0, carattere))

    def test_bentornato_per_un_bambino(self):
        """Il fumetto e la frase di quando si torna da Sbuffo, con una torre già accesa."""
        progressi_vuoti().torre_accesa(1)
        for maschile, parola in ((False, "Bentornata!"), (True, "Bentornato!")):
            g = guardiano.Guardiano(comune.Risorse(), self.voce, comune.Frasi(nome="Luca", maschile=maschile),
                                    self.mondo, 1, caso=random.Random(3))
            self.assertTrue(g.fumetto.startswith(parola), g.fumetto)
            self.assertTrue(self.voce.dette[-1].startswith(parola), self.voce.dette[-1])

    def test_il_pulsante_ricomincia_solo_a_mondo_completato(self):
        p = progressi_vuoti()
        p.avventura["caselle"] = len(self.mondo["caselle"])             # al castello, guardiano da aiutare
        mappa = avventura.Avventura(comune.Risorse(), VoceFinta(), self.frasi)
        self.assertFalse(mappa.completato())
        mappa.gestisci(tasto(pygame.K_RETURN))                           # Invio apre il guardiano
        self.assertIsNotNone(mappa.prossima)

    def test_quante_lettere_mette_pixellino(self):
        """Il genitore: al massimo 2, 3 o 4 lettere secondo la lunghezza; e almeno una resta da scrivere."""
        self.assertEqual([guardiano.massimo_aiuti(n) for n in (1, 2, 3, 5, 6, 7, 8, 10)], [0, 1, 2, 2, 3, 3, 4, 4])
        self.assertEqual(guardiano.semplice("perché"), "PERCHE")

    def test_gli_indovinelli(self):
        tutti = guardiano.leggi_indovinelli()
        dati = self.mondo["guardiano"]
        self.assertEqual(dati["torri"], ["parole", "numeri", "inglese"])      # scelta del genitore
        for gruppo in dati["torri"]:
            voci = tutti[gruppo]
            self.assertGreaterEqual(len(voci), 3 * dati["domande"], gruppo)   # da rigiocare senza ripetere
            self.assertEqual(len({i.domanda for i in voci}), len(voci), gruppo)
            for i in voci:
                if gruppo == "numeri":
                    self.assertTrue(i.risposta.isdigit() and int(i.risposta) <= 1000, i)
                else:
                    self.assertTrue(i.risposta.isalpha() and i.risposta.isascii() and i.risposta.isupper(), i)
                    self.assertTrue(3 <= len(i.risposta) <= 10, i)
                if gruppo == "inglese":                                  # il pulsante "In italiano"
                    self.assertTrue(i.traduzione and i.traduzione != i.domanda, i)

    def test_scrivere_sbagliare_e_rispondere(self):
        g = self.guardiano({"parole": [guardiano.Indovinello("Faccio miao.", "GATTO", "parole")]})
        self.assertEqual(self.voce.dette[-1], "Faccio miao.")
        self.assertFalse(g.si_traduce())                                 # la traduzione solo per l'inglese
        self.scrivi(g, "g1a ")                                           # le cifre e gli spazi non contano
        self.assertEqual(g.caselle, ["G", "A", "", "", ""])
        g.gestisci(tasto(pygame.K_BACKSPACE))
        self.assertEqual(g.caselle, ["G", "", "", "", ""])
        self.scrivi(g, "attà")                                           # l'accento non conta: GATTA
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("guardiano-quasi"))
        self.assertEqual(g.caselle, ["G", "A", "T", "T", ""])            # le giuste restano...
        self.assertEqual(g.giuste, {0, 1, 2, 3})
        g.gestisci(tasto(pygame.K_BACKSPACE))                            # ...e non si cancellano
        self.assertEqual(g.caselle, ["G", "A", "T", "T", ""])
        g.disegna(pygame.display.get_surface())
        self.scrivi(g, "o")
        self.assertEqual((g.stato, g.fatte), ("giusto", 1))
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("guardiano-giusto", risposta="gatto"))
        g.disegna(pygame.display.get_surface())

    def test_i_numeri_si_scrivono_in_cifre(self):
        g = self.guardiano({"parole": [guardiano.Indovinello("Dopo il 99?", "100", "parole")]})
        self.scrivi(g, "1a0")
        self.assertEqual(g.caselle, ["1", "0", ""])
        self.scrivi(g, "0")
        self.assertEqual(g.stato, "giusto")

    def test_un_aiuto_ogni_20_secondi_poi_la_soluzione(self):
        g = self.guardiano({"parole": [guardiano.Indovinello("Faccio miao.", "GATTO", "parole")]})
        self.voce.parla = True                                           # mentre si parla il tempo non conta
        prima = g.tempo_domanda
        for _ in range(10):
            g.aggiorna(1.0)
        self.assertEqual(g.tempo_domanda, prima)
        self.voce.parla = False
        self.assertEqual(guardiano.AIUTO_S, 20.0)
        for _ in range(19):
            g.aggiorna(1.0)
        self.assertEqual(g.aiuti, 0)
        g.aggiorna(1.0)
        self.assertEqual((g.aiuti, g.caselle[0], g.da_pixellino), (1, "G", {0}))   # prima l'iniziale
        self.assertEqual(self.voce.dette[-1], self.frasi.testo("guardiano-aiuto", cosa="una lettera"))
        g.disegna(pygame.display.get_surface())
        for _ in range(20):
            g.aggiorna(1.0)
        self.assertEqual(g.aiuti, 2)
        for _ in range(19):
            g.aggiorna(1.0)
        self.assertFalse(g.fantasma)
        g.aggiorna(1.0)                                                  # GATTO: al massimo 2, poi la soluzione
        self.assertEqual((g.aiuti, g.fantasma), (2, True))
        self.assertEqual(sum(1 for x in g.caselle if x), 2)
        g.gestisci(tasto(pygame.K_BACKSPACE))                            # le lettere di Pixellino restano
        self.assertEqual(sum(1 for x in g.caselle if x), 2)
        g.disegna(pygame.display.get_surface())
        for i, lettera in enumerate("GATTO"):                            # la ricalca
            if not g.caselle[i]:
                g.scrivi(lettera)
        self.assertEqual(g.stato, "giusto")
        self.assertEqual(g.facili, 0)                                    # la prima fatica non basta

    def test_la_voce_bloccata_non_ferma_gli_aiuti(self):
        """Nella VM, senza audio, la voce sembrava non finire mai: gli aiuti devono arrivare lo stesso."""
        g = self.guardiano({"parole": [guardiano.Indovinello("Faccio miao.", "GATTO", "parole")]})
        self.voce.parla = True
        for _ in range(int(comune.VOCE_AL_MASSIMO_S + guardiano.AIUTO_S + 2)):
            g.aggiorna(1.0)
        self.assertEqual(g.aiuti, 1)

    def test_le_torri_la_ripresa_e_la_festa(self):
        g = self.guardiano(domande=2)
        self.assertIn("Sbuffo", self.voce.dette[0])
        risposte = []
        for torre in range(2):                                           # due torri, poi si esce
            for _ in range(2):
                self.assertEqual(g.stato, "domanda")
                risposte.append(g.indovinello)
                self.scrivi(g, g.indovinello.risposta)
                for _ in range(80):
                    g.aggiorna(0.1)
            self.assertEqual(progressi.condivisi().torri_accese(1), torre + 1)
        self.assertEqual([i.gruppo for i in risposte], ["parole"] * 2 + ["numeri"] * 2)
        self.assertEqual(len({i.domanda for i in risposte}), 4)
        g.gestisci(premi(g.casa.rett().center))
        self.assertTrue(g.fine)
        self.voce = VoceFinta()                                          # si torna: la torre dell'inglese
        g = self.guardiano(domande=2)
        self.assertIn(self.frasi.testo("guardiano-bentornata", drago="Sbuffo"), self.voce.dette[0])
        self.assertEqual(g.gruppo, "inglese")
        self.assertTrue(self.voce.dette[-1].startswith(self.frasi.testo("guardiano-inglese") + " [en] "))
        self.assertNotIn("[en]", guardiano.senza_lingue(self.voce.dette[-1]))
        self.assertTrue(g.si_traduce())
        g.gestisci(premi(g.rett_traduci().center))                       # la domanda in italiano
        self.assertEqual(self.voce.dette[-1],
                         self.frasi.testo("guardiano-traduzione", traduzione=g.indovinello.traduzione))
        self.assertTrue(g.tradotto)
        g.disegna(pygame.display.get_surface())
        for _ in range(2):
            self.scrivi(g, g.indovinello.risposta)
            self.assertIn("[en]", self.voce.dette[-1])                   # "giusto: [en] sun [it]"
            for _ in range(80):
                g.aggiorna(0.1)
        self.assertEqual(g.stato, "festa")
        self.assertTrue(g.superato)
        p = progressi.condivisi()
        self.assertTrue(p.guardiano_aiutato(1))
        self.assertEqual(p.torri_accese(1), 0)
        g.disegna(pygame.display.get_surface())
        for _ in range(100):
            g.aggiorna(0.1)
        self.assertTrue(g.fine)

    def test_dalla_mappa_al_guardiano_e_il_castello_illuminato(self):
        p = progressi_vuoti()
        p.avventura["caselle"] = len(self.mondo["caselle"])
        voce = VoceFinta()
        risorse = comune.Risorse()
        mappa = avventura.Avventura(risorse, voce, self.frasi)
        self.assertIn("Sbuffo", voce.dette[0])
        nav = gioca.Navigazione(mappa, risorse, voce, self.frasi)
        nav.evento(premi(mappa.rett_castello().center))                  # si tocca il castello
        nav.avanti(0.01)
        g = nav.scena
        self.assertIsInstance(g, guardiano.Guardiano)
        p.torre_accesa(1)
        mappa.disegna(pygame.display.get_surface())                      # una lanterna accesa sulla mappa
        g.torre, g.stato, g.attesa = 2, "torre", 0.0                     # l'ultima torre accesa
        for _ in range(100):
            nav.avanti(0.1)
        self.assertIs(nav.scena, mappa)
        self.assertTrue(mappa.guardiano_aiutato())
        self.assertEqual(voce.dette[-1], " ".join((
            self.frasi.testo("avventura-stella-conquistata", quale="prima"),
            self.frasi.testo("avventura-completato", mondo="Il regno incantato"),
            self.frasi.testo("avventura-scegli-stella"))))
        self.assertEqual(progressi.condivisi().stelle(), 1)
        mappa.disegna(pygame.display.get_surface())                      # il castello illuminato e l'arcobaleno
        mappa.apri()
        self.assertIsNone(mappa.prossima)                                # aiutato: non si rifà da qui
        mappa = avventura.Avventura(risorse, voce, self.frasi)           # e la volta dopo è ancora così
        self.assertTrue(mappa.guardiano_aiutato())
        # le tre stelle, in fila sotto Pixellino: la prima da rigiocare, la seconda nuova, la terza chiusa
        self.assertTrue(mappa.completato())
        schermo = pygame.Rect(0, 0, comune.LARGO, comune.ALTO)
        for n in (1, 2, 3):
            self.assertTrue(schermo.contains(mappa.rett_stella(n)))
            self.assertFalse(mappa.rett_stella(n).colliderect(mappa.rett_pixellino()))
        mappa.disegna(pygame.display.get_surface())
        mappa.gestisci(premi(mappa.rett_stella(3).center))              # chiusa: non si parte
        self.assertEqual(voce.dette[-1], self.frasi.testo("avventura-stella-chiusa"))
        self.assertTrue(mappa.completato())
        mappa.gestisci(premi(mappa.rett_stella(2).center))              # la seconda: si parte, più difficile
        self.assertEqual((mappa.fatte, mappa.completato(), mappa.stella), (0, False, 2))
        self.assertTrue(voce.dette[-1].startswith(self.frasi.testo("avventura-stella-nuova", quale="seconda")))
        self.assertEqual(mappa.pixellino, mappa.posto_casella(0))
        p = progressi.condivisi()
        self.assertEqual((p.punto_avventura(), p.guardiano_aiutato(1), p.stelle(), p.stella()),
                         ((1, 0), False, 1, 2))
        mappa.disegna(pygame.display.get_surface())
        mappa.gestisci(premi(mappa.centro_casella(0)))                   # la prima casella: livello 5
        self.assertEqual(mappa.prossima().livello, 4)
        # finita anche la seconda: due stelle; rigiocando la prima non se ne conquistano altre
        p.avventura.update(caselle=len(self.mondo["caselle"]), guardiani=[1])
        self.assertTrue(p.stella_conquistata())
        p.gioca_stella(1)
        p.avventura.update(caselle=len(self.mondo["caselle"]), guardiani=[1])
        mappa = avventura.Avventura(risorse, voce, self.frasi)
        tornato = guardiano.Guardiano.__new__(guardiano.Guardiano)       # il guardiano aiutato, di nuovo
        tornato.superato = True
        mappa.bentornata(tornato)
        self.assertEqual(p.stelle(), 2)
        self.assertNotIn(self.frasi.testo("avventura-stella-conquistata", quale="prima"), voce.dette[-1])
        mappa.gestisci(tasto(pygame.K_RETURN))                           # Invio: la stella nuova, la terza
        self.assertEqual((p.stelle(), p.stella()), (2, 3))

    def test_la_voce_divide_italiano_e_inglese(self):
        sys.path.insert(0, str(comune.QUI.parent / "voce"))
        try:
            import voce_pixellino
        except ImportError:                                              # senza numpy
            self.skipTest("numpy")
        self.assertEqual(voce_pixellino.pezzi_per_lingua("Ecco! [en] What am I? [it] Scrivi."),
                         [("it", "Ecco!"), ("en", "What am I?"), ("it", "Scrivi.")])
        self.assertEqual(voce_pixellino.pezzi_per_lingua("Solo italiano."), [("it", "Solo italiano.")])
        self.assertEqual(voce_pixellino.pezzi_per_lingua("Premi la lettera [pausa] bi!"),   # la lettera staccata
                         [("it", "Premi la lettera"), ("pausa", ""), ("it", "bi!")])
        self.assertEqual(voce_pixellino.pezzi_per_lingua("[en] one [pausa] two"), [("en", "one"), ("pausa", ""), ("en", "two")])
        self.assertEqual(voce_pixellino.pronuncia("File: il file nuovo, i file, la fila, profile."),
                         "Fail: il fail nuovo, i fail, la fila, profile.")   # "file" all'inglese
        self.assertEqual(voce_pixellino.Regolazioni().lento_inglese, 2.0)   # l'inglese a metà velocità
        self.assertEqual(voce_pixellino.Regolazioni().pausa_parole_inglese, 0.08)   # a parole staccate
        import numpy
        x = numpy.concatenate([numpy.zeros(1000), numpy.full(500, 0.5), numpy.zeros(1000)])
        self.assertEqual(len(voce_pixellino.senza_silenzio(x, 10000)), 500 + 2 * 200)   # resta un filo di silenzio


class ProgressiDelGenitore(unittest.TestCase):
    """La finestra "Progressi dei giochi" del genitore: anche l'avventura si può far ricominciare."""

    def carica(self, nome):
        import importlib.machinery
        import importlib.util
        percorso = str(comune.QUI.parent / "sistema" / nome)
        caricatore = importlib.machinery.SourceFileLoader(nome.replace("-", "_"), percorso)
        modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader(caricatore.name, caricatore))
        caricatore.exec_module(modulo)
        return modulo

    def test_avventura_e_cancella_avventura(self):
        comando = self.carica("progressi-giochi")
        p = progressi_vuoti()
        self.assertEqual(comando.avventura(progressi.FILE).split("\t"),
                         ["Il regno incantato", "1", "0", "12", "0", "3", "0", "0", "1"])   # stelle 0, stella 1
        self.assertFalse(comando.cancella_avventura(progressi.FILE, utente=None))   # niente da cancellare
        p.livello_completato("regali", 1)
        p.avventura.update(caselle=12, torri=2)
        p.salva()
        self.assertEqual(comando.avventura(progressi.FILE).split("\t")[2:], ["12", "12", "2", "3", "0", "0", "1"])
        self.assertTrue(comando.cancella_avventura(progressi.FILE, utente=None))
        dopo = progressi.Progressi(progressi.FILE)
        self.assertEqual(dopo.punto_avventura(), (1, 0))
        self.assertEqual(dopo.torri_accese(1), 0)
        self.assertEqual(dopo.livello("regali"), 1)                      # i giochi non cambiano
        dopo.guardiano_superato(1)
        dopo.stella_conquistata()
        dopo.gioca_stella(2)
        self.assertTrue(comando.cancella_avventura(progressi.FILE, utente=None))   # con le stelle: c'è
        self.assertEqual(progressi.Progressi(progressi.FILE).stelle(), 0)                    # cancellate anche loro

    def test_i_progressi_di_un_altro_bambino(self):
        """--account: i progressi dell'account scelto; solo gli account dei giochi."""
        comando = self.carica("progressi-giochi")
        letti = []
        with tempfile.TemporaryDirectory() as cartella, \
                unittest.mock.patch.object(comando.os, "geteuid", lambda: 0), \
                unittest.mock.patch.object(comando.account_giochi, "elenco", lambda: ["bambina", "gioca2"]), \
                unittest.mock.patch.object(comando, "file_della_bambina",
                                           lambda utente="bambina": letti.append(utente) or Path(cartella) / utente):
            self.assertEqual(comando.main(["--account", "gioca2", "elenco"]), 0)
            self.assertEqual(comando.main(["elenco"]), 0)
            self.assertEqual(letti, ["gioca2", "bambina"])
            self.assertEqual(comando.main(["--account", "genitore", "elenco"]), 2)
            self.assertEqual(comando.main(["--account"]), 2)

    def test_la_riga_della_finestra(self):
        try:
            finestra = self.carica("progressi-bambina")
        except (ImportError, ValueError):
            self.skipTest("senza GTK")
        d = finestra.descrizione_avventura
        self.assertEqual(d("Il regno incantato", 0, 12, 0, 3, False), "non ancora cominciata")
        self.assertIn("5 caselle superate su 12", d("Il regno incantato", 5, 12, 0, 3, False))
        self.assertIn("torri accese 2 su 3", d("Il regno incantato", 12, 12, 2, 3, False))
        self.assertIn("completato", d("Il regno incantato", 12, 12, 0, 3, True))
        self.assertIn("stelle conquistate: 2 su 3. Stella 3", d("Il regno incantato", 4, 12, 0, 3, False, 2, 3))



class BarraSpaziatrice(unittest.TestCase):
    """La barra spaziatrice, in tutti i giochi: Pixellino ripete la sua guida (il genitore, 1 gennaio 2027)."""

    def setUp(self):
        self.frasi = comune.Frasi(nome="Sofia")

    def spazio(self, gioco, voce):
        """Lo spazio come arriva dal programma dei giochi (gioca.Navigazione): la frase detta, o None."""
        prima = len(voce.dette)
        gioca.Navigazione(gioco, gioco.risorse, voce, self.frasi).evento(tasto(pygame.K_SPACE, " "))
        return voce.dette[-1] if len(voce.dette) > prima else None

    def test_ogni_gioco_ripete_la_sua_guida(self):
        for classe, attesa in ((acchiappa.Acchiappa, "acchiappa-inizio"), (labirinto.Labirinto, "labirinto-inizio"),
                               (arcobaleno.Arcobaleno, None), (programma.Programma, "programma-inizio"),
                               (regali.Regali, None), (suoni.Suoni, None), (esplora.Esplora, "esplora-inizio"),
                               (avventura.Avventura, None), (gioca.Menu, "gioca-benvenuto")):
            gioco, voce = scena(classe, caso=random.Random(2)) if classe not in (avventura.Avventura, gioca.Menu) \
                else scena(classe)
            detta = self.spazio(gioco, voce)
            self.assertTrue(detta, classe.__name__)
            if attesa:
                self.assertTrue(detta.startswith(self.frasi.testo(attesa)), (classe.__name__, detta))
        gioco, voce = scena(suoni.Suoni, caso=random.Random(2))
        self.assertEqual(self.spazio(gioco, voce), gioco.parola.frase)      # la frase con il buco
        gioco, voce = scena(avventura.Avventura)
        self.assertEqual(self.spazio(gioco, voce), gioco.frase_della_casella())   # non entra più nella casella
        self.assertIs(gioco.prossima, None)

    def test_mentre_parla_non_ricomincia(self):
        gioco, voce = scena(acchiappa.Acchiappa, caso=random.Random(2))
        voce.parla = True
        self.assertIsNone(self.spazio(gioco, voce))

    def test_dove_lo_spazio_serve_al_gioco(self):
        gioco, voce = scena(colonnina.Colonnina, caso=random.Random(2))
        self.assertEqual(self.spazio(gioco, voce), gioco.domanda())       # lo ripete la Colonnina, a modo suo
        self.assertFalse(gioco.spazio())
        gioco, voce = scena(lettere.Lettere, caso=random.Random(2))
        self.assertFalse(gioco.spazio())

    def test_le_cartelle_ripetono_il_compito_e_il_passo(self):
        progressi_vuoti().livello_completato("cartelle", 2)
        gioco, voce = scena(cartelle.Cartelle, tieni_progressi=True, caso=random.Random(4), livello=3)
        passo = gioco.passo()
        self.assertEqual(self.spazio(gioco, voce),
                         self.frasi.testo("cartelle-cerca-ancora", cosa=gioco.cercata.chi()) + " "
                         + self.frasi.testo(passo.frase, **passo.valori))
        gioco.modifica = cartelle.Modifica(gioco.radice.dentro[0], "Gatti")   # mentre si scrive un nome
        self.assertFalse(gioco.spazio())


class MusicaFinta:
    def __init__(self):
        self.passi = []
        self.genitore = None

    def passo(self, schermata, parla, secondi):
        self.passi.append((schermata, parla))

    def cambia(self, genitore):
        self.genitore = genitore


class MusicaDeiGiochi(unittest.TestCase):
    """La musica (musica_giochi.py, richiesta del genitore del 2 gennaio 2027): piena nei menu e nei giochi di
    movimento, più bassa in quelli in cui ci si concentra, sotto la voce quando Pixellino parla; il genitore la
    spegne o ne sceglie il volume."""

    def test_piena_nei_menu_e_nei_giochi_di_movimento_bassa_nelle_parole_e_nei_numeri(self):
        piena = [gioca.Inizio, gioca.Menu, gioca.SceltaModo, comune.SceltaLivello, avventura.Avventura,
                 acchiappa.Acchiappa, labirinto.Labirinto, arcobaleno.Arcobaleno, regali.Regali]
        bassa = [suoni.Suoni, colonnina.Colonnina, lettere.Lettere, guardiano.Guardiano, esplora.Esplora,
                 cartelle.Cartelle, programma.Programma]
        for classe in piena:
            self.assertEqual(classe.MUSICA, musica_giochi.PIENA, classe.__name__)
        for classe in bassa:
            self.assertEqual(classe.MUSICA, musica_giochi.BASSA, classe.__name__)
        self.assertEqual(comune.Scena.MUSICA, musica_giochi.BASSA)       # un gioco nuovo: bassa, finché non si decide
        self.assertEqual({g[3] for g in gioca.GIOCHI} - set(piena) - set(bassa), set())   # nessun gioco dimenticato

    def test_il_volume_voluto(self):
        v = musica_giochi.volume_voluto
        self.assertEqual(v(0, musica_giochi.PIENA, False), 0)                 # spenta dal genitore
        self.assertEqual(v(7, musica_giochi.SPENTA, False), 0)
        self.assertAlmostEqual(v(10, musica_giochi.PIENA, False), musica_giochi.MASSIMO)
        self.assertLess(v(5, musica_giochi.BASSA, False), v(5, musica_giochi.PIENA, False))
        self.assertLess(v(5, musica_giochi.PIENA, True), v(5, musica_giochi.PIENA, False))   # sotto la voce
        self.assertLess(v(4, musica_giochi.PIENA, False), v(5, musica_giochi.PIENA, False))
        self.assertLessEqual(v(99, musica_giochi.PIENA, False), musica_giochi.MASSIMO)

    def test_scende_in_fretta_e_risale_piano(self):
        alto, basso = 0.5, 0.1
        self.assertEqual(musica_giochi.avvicina(alto, basso, musica_giochi.SCENDE_S), basso)
        self.assertGreater(musica_giochi.avvicina(basso, alto, musica_giochi.SCENDE_S), basso)
        self.assertLess(musica_giochi.avvicina(basso, alto, musica_giochi.SCENDE_S), alto)
        self.assertEqual(musica_giochi.avvicina(basso, alto, musica_giochi.SALE_S), alto)

    def test_spenta_non_apre_nemmeno_il_file(self):
        musica = musica_giochi.Musica(genitore=0, file=Path("/non/c/e.ogg"))
        musica.passo(musica_giochi.PIENA, False, 0.1)
        self.assertFalse(musica._provata)
        senza_file = musica_giochi.Musica(genitore=5, file=Path("/non/c/e.ogg"))
        senza_file.passo(musica_giochi.PIENA, False, 0.1)             # il file manca: nessun errore, niente musica
        self.assertIsNone(senza_file._canale)

    def test_la_navigazione_passa_la_schermata_e_la_voce(self):
        progressi_vuoti()
        voce, musica = VoceFinta(), MusicaFinta()
        frasi = comune.Frasi(nome="Sofia")
        nav = gioca.Navigazione(gioca.Inizio(comune.Risorse(), voce, frasi), comune.Risorse(), voce, frasi,
                                musica=musica)
        nav.avanti(0.03)
        self.assertEqual(musica.passi[-1], (musica_giochi.PIENA, False))
        nav.pila.append(suoni.Suoni(comune.Risorse(), voce, frasi))
        voce.parla = True
        nav.avanti(0.03)
        self.assertEqual(musica.passi[-1], (musica_giochi.BASSA, True))

    def test_la_scelta_del_genitore(self):
        m = musica_giochi
        self.assertEqual(m.leggi_musica("accesa = false\nvolume = 7\n"), (False, 7))
        self.assertEqual(m.leggi_musica(""), (True, m.VOLUME_INIZIALE))
        self.assertEqual(m.leggi_musica("non è toml ["), (True, m.VOLUME_INIZIALE))
        self.assertEqual(m.leggi_musica("volume = 99\naccesa = 3"), (True, m.VOLUME_MASSIMO))
        self.assertEqual(m.leggi_musica("volume = 0"), (True, 1))                  # spenta si dice con "accesa"
        for accesa, volume in ((True, 1), (False, 6), (True, 10)):
            self.assertEqual(m.leggi_musica(m.testo_musica(accesa, volume)), (accesa, volume))
        with tempfile.TemporaryDirectory() as cartella:
            file = Path(cartella) / "musica"
            file.write_text("accesa = false\nvolume = 8\n")
            self.assertEqual(m.volume_musica(file), 0)
            file.write_text("accesa = true\nvolume = 8\n")
            self.assertEqual(m.volume_musica(file), 8)
            file.unlink()
            self.assertEqual(m.volume_musica(file), m.VOLUME_INIZIALE)

    def test_il_tema_e_installato_con_la_finestra_del_genitore(self):
        progetto = Path(__file__).resolve().parent.parent
        self.assertTrue(musica_giochi.FILE.is_file())
        self.assertLess(musica_giochi.FILE.stat().st_size, 400_000)        # leggero: va nella chiavetta
        installa = (progetto / "sistema" / "installa.sh").read_text(encoding="utf-8")
        self.assertIn("../musica/tema-giochi.ogg /opt/pixellino-gioca/musica/", installa)
        self.assertIn("musica-giochi /usr/local/bin/musica-giochi", installa)
        self.assertIn("chgrp sudo /etc/giochi/musica", installa)
        self.assertIn("<execute>musica-giochi</execute>", (progetto / "sistema" / "menu-genitore.xml").read_text())
        self.assertIn('["musica-giochi"]', (progetto / "sistema" / "scrivania-genitore").read_text())
