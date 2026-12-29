"""Test di codice-recupero (il codice per cambiare la password del genitore se la dimentica).
Dalla cartella sistema:  python3 -m unittest -v test_codice_recupero

Non toccano le password vere: i file stanno in una cartella temporanea e i comandi che cambiano le password
(chpasswd, prepara-esercizi) sono sostituiti da funzioni che si annotano cosa avrebbero fatto.
"""
import importlib.machinery
import importlib.util
import re
import stat
import subprocess
import tempfile
import unittest
from unittest import mock
from pathlib import Path

QUI = Path(__file__).resolve().parent


def carica(nome: str):
    caricatore = importlib.machinery.SourceFileLoader(nome.replace("-", "_"), str(QUI / nome))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader(caricatore.name, caricatore))
    caricatore.exec_module(modulo)
    return modulo


cr = carica("codice-recupero")


class CodiceRecupero(unittest.TestCase):
    def setUp(self):
        self.cartella = tempfile.TemporaryDirectory()
        c = Path(self.cartella.name)
        self.originali = (cr.IMPRONTA, cr.CREATO, cr.TENTATIVI, cr.cambia_password_genitore,
                          cr.cambia_password_esercizi, cr.genitore)
        cr.IMPRONTA, cr.CREATO, cr.TENTATIVI = c / "etc/codice-recupero", c / "etc/codice-recupero.creato", \
            c / "var/tentativi.json"
        self.cambiate = []
        cr.cambia_password_genitore = lambda u, p: self.cambiate.append(("genitore", u, p))
        cr.cambia_password_esercizi = lambda u, p: self.cambiate.append(("esercizi", u, p))
        cr.genitore = lambda: "genitore"

    def tearDown(self):
        (cr.IMPRONTA, cr.CREATO, cr.TENTATIVI, cr.cambia_password_genitore, cr.cambia_password_esercizi,
         cr.genitore) = self.originali
        self.cartella.cleanup()

    def test_il_codice_ha_tre_gruppi_senza_caratteri_che_si_confondono(self):
        for _ in range(200):
            codice = cr.genera()
            self.assertRegex(codice, r"^[A-Z2-9]{4}-[A-Z2-9]{4}-[A-Z2-9]{4}$")
            self.assertFalse(set(codice) & set("01OIL"), codice)

    def test_si_puo_scrivere_minuscolo_e_con_gli_spazi(self):
        codice = cr.crea()
        self.assertTrue(cr.giusto(codice))
        self.assertTrue(cr.giusto(" " + codice.lower().replace("-", " ") + "\n"))
        self.assertFalse(cr.giusto(codice[:-1] + ("A" if codice[-1] != "A" else "B")))

    def test_sul_disco_solo_l_impronta_leggibile_da_root(self):
        codice = cr.crea()
        testo = cr.IMPRONTA.read_text()
        self.assertNotIn(cr.normalizza(codice), testo)
        self.assertNotIn(codice, testo)
        self.assertEqual(stat.S_IMODE(cr.IMPRONTA.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(cr.CREATO.stat().st_mode), 0o644)
        self.assertRegex(cr.CREATO.read_text(), r"^\d{4}-\d{2}-\d{2}\n$")

    def test_un_codice_nuovo_annulla_il_vecchio(self):
        vecchio = cr.crea()
        nuovo = cr.crea()
        self.assertFalse(cr.giusto(vecchio))
        self.assertTrue(cr.giusto(nuovo))

    def test_senza_codice_creato_non_si_cambia_niente(self):
        esito, testo = cr.reimposta(["ABCD-EFGH-JKMN", "nuova", "esercizi"])
        self.assertEqual(esito, cr.NESSUNO)
        self.assertEqual(self.cambiate, [])

    def test_codice_giusto_cambia_le_due_password_e_ne_crea_uno_nuovo(self):
        codice = cr.crea()
        esito, testo = cr.reimposta([codice, "la mia password", "esercizi", ""])
        self.assertEqual(esito, cr.FATTO)
        self.assertEqual(self.cambiate, [("genitore", "genitore", "la mia password"),
                                         ("esercizi", "genitore", "la mia password")])
        nuovo = re.fullmatch(r"CODICE=(\S+)", testo).group(1)
        self.assertNotEqual(nuovo, codice)
        self.assertFalse(cr.giusto(codice))     # quello usato non vale più
        self.assertTrue(cr.giusto(nuovo))

    def test_solo_genitore_lascia_stare_esercizi(self):
        codice = cr.crea()
        esito, _ = cr.reimposta([codice, "segreta", "solo-genitore"])
        self.assertEqual(esito, cr.FATTO)
        self.assertEqual(self.cambiate, [("genitore", "genitore", "segreta")])

    def test_se_esercizi_non_riesce_il_codice_si_rinnova_lo_stesso(self):
        def rotto(_u, _p):
            raise subprocess.CalledProcessError(1, "prepara-esercizi")
        cr.cambia_password_esercizi = rotto
        codice = cr.crea()
        esito, testo = cr.reimposta([codice, "segreta", "esercizi"])
        self.assertEqual(esito, cr.FATTO)
        self.assertIn("ESERCIZI=non cambiata", testo)
        self.assertFalse(cr.giusto(codice))

    def test_password_vuota_o_righe_mancanti(self):
        codice = cr.crea()
        self.assertEqual(cr.reimposta([codice, "", "esercizi"])[0], cr.ERRORE)
        self.assertEqual(cr.reimposta([codice, "x"])[0], cr.ERRORE)
        self.assertEqual(cr.reimposta([codice, "x", "forse"])[0], cr.ERRORE)
        self.assertEqual(self.cambiate, [])
        self.assertTrue(cr.giusto(codice))      # nessun tentativo contato

    def test_dopo_tre_codici_sbagliati_si_aspetta_sempre_di_piu(self):
        codice = cr.crea()
        for _ in range(cr.LIBERI):
            self.assertEqual(cr.reimposta(["AAAA-AAAA-AAAA", "x", "esercizi"])[0], cr.SBAGLIATO)
        esito, testo = cr.reimposta([codice, "x", "esercizi"])     # anche quello giusto deve aspettare
        self.assertEqual(esito, cr.ASPETTA)
        self.assertEqual(int(testo.removeprefix("ATTESA=")), cr.ATTESA_MINIMA)
        self.assertEqual(self.cambiate, [])
        ultimo = cr.leggi_tentativi()["ultimo"]
        self.assertEqual(cr.attesa(ultimo + cr.ATTESA_MINIMA), 0)  # passato il tempo si riprova
        # un altro sbagliato raddoppia l'attesa, fino a un'ora al massimo
        cr.scrivi_sicuro(cr.TENTATIVI, '{"sbagliati": 4, "ultimo": 1000}', 0o600)
        self.assertEqual(cr.attesa(1000), 2 * cr.ATTESA_MINIMA)
        cr.scrivi_sicuro(cr.TENTATIVI, '{"sbagliati": 40, "ultimo": 1000}', 0o600)
        self.assertEqual(cr.attesa(1000), cr.ATTESA_MASSIMA)

    def test_la_password_di_esercizi_in_ogni_account_dei_giochi(self):
        cr.cambia_password_esercizi = self.originali[4]
        lanciati = []

        def finto_run(comando, **_opzioni):
            lanciati.append(comando[2])                          # runuser -u ACCOUNT ...
            if comando[2] == "gioca2":
                raise subprocess.CalledProcessError(1, comando)
            return subprocess.CompletedProcess(comando, 0)
        with mock.patch.object(cr.account_giochi, "elenco", return_value=["bambina", "gioca2", "gioca3"]), \
                mock.patch.object(cr.subprocess, "run", finto_run):
            with self.assertRaises(subprocess.CalledProcessError):     # uno non riesce: errore alla fine,
                cr.cambia_password_esercizi("genitore", "x")
        self.assertEqual(lanciati, ["bambina", "gioca2", "gioca3"])     # ma ci prova in tutti

    def test_il_codice_giusto_azzera_i_tentativi(self):
        codice = cr.crea()
        cr.reimposta(["AAAA-AAAA-AAAA", "x", "esercizi"])
        self.assertEqual(cr.leggi_tentativi()["sbagliati"], 1)
        self.assertEqual(cr.reimposta([codice, "x", "esercizi"])[0], cr.FATTO)
        self.assertEqual(cr.leggi_tentativi()["sbagliati"], 0)

    def test_la_regola_polkit_permette_ai_bambini_solo_reimposta(self):
        regola = (QUI / "codice-recupero.rules").read_text()
        self.assertIn('"/usr/local/sbin/codice-recupero reimposta"', regola)
        self.assertIn('subject.isInGroup("giochi")', regola)
        # e la domanda di Ctrl+Alt+G chiama proprio quel comando
        accesso = (QUI / "accesso-genitore").read_text()
        self.assertIn('["pkexec", "/usr/local/sbin/codice-recupero", "reimposta"]', accesso)

    def test_il_genitore_lo_crea_dalla_scrivania_e_dal_menu(self):
        self.assertIn('["pkexec", "/usr/local/sbin/codice-recupero", "crea"]',
                      (QUI / "codice-recupero-genitore").read_text())
        self.assertIn('["codice-recupero-genitore"]', (QUI / "scrivania-genitore").read_text())
        self.assertIn("<execute>codice-recupero-genitore</execute>", (QUI / "menu-genitore.xml").read_text())
        installa = (QUI / "installa.sh").read_text()
        for riga in ("codice-recupero /usr/local/sbin/codice-recupero",
                     "codice-recupero-genitore /usr/local/bin/codice-recupero-genitore",
                     "codice-recupero.rules /etc/polkit-1/rules.d/50-codice-recupero.rules"):
            self.assertIn(riga, installa)


if __name__ == "__main__":
    unittest.main()
