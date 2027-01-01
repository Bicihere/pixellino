"""Test della schermata. Si avviano da questa cartella, con un desktop attivo:

    GIO_USE_VFS=local dbus-run-session -- python3 -m unittest -v

Non aprono finestre e non toccano il timekpr vero: ne usano uno finto su un bus privato.

"Sofia", nelle prove, è un nome di fantasia: il nome vero della bambina lo sceglie il genitore
quando installa Pixellino e resta solo sul suo computer.
"""

import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ["PIXELLINO_GENERE"] = "bambina"   # i test sono scritti per le frasi al femminile

import schermata as s
from gi.repository import Gio, GLib, Gtk


_SILENZIO = mock.patch.object(s, "parla")


def setUpModule():
    # Nessun test deve parlare davvero (sul computer di prova ci può essere una sintesi vocale)
    _SILENZIO.start()


def tearDownModule():
    _SILENZIO.stop()


def attendi(condizione, secondi=5):
    fine = time.monotonic() + secondi
    while not condizione() and time.monotonic() < fine:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.005)
    return condizione()


def app(*comando):
    return s.App("Prova", "🧩", "#FFD166", comando)


class Frasi(unittest.TestCase):
    def test_titolo_con_e_senza_nome(self):
        self.assertEqual(s.titolo_giochi("Sofia"), "Ciao Sofia! A cosa vuoi giocare?")
        self.assertEqual(s.titolo_giochi(""), "A cosa vuoi giocare?")

    def test_nome_dal_nome_completo_dell_account(self):
        utente = mock.Mock(pw_gecos="Sofia,,,")
        with mock.patch.object(s.pwd, "getpwuid", return_value=utente):
            self.assertEqual(s.nome_bambina(), "Sofia")
        with mock.patch.object(s.pwd, "getpwuid", side_effect=KeyError):
            self.assertEqual(s.nome_bambina(), "")

    def test_singolare_e_plurale(self):
        casi = {
            0: "Il tempo è quasi finito",
            59: "Il tempo è quasi finito",
            60: "Ti resta 1 minuto",
            35 * 60 + 59: "Ti restano 35 minuti",
            3600: "Ti resta 1 ora",
            3660: "Ti restano 1 ora e 1 minuto",
            2 * 3600: "Ti restano 2 ore",
            2 * 3600 + 600: "Ti restano 2 ore e 10 minuti",
        }
        for secondi, frase in casi.items():
            self.assertEqual(s.frase_tempo(secondi), frase)

    def test_avvisi_una_volta_sola(self):
        self.assertEqual(s.avviso_da_dare(601, 600), 10)
        self.assertIsNone(s.avviso_da_dare(600, 590))
        self.assertEqual(s.avviso_da_dare(700, 50), 1)
        self.assertIsNone(s.avviso_da_dare(None, 200))
        self.assertIsNone(s.avviso_da_dare(100, 900))  # il genitore ha aggiunto tempo


class Voce(unittest.TestCase):
    def test_festival_in_latin1(self):
        comando = s.comando_festival('Il tempo è "quasi" finito ⏰')
        self.assertEqual(comando[:3], [b"festival", b"-b", b"(voice_lp_diphone)"])
        self.assertEqual(comando[3], '(SayText "Il tempo è  quasi  finito ")'.encode("latin-1"))


class Frasi_di_Pixellino(unittest.TestCase):
    def test_nome_al_posto_giusto(self):
        self.assertEqual(s.con_nome("Ciao {nome}! Sono Pixellino.", "Sofia"), "Ciao Sofia! Sono Pixellino.")
        self.assertEqual(s.con_nome("Ciao {nome}! Sono Pixellino.", ""), "Ciao! Sono Pixellino.")
        self.assertEqual(s.con_nome("Buonasera {nome}, a domani.", ""), "Buonasera, a domani.")

    def test_saluto_secondo_l_ora(self):
        self.assertEqual(s.saluto_per_ora(9), "saluto-mattina")
        self.assertEqual(s.saluto_per_ora(15), "saluto-pomeriggio")
        self.assertEqual(s.saluto_per_ora(20), "saluto-sera")

    def test_frasi_del_progetto(self):
        frasi = s.leggi_frasi()
        for id_frase in ("saluto-mattina", "saluto-pomeriggio", "saluto-sera", "bentornata", "stanco",
                         "tempo-finito", "gioco-non-si-apre", "spegni-domanda", "spegni-ciao", "spegni-no"):
            self.assertTrue(frasi.get(id_frase), id_frase)
        self.assertEqual(s.leggi_frasi(Path("/non/esiste.toml")), {})

    def test_frasi_per_un_bambino(self):
        self.assertEqual(s.leggi_frasi(maschile=True)["bentornata"], "Bentornato {nome}! Vuoi fare un altro gioco?")
        self.assertEqual(s.leggi_frasi(maschile=False)["bentornata"], "Bentornata {nome}! Vuoi fare un altro gioco?")
        self.assertEqual(s.leggi_frasi(maschile=True)["stanco"], s.leggi_frasi(maschile=False)["stanco"])


