"""Test di tempo-bambina (il pannello del tempo del genitore), con il timekpra finto (finto-timekpra).

Dalla cartella sistema:  python3 -m unittest -v test_tempo_bambina
"""

import datetime
import importlib.machinery
import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent


def carica(nome: str):
    caricatore = importlib.machinery.SourceFileLoader(nome.replace("-", "_"), str(QUI / nome))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader(caricatore.name, caricatore))
    caricatore.exec_module(modulo)
    return modulo


tb = carica("tempo-bambina")
OGGI = datetime.date.today()
G = OGGI.isoweekday()


def ore(ora: int, minuto: int = 0) -> int:
    return ora * 3600 + minuto * 60


class TestOrari(unittest.TestCase):
    def test_ore_intere(self):
        self.assertEqual(tb.orario_per_timekpr(8 * 60, 20 * 60), "8;9;10;11;12;13;14;15;16;17;18;19")
        self.assertEqual(tb.orario_da_timekpr("8;9;10;11;12;13;14;15;16;17;18;19"), (480, 1200, True))

    def test_mezze_ore(self):
        testo = tb.orario_per_timekpr(8 * 60 + 30, 20 * 60 + 30)
        self.assertEqual(testo, "8[30-60];9;10;11;12;13;14;15;16;17;18;19;20[0-30]")
        self.assertEqual(tb.orario_da_timekpr(testo), (510, 1230, True))

    def test_dentro_un_ora_e_giorno_intero(self):
        self.assertEqual(tb.orario_per_timekpr(20 * 60, 20 * 60 + 30), "20[0-30]")
        self.assertEqual(tb.orario_per_timekpr(0, 1440), ";".join(str(h) for h in range(24)))
        self.assertEqual(tb.orario_da_timekpr(";".join(str(h) for h in range(24))), (0, 1440, True))

    def test_piu_fasce_e_infinito(self):
        self.assertEqual(tb.orario_da_timekpr("8;9;15;16"), (480, 1020, False))
        self.assertEqual(tb.orario_da_timekpr("8;!9;10"), (480, 660, False))
        self.assertIsNone(tb.orario_da_timekpr(""))
        self.assertIsNone(tb.orario_da_timekpr("otto"))

    def test_testi(self):
        self.assertEqual(tb.ora(510), "8:30")
        self.assertEqual(tb.ora(1440), "24:00")
        self.assertEqual(tb.durata(75 * 60 + 59), "1 ora e 15 minuti")
        self.assertEqual(tb.durata(30), "meno di un minuto")
        self.assertEqual(tb.durata(0), "0 minuti")
        self.assertEqual(tb.arrotonda_su(20 * 60 + 10), 20 * 60 + 30)
        self.assertEqual(tb.arrotonda_su(20 * 60), 20 * 60)
        self.assertEqual(tb.arrotonda_su(23 * 60 + 50), 1440)
        self.assertEqual(tb.data_in_parole(datetime.date(2026, 12, 26)), "sabato 26 dicembre")


def info(limite=3600, saldo=0, giocato=0, orario="8;9;10;11;12;13;14;15;16;17;18;19", giorno=G):
    dati = {"ALLOWED_WEEKDAYS": "1;2;3;4;5;6;7", "LIMITS_PER_WEEKDAYS": ";".join([str(limite)] * 7),
            "TIME_SPENT_BALANCE": str(saldo), "TIME_SPENT_DAY": str(giocato)}
    for g in range(1, 8):
        dati[f"ALLOWED_HOURS_{g}"] = orario
    return dati


