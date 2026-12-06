"""Run from the repository root after preparing runtime/. Requires Python 3 and Bun or Node 24."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    music = root / "Music"
    music.mkdir()
    for index, frequency in enumerate((440, 660), 1):
        subprocess.run(["runtime/ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"sine=frequency={frequency}:duration=2", "-metadata", "artist=Test Artist",
                        "-metadata", "album=Test Album", "-metadata", f"title=Tone {index}",
                        str(music / f"{index}.flac")], check=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    password = secrets.token_hex(20)
    env = dict(os.environ, PORT=str(port), ND_DATAFOLDER=str(root / "data"), ND_MUSICFOLDER=str(music))
    def start():
        return subprocess.Popen([shutil.which("bun") or "node", "server.ts"], env=env)
    def ready(process):
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("backend exited")
            try:
                if b"<html" in urlopen(base, timeout=3).read().lower():
                    return
            except OSError:
                pass
            time.sleep(.2)
        raise RuntimeError("backend startup timeout")
    def api(method, **params):
        salt = secrets.token_hex(8)
        token = hashlib.md5((password + salt).encode()).hexdigest()
        query = urlencode(dict(u="tester", t=token, s=salt, v="1.16.1", c="smoke", f="json", **params), doseq=True)
        with urlopen(f"{base}/rest/{method}?{query}", timeout=10) as response:
            if method == "stream":
                return response.read()
            result = json.load(response)["subsonic-response"]
            assert result["status"] == "ok", result
            return result
    process = start()
    try:
        ready(process)
        request = Request(base + "/auth/createAdmin", json.dumps(dict(username="tester", password=password)).encode(),
                          {"Content-Type": "application/json"})
        with urlopen(request, timeout=10) as response:
            assert response.status == 200
        api("startScan")
        for _ in range(100):
            albums = api("getAlbumList2", type="alphabeticalByName").get("albumList2", {}).get("album", [])
            if albums:
                break
            time.sleep(.2)
        assert albums[0]["name"] == "Test Album"
        artist = api("getArtists")["artists"]["index"][0]["artist"][0]
        assert artist["name"] == "Test Artist"
        tracks = api("getAlbum", id=albums[0]["id"])["album"]["song"]
        ids = [track["id"] for track in tracks]
        assert len(set(ids)) == 2
        for track in tracks:
            audio = api("stream", id=track["id"], format="raw")
            assert audio == (music / (track["title"].split()[-1] + ".flac")).read_bytes()
        playlist = api("createPlaylist", name="Test Playlist", songId=ids)["playlist"]["id"]
        process.terminate()
        process.wait(timeout=15)
        process = start()
        ready(process)
        saved = api("getPlaylist", id=playlist)["playlist"]
        assert [track["id"] for track in saved["entry"]] == ids
        print("PASS: admin, album, artist, two exact audio streams, playlist after restart")
    finally:
        process.terminate()
        process.wait(timeout=15)