class Voce_di_Pixellino(unittest.TestCase):
    def test_senza_piper_si_usa_festival(self):
        with tempfile.TemporaryDirectory() as vuota:
            self.assertFalse(s.VocePixellino(Path(vuota)).dici("Ciao"))

    def test_manda_le_frasi_al_programma_della_voce(self):
        import sys
        with tempfile.TemporaryDirectory() as cartella:
            cartella = Path(cartella)
            (cartella / "venv" / "bin").mkdir(parents=True)
            (cartella / "venv" / "bin" / "python").symlink_to(sys.executable)
            ricevuto = cartella / "ricevuto.txt"
            (cartella / "parla.py").write_text(
                "import sys\n"
                f"with open({str(ricevuto)!r}, 'a') as f:\n"
                "    for riga in sys.stdin:\n"
                "        f.write(riga); f.flush()\n"
            )
            voce = s.VocePixellino(cartella)
            self.assertTrue(voce.dici("Ciao Sofia!\nSono   Pixellino."))
            self.assertTrue(voce.dici("Bravissima!"))
            self.assertTrue(attendi(lambda: ricevuto.exists() and ricevuto.read_text().count("\n") == 2))
            self.assertEqual(ricevuto.read_text(), "Ciao Sofia! Sono Pixellino.\nBravissima!\n")
            voce._processo.stdin.close()
            voce._processo.wait(5)


class Elenco(unittest.TestCase):
    def leggi(self, testo):
        with tempfile.TemporaryDirectory() as cartella:
            file = Path(cartella) / "app.toml"
            file.write_text(testo, encoding="utf-8")
            return s.leggi_app(file)

    def test_elenco_fornito(self):
        elenco = s.leggi_app(s.CARTELLA / "app.toml")
        self.assertEqual(len(elenco), 6)
        # nella pagina principale solo Pixellino (e il riquadro "Altri giochi"): gli altri nella seconda pagina
        self.assertEqual([a.nome for a in elenco if not a.altri], ["Gioca con Pixellino"])
        self.assertEqual((elenco[0].nome, elenco[0].comando), ("Gioca con Pixellino", ("gioca-con-pixellino",)))

    def test_errori_comprensibili(self):
        with self.assertRaisesRegex(ValueError, "gioco 1: manca colore, comando"):
            self.leggi('[[app]]\nnome = "A"\nemoji = "B"\n')
        voce = '[[app]]\nnome = "A"\nemoji = "B"\ncolore = "#FFFFFF"\ncomando = ["a"]\n'
        with self.assertRaisesRegex(ValueError, "al massimo 8"):
            self.leggi(voce * 9)

    def test_altri_giochi(self):
        voce = '[[app]]\nnome = "A"\nemoji = "B"\ncolore = "#FFFFFF"\ncomando = ["a"]\n'
        self.assertFalse(self.leggi(voce)[0].altri)
        self.assertTrue(self.leggi(voce + "altri = true\n")[0].altri)
        with self.assertRaisesRegex(ValueError, "gioco 1: altri deve essere true o false"):
            self.leggi(voce + 'altri = "sì"\n')
        # al massimo 8 per pagina: 8 nella principale e 8 negli altri vanno bene, 9 no
        self.assertEqual(len(self.leggi(voce * 8 + (voce + "altri = true\n") * 8)), 16)
        with self.assertRaisesRegex(ValueError, "al massimo 8 giochi in Altri giochi"):
            self.leggi((voce + "altri = true\n") * 9)

    def test_tasto_casa(self):
        voce = '[[app]]\nnome = "A"\nemoji = "B"\ncolore = "#FFFFFF"\ncomando = ["a"]\n'
        self.assertFalse(self.leggi(voce)[0].tasto_casa)
        self.assertTrue(self.leggi(voce + "tasto_casa = true\n")[0].tasto_casa)
        with self.assertRaisesRegex(ValueError, "gioco 1: tasto_casa deve essere true o false"):
            self.leggi(voce + 'tasto_casa = "sì"\n')
        elenco = {a.nome: a.tasto_casa for a in s.leggi_app(s.CARTELLA / "app.toml")}
        self.assertNotIn("Regioni d'Italia", elenco)            # le carte di KGeography: c'è Esplora l'Italia


