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


def carica(nome):
    import importlib.machinery
    import importlib.util
    caricatore = importlib.machinery.SourceFileLoader(nome.replace("-", "_"), str(QUI / nome))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader(caricatore.name, caricatore))
    caricatore.exec_module(modulo)
    return modulo


agi = carica("account-giochi")


class ElencoAccesso(unittest.TestCase):
    """users.conf di LightDM: nella schermata di accesso si vede solo il genitore."""

    DEBIAN = ("#\n# User accounts configuration\n#\n[UserList]\nminimum-uid=500\n"
              "hidden-users=nobody nobody4 noaccess\nhidden-shells=/bin/false /usr/sbin/nologin /sbin/nologin\n")

    def test_riscrive_solo_hidden_users(self):
        nuovo = ag.testo_elenco_accesso(self.DEBIAN, ["bambina", "gioca2"])
        self.assertEqual(nuovo, self.DEBIAN.replace("noaccess\n", "noaccess bambina gioca2\n"))
        self.assertEqual(ag.testo_elenco_accesso(nuovo, ["bambina", "gioca2"]), nuovo)

    def test_file_mancante_o_senza_la_riga(self):
        self.assertEqual(ag.testo_elenco_accesso("", ["bambina"]),
                         "[UserList]\nhidden-users=nobody nobody4 noaccess bambina\n")
        self.assertEqual(ag.testo_elenco_accesso("[UserList]\nminimum-uid=500\n[Altro]\nx=1\n", ["bambina"]),
                         "[UserList]\nminimum-uid=500\nhidden-users=nobody nobody4 noaccess bambina\n[Altro]\nx=1\n")

    def test_scrive_il_file(self):
        with tempfile.TemporaryDirectory() as cartella:
            file = Path(cartella) / "users.conf"
            file.write_text(self.DEBIAN)
            with mock.patch.object(ag, "ELENCO_ACCESSO", file), mock.patch.object(ag, "elenco", lambda: ["bambina"]):
                ag.nascondi_all_accesso()
            self.assertIn("hidden-users=nobody nobody4 noaccess bambina\n", file.read_text())
            self.assertEqual(oct(file.stat().st_mode & 0o777), "0o644")


