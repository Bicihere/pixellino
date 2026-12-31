"""Test della chiavetta live (progetto-live.md): le impostazioni di Calamares e i pezzi che la preparano.

Dalla cartella installazione/live:  python3 -m unittest -v test_live
(serve PyYAML; senza, i test di Calamares si saltano)
"""

import shutil
import subprocess
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent
PROGETTO = QUI.parent.parent
CALAMARES = QUI / "calamares"

try:
    import yaml
except ImportError:
    yaml = None


def leggi(nome: str) -> dict:
    return yaml.safe_load((CALAMARES / nome).read_text(encoding="utf-8"))


@unittest.skipIf(yaml is None, "manca PyYAML")
class TestCalamares(unittest.TestCase):
    def test_ogni_file_si_legge(self):
        for file in CALAMARES.rglob("*.conf"):
            with self.subTest(file=file.name):
                self.assertIsInstance(yaml.safe_load(file.read_text(encoding="utf-8")), dict)
        self.assertIsInstance(leggi("branding/pixellino/branding.desc"), dict)

    def test_le_pagine_e_i_passi(self):
        impostazioni = leggi("settings.conf")
        mostra = [p["show"] for p in impostazioni["sequence"] if "show" in p]
        esegui = next(p["exec"] for p in impostazioni["sequence"] if "exec" in p)
        self.assertEqual(mostra[0], ["welcome", "notesqml@avviso", "partition", "users", "summary"])
        self.assertEqual(mostra[1], ["finished"])
        # l'ordine che conta: dischi, copia, utenti, caricatore, il nostro passo finale, smontare
        for prima, dopo in [("partition", "unpackfs"), ("unpackfs", "users"), ("users", "bootloader"),
                            ("bootloader", "shellprocess@dopo"), ("shellprocess@dopo", "umount")]:
            self.assertLess(esegui.index(prima), esegui.index(dopo), (prima, dopo))
        self.assertEqual(impostazioni["branding"], "pixellino")
        # ogni istanza ha il suo file
        for istanza in impostazioni["instances"]:
            self.assertTrue((CALAMARES / "modules" / istanza["config"]).is_file(), istanza)

    def test_genitore_fisso_e_niente_root(self):
        utenti = leggi("modules/users.conf")
        self.assertEqual(utenti["presets"]["loginName"], {"value": "genitore", "editable": False})
        self.assertFalse(utenti["setRootPassword"])
        self.assertFalse(utenti["doAutologin"])
        self.assertIn("sudo", utenti["defaultGroups"])
        self.assertEqual(utenti["hostname"]["location"], "None")

    def test_dischi_senza_manuale(self):
        dischi = leggi("modules/partition.conf")
        self.assertFalse(dischi["allowManualPartitioning"])
        self.assertEqual(dischi["initialPartitioningChoice"], "alongside")
        self.assertFalse(dischi["enableLuksAutomatedPartitioning"])
        self.assertEqual([(p["name"], p["mountPoint"], p["size"]) for p in dischi["partitionLayout"]],
                         [("Pixellino", "/", "100%")])

    def test_passo_finale_con_tempo(self):
        # rifare l'initrd senza KVM ha richiesto 11 minuti: il limite deve lasciare margine
        self.assertGreaterEqual(leggi("modules/shellprocess_dopo.conf")["timeout"], 1800)
        comandi = [r.strip() for r in (QUI / "dopo-calamares.sh").read_text(encoding="utf-8").splitlines()]
        self.assertFalse([r for r in comandi if r.startswith("update-initramfs")])  # lo fa già apt

    def test_caricatore_nella_cartella_debian(self):
        caricatore = leggi("modules/bootloader.conf")
        self.assertEqual(caricatore["efiBootloaderId"], "debian")
        self.assertFalse(caricatore["installEFIFallback"])

    def test_copia_dalla_chiavetta(self):
        copia = leggi("modules/unpackfs.conf")
        self.assertEqual(copia["unpack"][0]["source"], "/run/live/medium/live/filesystem.squashfs")

    def test_grafica(self):
        marchio = leggi("branding/pixellino/branding.desc")
        cartella = CALAMARES / "branding" / "pixellino"
        self.assertTrue((cartella / marchio["slideshow"]).is_file())
        self.assertTrue((cartella / "notesqml@avviso.qml").is_file())
        # le immagini le copia crea-live.sh da grafica/: devono esserci tutte quelle nominate
        crea = (QUI / "crea-live.sh").read_text(encoding="utf-8")
        for immagine in set(marchio["images"].values()) | {"pixellino.png"}:
            self.assertIn(f"/etc/calamares/branding/pixellino/{immagine}", crea)