@mock.patch.object(s, "parla")
class Pagine(unittest.TestCase):
    def crea(self, elenco, prova=True):
        schermata = s.Schermata(elenco, prova, 1280)
        schermata.show_all()
        return schermata

    def test_apre_e_torna_ai_giochi(self, _parla):
        schermata = self.crea([])
        schermata.apri(app("sleep", "0.2"))
        self.assertEqual(schermata.get_visible_child_name(), "attesa")
        prima = schermata.avviata
        schermata.apri(app("sleep", "9"))  # doppio clic: ignorato
        self.assertIs(schermata.avviata, prima)
        self.assertTrue(attendi(lambda: schermata.avviata is None))
        self.assertEqual(schermata.get_visible_child_name(), "giochi")

    def test_tasto_casa_chiude_il_gioco(self, _parla):
        with tempfile.TemporaryDirectory() as cartella:
            file = Path(cartella) / "pid"
            # un gioco che avvia a sua volta un altro processo: si chiudono tutti e due
            gioco = s.App("Prova", "🧩", "#FFD166", ("sh", "-c", f'sleep 60 & echo $! > "{file}"; wait'), True)
            schermata = self.crea([])
            schermata.apri(gioco)
            self.assertTrue(schermata._tasto_casa.get_visible())
            self.assertTrue(attendi(lambda: file.exists() and file.read_text().strip()))
            figlio = Path("/proc") / file.read_text().strip()
            schermata.chiudi_gioco()
            self.assertTrue(attendi(lambda: schermata.avviata is None))
            self.assertEqual(schermata.get_visible_child_name(), "giochi")  # non "errore": l'ha chiuso lei
            self.assertFalse(schermata._tasto_casa.get_visible())
            self.assertTrue(attendi(lambda: not figlio.exists()), "il processo avviato dal gioco è rimasto")

    def test_senza_tasto_casa(self, _parla):
        schermata = self.crea([])
        schermata.apri(app("sleep", "0.2"))
        self.assertIsNone(schermata._tasto_casa)
        self.assertTrue(attendi(lambda: schermata.avviata is None))

    def test_gioco_che_non_si_apre(self, _parla):
        for comando in ("false", "programma-che-non-esiste"):
            schermata = self.crea([])
            schermata.apri(app(comando))
            self.assertTrue(attendi(lambda: schermata.get_visible_child_name() == "errore"), comando)
            self.assertIsNone(schermata.avviata)

    def test_gioco_in_italiano(self, _parla):
        with tempfile.TemporaryDirectory() as cartella:
            file = Path(cartella) / "lingua"
            with mock.patch.dict(s.os.environ, {"LANG": "en_US.UTF-8", "LC_ALL": "C"}):
                schermata = self.crea([])
                schermata.apri(app("sh", "-c", f'echo "$LANG $LANGUAGE [$LC_ALL]" > "{file}"'))
            self.assertTrue(attendi(lambda: schermata.avviata is None))
            self.assertEqual(file.read_text().strip(), "it_IT.UTF-8 it []")

    def test_giochi_non_installati_nascosti(self, _parla):
        def riquadri(elemento):
            if isinstance(elemento, Gtk.Button):
                return int(elemento.get_style_context().has_class("riquadro"))
            return sum(map(riquadri, elemento.get_children())) if isinstance(elemento, Gtk.Container) else 0

        elenco = [app("sh"), app("programma-che-non-esiste")]
        self.assertEqual(riquadri(self.crea(elenco, prova=False)), 1)
        self.assertEqual(riquadri(self.crea(elenco, prova=True)), 2)

    def test_pagina_altri_giochi(self, parla):
        def riquadri(elemento):
            if isinstance(elemento, Gtk.Button):
                return [elemento.get_accessible().get_name()] if elemento.get_style_context().has_class("riquadro") else []
            if isinstance(elemento, Gtk.Container):
                return [n for figlio in elemento.get_children() for n in riquadri(figlio)]
            return []

        pixellino = s.App("Pixellino", "🎮", "#FFC8DD", ("sleep", "5"))
        disegno = s.App("Disegno", "🎨", "#F7A6B8", ("sleep", "0.2"), altri=True)
        numeri = s.App("Numeri", "🔢", "#9BD1F5", ("sleep", "5"), altri=True)
        schermata = self.crea([pixellino, disegno, numeri])
        facce = schermata.facce
        self.assertEqual(facce.get_visible_child_name(), "principali")
        self.assertEqual(sorted(riquadri(facce.get_child_by_name("principali"))), ["Altri giochi", "Pixellino"])
        self.assertEqual(sorted(riquadri(facce.get_child_by_name("altri"))), ["Disegno", "Numeri"])
        self.assertFalse(schermata.indietro.get_visible())
        parla.reset_mock()
        schermata.mostra_altri()
        self.assertEqual(facce.get_visible_child_name(), "altri")
        self.assertTrue(schermata.indietro.get_visible())
        self.assertEqual(schermata._titolo.get_text(), "Altri giochi")
        parla.assert_called_once_with(s.con_nome(schermata.frasi["altri-giochi"], ""))
        # chiuso un gioco degli altri, si torna agli altri giochi
        schermata.apri(disegno)
        self.assertTrue(attendi(lambda: schermata.avviata is None))
        self.assertEqual(schermata.get_visible_child_name(), "giochi")
        self.assertEqual(facce.get_visible_child_name(), "altri")
        schermata.indietro.clicked()
        self.assertEqual(facce.get_visible_child_name(), "principali")
        self.assertFalse(schermata.indietro.get_visible())
        self.assertEqual(schermata._titolo.get_text(), s.titolo_giochi(schermata._nome))

    def test_senza_altri_giochi_niente_riquadro(self, _parla):
        schermata = self.crea([app("sleep", "1")])
        self.assertIsInstance(schermata.facce.get_child_by_name("principali"), Gtk.Grid)
        self.assertEqual(len(schermata.facce.get_child_by_name("principali").get_children()), 1)

    def test_avviso_parlato(self, parla):
        schermata = self.crea([])
        parla.reset_mock()  # il saluto all'avvio
        for secondi in (620, 598, 590):
            schermata.aggiorna_tempo(secondi)
        parla.assert_called_once()
        detto = parla.call_args.args[0]
        self.assertTrue(detto.startswith("Ti restano 10 minuti."), detto)
        self.assertIn("stanco", detto)  # ai 10 minuti Pixellino dice anche che è stanco
        schermata.aggiorna_tempo(298)
        self.assertEqual(parla.call_args.args[0], "Ti restano 5 minuti")

    def test_avviso_sopra_il_gioco(self, _parla):
        schermata = self.crea([])
        schermata.aggiorna_tempo(620)
        self.assertIsNone(schermata._avviso)
        schermata.aggiorna_tempo(598)
        self.assertTrue(schermata._avviso.get_visible())
        self.assertEqual(schermata._avviso._testo.get_text(), "⏰ Ti restano 10 minuti")
        self.assertTrue(schermata._avviso._timer)  # sparisce da solo
        schermata.aggiorna_tempo(320)
        schermata.aggiorna_tempo(290)  # soglia dei 5 minuti vista in ritardo
        self.assertEqual(schermata._avviso._testo.get_text(), "⏰ Ti restano 5 minuti")
        schermata.aggiorna_tempo(61)
        schermata.aggiorna_tempo(58)
        self.assertEqual(schermata._avviso._testo.get_text(), "⏰ Ti resta 1 minuto")
        self.assertTrue(schermata._avviso.get_visible())
        self.assertFalse(schermata._avviso._timer)  # l'ultimo minuto resta fino alla fine
        schermata.aggiorna_tempo(40)
        self.assertEqual(schermata._avviso._testo.get_text(), "⏰ Il tempo è quasi finito")
        schermata.aggiorna_tempo(900)  # il genitore aggiunge tempo
        self.assertFalse(schermata._avviso.get_visible())

    def test_tempo_finito(self, _parla):
        schermata = self.crea([])
        schermata.aggiorna_tempo(30)
        self.assertEqual(schermata.get_visible_child_name(), "giochi")
        schermata.aggiorna_tempo(0)
        self.assertEqual(schermata.get_visible_child_name(), "finito")
        schermata.apri(app("sleep", "0.2"))  # un gioco aperto prima: chiuso, si torna al saluto
        self.assertTrue(attendi(lambda: schermata.avviata is None))
        self.assertEqual(schermata.get_visible_child_name(), "finito")
        schermata.aggiorna_tempo(600)  # il genitore aggiunge tempo
        self.assertEqual(schermata.get_visible_child_name(), "giochi")
        schermata.aggiorna_tempo(0)
        schermata.aggiorna_tempo(None)  # timekpr non risponde più: non si blocca la bambina
        self.assertEqual(schermata.get_visible_child_name(), "giochi")

    def test_tempo_finito_chiude_il_gioco_e_resta_la_buonanotte(self, parla):
        schermata = self.crea([])
        schermata.aggiorna_tempo(120)
        # un gioco che ignora la richiesta normale di chiudersi: dopo 5 secondi lo si chiude d'autorità
        schermata.apri(app("sh", "-c", 'trap "" TERM; sleep 60'))
        self.assertIsNotNone(schermata.avviata)
        schermata.aggiorna_tempo(0)
        self.assertTrue(attendi(lambda: schermata.avviata is None, 8), "il gioco è rimasto aperto")
        self.assertEqual(schermata.get_visible_child_name(), "finito")
        self.assertTrue(any("vado a dormire" in c.args[0] for c in parla.call_args_list))
        schermata.apri(app("sleep", "5"))                       # a tempo finito i giochi non si aprono
        self.assertIsNone(schermata.avviata)
        parla.reset_mock()
        schermata._chiedi_spegni()
        schermata._non_spegnere()
        self.assertEqual(schermata.get_visible_child_name(), "finito")
        self.assertNotIn("Evviva", " ".join(c.args[0] for c in parla.call_args_list))

    def test_buonanotte_alla_scadenza_esatta(self, _parla):
        schermata = self.crea([])
        schermata.aggiorna_tempo(2)                              # ultimi secondi: conto alla rovescia
        self.assertEqual(schermata.get_visible_child_name(), "giochi")
        self.assertTrue(attendi(lambda: schermata.get_visible_child_name() == "finito", 4))
        schermata.aggiorna_tempo(600)                            # il genitore aggiunge tempo
        self.assertEqual(schermata.get_visible_child_name(), "giochi")
        self.assertIsNone(schermata._scadenza)

    def test_spegni_in_prova_non_spegne(self, _parla):
        with mock.patch.object(s.subprocess, "Popen") as avvia:
            self.crea([])._spegni()
            self.assertFalse(attendi(lambda: avvia.called, 3))
            self.crea([], prova=False)._spegni()
            avvia.assert_not_called()  # prima Pixellino saluta
            self.assertTrue(attendi(lambda: avvia.called, 4))
            avvia.assert_called_once_with(["systemctl", "poweroff"])

    def test_pixellino_parla_nei_momenti_giusti(self, parla):
        detto = lambda: [c.args[0] for c in parla.call_args_list]  # noqa: E731
        schermata = self.crea([])
        self.assertIn("Sono Pixellino", detto()[0])                 # il saluto all'avvio
        parla.reset_mock()
        schermata.apri(app("sleep", "0.2"))
        self.assertTrue(attendi(lambda: schermata.avviata is None))
        bentornata = s.con_nome(schermata.frasi["bentornata"], schermata._nome)
        self.assertEqual(detto(), ["Prova", bentornata])
        self.assertEqual(s.con_nome(schermata.frasi["bentornata"], "Sofia"), "Bentornata Sofia! Vuoi fare un altro gioco?")
        parla.reset_mock()
        schermata.apri(app("false"))
        self.assertTrue(attendi(lambda: schermata.get_visible_child_name() == "errore"))
        self.assertIn("non si apre", detto()[-1])
        parla.reset_mock()
        schermata.torna()
        schermata._chiedi_spegni()
        schermata._non_spegnere()
        self.assertEqual(detto(), ["Vuoi spegnere il computer?", "Evviva, giochiamo ancora!"])
        parla.reset_mock()
        schermata.aggiorna_tempo(0)
        self.assertIn("vado a dormire", detto()[-1])

    def test_nome_del_gioco_con_il_mouse_fermo(self, parla):
        gioco = app("sleep", "5")
        schermata = self.crea([gioco])
        parla.reset_mock()
        schermata._mouse_sopra(gioco)
        schermata._mouse_via()                                    # passato senza fermarsi: niente
        self.assertFalse(attendi(lambda: parla.called, 1))
        schermata._mouse_sopra(gioco)
        self.assertTrue(attendi(lambda: parla.called, 2))
        parla.assert_called_once_with("Prova!")


