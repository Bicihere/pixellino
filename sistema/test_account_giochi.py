"""Test degli account dei giochi (account_giochi.py) e delle regole del blocco della rete (blocco-rete), senza
toccare gli account veri del computer: grp, pwd, getent e id sono finti. Da questa cartella:

    python3 -m unittest test_account_giochi
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import account_giochi as ag

QUI = Path(__file__).resolve().parent


def utente(nome, uid, gecos=""):
    return SimpleNamespace(pw_name=nome, pw_uid=uid, pw_gecos=gecos)


class Account(unittest.TestCase):
    def finti(self, membri, utenti):
        """grp e pwd finti: il gruppo giochi con 'membri' (None: il gruppo non c'è) e gli 'utenti'."""
        def getgrnam(nome):
            if membri is None:
                raise KeyError(nome)
            return SimpleNamespace(gr_mem=list(membri))

        def getpwnam(nome):
            for u in utenti:
                if u.pw_name == nome:
                    return u
            raise KeyError(nome)
        return mock.patch.multiple(ag, grp=SimpleNamespace(getgrnam=getgrnam), pwd=SimpleNamespace(getpwnam=getpwnam))

    def test_in_ordine_di_creazione(self):
        utenti = [utente("gioca3", 1003), utente("bambina", 1001, "Sofia,,,"), utente("gioca2", 1002, "Luca")]
        with self.finti(["gioca3", "bambina", "gioca2"], utenti):
            self.assertEqual(ag.elenco(), ["bambina", "gioca2", "gioca3"])
            self.assertEqual(ag.nome("bambina"), "Sofia")
            self.assertEqual(ag.nome("gioca2"), "Luca")
            self.assertEqual(ag.nome("chi-non-esiste"), "")

    def test_prima_del_gruppo_solo_bambina(self):
        with self.finti(None, [utente("bambina", 1001)]):
            self.assertEqual(ag.elenco(), ["bambina"])
        with self.finti([], [utente("bambina", 1001)]):
            self.assertEqual(ag.elenco(), ["bambina"])
        with self.finti(None, []):                                   # nemmeno lei: nessun account
            self.assertEqual(ag.elenco(), [])

    def test_un_account_tolto_ma_ancora_nel_gruppo_non_conta(self):
        with self.finti(["bambina", "gioca2"], [utente("bambina", 1001)]):
            self.assertEqual(ag.elenco(), ["bambina"])

    def test_il_genere_di_ogni_account(self):
        with tempfile.TemporaryDirectory() as cartella, mock.patch.object(ag, "CARTELLA", Path(cartella)):
            (Path(cartella) / "genere-gioca2").write_text("bambino\n")
            (Path(cartella) / "genere-gioca3").write_text("qualcos'altro\n")
            self.assertEqual(ag.genere("gioca2"), "bambino")
            self.assertEqual(ag.genere("bambina"), "bambina")             # senza il file
            self.assertEqual(ag.genere("gioca3"), "bambina")              # un valore strano


class BloccoRete(unittest.TestCase):
    """blocco-rete --stampa con getent e id finti (messi prima nel PATH)."""

    def regole(self, gruppo, uid):
        with tempfile.TemporaryDirectory() as cartella:
            finto = Path(cartella)
            righe = f'echo "giochi:x:1000:{gruppo}"' if gruppo is not None else "exit 2"
            (finto / "getent").write_text(f'#!/bin/sh\n[ "$1 $2" = "group giochi" ] || exit 2\n{righe}\n')
            casi = "\n".join(f'  {nome}) echo {numero} ;;' for nome, numero in uid.items())
            (finto / "id").write_text(f'#!/bin/sh\ncase "$2" in\n{casi}\n  *) exit 1 ;;\nesac\n')
            for f in ("getent", "id"):
                (finto / f).chmod(0o755)
            ambiente = dict(os.environ, PATH=f"{finto}:{os.environ['PATH']}")
            return subprocess.run(["sh", str(QUI / "blocco-rete"), "--stampa"], env=ambiente, check=True,
                                  capture_output=True, text=True).stdout

    def test_tutti_gli_account_del_gruppo(self):
        testo = self.regole("bambina,gioca2", {"bambina": 1001, "gioca2": 1002})
        self.assertIn("meta skuid { 1001, 1002 } counter reject", testo)
        # tutto in una transazione: la tabella vecchia si toglie solo insieme alla nuova
        self.assertTrue(testo.startswith("table inet blocco_bambina\ndelete table inet blocco_bambina\n"))

    def test_prima_del_gruppo_la_bambina(self):
        self.assertIn("meta skuid { 1001 } counter reject", self.regole(None, {"bambina": 1001}))

    def test_un_account_che_non_esiste_si_salta(self):
        self.assertIn("meta skuid { 1001 } counter reject",
                      self.regole("bambina,tolto", {"bambina": 1001}))

    def test_nessun_account_nessuna_regola(self):
        testo = self.regole("", {})
        self.assertNotIn("skuid", testo)
        self.assertIn("chain uscita", testo)


if __name__ == "__main__":
    unittest.main()