class TestScript(unittest.TestCase):
    def test_sintassi(self):
        sistema = PROGETTO / "sistema"
        for script in [QUI / "crea-live.sh", QUI / "dopo-calamares.sh", QUI / "prima-di-calamares.sh",
                       sistema / "pixellino-live", sistema / "installa-pixellino", sistema / "installa.sh",
                       PROGETTO / "installazione" / "procedura-guidata"]:
            with self.subTest(script=script.name):
                subprocess.run(["sh", "-n", str(script)], check=True)

    def test_il_servizio_parte_solo_dalla_chiavetta(self):
        servizio = (PROGETTO / "sistema" / "pixellino-live.service").read_text()
        self.assertIn("ConditionKernelCommandLine=boot=live", servizio)
        installa = (PROGETTO / "sistema" / "installa.sh").read_text()
        for pezzo in ("pixellino-live.service", "installa-pixellino", "net.pixellino.installa.policy"):
            self.assertIn(pezzo, installa)

    def test_la_regola_della_chiavetta_e_solo_in_memoria(self):
        """La regola che apre l'installatore senza password la scrive pixellino-live all'avvio della
        chiavetta: non deve stare fra i file che installa.sh mette nell'immagine (e quindi sul disco)."""
        installa = (PROGETTO / "sistema" / "installa.sh").read_text()
        self.assertNotIn("49-pixellino-live", installa)
        live = (PROGETTO / "sistema" / "pixellino-live").read_text()
        self.assertIn("/etc/polkit-1/rules.d/49-pixellino-live.rules", live)

    def test_procedura_dalla_live_senza_internet(self):
        procedura = (PROGETTO / "installazione" / "procedura-guidata").read_text()
        self.assertIn("/etc/giochi/installato-dalla-live", procedura)
        self.assertIn("/etc/giochi/installato-dalla-live", (QUI / "dopo-calamares.sh").read_text())

    def test_immagine_senza_cose_uniche(self):
        crea = (QUI / "crea-live.sh").read_text()
        self.assertIn("rm -f /etc/ssh/ssh_host_*", crea)
        self.assertIn(": >/etc/machine-id", crea)
        self.assertIn("ssh-keygen -A", (QUI / "dopo-calamares.sh").read_text())