INTERFACCIA = """<node><interface name="com.timekpr.server.user.limits">
  <method name="requestTimeLeft"><arg type="s" direction="in"/>
    <arg type="i" direction="out"/><arg type="s" direction="out"/></method>
  <method name="requestTimeLimits"><arg type="s" direction="in"/>
    <arg type="i" direction="out"/><arg type="s" direction="out"/></method>
</interface></node>"""


@mock.patch.object(s, "parla")
class ChiGioca(unittest.TestCase):
    """Più bambini sullo stesso computer: "Chi gioca?" prima della schermata dei giochi."""
    BAMBINI = [("bambina", "Sofia", "bambina"), ("gioca2", "Luca", "bambino")]

    def crea(self, bambini, account="bambina"):
        schermata = s.Schermata([], True, 1280, bambini=bambini, account=account)
        schermata.show_all()
        attendi(lambda: False, 0.1)                       # la pagina "chi" arriva appena si vede la finestra
        return schermata

    def test_con_un_solo_bambino_non_si_chiede(self, parla):
        schermata = self.crea(self.BAMBINI[:1])
        self.assertIsNone(schermata.get_child_by_name("chi"))
        self.assertEqual(schermata.get_visible_child_name(), "giochi")
        self.assertIn("Sono Pixellino", parla.call_args_list[0].args[0])      # il saluto di sempre

    def test_con_due_bambini_prima_chi_gioca(self, parla):
        schermata = self.crea(self.BAMBINI)
        self.assertEqual(schermata.get_visible_child_name(), "chi")
        self.assertIn("Chi gioca con me", parla.call_args_list[0].args[0])
        parla.reset_mock()
        schermata.scegli("bambina")                       # è questo account: si gioca qui, con il saluto
        self.assertEqual(schermata.get_visible_child_name(), "giochi")
        self.assertIn("Sono Pixellino", parla.call_args_list[-1].args[0])
        schermata.mostra_chi()                            # il pulsante "Chi gioca?" nella testata
        self.assertEqual(schermata.get_visible_child_name(), "chi")

    def test_un_altro_bambino_riparte_nel_suo_account(self, _parla):
        schermata = s.Schermata([], False, 1280, bambini=self.BAMBINI, account="bambina")
        schermata.show_all()
        with mock.patch.object(s.Gio.Subprocess, "new", side_effect=s.GLib.Error("pkexec non c'è")) as nuovo:
            schermata.scegli("gioca2")
        self.assertEqual(nuovo.call_args.args[0], s.CAMBIA_GIOCATORE + ["gioca2"])
        self.assertEqual(schermata.get_visible_child_name(), "chi")            # non è riuscito: si riprova
        self.assertTrue(schermata._chi_errore.get_visible())

    def test_tempo_finito_mentre_si_sceglie(self, parla):
        """Finito il tempo di questo account: la buonanotte si dice solo se si sceglie lui."""
        schermata = self.crea(self.BAMBINI)
        parla.reset_mock()
        schermata.aggiorna_tempo(0)
        self.assertEqual(schermata.get_visible_child_name(), "chi")
        self.assertEqual(parla.call_args_list, [])
        schermata.scegli("bambina")
        self.assertEqual(schermata.get_visible_child_name(), "finito")
        self.assertIn("finito", parla.call_args_list[-1].args[0])

    def test_colori_per_bambino_e_bambina(self, _parla):
        """Azzurro per i bambini, rosa per le bambine, qualunque sia l'ordine."""
        bambini = [("gioca2", "Luca", "bambino"), ("bambina", "Sofia", "bambina"), ("gioca3", "Leo", "bambino")]
        colori = []
        vero = s.colora

        def annota(elemento, colore):
            if elemento.get_style_context().has_class("riquadro"):
                colori.append(colore)
            vero(elemento, colore)

        with mock.patch.object(s, "colora", annota):
            s.Schermata([], True, 1280, bambini=bambini, account="bambina")
        azzurro, rosa = s.COLORI_BAMBINI["bambino"], s.COLORI_BAMBINI["bambina"]
        self.assertEqual(colori, [azzurro, rosa, azzurro])

    def test_i_bambini_del_computer(self, _parla):
        with mock.patch.object(s, "account_giochi", None):
            self.assertEqual(s.bambini_del_computer(), [])
        finto = mock.Mock(elenco=lambda: ["bambina", "gioca2"], nome_da_mostrare=lambda a: a.upper(),
                          genere=lambda a: "bambino" if a == "gioca2" else "bambina")
        with mock.patch.object(s, "account_giochi", finto):
            self.assertEqual(s.bambini_del_computer(),
                             [("bambina", "BAMBINA", "bambina"), ("gioca2", "GIOCA2", "bambino")])