class TestSituazione(unittest.TestCase):
    def test_tempo_aggiunto(self):
        oggi = tb.situazione(info(saldo=1800 - 900, giocato=1800), G, ore(10))
        self.assertEqual(oggi.rimasti, 2700)
        self.assertEqual(oggi.cambio, 900)
        self.assertEqual(oggi.disponibili, 2700)
        self.assertEqual(tb.avviso(oggi), (None, None))

    def test_orario_che_taglia(self):
        # 19:55, orario fino alle 20, 20 minuti rimasti: ne può usare 5; si allunga fino alle 20:30
        oggi = tb.situazione(info(saldo=2400), G, ore(19, 55))
        self.assertEqual(oggi.disponibili, 300)
        frase, fino = tb.avviso(oggi)
        self.assertIn("finisce alle 20:00", frase)
        self.assertIn("solo fino ad allora (5 minuti)", frase)
        self.assertEqual(fino, 20 * 60 + 30)

    def test_dopo_l_orario(self):
        # il caso del genitore: alle 21:10, orario fino alle 20
        oggi = tb.situazione(info(saldo=2700), G, ore(21, 10))
        self.assertEqual(oggi.disponibili, 0)
        frase, fino = tb.avviso(oggi)
        self.assertIn("finito alle 20:00", frase)
        self.assertEqual(fino, 21 * 60 + 30)

    def test_prima_dell_orario(self):
        oggi = tb.situazione(info(), G, ore(7))
        self.assertEqual(oggi.disponibili, 3600)
        self.assertEqual(tb.avviso(oggi), ("Potrà giocare dalle 8:00.", None))

    def test_tempo_finito(self):
        oggi = tb.situazione(info(saldo=3600, giocato=3600), G, ore(10))
        self.assertEqual(tb.avviso(oggi), ("Il tempo di oggi è finito.", None))

    def test_mentre_gioca_valgono_i_valori_attuali(self):
        dati = info(saldo=600, giocato=600) | {"ACTUAL_TIME_SPENT_BALANCE": "900", "ACTUAL_TIME_SPENT_DAY": "900"}
        self.assertEqual(tb.situazione(dati, G, ore(10)).giocato, 900)

    def test_giorno_non_permesso(self):
        dati = info() | {"ALLOWED_WEEKDAYS": "1;2;3;4;5", "LIMITS_PER_WEEKDAYS": "1;2;3;4;5"}
        self.assertEqual(tb.limiti_settimana(dati), [1, 2, 3, 4, 5, 0, 0])


class ConTimekprFinto(unittest.TestCase):
    def setUp(self):
        self.cartella = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.cartella)
        os.environ["FINTO_TIMEKPRA_STATO"] = str(self.cartella / "timekpr.json")
        os.environ.pop("FINTO_TIMEKPRA_ERRORE", None)
        self.tk = tb.Timekpr(str(QUI / "finto-timekpra"))
        self.stato = tb.file_stato("bambina", self.cartella)

    def finto(self) -> dict:
        return json.loads((self.cartella / "timekpr.json").read_text())


class TestTimekpr(ConTimekprFinto):
    def test_aggiungi_togli_porta(self):
        self.tk.tempo("+", 900)
        self.assertEqual(self.tk.info()["TIME_SPENT_BALANCE"], "-900")
        self.tk.tempo("-", 300)
        self.assertEqual(self.tk.info()["TIME_SPENT_BALANCE"], "-600")
        self.tk.tempo("=", 600)
        limite = tb.limiti_settimana(self.tk.info())[G - 1]
        self.assertEqual(int(self.tk.info()["TIME_SPENT_BALANCE"]), limite - 600)

    def test_ore_e_limiti(self):
        self.tk.ore(3, "8[30-60];9;20[0-30]")
        self.assertEqual(self.tk.info()["ALLOWED_HOURS_3"], "8[30-60];9;20[0-30]")
        self.tk.limiti([600] * 7)
        self.assertEqual(self.tk.info()["LIMITS_PER_WEEKDAYS"], ";".join(["600"] * 7))

    def test_limiti_con_giorni_mancanti(self):
        self.tk._imposta("--setalloweddays", "bambina", "1;2;3;4;5")
        self.tk._imposta("--settimelimits", "bambina", "1;2;3;4;5")
        self.tk.limiti([60] * 7)
        self.assertEqual(self.tk.info()["ALLOWED_WEEKDAYS"], "1;2;3;4;5;6;7")

    def test_errore_scritto(self):
        os.environ["FINTO_TIMEKPRA_ERRORE"] = "Utente non trovato"
        with self.assertRaisesRegex(tb.ErroreTimekpr, "Utente non trovato"):
            self.tk.tempo("+", 60)

    def test_timekpr_mancante(self):
        with self.assertRaises(tb.ErroreTimekpr):
            tb.Timekpr(str(self.cartella / "non-c-e")).info()


