# Anleitung: Installieren, mit Proton Drive verbinden und benutzen

Diese Anleitung führt dich einmal komplett durch: vom leeren System bis zum
Tastenkürzel, das deine Wallpaper aus Proton Drive anzeigt.

**Voraussetzungen**

- CachyOS (oder ein anderes Arch-basiertes System) mit **KDE Plasma 6**
- Ein **Proton-Konto** (Proton Drive ist auch im kostenlosen Plan dabei)
- `git` (auf CachyOS vorinstalliert)

**So funktioniert es**

```
Handy / Browser / anderer PC
        │  Bilder hochladen
        ▼
Proton Drive: /Wallpapers/…
        │  rclone holt neue Bilder (automatisch alle 15 min)
        ▼
~/Bilder/Wallpapers/…  (lokale Kopie)
        │  Meta+Alt+W
        ▼
Plasma Wallpicker → Klick → Hintergrund ist gesetzt
```

Proton Drive hat keinen offiziellen Linux-Client. Deshalb verbindet sich das Tool
über **rclone**, ein bewährtes Programm für Cloud-Speicher mit eingebauter
Proton-Drive-Unterstützung.

---

## Schritt 1: Proton Drive vorbereiten

1. Öffne <https://drive.proton.me> (oder die Proton-Drive-App auf dem Handy).
2. Lege im Hauptverzeichnis einen Ordner **`Wallpapers`** an.
3. Leg darin nach Wunsch **Unterordner** an. Jeder Unterordner wird im Picker zu einer
   eigenen Kategorie, auch verschachtelt:

   ```
   Wallpapers/
   ├── Anime/
   ├── Minimal/
   └── Natur/
       ├── Berge/
       └── Meer/
   ```

4. Lade ein paar Bilder hoch (JPG, PNG, WebP, AVIF, JXL …).

---

## Schritt 2: Herunterladen und installieren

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
- kopiert das Programm nach `~/.local/bin/plasma-wallpicker`,
- legt den Startmenü-Eintrag **„Plasma Wallpicker“** an,
- setzt das Tastenkürzel **Meta+Alt+W**,
- richtet einen Timer ein, der alle 15 Minuten synchronisiert.

Beim ersten Mal stellt es zwei Fragen. Einfach **Enter** drücken übernimmt den Vorschlag:

| Frage | Vorschlag | Bedeutung |
|---|---|---|
| Lokaler Wallpaper-Ordner | `~/Bilder/Wallpapers` | Wohin die Bilder kopiert werden |
| rclone-Remote und Ordner | `proton:Wallpapers` | Verbindungsname `proton` + Ordner in Proton Drive |

Am Ende meldet das Skript, dass das Remote `proton` noch fehlt. Das richtest du im
nächsten Schritt ein.

> Anderes Tastenkürzel oder anderer Sync-Abstand:
> `SHORTCUT="Meta+Shift+W" SYNC_MINUTES=5 ./install.sh`

---

## Schritt 3: Proton Drive mit rclone verbinden

```bash
rclone config
```

Beantworte die Fragen so (alles, was hier nicht steht: **Enter** für den Standardwert):

| rclone fragt | Du antwortest |
|---|---|
| `n) New remote` … | `n` |
| `name>` | `proton` |
| `Storage>` | `protondrive` (oder die Nummer, die davor steht) |
| `username>` | deine Proton-Adresse, z. B. `name@proton.me` |
| `password` → `y) Yes, type in my own password` | `y`, dann dein Proton-Passwort zweimal |
| `2fa>` | den aktuellen 6-stelligen Code aus deiner Authenticator-App (leer lassen, wenn du kein 2FA nutzt) |
| `mailbox_password` | leer lassen. Nur ausfüllen, wenn du in Proton den alten **Zwei-Passwort-Modus** nutzt |
| `Edit advanced config?` | `n` |
| `Keep this "proton" remote?` | `y` |
| `e/n/d/r/c/s/q>` | `q` (beenden) |

Der 2FA-Code wird nur bei der Einrichtung gebraucht. rclone merkt sich danach die
Anmeldung in `~/.config/rclone/rclone.conf`.

**Verbindung testen:**

```bash
rclone lsd proton:
```

Hier sollte dein Ordner `Wallpapers` auftauchen. Und die Bilder darin:

```bash
rclone ls proton:Wallpapers
```

---

## Schritt 4: Erster Sync und automatischer Abgleich

Bilder jetzt einmal holen:

```bash
~/.local/bin/plasma-wallpicker --sync
```