class ProgrammaAccount(unittest.TestCase):
    """account-giochi con i comandi di sistema finti: si annotano, nessun account vero cambia."""

    def setUp(self):
        self.comandi = []
        self.cartella = tempfile.TemporaryDirectory()
        self.account = ["bambina"]
        self.toppe = [
            mock.patch.object(agi, "esegui", self.finto_esegui),
            mock.patch.object(agi.ag, "elenco", lambda: list(self.account)),
            mock.patch.object(agi.ag, "CARTELLA", Path(self.cartella.name)),
            mock.patch.object(agi.ag, "ACCESSO_AUTOMATICO", Path(self.cartella.name) / "60-chi-gioca.conf"),
            mock.patch.object(agi.ag, "ELENCO_ACCESSO", Path(self.cartella.name) / "users.conf"),
            mock.patch.object(agi, "account_del_computer", lambda: {"root", "genitore", "bambina", "gioca2"}),
            mock.patch.object(agi, "impronta_esercizi", lambda a: ("genitore", "0" * 32)),
            mock.patch.object(agi, "copia_tempo", lambda da, a: self.comandi.append(["copia_tempo", da, a])),
            mock.patch.object(agi.subprocess, "run", lambda c, **o: self.comandi.append(c)),
            mock.patch.object(agi.time, "sleep", lambda s: None),
        ]
        for t in self.toppe:
            t.start()

    def tearDown(self):
        for t in self.toppe:
            t.stop()
        self.cartella.cleanup()

    def finto_esegui(self, comando, **_opzioni):
        self.comandi.append(comando)
        return ""

    def test_controlla_il_nome(self):
        self.assertEqual(agi.controlla_nome("  Luca   Maria "), "Luca Maria")
        self.assertEqual(agi.controlla_nome("  luca "), "Luca")
        for sbagliato in ("", "   ", "Luca,", 'Lu"ca', "a" * 31, "Luca;rm"):
            with self.assertRaises(agi.Errore, msg=sbagliato):
                agi.controlla_nome(sbagliato)

    def test_il_nome_tecnico_e_il_primo_libero(self):
        self.assertEqual(agi.nuovo_nome_account({"bambina"}), "gioca2")
        self.assertEqual(agi.nuovo_nome_account({"bambina", "gioca2", "gioca4"}), "gioca3")

    def test_crea_chiude_la_rete_prima_di_tutto(self):
        self.assertEqual(agi.main(["crea", "Luca", "bambino"]), 0)
        nomi = [c[0] if c[0] != "sh" else c[1].rsplit("/", 1)[-1] for c in self.comandi]
        # gioca2 c'è già sul computer: il nuovo è gioca3
        self.assertEqual(self.comandi[0], ["adduser", "--quiet", "--disabled-password", "--comment", "Luca", "gioca3"])
        self.assertEqual(self.comandi[1], ["adduser", "--quiet", "gioca3", "giochi"])
        self.assertEqual(nomi[2], agi.BLOCCO_RETE)                      # la rete, prima della preparazione
        self.assertLess(nomi.index(agi.BLOCCO_RETE), nomi.index("prepara-account"))
        self.assertEqual((Path(self.cartella.name) / "genere-gioca3").read_text(), "bambino\n")
        self.assertIn(["copia_tempo", "bambina", "gioca3"], self.comandi)
        self.assertTrue(any("--impronta" in c for c in self.comandi))   # Esercizi con la password del genitore

    def test_crea_a_meta_si_annulla(self):
        def esegui_che_si_ferma(comando, **_opzioni):
            self.comandi.append(comando)
            if comando[0] == "sh":
                raise agi.Errore("prepara-account: niente da fare")
            return ""
        with mock.patch.object(agi, "esegui", esegui_che_si_ferma):
            self.assertEqual(agi.main(["crea", "Luca", "bambino"]), 2)
        self.assertIn(["userdel", "--remove", "gioca3"], self.comandi)
        self.assertFalse((Path(self.cartella.name) / "genere-gioca3").exists())

    def test_crea_con_un_nome_sbagliato_non_fa_niente(self):
        self.assertEqual(agi.main(["crea", "Lu:ca", "bambino"]), 2)
        self.assertEqual(agi.main(["crea", "Luca", "maschio"]), 2)
        self.assertEqual(self.comandi, [])

    def test_cambia_nome_e_genere(self):
        self.account = ["bambina", "gioca2"]
        self.assertEqual(agi.main(["cambia", "gioca2", "Luca", "bambino"]), 0)
        self.assertIn(["usermod", "-c", "Luca", "gioca2"], self.comandi)
        self.assertEqual((Path(self.cartella.name) / "genere-gioca2").read_text(), "bambino\n")
        self.assertEqual(agi.main(["cambia", "genitore", "X", "bambino"]), 2)   # solo gli account dei giochi

    def test_crea_e_togli_nascondono_i_bambini_all_accesso(self):
        elenco_accesso = Path(self.cartella.name) / "users.conf"
        self.account = ["bambina", "gioca3"]
        agi.main(["crea", "Luca", "bambino"])
        self.assertIn("hidden-users=nobody nobody4 noaccess bambina gioca3\n", elenco_accesso.read_text())
        # userdel toglie davvero l'account: l'elenco letto dopo non lo contiene più
        esegui = agi.esegui
        with mock.patch.object(agi, "esegui", lambda c, **o: (self.account.remove(c[-1]) if c[0] == "userdel"
                                                               else None) or esegui(c, **o)):
            self.assertEqual(agi.main(["togli", "gioca3"]), 0)
        self.assertIn("hidden-users=nobody nobody4 noaccess bambina\n", elenco_accesso.read_text())

    def test_l_ultimo_account_non_si_toglie(self):
        self.assertEqual(agi.main(["togli", "bambina"]), 2)
        self.assertEqual(self.comandi, [])

    def test_togli_e_l_accesso_automatico_passa_a_un_altro(self):
        self.account = ["bambina", "gioca2"]
        agi.ag.scrivi_accesso_automatico("gioca2")
        self.assertEqual(agi.main(["togli", "gioca2"]), 0)
        self.assertEqual(agi.ag.accesso_automatico(), "bambina")
        self.assertIn(["userdel", "--remove", "gioca2"], self.comandi)
        self.assertEqual(self.comandi[-2], [agi.BLOCCO_RETE])           # la regola senza l'uid tolto

    def test_togli_cancella_anche_le_copie_di_timekpr(self):
        self.account = ["bambina", "gioca2"]
        timekpr = Path(self.cartella.name) / "timekpr"
        (timekpr / "config").mkdir(parents=True)
        (timekpr / "work").mkdir()
        nomi = ["config/timekpr.gioca2.conf", "config/timekpr.gioca2.conf.prev", "work/gioca2.time",
                "work/gioca2.time.prev", "config/timekpr.bambina.conf.prev"]
        for nome in nomi:
            (timekpr / nome).write_text("")
        with mock.patch.object(agi, "TIMEKPR", timekpr), mock.patch.object(agi, "STATI_TEMPO", timekpr):
            self.assertEqual(agi.main(["togli", "gioca2"]), 0)
        rimasti = sorted(str(f.relative_to(timekpr)) for f in timekpr.rglob("*") if f.is_file())
        self.assertEqual(rimasti, ["config/timekpr.bambina.conf.prev"])  # quelli degli altri restano

    def test_solo_gli_amministratori_dalla_regola_polkit(self):
        regola = (QUI / "account-giochi.rules").read_text()
        self.assertIn('"/usr/local/sbin/account-giochi"', regola)
        self.assertIn('subject.isInGroup("sudo")', regola)
        self.assertNotIn("giochi\")", regola.replace('account-giochi"', ""))