class TestOrarioDiOggi(ConTimekprFinto):
    def test_cambia_e_ripristina_il_giorno_dopo(self):
        normale = self.tk.info()[f"ALLOWED_HOURS_{G}"]
        tb.cambia_orario_oggi(self.tk, self.tk.info(), OGGI, 8 * 60, 22 * 60, self.stato)
        self.assertEqual(self.tk.info()[f"ALLOWED_HOURS_{G}"], tb.orario_per_timekpr(480, 1320))
        self.assertEqual(tb.leggi_stato(self.stato)["ore_normali"], normale)
        # un secondo cambio lo stesso giorno non perde l'orario normale
        tb.cambia_orario_oggi(self.tk, self.tk.info(), OGGI, 8 * 60, 23 * 60, self.stato)
        self.assertEqual(tb.leggi_stato(self.stato)["ore_normali"], normale)
        # oggi non si ripristina
        self.assertIsNone(tb.ripristina(self.tk, self.stato, OGGI))
        self.assertTrue(self.stato.exists())
        # domani sì
        self.assertIn("rimesso", tb.ripristina(self.tk, self.stato, OGGI + datetime.timedelta(days=1)))
        self.assertEqual(self.tk.info()[f"ALLOWED_HOURS_{G}"], normale)
        self.assertFalse(self.stato.exists())

    def test_tornare_all_orario_normale_toglie_il_file(self):
        tb.cambia_orario_oggi(self.tk, self.tk.info(), OGGI, 8 * 60, 22 * 60, self.stato)
        tb.cambia_orario_oggi(self.tk, self.tk.info(), OGGI, 8 * 60, 20 * 60, self.stato)
        self.assertFalse(self.stato.exists())

    def test_torna_normale(self):
        normale = self.tk.info()[f"ALLOWED_HOURS_{G}"]
        tb.cambia_orario_oggi(self.tk, self.tk.info(), OGGI, 0, 1440, self.stato, senza_limiti=True)
        self.tk.tempo("=", 5000)
        self.assertTrue(tb.leggi_stato(self.stato)["senza_limiti"])
        tb.torna_normale(self.tk, self.tk.info(), OGGI, self.stato)
        dati = self.tk.info()
        self.assertEqual(dati[f"ALLOWED_HOURS_{G}"], normale)
        self.assertEqual(dati["TIME_SPENT_BALANCE"], dati["TIME_SPENT_DAY"])  # nessun minuto aggiunto
        self.assertFalse(self.stato.exists())

    def test_servizio_ripristina(self):
        """tempo-bambina --ripristina, come lo avvia il servizio (con i percorsi delle prove)."""
        normale = self.tk.info()[f"ALLOWED_HOURS_{G}"]
        ieri = OGGI - datetime.timedelta(days=1)
        self.stato.write_text(json.dumps({"data": ieri.isoformat(), "giorno": G, "ore_normali": normale}))
        self.tk.ore(G, "0;1;2")
        # anche un secondo bambino con l'orario cambiato ieri
        luca = tb.Timekpr(self.tk.comando, "gioca2")
        normale_luca = luca.info()[f"ALLOWED_HOURS_{G}"]
        stato_luca = tb.file_stato("gioca2", self.cartella)
        stato_luca.write_text(json.dumps({"data": ieri.isoformat(), "giorno": G, "ore_normali": normale_luca}))
        luca.ore(G, "5;6")
        vecchi = tb.CARTELLA_STATI, tb.TIMEKPRA_ROOT, tb.account_giochi.elenco
        tb.CARTELLA_STATI, tb.TIMEKPRA_ROOT = self.cartella, self.tk.comando
        tb.account_giochi.elenco = lambda: ["bambina", "gioca2"]
        try:
            self.assertEqual(tb.main(["tempo-bambina", "--ripristina"]), 0)
            self.assertEqual(tb.main(["tempo-bambina", "--ripristina"]), 0)  # niente da fare
        finally:
            tb.CARTELLA_STATI, tb.TIMEKPRA_ROOT, tb.account_giochi.elenco = vecchi
        self.assertEqual(self.tk.info()[f"ALLOWED_HOURS_{G}"], normale)
        self.assertEqual(luca.info()[f"ALLOWED_HOURS_{G}"], normale_luca)
        self.assertFalse(self.stato.exists())
        self.assertFalse(stato_luca.exists())

    def test_il_file_di_prima_diventa_quello_di_bambina(self):
        vecchio = self.cartella / "oggi.json"
        vecchio.write_text("{}")
        tb.sposta_stato_vecchio(self.cartella)
        self.assertFalse(vecchio.exists())
        self.assertEqual(self.stato.read_text(), "{}")

    def test_applica_le_regole_a_un_altro_bambino(self):
        """"Applica a tutti i bambini": tutti i minuti e gli orari, anche senza le regole lette prima."""
        luca = tb.Timekpr(self.tk.comando, "gioca2")
        regole = [(45, 9 * 60, 18 * 60)] * 5 + [(90, 10 * 60, 20 * 60 + 30)] * 2
        tb.applica_regole(luca, luca.info(), regole, None, OGGI, tb.file_stato("gioca2", self.cartella))
        info = luca.info()
        self.assertEqual(info["LIMITS_PER_WEEKDAYS"], ";".join(["2700"] * 5 + ["5400"] * 2))
        self.assertEqual(info["ALLOWED_HOURS_1"], tb.orario_per_timekpr(9 * 60, 18 * 60))
        self.assertEqual(info["ALLOWED_HOURS_7"], tb.orario_per_timekpr(10 * 60, 20 * 60 + 30))
        self.assertNotEqual(self.tk.info()["LIMITS_PER_WEEKDAYS"], info["LIMITS_PER_WEEKDAYS"])  # bambina no

    def test_applica_le_regole_e_l_orario_solo_per_oggi(self):
        """Se oggi l'altro bambino ha l'orario cambiato solo per oggi, la regola nuova va nel file di oggi."""
        luca = tb.Timekpr(self.tk.comando, "gioca2")
        percorso = tb.file_stato("gioca2", self.cartella)
        tb.cambia_orario_oggi(luca, luca.info(), OGGI, 8 * 60, 22 * 60, percorso)
        oggi_ore = luca.info()[f"ALLOWED_HOURS_{G}"]
        regole = [(30, 9 * 60, 17 * 60)] * 7
        tb.applica_regole(luca, luca.info(), regole, None, OGGI, percorso)
        self.assertEqual(luca.info()[f"ALLOWED_HOURS_{G}"], oggi_ore)              # oggi resta com'è
        self.assertEqual(tb.leggi_stato(percorso)["ore_normali"], tb.orario_per_timekpr(9 * 60, 17 * 60))

    def test_stato_non_valido(self):
        self.stato.write_text(json.dumps({"data": "ieri", "giorno": 9, "ore_normali": "x"}))
        self.assertIsNone(tb.leggi_stato(self.stato))
        self.assertIn("non valido", tb.ripristina(self.tk, self.stato, OGGI))
        self.assertFalse(self.stato.exists())


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(os.environ.get("DISPLAY"), "serve uno schermo (GTK)")
class TestFinestraConDueBambini(ConTimekprFinto):
    def test_la_lettura_in_ritardo_del_bambino_di_prima_si_scarta(self):
        """Prove sul portatile (30 dicembre): scelto Luca, "Oggi" mostrava ancora i numeri di Sofia."""
        stato = self.cartella / "timekpr.json"
        stato.write_text(json.dumps({"giorni": "1;2;3;4;5;6;7", "limiti": [1800] * 7, "saldo": 0,
                                     "giocato": 1200, "ore": {str(g): "8;9;10;11;12;13;14;15;16;17;18;19"
                                                              for g in range(1, 8)}}))
        Pannello, Gtk = tb.finestra_principale(str(QUI / "finto-timekpra"),
                                               [("bambina", "Sofia"), ("gioca2", "Luca")], self.cartella)
        pannello = Pannello()
        self.addCleanup(pannello.destroy)
        di_sofia = pannello.valori["giocato"].get_text()
        pannello._aggiorna_dopo()  # la lettura periodica parte per Sofia...
        self.assertIsNotNone(pannello.lettura)
        pannello.chi.set_active_id("gioca2")  # ...e intanto il genitore sceglie Luca
        di_luca = pannello.valori["giocato"].get_text()
        self.assertNotEqual(di_sofia, di_luca)
        fine = datetime.datetime.now() + datetime.timedelta(seconds=10)
        while pannello.lettura is not None and datetime.datetime.now() < fine:
            Gtk.main_iteration_do(False)
        self.assertIsNone(pannello.lettura)
        self.assertEqual(pannello.valori["giocato"].get_text(), di_luca)
        self.assertEqual(pannello.info.get("TIME_SPENT_DAY", "0"), "0")