@mock.patch.object(s, "parla")
class Live(unittest.TestCase):
    """Dalla chiavetta live: si prova, e il pulsante "Installa Pixellino" apre l'installatore."""

    def test_sul_computer_installato_niente_pulsante(self, _parla):
        schermata = s.Schermata([], True, 1280, bambini=[], account="bambina", live=False)
        self.assertIsNone(schermata.get_child_by_name("installa"))

    def test_dalla_chiavetta_chiede_e_poi_apre(self, _parla):
        schermata = s.Schermata([], False, 1280, bambini=[], account="bambina", live=True)
        schermata.show_all()
        schermata.chiedi_installa()
        self.assertEqual(schermata.get_visible_child_name(), "installa")
        schermata.torna()                                  # "No, gioco ancora"
        self.assertEqual(schermata.get_visible_child_name(), "giochi")
        with mock.patch.object(s.Gio.Subprocess, "new", side_effect=s.GLib.Error("pkexec non c'è")) as nuovo:
            schermata._apri_installatore()
        self.assertEqual(nuovo.call_args.args[0], s.INSTALLA)
        self.assertEqual(schermata.get_visible_child_name(), "installa")       # non si apre: lo dice
        self.assertTrue(schermata._installa_errore.get_visible())

    def test_mentre_si_apre_la_pagina_dice_di_aspettare(self, _parla):
        schermata = s.Schermata([], False, 1280, bambini=[], account="bambina", live=True)
        schermata.show_all()
        schermata.chiedi_installa()
        processo = mock.Mock()
        with mock.patch.object(s.Gio.Subprocess, "new", return_value=processo):
            schermata._apri_installatore()
        self.assertEqual(schermata.get_visible_child_name(), "attesa")         # non torna subito ai giochi
        self.assertIn("Preparo l'installazione", schermata._attesa.get_text())
        fatto = processo.communicate_utf8_async.call_args.args[2]
        for esito, pagina in ((3, "giochi"), (0, "giochi"), (1, "installa")):
            with self.subTest(esito=esito):
                schermata.set_visible_child_name("attesa")
                processo.communicate_utf8_finish.return_value = (True, "", "")
                processo.get_exit_status.return_value = esito
                fatto(processo, None)
                self.assertEqual(schermata.get_visible_child_name(), pagina)

    def test_con_la_voce_installa_del_menu_si_apre_subito(self, _parla):
        with mock.patch.object(s, "INSTALLA_SUBITO", mock.Mock(exists=lambda: True)), \
                mock.patch.object(s.Schermata, "_apri_installatore") as apri:
            schermata = s.Schermata([], False, 1280, bambini=[], account="bambina", live=True)
            schermata.show_all()
            attendi(lambda: apri.called, 1)
        apri.assert_called_once()

    def test_con_la_voce_togli_del_menu_si_apre_togli_pixellino(self, _parla):
        with mock.patch.object(s, "TOGLI_SUBITO", mock.Mock(exists=lambda: True)), \
                mock.patch.object(s, "INSTALLA_SUBITO", mock.Mock(exists=lambda: False)):
            schermata = s.Schermata([], False, 1280, bambini=[], account="bambina", live=True)
            schermata.show_all()
            processo = mock.Mock()
            with mock.patch.object(s.Gio.Subprocess, "new", return_value=processo) as nuovo:
                attendi(lambda: nuovo.called, 1)
        self.assertEqual(nuovo.call_args.args[0], s.TOGLI)
        self.assertEqual(schermata.get_visible_child_name(), "attesa")
        fatto = processo.communicate_utf8_async.call_args.args[2]
        processo.communicate_utf8_finish.return_value = (True, "", "")
        processo.get_exit_status.return_value = 3
        fatto(processo, None)
        self.assertEqual(schermata.get_visible_child_name(), "giochi")      # le finestre hanno già detto tutto