class CambiaGiocatore(unittest.TestCase):
    """cambia-giocatore ("Chi gioca?"): solo verso un account dei giochi; poi LightDM riparte."""

    def test_cambia_e_riparte(self):
        cg = carica("cambia-giocatore")
        lanciati = []
        with tempfile.TemporaryDirectory() as c, \
                mock.patch.object(cg.ag, "elenco", lambda: ["bambina", "gioca2"]), \
                mock.patch.object(cg.ag, "SCELTO", Path(c) / "run" / "scelto"), \
                mock.patch.object(cg.ag, "ACCESSO_AUTOMATICO", Path(c) / "60-chi-gioca.conf"), \
                mock.patch.object(cg.subprocess, "run", lambda comando, **o: lanciati.append(comando)):
            self.assertEqual(cg.main(["genitore"]), 2)                 # non è un account dei giochi
            self.assertEqual(cg.main([]), 2)
            self.assertEqual(lanciati, [])
            self.assertEqual(cg.main(["gioca2"]), 0)
            self.assertEqual(cg.ag.accesso_automatico(), "gioca2")
            self.assertTrue(cg.ag.appena_scelto("gioca2", __import__("time").time()))
        self.assertEqual(lanciati, [["systemctl", "--no-block", "restart", "lightdm.service"]])

    def test_la_regola_polkit_e_per_i_bambini(self):
        regola = (QUI / "cambia-giocatore.rules").read_text()
        self.assertIn('"/usr/local/sbin/cambia-giocatore"', regola)
        self.assertIn('subject.isInGroup("giochi")', regola)


class AccessoAutomatico(unittest.TestCase):
    def test_scrivi_e_rileggi(self):
        with tempfile.TemporaryDirectory() as c, \
                mock.patch.object(ag, "ACCESSO_AUTOMATICO", Path(c) / "lightdm.conf.d" / "60-chi-gioca.conf"):
            self.assertEqual(ag.accesso_automatico(), "bambina")             # senza il file: la prima
            ag.scrivi_accesso_automatico("gioca2")
            self.assertEqual(ag.accesso_automatico(), "gioca2")
            self.assertIn("[Seat:*]\nautologin-user=gioca2\n", ag.ACCESSO_AUTOMATICO.read_text())

    def test_appena_scelto(self):
        with tempfile.TemporaryDirectory() as c, mock.patch.object(ag, "SCELTO", Path(c) / "scelto"):
            self.assertFalse(ag.appena_scelto("gioca2", 1000.0))
            ag.SCELTO.write_text("gioca2 1000.0\n")
            self.assertTrue(ag.appena_scelto("gioca2", 1010.0))
            self.assertFalse(ag.appena_scelto("bambina", 1010.0))
            self.assertFalse(ag.appena_scelto("gioca2", 1000.0 + ag.SCELTO_VALE_S + 1))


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
