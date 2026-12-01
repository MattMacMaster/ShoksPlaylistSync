# To activate a venv and run this script in PowerShell (from this folder):
# .\.venv\Scripts\Activate.ps1
# If Spotipy is missing, install it in that same environment:
# python -m pip install spotipy
# python .\Script.py

# Goals
# Want to scrape either library or sub playlist for songs
# Mp3 them somehow
# move them into the Aftershocks
# Should act like a sync job
# And should have specific request functions as well
# Therefore a CLI command that sync and load

import os
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from yt_dlp import YoutubeDL

os.environ["SPOTIPY_CLIENT_ID"] = ""
os.environ["SPOTIPY_CLIENT_SECRET"] = ""
os.environ["SPOTIPY_REDIRECT_URI"] = "http://127.0.0.1:9090"

sp = spotipy.Spotify(
    auth_manager=SpotifyOAuth(
        client_id=os.environ["SPOTIPY_CLIENT_ID"],
        client_secret=os.environ["SPOTIPY_CLIENT_SECRET"],
        redirect_uri=os.environ["SPOTIPY_REDIRECT_URI"],
        scope="playlist-read-private playlist-read-collaborative",
    )
)


def get_playlist_tracks(playlist_id):
    """Return a list of (artist, title) tuples for a playlist."""
    tracks = []
    results = sp.playlist_items(playlist_id, limit=100)
    print(f"Raw items returned on first page: {len(results.get('items', []))}")

    first = True
    while results:
        for entry in results["items"]:
            if first:
                print("Keys on first entry:", list(entry.keys()))
                first = False
            # Newer API responses use "item", older ones use "track"
            track = entry.get("item") or entry.get("track")
            if not track or not track.get("artists"):
                continue
            tracks.append((track["artists"][0]["name"], track["name"]))
        results = sp.next(results) if results.get("next") else None
    return tracks


def find_youtube_url(ydl, artist, title):
    """Search YouTube and return the top result's URL."""
    info = ydl.extract_info(f"ytsearch1:{artist} - {title} audio", download=False)
    entries = info.get("entries", [])
    return entries[0]["webpage_url"] if entries else None

def make_opts(out_dir="downloads"):
    os.makedirs(out_dir, exist_ok=True)
    return {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(out_dir, "%(title)s.%(ext)s"),
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
        "quiet": True,
    }


def search_youtube(query, n=1):
    """Return a list of (title, url) for the top n YouTube results."""
    opts = {"quiet": True, "extract_flat": True, "skip_download": True}
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"ytsearch{n}:{query}", download=False)
    results = []
    for e in info.get("entries", []):
        if not e:
            continue
        url = e.get("webpage_url") or e.get("url") or f"https://www.youtube.com/watch?v={e['id']}"
        results.append((e.get("title", "Unknown"), url))
    return results


def download_song(query, out_dir="F:\\", choose=False):
    """Request a song by name, e.g. download_song("Radiohead Karma Police").

    choose=True shows the top 5 matches and lets you pick one.
    """
    results = search_youtube(f"{query} audio", n=5 if choose else 1)
    if not results:
        print(f"No results for: {query}")
        return

    if choose:
        for i, (title, url) in enumerate(results, 1):
            print(f"{i}. {title}  ({url})")
        pick = input("Pick a number (Enter for 1, q to cancel): ").strip()
        if pick.lower() == "q":
            return
        idx = int(pick) - 1 if pick.isdigit() and 1 <= int(pick) <= len(results) else 0
        title, url = results[idx]
    else:
        title, url = results[0]

    print(f"Downloading: {title} -> {url}")
    with YoutubeDL(make_opts(out_dir)) as ydl:
        try:
            ydl.download([url])
        except Exception as e:
            print(f"  Failed: {e}")


def download_playlist(playlist_name, out_dir="F:\\"):
    playlist_id = find_playlist_id(playlist_name)
    if not playlist_id:
        print(f"Couldn't find a playlist named '{playlist_name}'")
        return

    tracks = get_playlist_tracks(playlist_id)
    print(f"Found {len(tracks)} tracks in '{playlist_name}'")

    with YoutubeDL(make_opts(out_dir)) as downloader:
        for artist, title in tracks:
            results = search_youtube(f"{artist} - {title} audio")
            if not results:
                print(f"No result: {artist} - {title}")
                continue
            _, url = results[0]
            print(f"{artist} - {title} -> {url}")
            try:
                downloader.download([url])
            except Exception as e:
                print(f"  Failed: {e}")

                
def find_playlist_id(name):
    """Return the ID of one of your playlists by name (case-insensitive)."""
    results = sp.current_user_playlists(limit=50)
    while results:
        for pl in results["items"]:
            if pl and pl["name"].strip().lower() == name.strip().lower():
                return pl["id"]
        results = sp.next(results) if results["next"] else None
    return None

# Usage: plug in one of the playlist IDs your existing loop prints
download_playlist("Gettin into it", out_dir="F:\\")
#download_song("Daft Punk Get Lucky")
#download_song("Karma Police", choose=True)   # pick from the top 5