class FuoriOrario(unittest.TestCase):
    """Fuori dall'orario permesso la pagina dice perché non si gioca (richiesta del genitore, 28 dicembre)."""

    def test_il_perche(self):
        ore = lambda o: o * 3600
        orario = [(ore(15), ore(19))]
        self.assertEqual(s.perche_non_si_gioca(orario, ore(10), None), ("presto", ore(15)))
        self.assertEqual(s.perche_non_si_gioca(orario, ore(10), 1800), ("presto", ore(15)))
        self.assertEqual(s.perche_non_si_gioca(orario, ore(10), 0), ("finito", None))   # minuti già usati
        self.assertEqual(s.perche_non_si_gioca(orario, ore(16), 0), ("finito", None))   # dentro l'orario
        self.assertEqual(s.perche_non_si_gioca(orario, ore(21), 1800), ("tardi", None))
        due = [(ore(16), ore(18)), (ore(8), ore(9))]                                       # due fasce
        self.assertEqual(s.perche_non_si_gioca(due, ore(12), 600), ("presto", ore(16)))
        self.assertEqual(s.perche_non_si_gioca(None, ore(12), 600), ("finito", None))   # orario non ancora arrivato
        self.assertEqual(s.ora_da_secondi(ore(15) + 1800), "15:30")

    def test_l_orario_di_timekpr(self):
        limiti = {"1": {"LIMITD": 1800, "INTERVALS": [[28800, 72000, False]]}, "6": {"LIMITD": 3600, "INTERVALS": []},
                  "LIMITW": 0}
        self.assertEqual(s.orario_da_timekpr(limiti), {1: [(28800, 72000)], 6: []})

    def test_la_pagina_secondo_il_perche(self):
        import datetime
        with mock.patch.object(s, "parla") as parla:
            schermata = s.Schermata([], True, 1280)
            schermata.show_all()
            adesso = datetime.datetime.now()
            ora = adesso.hour * 3600
            schermata.imposta_orario({adesso.isoweekday(): [(ora + 7200, min(86400, ora + 10800))]})
            schermata.aggiorna_tempo(0)
            if ora + 7200 < 86400:                                   # (dopo le 22 non c'è un "più tardi")
                self.assertEqual(schermata.perche, "presto")
                self.assertEqual(schermata.get_visible_child_name(), "finito")
                self.assertIn(f"dalle {s.ora_da_secondi(ora + 7200)}", schermata._fuori_righe[1].get_text())
                self.assertIn("non è l'ora di giocare", parla.call_args[0][0])
            schermata.aggiorna_tempo(600)                            # arriva l'ora: si torna ai giochi
            self.assertEqual(schermata.get_visible_child_name(), "giochi")
            schermata.imposta_orario({adesso.isoweekday(): [(0, max(60, ora - 60))]})
            schermata.aggiorna_tempo(0)
            self.assertEqual(schermata.perche, "tardi")
            self.assertIn("È tardi", parla.call_args[0][0])
            schermata.imposta_orario({adesso.isoweekday(): [(0, 86400)]})   # il genitore allunga l'orario
            self.assertEqual(schermata.perche, "finito")
            self.assertEqual(schermata._fuori_righe[0].get_text(), "Il tempo per giocare è finito.")

    def test_l_orario_dal_bus(self):
        indirizzo = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION)
        opzioni = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
        server, cliente = (Gio.DBusConnection.new_for_address_sync(indirizzo, opzioni) for _ in range(2))
        self.addCleanup(server.close_sync, None)            # libera il nome per il test del tempo
        percorso = "/com/timekpr/server/user/bambina"

        def rispondi(_bus, _chi, _percorso, _interfaccia, metodo, _parametri, invito):
            if metodo == "requestTimeLimits":
                giorno = {"LIMITD": GLib.Variant("i", 1800), "INTERVALS": GLib.Variant("aai", [[54000, 68400, 0]])}
                server.emit_signal(None, percorso, "com.timekpr.server.user.limits", "timeLimits",
                                   GLib.Variant("(sa{sa{sv}})", ("low", {"3": giorno})))
            else:
                server.emit_signal(None, percorso, "com.timekpr.server.user.limits", "timeLeft",
                                   GLib.Variant("(sa{si})", ("low", {"LEFT": 0, "LEFTD": 900})))
            invito.return_value(GLib.Variant("(is)", (0, "")))

        nodo = Gio.DBusNodeInfo.new_for_xml(INTERFACCIA)
        server.register_object("/com/timekpr/server", nodo.interfaces[0], rispondi, None, None)
        preso = []
        Gio.bus_own_name_on_connection(server, "com.timekpr.server", Gio.BusNameOwnerFlags.NONE,
                                       lambda *_: preso.append(1), None)
        self.assertTrue(attendi(lambda: preso), "il finto timekpr non è partito")
        orari, oggi, tempi = [], [], []
        s.TempoTimekpr(tempi.append, bus=cliente, utente="bambina", quando_orario=orari.append,
                       quando_oggi=oggi.append)
        self.assertTrue(attendi(lambda: orari and tempi))
        self.assertEqual(orari[0], {3: [(54000, 68400)]})
        self.assertEqual((oggi[0], tempi[0]), (900, 0))


