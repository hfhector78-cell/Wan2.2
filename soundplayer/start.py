"""Startet den Soundplayer lokal und öffnet ihn im Browser."""
import functools
import http.server
import pathlib
import webbrowser

# Fester Port: Der Browser merkt sich Playlists und Dateien pro Adresse.
PORT = 8765
URL = f"http://localhost:{PORT}/"

handler = functools.partial(
    http.server.SimpleHTTPRequestHandler,
    directory=str(pathlib.Path(__file__).resolve().parent),
)
try:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
except OSError:
    print("Port ist belegt, der Player läuft wohl schon:", URL)
    webbrowser.open(URL)
else:
    print("Soundplayer läuft auf", URL, "- dieses Fenster offen lassen.")
    webbrowser.open(URL)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