class TestProveSulPortatile(unittest.TestCase):
    """Gli errori trovati nelle prove sul portatile (30 dicembre): che non tornino."""

    def test_primo_avvio_senza_stallo_con_plymouth(self):
        servizio = (PROGETTO / "installazione" / "giochi-primo-avvio.service").read_text()
        dopo = next(r for r in servizio.splitlines() if r.startswith("After="))
        self.assertNotIn("plymouth-quit-wait", dopo)
        self.assertIn("timeout 10 plymouth quit || pkill -KILL -x plymouthd", servizio)
        self.assertIn("display-manager.service", servizio)

    def test_grub_pc_sa_su_quale_disco(self):
        script = (QUI / "dopo-calamares.sh").read_text()
        self.assertLess(script.index("grub-pc/install_devices"), script.index("grub-pc_*.deb"))
        # i passi di Pixellino prima di quelli di GRUB
        self.assertLess(script.index("giochi-primo-avvio.service"), script.index("dpkg -i"))

    def test_orologio_di_windows(self):
        self.assertIn("LOCAL", (QUI / "dopo-calamares.sh").read_text())
        self.assertIn("set-local-rtc 1 --adjust-system-clock",
                      (PROGETTO / "installazione" / "avvio-accanto").read_text())

    def test_menu_uefi_con_il_carattere_del_grub_firmato(self):
        self.assertIn("loadfont unicode", (QUI / "grub.cfg").read_text())

    @unittest.skipIf(shutil.which("grub-script-check") is None, "manca grub-script-check (grub-common)")
    def test_grub_cfg_senza_errori_di_sintassi(self):
        # Un "||" nel grub.cfg faceva saltare tutto il blocco dei caratteri e della grafica (31 dicembre)
        esito = subprocess.run(["grub-script-check", str(QUI / "grub.cfg")], capture_output=True, text=True)
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)

    def test_menu_bios_in_italiano(self):
        self.assertIn("menu autoboot", (QUI / "isolinux.cfg").read_text())

    @unittest.skipIf(yaml is None, "manca PyYAML")
    def test_alla_fine_togli_la_chiavetta_poi_invio(self):
        self.assertIn("fine-installazione", leggi("modules/finished.conf")["restartNowCommand"])
        script = (QUI / "fine-installazione").read_text()
        # dopo il passaggio a busybox in memoria niente deve venire dalla chiavetta: solo $B e i comandi della shell
        dopo = script.split("<<'FINE'")[1].split("\nFINE\n")[0]
        for riga in dopo.splitlines():
            parola = riga.strip().split(" ")[0] if riga.strip() and not riga.strip().startswith("#") else ""
            with self.subTest(riga=riga):
                self.assertTrue(parola in ("", "$B", "exec", "printf", "read") or
                                parola.startswith('B="/run/pixellino-fine/'))
        self.assertIn("reboot -f", dopo)
        self.assertIn("Togli la chiavetta, poi premi Invio", dopo)