class Orologio(unittest.TestCase):
    """L'orologio del tempo che resta, sopra i giochi (richiesta del genitore, 28 dicembre)."""

    def colore(self, secondi, x, y, lato=100):
        import cairo
        superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, lato, lato)
        s.disegna_orologio(cairo.Context(superficie), lato, secondi)
        superficie.flush()
        dati = superficie.get_data()
        b, g, r, _a = dati[y * superficie.get_stride() + x * 4: y * superficie.get_stride() + x * 4 + 4]
        return r, g, b

    def test_lo_spicchio_del_tempo_che_resta(self):
        bianco = (255, 255, 255)
        self.assertEqual(self.colore(900, 30, 30), bianco)                 # 15 minuti: da 12 a 3, a sinistra niente
        self.assertEqual(self.colore(900, 72, 40), (6, 214, 160))          # e a destra in alto verde
        self.assertEqual(self.colore(3300, 30, 30), (6, 214, 160))         # 55 minuti: quasi tutto
        self.assertEqual(self.colore(480, 56, 24), (255, 183, 3))          # 8 minuti: arancione
        self.assertEqual(self.colore(240, 54, 25), (239, 71, 111))         # 4 minuti: rosso
        self.assertEqual(self.colore(0, 56, 24), bianco)                   # finito: niente spicchio
        self.assertEqual(self.colore(5400, 30, 30), (6, 214, 160))         # più di un'ora: tutto pieno (e "+1 h")

    def test_c_e_solo_mentre_si_gioca(self, ):
        with mock.patch.object(s, "parla"):
            schermata = s.Schermata([], True, 1280)
            schermata.show_all()
            schermata.aggiorna_tempo(1800)
            self.assertIsNone(schermata._orologio)                         # nella schermata: la scritta basta
            schermata.apri(app("sleep", "0.5"))
            self.assertTrue(schermata._orologio.get_visible())
            self.assertEqual(schermata._orologio.secondi_adesso(), 1800)
            schermata.aggiorna_tempo(1770)
            self.assertEqual(schermata._orologio.secondi_adesso(), 1770)
            schermata.aggiorna_tempo(None)                                 # nessun limite: niente orologio
            self.assertFalse(schermata._orologio.get_visible())
            schermata.aggiorna_tempo(600)
            self.assertTrue(schermata._orologio.get_visible())
            self.assertTrue(attendi(lambda: schermata.avviata is None))
            self.assertFalse(schermata._orologio.get_visible())            # gioco chiuso: sparisce


