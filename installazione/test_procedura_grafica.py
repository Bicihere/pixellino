"""Test della procedura guidata in una finestra (procedura-grafica): i controlli e il dialogo con
procedura-guidata --applica.

Dalla cartella installazione:  python3 -m unittest -v test_procedura_grafica
"""

import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent
_caricatore = importlib.machinery.SourceFileLoader("procedura_grafica", str(QUI / "procedura-grafica"))
pg = importlib.util.module_from_spec(importlib.util.spec_from_loader("procedura_grafica", _caricatore))
sys.modules["procedura_grafica"] = pg
_caricatore.exec_module(pg)


class TestControlli(unittest.TestCase):
    def test_nome(self):
        self.assertTrue(pg.nome_valido("Sofia"))
        self.assertTrue(pg.nome_valido(""))
        self.assertTrue(pg.nome_valido("Maria Chiara"))
        for nome in ('So"fia', "Luca,", "a:b", "x=y", "$HOME", "`id`", "l'orso", "a\\b", "x" * 31):
            with self.subTest(nome=nome):
                self.assertFalse(pg.nome_valido(nome))

    def test_nome_pulito(self):
        self.assertEqual(pg.nome_pulito("  luca  "), "Luca")
        self.assertEqual(pg.nome_pulito("anna   maria"), "Anna Maria")
        self.assertEqual(pg.nome_pulito("McKenzie"), "McKenzie")
        self.assertEqual(pg.nome_pulito(""), "")

    def test_zero_minuti_niente_giochi(self):
        self.assertEqual(pg.minuti_al_giorno(0), "<b>niente giochi</b>")
        self.assertEqual(pg.minuti_al_giorno(30), "<b>30 minuti</b> al giorno")

    def test_orario(self):
        self.assertTrue(pg.orario_valido(8, 20))
        self.assertTrue(pg.orario_valido(0, 24))
        self.assertFalse(pg.orario_valido(20, 20))
        self.assertFalse(pg.orario_valido(23, 25))

    def test_file_delle_risposte_si_legge_con_sh(self):
        testo = pg.risposte("bambino", "Luca", 45, 90, 9, 19)
        with tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False) as f:
            f.write(testo)
        self.addCleanup(os.unlink, f.name)
        uscita = subprocess.run(["sh", "-c", f'. "{f.name}"; echo "$GENERE|$NOME|$MINUTI_FERIALI|$MINUTI_FESTIVI|'
                                 f'$ORA_INIZIO|$ORA_FINE"'], capture_output=True, text=True, check=True).stdout
        self.assertEqual(uscita.strip(), "bambino|Luca|45|90|9|19")

    def test_risposte_non_valide(self):
        for argomenti in (("bimbo", "Luca", 30, 60, 8, 20), ("bambina", 'x"', 30, 60, 8, 20),
                          ("bambina", "Sofia", 700, 60, 8, 20), ("bambina", "Sofia", 30, 60, 20, 8)):
            with self.subTest(argomenti=argomenti), self.assertRaises(ValueError):
                pg.risposte(*argomenti)

    def test_tastiera(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write('# KEYBOARD CONFIGURATION FILE\nXKBMODEL="pc105"\nXKBLAYOUT="it"\nXKBVARIANT=""\n')
        self.addCleanup(os.unlink, f.name)
        self.assertEqual(pg.tastiera_del_computer(f.name), ["-layout", "it"])
        self.assertEqual(pg.tastiera_del_computer("/non/esiste"), ["-layout", "it"])

    def test_esito(self):
        esito = pg.leggi_esito("CODICE=ABCD-EFGH-1234\nMESSAGGIO=Fatto!\\n\\nIl computer ora si riavvia.\n")
        self.assertEqual(esito["CODICE"], "ABCD-EFGH-1234")
        self.assertEqual(esito["MESSAGGIO"], "Fatto!\n\nIl computer ora si riavvia.")


class TestProceduraGuidata(unittest.TestCase):
    def test_modalita_applica_e_finestra_grafica(self):
        procedura = (QUI / "procedura-guidata").read_text(encoding="utf-8")
        self.assertIn('"${1:-}" = --applica', procedura)
        self.assertIn("exec /usr/local/sbin/procedura-grafica", procedura)
        self.assertIn("xsetroot -cursor_name left_ptr", procedura)            # niente X del server grafico
        # la finestra grafica solo dopo la chiavetta live; se non finisce si continua con il testo
        self.assertIn('[ -n "$DALLA_LIVE" ] && [ -x /usr/local/sbin/procedura-grafica ]', procedura)
        subprocess.run(["sh", "-n", str(QUI / "procedura-guidata")], check=True)

    def test_la_installa_la_chiavetta_live(self):
        dopo = (QUI / "live" / "dopo-calamares.sh").read_text(encoding="utf-8")
        self.assertIn("/usr/local/sbin/procedura-grafica", dopo)


@unittest.skipUnless(os.environ.get("DISPLAY"), "serve uno schermo (GTK)")
class TestFinestra(unittest.TestCase):
    def test_le_domande_in_ordine_fino_al_codice(self):
        finestra = pg.Procedura(prova=True)
        self.addCleanup(finestra.destroy)
        self.assertEqual(finestra.pagine.get_visible_child_name(), "benvenuto")
        finestra.vai("nome")
        finestra.campo_nome.set_text('So"fia')
        finestra._dopo_nome()
        self.assertEqual(finestra.pagine.get_visible_child_name(), "nome")   # nome non valido: si resta qui
        finestra.campo_nome.set_text("Sofia")
        finestra._dopo_nome()
        self.assertEqual(finestra.pagine.get_visible_child_name(), "tempo")
        finestra.inizio.imposta(22)
        self.assertEqual(finestra.fine.valore, 23)    # la fine resta dopo l'inizio
        finestra.password.set_text("uno")
        finestra.ripetuta.set_text("due")
        finestra._dopo_password()
        self.assertEqual(finestra.pagine.get_visible_child_name(), "tempo")  # diverse: non si va avanti
        finestra.ripetuta.set_text("uno")
        finestra._dopo_password()
        self.assertEqual(finestra.pagine.get_visible_child_name(), "riepilogo")
        finestra._fatto({"CODICE": "ABCD-EFGH-1234", "MESSAGGIO": "Fatto!\n\nSi riavvia."})
        self.assertEqual(finestra.pagine.get_visible_child_name(), "codice")
        self.assertEqual(finestra.titolo_fine.get_text(), "Fatto!")
