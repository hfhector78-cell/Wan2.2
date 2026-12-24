# Soundplayer

Spielt eigene Musikdateien und YouTube-Playlists. Kein Konto, kein API-Schlüssel.

**Starten** (Python 3 nötig): Windows `start.bat`, Mac `start.command`, Linux `python3 start.py`.
Der Player öffnet sich unter http://localhost:8765/. `index.html` nicht direkt öffnen, sonst blockiert YouTube.

**Am Handy:** https://hfhector78-cell.github.io/Wan2.2/soundplayer/ öffnen (GitHub Pages) und zum Startbildschirm hinzufügen.
Playlists und Dateien bleiben auf dem jeweiligen Gerät.

**Playlist:** Link einfügen, „Hinzufügen“. Sie muss „Öffentlich“ oder „Nicht gelistet“ sein.

**Ordner:** Ordner öffnen, dann Musik hinzufügen. Vorhandene Listen über das Feld „Ordner“ unter der Titelliste verschieben.

**Grenzen von YouTube:** höchstens 200 Titel pro Playlist, Werbung möglich, manche Videos sind
außerhalb von YouTube gesperrt (werden übersprungen), am Handy stoppt YouTube bei gesperrtem Bildschirm.

Technik: offizielle [YouTube IFrame Player API](https://developers.google.com/youtube/iframe_api_reference).