class Timekpr(unittest.TestCase):
    def test_tempo_dal_bus(self):
        indirizzo = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION)
        opzioni = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
        server, cliente = (
            Gio.DBusConnection.new_for_address_sync(indirizzo, opzioni) for _ in range(2)
        )
        valori = {"LEFT": 1500}

        def rispondi(_bus, _chi, _percorso, _interfaccia, _metodo, parametri, invito):
            self.assertEqual(parametri.unpack(), ("anna-maria.r",))
            server.emit_signal(
                None, "/com/timekpr/server/user/annamariar", "com.timekpr.server.user.limits", "timeLeft",
                GLib.Variant("(sa{si})", ("low", valori)),
            )
            invito.return_value(GLib.Variant("(is)", (0, "")))

        nodo = Gio.DBusNodeInfo.new_for_xml(INTERFACCIA)
        server.register_object("/com/timekpr/server", nodo.interfaces[0], rispondi, None, None)
        preso = []
        Gio.bus_own_name_on_connection(
            server, "com.timekpr.server", Gio.BusNameOwnerFlags.NONE, lambda *_: preso.append(1), None
        )
        self.assertTrue(attendi(lambda: preso), "il finto timekpr non è partito")

        ricevuti = []
        tempo = s.TempoTimekpr(ricevuti.append, bus=cliente, utente="anna-maria.r")
        self.assertTrue(attendi(lambda: ricevuti))
        self.assertEqual(ricevuti, [1500])

        valori["TNL"] = 1
        tempo._chiedi()
        self.assertTrue(attendi(lambda: len(ricevuti) == 2))
        self.assertIsNone(ricevuti[1])



class PixellinoTest(unittest.TestCase):
    def test_espressione_secondo_il_tempo(self):
        self.assertEqual(s.espressione_pixellino(None, False), "normale")       # nessun limite
        self.assertEqual(s.espressione_pixellino(25 * 60, False), "normale")
        self.assertEqual(s.espressione_pixellino(10 * 60, False), "stanco")
        self.assertEqual(s.espressione_pixellino(30, False), "stanco")
        self.assertEqual(s.espressione_pixellino(0, True), "dorme")

    def test_fotogrammi_battito_e_saluto(self):
        p = s.Pixellino()
        self.assertTrue(p._immagini, "mancano i fotogrammi in grafica/schermata")
        self.assertEqual(p.fotogramma(), "normale")
        p._battito()
        self.assertEqual(p.fotogramma(), "chiusi")
        self.assertTrue(attendi(lambda: p.fotogramma() == "normale", 2))
        p.saluta(volte=1)
        self.assertTrue(attendi(lambda: p.fotogramma() == "braccio-giu", 2))
        self.assertTrue(attendi(lambda: p.fotogramma() == "normale", 2))
        p.imposta("dorme")
        p._battito()
        self.assertEqual(p.fotogramma(), "dorme")    # chi dorme non sbatte le palpebre

    def test_senza_fotogrammi_non_si_vede_e_non_si_rompe(self):
        with tempfile.TemporaryDirectory() as vuota:
            p = s.Pixellino(Path(vuota))
            self.assertTrue(p.get_no_show_all())
            p.saluta()
            p.imposta("stanco")
            self.assertEqual(p.fotogramma(), "stanco")

    def test_animato_salto_e_saluto_tornano_normali(self):
        p = s.PixellinoAnimato(caso=s.random.Random(1))
        self.assertTrue(p._immagini, "mancano i fotogrammi in grafica/schermata")
        self.assertEqual(set(p._immagini), set(s.PixellinoAnimato.FOTOGRAMMI))
        p.salta()
        visti = [p.fotogramma()]
        for _ in range(7):
            p.avanza()
            visti.append(p.fotogramma())
        self.assertEqual(visti[:7], ["piegato", "piegato", "salto", "salto", "salto", "piegato", "piegato"])
        self.assertNotIn(visti[-1], ("piegato", "salto"))
        p.saluta(volte=1)
        self.assertEqual([p.fotogramma() for _ in range(1)], ["braccio-giu"])

    def test_animato_cammina_fino_alla_meta(self):
        p = s.PixellinoAnimato(caso=s.random.Random(1))
        p._limite = lambda: 800.0
        p.x, p._meta, p.stato = 400.0, 100.0, "cammina"
        passi = set()
        for _ in range(60):
            p.avanza()
            passi.add(p.fotogramma())
            if p.stato == "fermo":
                break
        self.assertEqual(p.x, 100.0)
        self.assertEqual(p.verso, -1)                       # verso sinistra: disegno specchiato
        self.assertTrue({"passo-1", "passo-2"} <= passi)

    def test_animato_stanco_sta_fermo_con_le_braccia_giu(self):
        p = s.PixellinoAnimato(caso=s.random.Random(1))
        p._limite = lambda: 800.0
        p.x, p._meta, p.stato = 400.0, 100.0, "cammina"
        p.imposta("stanco")
        for _ in range(100):
            p.avanza()
            self.assertIn(p.fotogramma(), ("stanco", "chiusi-giu"))
        self.assertEqual(p.x, 400.0)

    def test_animato_clic_e_pausa(self):
        cliccato = []
        p = s.PixellinoAnimato(quando_cliccato=lambda: cliccato.append(1), caso=s.random.Random(1))
        evento = mock.Mock(x=10.0)
        self.assertTrue(p._clic(p, evento))
        self.assertEqual((cliccato, p.fotogramma()), ([1], "piegato"))
        evento.x = p.larghezza_disegno + 50                   # accanto a Pixellino: niente
        self.assertFalse(p._clic(p, evento))
        p.pausa(True)
        prima = (p.fotogramma(), p.x)
        p._tick()
        self.assertEqual((p.fotogramma(), p.x), prima)

    def test_la_schermata_lo_fa_stancare_e_dormire(self):
        schermata = s.Schermata([app("true")], prova=True, larghezza=1280)
        schermata.aggiorna_tempo(30 * 60)
        self.assertEqual(schermata.pixellino.espressione, "normale")
        schermata.aggiorna_tempo(9 * 60)
        self.assertEqual(schermata.pixellino.espressione, "stanco")
        schermata.aggiorna_tempo(0)
        self.assertEqual(schermata.pixellino.espressione, "dorme")


if __name__ == "__main__":
    unittest.main()
