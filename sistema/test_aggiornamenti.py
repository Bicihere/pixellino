"""Test della finestra "Aggiorna il sistema" (aggiornamenti): le novità senza i segni di markdown.

Dalla cartella sistema:  python3 -m unittest -v test_aggiornamenti
"""

import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent
_caricatore = importlib.machinery.SourceFileLoader("aggiornamenti", str(QUI / "aggiornamenti"))
agg = importlib.util.module_from_spec(importlib.util.spec_from_loader("aggiornamenti", _caricatore))
_caricatore.exec_module(agg)


class TestNovita(unittest.TestCase):
    def test_titolo_in_grassetto_senza_cancelletti(self):
        self.assertEqual(agg.pezzi_novita("## versione-42"), [("versione-42", True)])

    def test_elenco_e_grassetto(self):
        self.assertEqual(agg.pezzi_novita("- **Wi-Fi**: scegli la rete."),
                         [("• ", False), ("Wi-Fi", True), (": scegli la rete.", False)])

    def test_rientro_e_codice(self):
        self.assertEqual(agg.pezzi_novita("  - scrivi `sudo comando`"), [("  • scrivi sudo comando", False)])

    def test_riga_vuota(self):
        self.assertEqual(agg.pezzi_novita(""), [])
