"""German translations: English source text -> German."""

DE = {
    # core / command line
    "Local folder": "Lokaler Ordner",
    "Neither plasma-apply-wallpaperimage nor qdbus was found.":
        "Weder plasma-apply-wallpaperimage noch qdbus gefunden.",
    "plasma-apply-wallpaperimage failed": "plasma-apply-wallpaperimage fehlgeschlagen",
    "qdbus failed": "qdbus fehlgeschlagen",
    "Local mode: no cloud storage configured, nothing to sync.":
        "Lokaler Modus: kein Cloud-Speicher eingerichtet, nichts zu synchronisieren.",
    "rclone is not installed (sudo pacman -S rclone).":
        "rclone ist nicht installiert (sudo pacman -S rclone).",
    "No wallpapers found in {path}": "Keine Wallpaper gefunden in {path}",
    "Wallpaper picker for KDE Plasma": "Wallpaper-Auswahl für KDE Plasma",
    "set a random wallpaper (no GUI)": "zufälliges Wallpaper setzen (ohne GUI)",
    "sync the folder with the cloud storage (rclone)":
        "Ordner mit dem Cloud-Speicher abgleichen (rclone)",
    # grid
    "● ACTIVE": "● AKTIV",
    "Loading …": "Wird geladen …",
    "Cannot be loaded": "Kann nicht geladen werden",
    # welcome dialog
    "Welcome": "Willkommen",
    "Welcome to Wallpicker 👋": "Willkommen beim Wallpicker 👋",
    "Where should your wallpapers come from? You can change this any time under ⚙ Settings.":
        "Woher sollen deine Wallpaper kommen? Das kannst du später jederzeit unter "
        "⚙ Einstellungen ändern.",
    "From this computer": "Von diesem Computer",
    "Use images from a folder on this PC": "Bilder aus einem Ordner auf diesem PC verwenden",
    "From a cloud storage": "Aus einem Cloud-Speicher",
    "Skip": "Überspringen",
    "Folder on this computer": "Ordner auf diesem Computer",
    "Enter the path to the folder that contains your wallpapers. Subfolders become "
    "categories in the picker.":
        "Gib den Pfad zu dem Ordner ein, in dem deine Wallpaper liegen. Unterordner werden "
        "im Picker zu Kategorien.",
    "Browse …": "Durchsuchen …",
    "Back": "Zurück",
    "Done": "Fertig",
    "Choose wallpaper folder": "Wallpaper-Ordner wählen",
    "Please enter a path or pick one with “Browse …”.":
        "Bitte einen Pfad eingeben oder über „Durchsuchen …“ wählen.",
    "Please enter a full path, e.g. {path}": "Bitte einen vollständigen Pfad angeben, z. B. {path}",
    "That is a file, not a folder.": "Das ist eine Datei, kein Ordner.",
    "Create folder?": "Ordner anlegen?",
    "The folder\n{path}\ndoes not exist yet. Create it now?":
        "Den Ordner\n{path}\ngibt es noch nicht. Jetzt anlegen?",
    "Could not create the folder: {error}": "Konnte den Ordner nicht anlegen: {error}",
    # settings
    "Settings": "Einstellungen",
    "Where should the wallpapers come from?": "Woher sollen die Wallpaper kommen?",
    "Language": "Sprache",
    "Source": "Quelle",
    "Local folder only": "Nur lokaler Ordner",
    "Cloud storage via rclone": "Cloud-Speicher über rclone",
    "Choose …": "Wählen …",
    "Remote": "Remote",
    "Folder in the cloud": "Ordner in der Cloud",
    "Folder in the cloud storage, e.g. Wallpapers": "Ordner im Cloud-Speicher, z. B. Wallpapers",
    "Sync": "Abgleich",
    "Mirror (local = cloud)": "Spiegeln (lokal = Cloud)",
    "Add only (never delete locally)": "Nur hinzufügen (lokal nie löschen)",
    "Whatever you delete in the cloud is removed locally too.":
        "Was du in der Cloud löschst, verschwindet auch lokal.",
    "New images are added, nothing is ever deleted locally.":
        "Neue Bilder kommen dazu, lokal wird nie etwas gelöscht.",
    "Test connection": "Verbindung testen",
    "Testing …": "Teste …",
    "✓  Connected – {n} images found": "✓  Verbunden – {n} Bilder gefunden",
    "not configured": "nicht eingerichtet",
    "Please choose a remote first.": "Bitte zuerst ein Remote angeben.",
    "To connect a new cloud storage (Proton Drive, Google Drive, Nextcloud, SFTP, …) run "
    "<b>rclone config</b> in a terminal, then reopen this dialog. See DEPLOY.md for details.":
        "Neuen Cloud-Speicher verbinden (Proton Drive, Google Drive, Nextcloud, SFTP, …): im "
        "Terminal <b>rclone config</b> ausführen, danach diesen Dialog neu öffnen. Details "
        "stehen in DEPLOY.de.md.",
    "No cloud storage configured yet. Run <b>rclone config</b> in a terminal (Proton Drive, "
    "Google Drive, Nextcloud, SFTP, …), then reopen this dialog.":
        "Noch kein Cloud-Speicher eingerichtet. Im Terminal <b>rclone config</b> ausführen "
        "(Proton Drive, Google Drive, Nextcloud, SFTP, …), danach diesen Dialog neu öffnen.",
    "Folder missing": "Ordner fehlt",
    "Please enter a local folder.": "Bitte einen lokalen Ordner angeben.",
    "Remote missing": "Remote fehlt",
    "Please choose an rclone remote.": "Bitte ein rclone-Remote angeben.",
    "Save": "Speichern",
    "Cancel": "Abbrechen",
    # main window
    "Lock screen too": "Auch Sperrbildschirm",
    "Close after choosing": "Nach Auswahl schließen",
    "Sync now": "Jetzt synchronisieren",
    "Syncing …": "Sync läuft …",
    "Open folder": "Ordner öffnen",
    "Language, source, folder and cloud storage (Ctrl+,)":
        "Sprache, Quelle, Ordner und Cloud-Speicher (Strg+,)",
    "All": "Alle",
    "Search …": "Suchen …",
    "Name": "Name",
    "Newest first": "Neueste zuerst",
    "Random": "Zufällig",
    "Rescan folder (F5)": "Ordner neu einlesen (F5)",
    "Set a random wallpaper from this view (Ctrl+R)":
        "Zufälliges Wallpaper aus dieser Ansicht setzen (Strg+R)",
    "Click  set   ·   Right-click  more   ·   Ctrl+D  favorite   ·   Esc  close":
        "Klick  setzen   ·   Rechtsklick  mehr   ·   Strg+D  Favorit   ·   Esc  schließen",
    "LIBRARY": "BIBLIOTHEK",
    "FOLDERS": "ORDNER",
    "Favorites": "Favoriten",
    "Recently used": "Zuletzt benutzt",
    "Top level": "Hauptordner",
    "{n} wallpapers": "{n} Wallpaper",
    "of {total}": "von {total}",
    "✓  Settings saved": "✓  Einstellungen gespeichert",
    "Folder missing: {path}": "Ordner fehlt: {path}",
    "click “Sync now”": "„Jetzt synchronisieren“ klicken",
    "choose a folder in the settings": "in den Einstellungen einen Ordner wählen",
    "No images in {path}": "Keine Bilder in {path}",
    "Error": "Fehler",
    "✓  Set: {name}": "✓  Gesetzt: {name}",
    "(+ lock screen)": "(+ Sperrbildschirm)",
    "Set as wallpaper": "Als Hintergrund setzen",
    "Set as wallpaper + lock screen": "Hintergrund + Sperrbildschirm",
    "Add to favorites": "Zu Favoriten",
    "Remove from favorites": "Aus Favoriten entfernen",
    "Open in image viewer": "Im Bildbetrachter öffnen",
    "Show in file manager": "Im Dateimanager zeigen",
    "rclone missing": "rclone fehlt",
    "Syncing with {source} …": "Synchronisiere mit {source} …",
    "Sync failed": "Sync fehlgeschlagen",
    "rclone exited with code {code}.": "rclone beendete sich mit Code {code}.",
    "Test in a terminal:  rclone lsd {remote}": "Test im Terminal:  rclone lsd {remote}",
    "The folder “{path}” does not exist on “{name}”.\nFolder names are case-sensitive.":
        "Der Ordner „{path}“ existiert nicht auf „{name}“.\n"
        "Groß- und Kleinschreibung zählt.",
    "Folders in “{parent}”: {folders}": "Ordner in „{parent}“: {folders}",
    "“{parent}” contains no folders.": "„{parent}“ enthält keine Ordner.",
    "Create the folder in the cloud or fix the name under ⚙ Settings → Folder in the cloud.":
        "Lege den Ordner in der Cloud an oder korrigiere den Namen unter "
        "⚙ Einstellungen → Ordner in der Cloud.",
    "✓  Sync finished": "✓  Sync fertig",
    # carousel view
    "Carousel": "Karussell",
    "Grid": "Raster",
    "Shortcut opens": "Tastenkürzel öffnet",
    "Switcher (carousel)": "Wechsler (Karussell)",
    "Main window (grid)": "Hauptfenster (Raster)",
    "Opening the app normally always shows the main window.":
        "Beim normalen Öffnen der App kommt immer das Hauptfenster.",
    "what the keyboard shortcut runs: opens the view chosen in the settings":
        "das ruft das Tastenkürzel auf: öffnet die in den Einstellungen gewählte Ansicht",
    "Folder": "Ordner",
    "Desktop & lock": "Desktop & Sperrbildschirm",
    "Also set the lock screen (L)": "Auch den Sperrbildschirm setzen (L)",
    "Switch to the grid view (G)": "Zur Rasteransicht wechseln (G)",
    "Switch to the carousel view": "Zur Karussell-Ansicht wechseln",
    "No wallpapers match": "Keine passenden Wallpaper",
    "← →  browse   ·   Enter  set   ·   F  favorite   ·   Esc  close":
        "← →  blättern   ·   Enter  setzen   ·   F  Favorit   ·   Esc  schließen",
    "open a specific view: grid or carousel": "eine bestimmte Ansicht öffnen: grid oder carousel",
    # Wallpaper Engine
    "Live": "Live",
    "LIVE": "LIVE",
    "Workshop": "Workshop",
    "Get more live wallpapers from the Steam Workshop (needs Wallpaper Engine in Steam). Subscribed ones show up here.":
        "Mehr Live-Wallpaper aus dem Steam Workshop holen (braucht Wallpaper Engine in Steam). "
        "Abonnierte erscheinen hier.",
    "Show live wallpapers from Steam": "Live-Wallpaper aus Steam anzeigen",
    "Steam not found.": "Steam nicht gefunden.",
    "{n} live wallpapers found in Steam.": "{n} Live-Wallpaper in Steam gefunden.",
    "To play them, install the KDE plugin <b>wallpaper-engine-kde-plugin</b> (AUR). See DEPLOY.md.":
        "Zum Abspielen das KDE-Plugin <b>wallpaper-engine-kde-plugin</b> (AUR) installieren. "
        "Siehe DEPLOY.de.md.",
    "This Wallpaper Engine wallpaper cannot be played (only video, scene and web).":
        "Dieses Wallpaper-Engine-Wallpaper kann nicht abgespielt werden (nur Video, Szene und Web).",
    "The KDE plugin for Wallpaper Engine is not installed.\nInstall “wallpaper-engine-kde-plugin” (AUR) and log out and back in.":
        "Das KDE-Plugin für Wallpaper Engine ist nicht installiert.\n"
        "Installiere „wallpaper-engine-kde-plugin“ (AUR) und melde dich neu an.",
    "⚠  only {w}×{h} – your screen has {sw}×{sh}, so it looks blurry":
        "⚠  nur {w}×{h} – dein Bildschirm hat {sw}×{sh}, darum wirkt es unscharf",
    # Workshop search
    "API key": "API-Schlüssel",
    "All types": "Alle Arten",
    "Click “Subscribe” in Steam. As soon as Steam has downloaded “{title}”, it shows up here and in the picker.":
        "Klicke in Steam auf „Abonnieren“. Sobald Steam „{title}“ heruntergeladen hat, erscheint es "
        "hier und im Picker.",
    "Installed": "Installiert",
    "Most popular": "Am beliebtesten",
    "No Steam Web API key set.": "Kein Steam-Web-API-Schlüssel eingetragen.",
    "Note: the KDE plugin for Wallpaper Engine is not installed yet, so downloaded wallpapers cannot play. See DEPLOY.md.":
        "Hinweis: Das KDE-Plugin für Wallpaper Engine ist noch nicht installiert, heruntergeladene "
        "Wallpaper können also nicht abspielen. Siehe DEPLOY.de.md.",
    "Nothing found.": "Nichts gefunden.",
    "Open in Steam": "In Steam öffnen",
    "Open in browser": "Im Browser öffnen",
    "Open key page": "Schlüssel-Seite öffnen",
    "Paste API key": "API-Schlüssel einfügen",
    "Save and search": "Speichern und suchen",
    "Scene": "Szene",
    "Search": "Suchen",
    "Search live wallpapers. Click one to get it through Steam – as soon as Steam has downloaded it, a click sets it.":
        "Live-Wallpaper suchen. Ein Klick holt es über Steam – sobald Steam es heruntergeladen hat, "
        "setzt ein Klick es als Hintergrund.",
    "Searching …": "Suche läuft …",
    "Steam Web API key": "Steam-Web-API-Schlüssel",
    "Steam answered with error {code}.": "Steam hat mit Fehler {code} geantwortet.",
    "Steam cannot be reached. Are you online?": "Steam ist nicht erreichbar. Bist du online?",
    "Steam rejected the API key. Check it under “API key”.":
        "Steam hat den API-Schlüssel abgelehnt. Prüfe ihn unter „API-Schlüssel“.",
    "To search the Workshop inside the picker, Steam needs a free API key from your account. Open the key page, enter any domain name (e.g. <b>localhost</b>), copy the key and paste it here. It is only stored on this PC (in config.json).<br><br>Without a key, “Open in Steam” searches directly in Steam.":
        "Damit du den Workshop direkt im Picker durchsuchen kannst, braucht Steam einen kostenlosen "
        "API-Schlüssel von deinem Konto. Öffne die Schlüssel-Seite, trag einen beliebigen "
        "Domainnamen ein (z. B. <b>localhost</b>), kopiere den Schlüssel und füge ihn hier ein. Er "
        "wird nur auf diesem PC gespeichert (in config.json).<br><br>Ohne Schlüssel sucht "
        "„In Steam öffnen“ direkt in Steam.",
    "Top rated": "Am besten bewertet",
    "Trending": "Im Trend",
    "Unexpected answer from Steam.": "Unerwartete Antwort von Steam.",
    "Waiting for Steam": "Warte auf Steam",
    "{n} of {total} results": "{n} von {total} Ergebnissen",
    "✓  “{title}” is downloaded – click it to set it.":
        "✓  „{title}“ ist heruntergeladen – klick drauf, um es zu setzen.",
    "{n} subscribers": "{n} Abonnenten",
    # folders for Wallpaper Engine wallpapers
    "Drag it onto a folder on the left to sort it.":
        "Zieh es links auf einen Ordner, um es einzusortieren.",
    "Folder name (use / for subfolders, e.g. Anime/Chill):":
        "Ordnername (/ für Unterordner, z. B. Anime/Chill):",
    "New folder": "Neuer Ordner",
    "New folder …": "Neuer Ordner …",
    "Move to folder": "In Ordner verschieben",
    "Move {n} live wallpapers to folder": "{n} Live-Wallpaper in Ordner verschieben",
    "Rename folder": "Ordner umbenennen",
    "Rename folder …": "Ordner umbenennen …",
    "Remove folder (the wallpapers stay)": "Ordner auflösen (die Wallpaper bleiben)",
    "No folder": "Kein Ordner",
    "New subfolder …": "Neuer Unterordner …",
    "✓  Folder “{folder}” created – drag live wallpapers onto it.":
        "✓  Ordner „{folder}“ angelegt – zieh Live-Wallpaper darauf.",
    "Unsorted": "Nicht einsortiert",
    "✓  Added to favorites": "✓  Zu Favoriten hinzugefügt",
    "✓  Moved {n} to “{folder}”": "✓  {n} nach „{folder}“ verschoben",
    # plasmashell crashed or restarting, and repairing it
    "Plasma (desktop and taskbar) is not running – it probably crashed, often inside the Wallpaper Engine plugin.\nIf the taskbar does not come back, open a terminal (Ctrl+Alt+T) and run:  plasma-wallpicker --rescue":
        "Plasma (Desktop und Taskleiste) läuft gerade nicht – vermutlich abgestürzt, oft im "
        "Wallpaper-Engine-Plugin.\nKommt die Taskleiste nicht zurück, ein Terminal öffnen "
        "(Strg+Alt+T) und ausführen:  plasma-wallpicker --rescue",
    "desktop or taskbar gone? switch back to an image and restart Plasma":
        "Desktop oder Taskleiste weg? Zurück auf ein Bild stellen und Plasma neu starten",
    "Switched {n} desktop(s) from Wallpaper Engine back to an image.":
        "{n} Desktop(s) von Wallpaper Engine zurück auf ein Bild gestellt.",
    "No desktop uses Wallpaper Engine; only restarting Plasma.":
        "Kein Desktop nutzt Wallpaper Engine; Plasma wird nur neu gestartet.",
    "✓  Desktop and taskbar are back.": "✓  Desktop und Taskleiste sind wieder da.",
    "Plasma did not start. Log out and back in, or restart the computer.":
        "Plasma ist nicht gestartet. Ab- und wieder anmelden oder den Rechner neu starten.",
    # crash guard for live wallpapers
    "A live wallpaper that crashes Plasma was still set. It was replaced by an image.":
        "Ein Live-Wallpaper, das Plasma abstürzen lässt, war noch gesetzt. Es wurde durch ein Bild ersetzt.",
    "Blocked": "Gesperrt",
    "Blocked live wallpaper removed": "Gesperrtes Live-Wallpaper entfernt",
    "Live wallpaper crashed Plasma": "Live-Wallpaper hat Plasma abstürzen lassen",
    "Nothing to repair.": "Nichts zu reparieren.",
    "Plasma crashed while starting this live wallpaper. The previous wallpaper comes back by itself in a few seconds, and this one gets blocked.":
        "Plasma ist beim Starten dieses Live-Wallpapers abgestürzt. Das vorherige Wallpaper kommt in "
        "ein paar Sekunden von selbst zurück, und dieses wird gesperrt.",
    "at login: remove a live wallpaper that is blocked because it crashed Plasma":
        "beim Anmelden: ein gesperrtes Live-Wallpaper entfernen, das Plasma abstürzen ließ",
    "“{name}” made Plasma (desktop and taskbar) crash. The previous wallpaper was restored and this wallpaper is now blocked.":
        "„{name}“ hat Plasma (Desktop und Taskleiste) abstürzen lassen. Das vorherige Wallpaper "
        "wurde wiederhergestellt und dieses Wallpaper ist jetzt gesperrt.",
    "CRASHES PLASMA": "LÄSST PLASMA ABSTÜRZEN",
    "Crashes Plasma": "Lässt Plasma abstürzen",
    "These wallpapers made Plasma crash. They go back to their folder. If one crashes Plasma again, the previous wallpaper comes back by itself and it is blocked again.\n\nUnblock {n}?":
        "Diese Wallpaper haben Plasma abstürzen lassen. Sie kommen zurück in ihren Ordner. Stürzt "
        "Plasma bei einem wieder ab, kommt das vorherige Wallpaper von selbst zurück und es wird "
        "wieder gesperrt.\n\n{n} freigeben?",
    "They go back to their folders. They will most likely crash Plasma again; then the previous wallpaper comes back by itself and they are blocked again.":
        "Sie kommen zurück in ihre Ordner. Sehr wahrscheinlich lassen sie Plasma wieder abstürzen; "
        "dann kommt das vorherige Wallpaper von selbst zurück und sie werden wieder gesperrt.",
    "This live wallpaper crashed Plasma before, so it is blocked. It waits in Wallpaper Engine → “Crashes Plasma”.\nRight-click → “Unblock …” puts it back into its folder, if you want to try it again.":
        "Dieses Live-Wallpaper hat Plasma schon einmal abstürzen lassen und ist deshalb gesperrt. Es "
        "liegt unter Wallpaper Engine → „Lässt Plasma abstürzen“.\nRechtsklick → „Freigeben …“ "
        "bringt es zurück in seinen Ordner, wenn du es noch einmal versuchen willst.",
    "Unblock": "Freigeben",
    "Unblock all": "Alle freigeben",
    "Unblock all …": "Alle freigeben …",
    "Unblock …": "Freigeben …",
    "Unblocked – back in their folders.": "Freigegeben – wieder in ihren Ordnern.",
    "{n} blocked because they crash Plasma.": "{n} gesperrt, weil sie Plasma abstürzen lassen.",
    "✓  Unblocked – back in its folder": "✓  Freigegeben – wieder in seinem Ordner",
    "Cloud": "Cloud",
    "Images": "Bilder",
    "Plasma crashed while switching live wallpapers quickly. Your last image is back; nothing was blocked. Give a live wallpaper a few seconds before switching again.":
        "Plasma ist beim schnellen Wechseln von Live-Wallpapern abgestürzt. Dein letztes Bild ist "
        "zurück; gesperrt wurde nichts. Gib einem Live-Wallpaper ein paar Sekunden, bevor du "
        "wieder wechselst.",
}