class TestTraduzioneCalamares(unittest.TestCase):
    """La traduzione italiana corretta di Calamares (traduzione-calamares/, errori-prova-live.md 11, 16, 18-20)."""

    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("correggi", QUI / "traduzione-calamares" / "correggi.py")
        self.correggi = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.correggi)

    def test_l_originale_e_quello_di_calamares_3_3_14(self):
        import hashlib
        impronta = hashlib.sha256(self.correggi.ORIGINALE.read_bytes()).hexdigest()
        self.assertEqual(impronta, "6fbacd603d4d31dc55add3df7b389516b6e181f55ff2b338d2e94e3993531fab")

    def test_ogni_correzione_trova_la_sua_frase(self):
        import tempfile
        import xml.etree.ElementTree as ET
        with tempfile.TemporaryDirectory() as cartella:
            uscita = Path(cartella) / "calamares_it_IT.ts"
            self.assertEqual(self.correggi.main([str(uscita)]), 0)
            frasi = {(f["contesto"], f["inglese"]) for f in self.correggi.leggi_correzioni()}
            corrette = set()
            for contesto in ET.parse(uscita).getroot().iter("context"):
                for messaggio in contesto.findall("message"):
                    chiave = (contesto.findtext("name"), messaggio.findtext("source"))
                    if chiave in frasi:
                        self.assertIsNone(messaggio.find("translation").get("type"))
                        corrette.add(chiave)
            self.assertEqual(corrette, frasi)

    def test_i_difetti_visti_sul_portatile(self):
        testi = " ".join(t for f in self.correggi.leggi_correzioni()
                         for t in (f["italiano"] if isinstance(f["italiano"], list) else [f["italiano"]]))
        for difetto in ("affianco", "nuova<strong>", "</ h1>", " .", "MiB</strong> partizione", "Installa%1"):
            self.assertNotIn(difetto, testi)
        self.assertIn("una scritta ti dice quando togliere la chiavetta", testi)

    def test_segnaposto_cambiati_o_frase_che_non_c_e(self):
        import tempfile
        originale = (QUI / "traduzione-calamares" / "correzioni.toml").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as cartella:
            file = Path(cartella) / "correzioni.toml"
            file.write_text(originale.replace('"%1 sarà ridotta a %2 MiB', '"%1 sarà ridotta a MiB', 1), encoding="utf-8")
            with self.assertRaises(self.correggi.Errore):
                self.correggi.leggi_correzioni(file)
        import xml.etree.ElementTree as ET
        with self.assertRaises(self.correggi.Errore):
            self.correggi.correggi(ET.parse(self.correggi.ORIGINALE),
                                   [{"contesto": "ChoicePage", "inglese": "Non esiste", "italiano": "x"}])

    @unittest.skipIf(not Path("/usr/lib/qt6/bin/lrelease").exists(), "manca lrelease (qt6-l10n-tools)")
    def test_si_compila(self):
        import tempfile
        with tempfile.TemporaryDirectory() as cartella:
            ts, qm = Path(cartella) / "it.ts", Path(cartella) / "calamares_it_IT.qm"
            self.correggi.main([str(ts)])
            r = subprocess.run(["/usr/lib/qt6/bin/lrelease", str(ts), "-qm", str(qm)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("0 unfinished", r.stdout)


class TestProtezioni(unittest.TestCase):
    """protezioni/: i limiti per Windows e per Linux, sfdisk e wipefs della chiavetta live (seconda prova sul
    portatile, errori 1 e 2; terza prova, 20 GB al massimo)."""

    LIMITI = str(QUI / "protezioni" / "limiti.sh")

    def setUp(self):
        import tempfile
        self.cartella = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.cartella)

    def programma(self, nome: str, testo: str) -> Path:
        file = self.cartella / nome
        file.write_text("#!/bin/sh\n" + testo, encoding="utf-8")
        file.chmod(0o755)
        return file

    def ntfsinfo(self, *argomenti: str, liberi: int = 4_000_000) -> str:
        vero = self.programma("ntfsinfo.vero", f"""echo "Volume Information"
echo "	Cluster Size: 4096"
echo "	Volume Size in Clusters: 20000000"
echo "	Free Clusters: {liberi} (20,0%)"
echo "argomenti: $*"
""")
        r = subprocess.run([str(QUI / "protezioni" / "ntfsinfo"), *argomenti], capture_output=True, text=True,
                           env={"PIXELLINO_NTFSINFO_VERO": str(vero), "PIXELLINO_RISERVA_GIB": "10",
                                "PIXELLINO_LIMITI": self.LIMITI})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_ntfsinfo_toglie_dieci_giga_ai_cluster_liberi(self):
        uscita = self.ntfsinfo("--mft", "--force", "/dev/sda3")
        # 10 GiB = 2621440 cluster da 4096 byte
        self.assertIn("Free Clusters: 1378560 (20,0%)", uscita)
        self.assertIn("Cluster Size: 4096", uscita)
        self.assertIn("argomenti: --mft --force /dev/sda3", uscita)

    def test_ntfsinfo_con_poco_spazio_libero_arriva_a_zero(self):
        self.assertIn("Free Clusters: 0 (20,0%)", self.ntfsinfo("--mft", "--force", "/dev/sda3", liberi=1000))

    def test_ntfsinfo_a_pixellino_al_massimo_venti_giga(self):
        # 20 milioni di cluster da 4096 (76 GiB), 15 milioni liberi: senza il massimo Windows potrebbe scendere molto
        uscita = self.ntfsinfo("--mft", "--force", "/dev/sda3", liberi=15_000_000)
        liberi = int(uscita.split("Free Clusters: ")[1].split()[0])
        minimo_windows = round((20_000_000 - liberi) * 4096 * 1.1)          # come lo calcola Calamares
        a_pixellino = 20_000_000 * 4096 - minimo_windows
        self.assertLessEqual(a_pixellino, 20 * 2**30)
        self.assertGreater(a_pixellino, 20 * 2**30 - 2**20)

    def ntfsresize(self, *argomenti: str) -> subprocess.CompletedProcess:
        info = self.programma("ntfsinfo.vero", """echo "	Cluster Size: 4096"
echo "	Volume Size in Clusters: 20000000"
echo "	Free Clusters: 15000000 (75,0%)"
""")
        vero = self.programma("ntfsresize.vero", 'echo "VERO $*"\n')
        return subprocess.run([str(QUI / "protezioni" / "ntfsresize"), *argomenti], capture_output=True, text=True,
                              env={"PIXELLINO_NTFSINFO_VERO": str(info), "PIXELLINO_NTFSRESIZE_VERO": str(vero),
                                   "PIXELLINO_LIMITI": self.LIMITI})

    def test_ntfsresize_ai_limiti_passa(self):
        totale = 20_000_000 * 4096
        r = self.ntfsresize("--no-progress-bar", "--force", "/dev/sda3", "--size", str(totale - 20 * 2**30),
                            "--no-action")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("VERO --no-progress-bar --force /dev/sda3 --size", r.stdout)

    def test_ntfsresize_barra_lasciata_a_meta_si_ferma(self):
        r = self.ntfsresize("--no-progress-bar", "--force", "/dev/sda3", "--size", str(20_000_000 * 4096 // 2),
                            "--no-action")
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("VERO", r.stdout)
        self.assertIn("a Pixellino andrebbero 38 GB", r.stderr)

    def test_ntfsresize_windows_con_poco_spazio_si_ferma(self):
        usati = 5_000_000 * 4096
        r = self.ntfsresize("--no-progress-bar", "--force", "/dev/sda3", "--size", str(usati + 5 * 2**30))
        self.assertEqual(r.returncode, 1)
        self.assertIn("a Windows resterebbero solo 5 GB liberi", r.stderr)

    def test_ntfsresize_senza_size_passa(self):
        r = self.ntfsresize("--info", "--force", "/dev/sda3")
        self.assertEqual(r.stdout.strip(), "VERO --info --force /dev/sda3")

    def test_ntfsinfo_senza_mft_non_cambia_niente(self):
        self.assertIn("Free Clusters: 4000000 ", self.ntfsinfo("--force", "/dev/sda3"))

    # --- Linux (ext2/3/4): dumpe2fs e resize2fs, con l'uscita di "dumpe2fs -h" vera ---------------------------
    def info_ext4(self, liberi: int) -> Path:
        return self.programma("dumpe2fs.vero", f"""case " $* " in *" -h "*) ;; *) echo "TUTTO $*"; exit 0 ;; esac
echo "dumpe2fs 1.47.2 (1-Jan-2025)" >&2
echo "Filesystem volume name:   <none>"
echo "Block count:              20000000"
echo "Reserved block count:     1000000"
echo "Overhead clusters:        300000"
echo "Free blocks:              {liberi}"
echo "Free inodes:              5000000"
echo "Block size:               4096"
""")

    def dumpe2fs(self, *argomenti: str, liberi: int = 4_000_000) -> str:
        r = subprocess.run([str(QUI / "protezioni" / "dumpe2fs"), *argomenti], capture_output=True, text=True,
                           env={"PIXELLINO_DUMPE2FS_VERO": str(self.info_ext4(liberi)), "PIXELLINO_LIMITI": self.LIMITI})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_dumpe2fs_toglie_dieci_giga_ai_blocchi_liberi(self):
        uscita = self.dumpe2fs("-h", "/dev/sda4")
        self.assertIn("Free blocks:              1378560\n", uscita)
        self.assertIn("Free inodes:              5000000", uscita)
        self.assertIn("Block count:              20000000", uscita)

    def test_dumpe2fs_a_pixellino_al_massimo_venti_giga(self):
        uscita = self.dumpe2fs("-h", "/dev/sda4", liberi=15_000_000)
        liberi = int(uscita.split("Free blocks:")[1].split()[0])
        minimo_linux = round((20_000_000 - liberi) * 4096 * 1.1)            # come lo calcola Calamares
        a_pixellino = 20_000_000 * 4096 - minimo_linux
        self.assertLessEqual(a_pixellino, 20 * 2**30)
        self.assertGreater(a_pixellino, 20 * 2**30 - 2**20)

    def test_dumpe2fs_con_poco_spazio_libero_arriva_a_zero(self):
        self.assertIn("Free blocks:              0\n", self.dumpe2fs("-h", "/dev/sda4", liberi=1000))

    def test_dumpe2fs_senza_h_non_cambia_niente(self):
        self.assertEqual(self.dumpe2fs("/dev/sda4").strip(), "TUTTO /dev/sda4")

    def resize2fs(self, *argomenti: str) -> subprocess.CompletedProcess:
        vero = self.programma("resize2fs.vero", 'echo "VERO $*"\n')
        return subprocess.run([str(QUI / "protezioni" / "resize2fs"), *argomenti], capture_output=True, text=True,
                              env={"PIXELLINO_DUMPE2FS_VERO": str(self.info_ext4(15_000_000)),
                                   "PIXELLINO_RESIZE2FS_VERO": str(vero), "PIXELLINO_LIMITI": self.LIMITI})

    def test_resize2fs_ai_limiti_passa(self):
        totale = 20_000_000 * 4096
        r = self.resize2fs("/dev/sda4", f"{(totale - 20 * 2**30) // 512}s")      # come lo chiama kpmcore
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("VERO /dev/sda4", r.stdout)

    def test_resize2fs_barra_lasciata_a_meta_si_ferma(self):
        r = self.resize2fs("/dev/sda4", f"{20_000_000 * 4096 // 2 // 512}s")
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("VERO", r.stdout)
        self.assertIn("a Pixellino andrebbero 38 GB", r.stderr)

    def test_resize2fs_linux_con_poco_spazio_si_ferma(self):
        usati = 5_000_000 * 4096
        for misura in (f"{(usati + 5 * 2**30) // 1024}K", str((usati + 5 * 2**30) // 4096)):
            with self.subTest(misura=misura):
                r = self.resize2fs("-f", "/dev/sda4", misura)
                self.assertEqual(r.returncode, 1)
                self.assertIn("all'altro sistema resterebbero solo 5 GB liberi", r.stderr)

    def test_resize2fs_ingrandire_o_misura_minima_passa(self):
        for argomenti in (("/dev/sda4",), ("-P", "/dev/sda4"), ("/dev/sda4", f"{20_000_000 * 8}s")):
            with self.subTest(argomenti=argomenti):
                r = self.resize2fs(*argomenti)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.strip(), "VERO " + " ".join(argomenti))

    def test_le_protezioni_si_installano_e_sono_sh_valido(self):
        testo = (QUI / "prima-di-calamares.sh").read_text(encoding="utf-8")
        for programma in ("/usr/bin/ntfsinfo", "/usr/sbin/ntfsresize", "/usr/sbin/dumpe2fs", "/usr/sbin/resize2fs",
                          "/usr/sbin/sfdisk", "/usr/sbin/wipefs"):
            with self.subTest(programma=programma):
                self.assertIn(f"proteggi {programma}\n", testo)
                subprocess.run(["sh", "-n", str(QUI / "protezioni" / programma.rsplit("/", 1)[1])], check=True)
        subprocess.run(["sh", "-n", self.LIMITI], check=True)

    def sfdisk(self, *argomenti: str) -> subprocess.CompletedProcess:
        # dischi finti: /sys con sda (1 EFI, 2 riservata, 3 Windows, 4 Mint, 5 Pixellino vecchio, 6 vuota)
        sys_finto = self.cartella / "sys"
        for n in range(1, 7):
            (sys_finto / "block" / "sda" / f"sda{n}").mkdir(parents=True, exist_ok=True)
            (sys_finto / "block" / "sda" / f"sda{n}" / "partition").write_text(f"{n}\n")
        dentro = self.cartella / "dentro"
        for n, rilascio, pixellino in ((4, 'NAME="Linux Mint"', False), (5, 'NAME="Debian GNU/Linux"', True)):
            (dentro / f"sda{n}" / "etc").mkdir(parents=True, exist_ok=True)
            (dentro / f"sda{n}" / "etc" / "os-release").write_text(rilascio + "\n")
            if pixellino:
                (dentro / f"sda{n}" / "opt" / "sistema-bambini").mkdir(parents=True, exist_ok=True)
        (dentro / "sda6").mkdir(parents=True, exist_ok=True)
        tipi = {"sda1": "vfat", "sda2": "", "sda3": "ntfs", "sda4": "ext4", "sda5": "ext4", "sda6": "ext4"}
        riconosci = self.programma("riconosci-finto.sh", f"""SYS={sys_finto}
. {QUI.parent / "riconosci.sh"}
proprieta() {{ case "$1:$2" in {" ".join(f"/dev/{p}:ID_FS_TYPE) echo {t} ;;" for p, t in tipi.items())} esac; }}
bitlocker() {{ return 1; }}
monta() {{ [ -d "{dentro}/${{1#/dev/}}" ] || return 1; rmdir "$2" && ln -s "{dentro}/${{1#/dev/}}" "$2"; }}
smonta() {{ rm "$1" && mkdir "$1"; }}
""")
        vero = self.programma("vero", 'echo "VERO $*"\n')
        programma = "wipefs" if argomenti[:1] == ("wipefs",) else "sfdisk"
        argomenti = argomenti[1:] if programma == "wipefs" else argomenti
        return subprocess.run([str(QUI / "protezioni" / programma), *argomenti], capture_output=True, text=True,
                              env={"PIXELLINO_SFDISK_VERO": str(vero), "PIXELLINO_WIPEFS_VERO": str(vero),
                                   "PIXELLINO_RICONOSCI": str(riconosci),
                                   "PIXELLINO_PROTETTE": str(QUI / "protezioni" / "protette.sh")})

    def test_sfdisk_non_cancella_windows_ne_mint(self):
        for numero, cosa in (("3", "Windows"), ("4", "Linux Mint")):
            with self.subTest(numero=numero):
                r = self.sfdisk("--force", "--delete", "/dev/sda", numero)
                self.assertEqual(r.returncode, 1)
                self.assertNotIn("VERO", r.stdout)
                self.assertIn(f"/dev/sda{numero} contiene {cosa}", r.stderr)

    def test_sfdisk_cancella_un_pixellino_vecchio_o_una_partizione_vuota(self):
        for numero in ("5", "6"):
            with self.subTest(numero=numero):
                r = self.sfdisk("--force", "--delete", "/dev/sda", numero)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.strip(), f"VERO --force --delete /dev/sda {numero}")

    def test_wipefs_non_cancella_la_firma_di_windows_ne_di_mint(self):
        for numero, cosa in (("3", "Windows"), ("4", "Linux Mint")):
            with self.subTest(numero=numero):
                r = self.sfdisk("wipefs", "--all", f"/dev/sda{numero}")
                self.assertEqual(r.returncode, 1)
                self.assertNotIn("VERO", r.stdout)
                self.assertIn(f"/dev/sda{numero} contiene {cosa}", r.stderr)

    def test_wipefs_su_pixellino_vecchio_partizione_vuota_o_disco_intero(self):
        for dispositivo in ("/dev/sda5", "/dev/sda6", "/dev/sda"):
            with self.subTest(dispositivo=dispositivo):
                r = self.sfdisk("wipefs", "--all", dispositivo)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.strip(), f"VERO --all {dispositivo}")

    def test_sfdisk_senza_delete_passa_tutto(self):
        r = self.sfdisk("--force", "--part-type", "/dev/sda", "3", "ef")
        self.assertEqual(r.stdout.strip(), "VERO --force --part-type /dev/sda 3 ef")


if __name__ == "__main__":
    unittest.main()