Automatischen Abgleich alle 15 Minuten einschalten:

```bash
systemctl --user enable --now plasma-wallpicker-sync.timer
```

Prüfen, ob der Timer läuft und wann er das nächste Mal startet:

```bash
systemctl --user list-timers plasma-wallpicker-sync.timer
```

> **Wichtig:** Der Abgleich läuft nur **von Proton Drive zum PC**. Der lokale Ordner ist
> ein Spiegel. Was du in Proton Drive löschst, verschwindet auch lokal, und Bilder, die du
> nur lokal hineinlegst, werden beim nächsten Sync entfernt. Neue Wallpaper also immer
> in Proton Drive hochladen.

---

## Schritt 5: Benutzen

- **Meta+Alt+W** drücken (Meta = Windows-Taste). Der Picker öffnet sich.
  Nochmal drücken schließt ihn.
- Links eine **Kategorie** wählen, dann auf ein Bild **klicken**. Es wird sofort auf allen
  Bildschirmen gesetzt.
- **Rechtsklick** auf ein Bild: auch als Sperrbildschirm setzen, zu Favoriten hinzufügen,
  im Dateimanager zeigen.
- Unten links:
  - **Auch Sperrbildschirm**: Jedes gewählte Bild wird auch auf den Sperrbildschirm gesetzt.
  - **Nach Auswahl schließen**: Das Fenster geht nach dem Klick von selbst zu.
  - **Mit Proton Drive syncen**: sofort abgleichen, ohne auf den Timer zu warten.

| Taste | Funktion |
|---|---|
| `Strg+F` | Suchen |
| `Strg+D` | Ausgewähltes Bild als Favorit markieren |
| `Strg+R` | Zufälliges Wallpaper aus der aktuellen Ansicht |
| `F5` | Ordner neu einlesen |
| `Esc` | Schließen |

**Neues Wallpaper von unterwegs:** Bild in der Proton-Drive-App in `Wallpapers` (oder
einen Unterordner) hochladen. Spätestens 15 Minuten später ist es im Picker. Sofort geht
es mit dem Sync-Knopf.

**Zufälliges Wallpaper ohne Fenster** (zum Beispiel für ein zweites Kürzel unter
Systemeinstellungen → Tastatur → Kurzbefehle):

```bash
~/.local/bin/plasma-wallpicker --random
```

---

## Aktualisieren

```bash
cd ~/plasma-wallpicker && git pull && ./install.sh
```

Einstellungen, Favoriten und die rclone-Verbindung bleiben dabei erhalten.

---

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| Tastenkürzel reagiert nicht | Einmal ab- und wieder anmelden. Sonst: Systemeinstellungen → Tastatur → Kurzbefehle → **Neu hinzufügen** → Anwendung → „Plasma Wallpicker“ → Kürzel festlegen |
| Kürzel ist schon belegt | `SHORTCUT="Meta+Shift+W" ./install.sh` oder in den Systemeinstellungen ändern |
| „Sync fehlgeschlagen“ | `rclone lsd proton:` im Terminal ausführen und die Fehlermeldung lesen |
| rclone meldet Anmeldefehler / Token abgelaufen | `rclone config reconnect proton:` (fragt ggf. erneut nach dem 2FA-Code) |
| Picker zeigt „Ordner fehlt“ | Erst `~/.local/bin/plasma-wallpicker --sync` ausführen |
| Timer läuft, aber nichts kommt an | Log ansehen: `journalctl --user -u plasma-wallpicker-sync.service -n 50` |
| Anderen Ordner oder anderes Remote nutzen | `~/.config/plasma-wallpicker/config.json` bearbeiten (`wallpaper_dir`, `rclone_remote`) |
| Vorschaubilder veraltet | `rm -rf ~/.cache/plasma-wallpicker` und Picker neu öffnen |

Den Sync-Befehl kannst du auch direkt ausprobieren, um alle Meldungen zu sehen:

```bash
rclone sync proton:Wallpapers ~/Bilder/Wallpapers -v --dry-run
```

`--dry-run` zeigt nur, was passieren würde, ohne etwas zu ändern.

---

## Deinstallieren

```bash
cd ~/plasma-wallpicker && ./uninstall.sh
```

Das entfernt Programm, Kürzel, Startmenü-Eintrag und Timer. Deine Bilder, die
Einstellungen und die rclone-Verbindung bleiben erhalten. rclone-Verbindung auch
löschen:

```bash
rclone config delete proton
```
