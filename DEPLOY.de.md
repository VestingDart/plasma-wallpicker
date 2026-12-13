# Anleitung: Installieren, Quelle einrichten und benutzen

[English](DEPLOY.md) · **Deutsch**

Diese Anleitung führt dich einmal komplett durch: vom leeren System bis zum
Tastenkürzel, das deine Wallpaper anzeigt.

**Voraussetzungen**

- CachyOS (oder ein anderes Arch-basiertes System) mit **KDE Plasma 6**
- `git` (auf CachyOS vorinstalliert)
- Optional: ein Cloud-Speicher (Proton Drive, Google Drive, Nextcloud, …)

**Inhalt**

1. [Installieren](#schritt-1-installieren)
2. [Erster Start: Quelle wählen](#schritt-2-erster-start-quelle-wählen)
3. [Variante A: Ordner auf diesem Computer](#variante-a-ordner-auf-diesem-computer)
4. [Variante B: Cloud-Speicher verbinden](#variante-b-cloud-speicher-verbinden)
   - [Proton Drive](#proton-drive) · [Google Drive](#google-drive) ·
     [Nextcloud / WebDAV](#nextcloud--webdav-selbst-gehostet) ·
     [SFTP / eigener Server / NAS](#sftp--eigener-server--nas-selbst-gehostet) ·
     [Andere Anbieter](#andere-anbieter)
5. [Benutzen](#schritt-3-benutzen) · [Wechsler](#wechsler-karussell) · [Wallpaper Engine](#wallpaper-engine-live-wallpaper)
6. [Aktualisieren](#aktualisieren) · [Fehlerbehebung](#fehlerbehebung) · [Deinstallieren](#deinstallieren)

---

## Schritt 1: Installieren

```bash
git clone https://github.com/VestingDart/plasma-wallpicker.git ~/plasma-wallpicker
```

```bash
cd ~/plasma-wallpicker
```

```bash
./install.sh
```

Das Skript

- installiert bei Bedarf `python-pyqt6` und `rclone` (fragt nach deinem sudo-Passwort),
- kopiert das Programm nach `~/.local/share/plasma-wallpicker/` und verlinkt es als `~/.local/bin/plasma-wallpicker`,
- legt den Startmenü-Eintrag **„Plasma Wallpicker“** an,
- legt **„Wallpaper-Wechsler“** an und setzt dafür das Tastenkürzel **Meta+Alt+W** (Meta = Windows-Taste),
- richtet einen Timer für den automatischen Cloud-Abgleich ein. Der läuft nur, wenn du
  einen Cloud-Speicher nutzt.

> Anderes Tastenkürzel oder anderer Sync-Abstand:
> `SHORTCUT="Meta+Shift+W" SYNC_MINUTES=5 ./install.sh`

---

## Schritt 2: Erster Start: Quelle wählen

Starte **„Plasma Wallpicker“** aus dem Startmenü (oder drück **Meta+Alt+W**). Beim ersten
Start erscheint ein Willkommensfenster:

<img src="docs/welcome.de.png" alt="Willkommensfenster" width="560">

> **Sprache:** Der Picker startet auf Englisch. Oben rechts im Willkommensfenster
> (🌐) kannst du auf **Deutsch** umstellen. Das Fenster startet dann kurz neu.
> Später geht das unter ⚙ Einstellungen → Sprache.

| Auswahl | Was passiert |
|---|---|
| **📁 Von diesem Computer** | Du gibst den Pfad zu einem Ordner ein, fertig. → [Variante A](#variante-a-ordner-auf-diesem-computer) |
| **☁ Aus einem Cloud-Speicher** | Die Einstellungen öffnen sich, du wählst dein rclone-Remote. → [Variante B](#variante-b-cloud-speicher-verbinden) |
| **Überspringen** | Der Picker nutzt `~/Bilder/Wallpapers`. Einrichten kannst du später jederzeit. |

Alles lässt sich später unter **⚙ Einstellungen** (unten links im Picker oder `Strg+,`)
ändern, auch die Sprache.

---

## Variante A: Ordner auf diesem Computer

1. Im Willkommensfenster **„Von diesem Computer“** wählen.
2. Den **Pfad** zu deinem Wallpaper-Ordner eingeben, z. B. `/home/DEINNAME/Bilder/Wallpapers`,
   oder über **„Durchsuchen …“** auswählen. `~/Bilder/Wallpapers` geht auch.
3. **Fertig** klicken. Gibt es den Ordner noch nicht, fragt der Picker, ob er ihn anlegen soll.

<img src="docs/local-folder.de.png" alt="Pfad eingeben" width="560">

Unterordner werden zu Kategorien:

```
~/Bilder/Wallpapers/
├── Anime/
├── Minimal/
└── Natur/
    ├── Berge/
    └── Meer/
```

Neue Bilder einfach in den Ordner kopieren. Sie erscheinen sofort im Picker, auch wenn
er gerade offen ist.

> **Tipp für Selbst-Hoster:** Der lokale Ordner kann auch ein eingebundenes NAS
> (`/mnt/nas/Wallpapers`) oder ein **Syncthing**-Ordner sein. So synchronisierst du
> Wallpaper zwischen deinen Geräten ganz ohne Cloud-Anbieter.

---

## Variante B: Cloud-Speicher verbinden

Der Picker gleicht über **rclone** einen Ordner in deinem Cloud-Speicher mit einem
lokalen Ordner ab. Das geht in drei Schritten:

1. In der Cloud einen Ordner **`Wallpapers`** anlegen (Unterordner = Kategorien) und
   ein paar Bilder hochladen.
2. Den Cloud-Speicher **einmalig mit rclone verbinden**: `rclone config`, siehe unten
   für deinen Anbieter.
3. Im Picker unter **⚙ Einstellungen** die Quelle **„Cloud-Speicher über rclone“** wählen,
   das Remote auswählen, **„Verbindung testen“** klicken und **Speichern**.

<img src="docs/settings.de.png" alt="Einstellungen" width="560">

Beim Speichern schaltet der Picker den automatischen Abgleich (alle 15 Minuten) ein.
Mit **„⟳ Jetzt synchronisieren“** holst du neue Bilder sofort.

**Abgleich-Modus** (in den Einstellungen):

| Modus | Verhalten |
|---|---|
| **Spiegeln** (Standard) | Lokal = Cloud. Was du in der Cloud löschst, verschwindet auch lokal. Bilder, die du nur lokal hineinlegst, werden beim nächsten Abgleich entfernt. |
| **Nur hinzufügen** | Neue Bilder aus der Cloud kommen dazu, lokal wird nie etwas gelöscht. |

Den Namen, den du in `rclone config` vergibst (z. B. `proton`, `gdrive`, `nextcloud`),
wählst du später in den Einstellungen als **Remote** aus.

`rclone config` fragt viele Dinge. Für alles, was in den Tabellen unten nicht steht,
einfach **Enter** drücken (Standardwert). Zum Starten immer:

```bash
rclone config
```

und dort `n` (New remote).

### Proton Drive

| rclone fragt | Du antwortest |
|---|---|
| `name>` | `proton` |
| `Storage>` | `protondrive` |
| `username>` | deine Proton-Adresse, z. B. `name@proton.me` |
| `password` → `y) Yes, type in my own password` | `y`, dann dein Proton-Passwort zweimal |
| `2fa>` | aktueller 6-stelliger Code aus deiner Authenticator-App (leer, wenn kein 2FA) |
| `mailbox_password` | leer lassen (nur für den alten Zwei-Passwort-Modus) |
| `Edit advanced config?` | `n` |
| `Keep this "proton" remote?` | `y`, danach `q` |

Den 2FA-Code braucht rclone nur bei der Einrichtung.

### Google Drive

| rclone fragt | Du antwortest |
|---|---|
| `name>` | `gdrive` |
| `Storage>` | `drive` |
| `client_id>` / `client_secret>` | leer lassen |
| `scope>` | `1` (voller Zugriff) oder `2` (nur lesen, reicht für den Picker) |
| `service_account_file>` | leer lassen |
| `Edit advanced config?` | `n` |
| `Use web browser to automatically authenticate?` | `y`: Es öffnet sich der Browser, bei Google anmelden und zustimmen |
| `Configure this as a Shared Drive?` | `n` |
| `Keep this "gdrive" remote?` | `y`, danach `q` |

### Nextcloud / WebDAV (selbst gehostet)

Erstelle vorher in Nextcloud ein **App-Passwort**: Einstellungen → Sicherheit →
„Neues App-Passwort erstellen“.

| rclone fragt | Du antwortest |
|---|---|
| `name>` | `nextcloud` |
| `Storage>` | `webdav` |
| `url>` | `https://DEINE-CLOUD/remote.php/dav/files/BENUTZERNAME/` |
| `vendor>` | `nextcloud` (für ownCloud: `owncloud`, sonst `other`) |
| `user>` | dein Nextcloud-Benutzername |
| `password` → `y` | das App-Passwort |
| `bearer_token>` | leer lassen |
| `Keep this "nextcloud" remote?` | `y`, danach `q` |

### SFTP / eigener Server / NAS (selbst gehostet)

Funktioniert mit jedem Linux-Server, Raspberry Pi oder NAS mit SSH-Zugang.

| rclone fragt | Du antwortest |
|---|---|
| `name>` | `server` |
| `Storage>` | `sftp` |
| `host>` | Adresse des Servers, z. B. `192.168.1.10` oder `nas.example.com` |
| `user>` | dein SSH-Benutzer |
| `port>` | leer (22) |
| `password` | leer lassen, wenn du dich per SSH-Schlüssel anmeldest. Sonst `y` und Passwort |
| `key_file>` | z. B. `~/.ssh/id_ed25519` (bei Schlüssel-Anmeldung) |
| `Keep this "server" remote?` | `y`, danach `q` |

In den Einstellungen als **Ordner in der Cloud** dann den Pfad auf dem Server angeben,
z. B. `/srv/wallpapers` oder `Bilder/Wallpapers` (relativ zum Home-Verzeichnis).

> Ein NAS per **SMB** geht genauso mit Typ `smb`. Ein **MinIO**/S3-Server mit Typ `s3`.

### Andere Anbieter

rclone unterstützt über 70 Speicher, darunter OneDrive (`onedrive`), Dropbox (`dropbox`),
pCloud, MEGA, Box, Koofr, Seafile und Backblaze B2. Die Einrichtung läuft immer über
`rclone config`. Anleitungen je Anbieter: <https://rclone.org/docs/>.

### Verbindung prüfen

Ob rclone deinen Speicher sieht, kannst du auch im Terminal testen (Name anpassen):

```bash
rclone lsd proton:
```

```bash
rclone ls proton:Wallpapers
```

Ob der automatische Abgleich läuft:

```bash
systemctl --user list-timers plasma-wallpicker-sync.timer
```

---

## Schritt 3: Benutzen

- **Plasma Wallpicker** wie jedes Programm aus dem Startmenü starten. Das Hauptfenster
  (Raster) öffnet sich.
- **Meta+Alt+W** öffnet zusätzlich den **Wechsler** im Vollbild, auch wenn das Hauptfenster
  offen ist, und zwar auf dem Bildschirm, auf dem du gerade arbeitest. Nochmal drücken schließt
  ihn; nach **Enter** schließt er sich von selbst.
- Links eine **Kategorie** wählen, dann auf ein Bild **klicken**. Es wird sofort auf allen
  Bildschirmen gesetzt.
- **Rechtsklick** auf ein Bild: auch als Sperrbildschirm setzen, Favorit, im Dateimanager zeigen.
- Unten links:
  - **Auch Sperrbildschirm**: Jedes gewählte Bild wird auch auf den Sperrbildschirm gesetzt.
  - **Nach Auswahl schließen**: Das Fenster geht nach dem Klick von selbst zu.
  - **⟳ Jetzt synchronisieren** (nur bei Cloud): sofort abgleichen.
  - **📂 Ordner öffnen** und **⚙ Einstellungen**.

| Taste | Funktion |
|---|---|
| `Strg+F` | Suchen |
| `Strg+D` | Ausgewähltes Bild als Favorit markieren |
| `Strg+R` | Zufälliges Wallpaper aus der aktuellen Ansicht |
| `Strg+,` | Einstellungen |
| `F5` | Ordner neu einlesen |
| `Esc` | Schließen |

**Neues Wallpaper von unterwegs (Cloud):** Bild in der App deines Cloud-Speichers in
`Wallpapers` hochladen. Spätestens 15 Minuten später ist es im Picker, sofort mit
„Jetzt synchronisieren“.

**Zufälliges Wallpaper ohne Fenster**, zum Beispiel für ein zweites Kürzel unter
Systemeinstellungen → Tastatur → Kurzbefehle:

```bash
~/.local/bin/plasma-wallpicker --random
```

---

## Wechsler (Karussell)

**Meta+Alt+W** öffnet den Wechsler im Vollbild, oder oben im Hauptfenster auf **◧ Karussell**
klicken. **▦ Raster** unten bringt dich ins Hauptfenster. Soll das Kürzel lieber das
Hauptfenster öffnen? ⚙ Einstellungen → **Tastenkürzel öffnet**.

| Taste | Aktion |
|---|---|
| `←` `→` / Mausrad | Blättern |
| `Enter` / Klick auf die mittlere Karte | Als Hintergrund setzen und Wechsler schließen |
| Klick auf eine seitliche Karte | Dorthin springen |
| `F` | Favorit |
| `R` | Zufälliges Wallpaper (bleibt offen, nochmal drücken für ein anderes) |
| `L` | Auch den Sperrbildschirm setzen |
| `/` | Suchen |
| `G` | Rasteransicht |
| `Esc` | Schließen |

Die obere Leiste zeigt Name, Ordner, **Auflösung** und Dateigröße. Wird die Auflösung
**gelb**, ist das Bild kleiner als dein Bildschirm und wirkt unscharf.

---

## Wallpaper Engine (Live-Wallpaper)

1. **Wallpaper Engine** in Steam besitzen und installieren (Steam für Linux).
2. Das KDE-Plugin **wallpaper-engine-kde-plugin** aus dem AUR installieren. Erst den genauen
   Paketnamen suchen:

   ```bash
   paru -Ss wallpaper-engine
   ```

   Das passende Paket installieren, dann **ab- und wieder anmelden**.
3. Picker öffnen: Deine abonnierten Wallpaper erscheinen im Tab **● Wallpaper Engine** (Karussell) bzw.
   im Abschnitt **Wallpaper Engine** der Seitenleiste (Hauptfenster). ⚙ Einstellungen →
   Wallpaper Engine zeigt, was gefunden wurde.
4. Optional: in Ordner sortieren. Am Ende dieses Abschnitts auf **＋ Neuer Ordner …** klicken,
   dann Wallpaper darauf ziehen (oder Rechtsklick auf ein Wallpaper → **📁 In Ordner
   verschieben**). Rechtsklick auf einen Ordner: Unterordner, umbenennen oder auflösen. Ein
   einsortiertes Wallpaper verschwindet aus **Nicht einsortiert** und aus dem Oberordner.

Der Picker merkt sich, wo du aufgehört hast: Fenstergröße, Ordner, Sortierung und den Tab im Wechsler.

**Neue holen (Suche direkt im Picker):**

1. Auf **⬇ Workshop** klicken (im Raster oben, im Karussell unten).
2. Beim ersten Mal fragt das Fenster nach einem **Steam-Web-API-Schlüssel**. Auf
   **Schlüssel-Seite öffnen** klicken, bei Steam anmelden, eine beliebige Domain eintragen
   (z. B. `localhost`), den Schlüssel kopieren, einfügen und **Speichern und suchen** klicken.
3. Suchen, nach Art filtern und sortieren. **Auf ein Ergebnis klicken**: Seine Seite öffnet
   sich in Steam. Dort **Abonnieren** klicken.
4. Beim Ergebnis steht **⏳ Warte auf Steam**, dann **✓ Installiert**, sobald Steam es
   heruntergeladen hat. Noch einmal draufklicken, und es ist dein Hintergrund.

Ohne Schlüssel sucht **In Steam öffnen** direkt in Steam. Abos gehören zu deinem Steam-Konto
und kommen auf jedem PC an, auf dem du Steam nutzt; einen Cloud-Ordner brauchst du dafür nicht.

Unterstützt: Video-, Szenen- und Web-Wallpaper. Der Sperrbildschirm behält bei Live-Wallpapern
sein Bild.

**Lässt ein Live-Wallpaper Plasma abstürzen** (schwarzer Bildschirm, Taskleiste weg; passiert bei
manchen *Szenen*), stellt der Picker innerhalb von etwa 15 Sekunden von selbst das vorherige
Wallpaper zurück, startet Plasma neu und sperrt dieses Wallpaper: rotes **⚠ LÄSST PLASMA
ABSTÜRZEN**, verschoben nach **Wallpaper Engine → ⚠ Lässt Plasma abstürzen**, nie wieder gesetzt.
Sein Ordner bleibt gespeichert: Rechtsklick → **Freigeben …** legt es dorthin zurück. Beim Anmelden sorgt ein Autostart-Eintrag dafür, dass kein gesperrtes Wallpaper mehr
gesetzt ist. Video-Wallpaper sind die sicherere Wahl.

---

## Aktualisieren

```bash
cd ~/plasma-wallpicker && git pull && ./install.sh
```

Einstellungen, Favoriten und rclone-Verbindungen bleiben erhalten.

---

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| Tastenkürzel reagiert nicht | `./install.sh` nochmal in deiner Plasma-Sitzung ausführen (es setzt das Kürzel in der laufenden Sitzung und meldet „Shortcut active“). Sonst: Systemeinstellungen → Tastatur → Kurzbefehle → nach „Wallpaper-Wechsler“ suchen und das Kürzel dort setzen. Achte darauf, dass „Plasma Wallpicker“ nicht auch Meta+Alt+W hat |
| „Cannot find 'org.kde.PlasmaShell.evaluateScript'“ oder die Taskleiste ist weg | plasmashell (Desktop und Taskleiste) ist abgestürzt, meist im Wallpaper-Engine-Plugin. Der Picker wartet jetzt, bis es neu gestartet ist. Bleibt die Taskleiste weg: mit Strg+Alt+T ein Terminal öffnen (oder Alt+Leertaste → „Desktop und Taskleiste reparieren“) und `plasma-wallpicker --rescue` ausführen. Das stellt auf dein letztes Bild zurück und startet Plasma neu. Normalerweise macht das der Absturzschutz innerhalb von ~15 s von selbst und sperrt das schuldige Wallpaper; nach einem Neustart erledigt es die Prüfung beim Anmelden. Ein gesperrtes Wallpaper liegt unter **⚠ Lässt Plasma abstürzen** und wird nie wieder gesetzt. Absturz-Details: `coredumpctl list plasmashell` |
| Kürzel ist schon belegt | `SHORTCUT="Meta+Shift+W" ./install.sh` oder in den Systemeinstellungen ändern |
| Willkommensfenster nochmal sehen | In `~/.config/plasma-wallpicker/config.json` `"setup_done": false` setzen |
| Remote fehlt in den Einstellungen | Erst `rclone config` ausführen, dann die Einstellungen neu öffnen |
| „Verbindung testen“ schlägt fehl | Im Terminal `rclone lsd NAME:` ausführen und die Fehlermeldung lesen |
| „rclone beendete sich mit Code 3“ | Der Ordner existiert nicht in der Cloud (Groß-/Kleinschreibung zählt: `wallpapers` ≠ `Wallpapers`). Mit `rclone lsd NAME:` die echten Ordnernamen ansehen, dann unter ⚙ Einstellungen → Ordner in der Cloud korrigieren |
| Anmeldung abgelaufen (Proton, Google, …) | `rclone config reconnect NAME:` |
| Picker zeigt „Ordner fehlt“ | Cloud: „Jetzt synchronisieren“. Lokal: in den Einstellungen den richtigen Ordner wählen |
| Timer läuft, aber nichts kommt an | Log ansehen: `journalctl --user -u plasma-wallpicker-sync.service -n 50` |
| Vorschaubilder veraltet | `rm -rf ~/.cache/plasma-wallpicker` und Picker neu öffnen |
| Wallpaper wirkt unscharf, im Picker aber scharf | Das Bild ist kleiner als dein Bildschirm; die kleinen Vorschaubilder verstecken das. Mit `file BILD.jpg` prüfen oder im Karussell auf die Auflösung schauen (gelb = zu klein). Eine größere Version des Bildes nehmen |
| Live-Wallpaper: „Plugin ist nicht installiert“ | wallpaper-engine-kde-plugin (AUR) installieren, dann ab- und wieder anmelden |
| Workshop-Suche: „Steam hat den API-Schlüssel abgelehnt“ | Auf steamcommunity.com/dev/apikey einen neuen Schlüssel holen und im Workshop-Fenster unter **API-Schlüssel** eintragen |
| Live-Wallpaper bleibt schwarz | Wallpaper Engine selbst muss in Steam installiert sein (das Plugin braucht dessen Dateien) |

Was ein Abgleich tun würde, ohne etwas zu ändern (Namen und Pfad anpassen):

```bash
rclone sync proton:Wallpapers ~/Bilder/Wallpapers -v --dry-run
```

---

## Deinstallieren

```bash
cd ~/plasma-wallpicker && ./uninstall.sh
```

Das entfernt Programm, Kürzel, Startmenü-Eintrag und Timer. Deine Bilder, die
Einstellungen und die rclone-Verbindungen bleiben erhalten. Eine rclone-Verbindung
löschen (Name anpassen):

```bash
rclone config delete proton
```
