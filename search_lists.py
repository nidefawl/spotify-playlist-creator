"""
Spotify Liked Tracks and Playlists Search and List Manager
Search and display liked tracks and playlists
"""

import json
import os
import sys
from datetime import datetime
from collections import Counter
from spotify_api import load_playlist_from_file, merge_all_tracks


def list_liked_tracks():
    """List all liked tracks"""
    liked_tracks = load_playlist_from_file('liked_tracks')
    tracks = liked_tracks.get('tracks', []) if liked_tracks else []
    
    if not tracks:
        print("No liked tracks found.")
        return
    
    print(f"\n{'-' * 100}")
    print(f"{'Track':<40} {'Artist(s)':<35} {'Album':<20}")
    print(f"{'-' * 100}")
    
    for i, track in enumerate(tracks, 1):
        track_name = track['name'][:39]
        artists = ", ".join(track['artists'][:2])[:34]  # Show first 2 artists
        album = track['album'][:19]
        print(f"{track_name:<40} {artists:<35} {album:<20}")
    
    print(f"{'-' * 100}")
    print(f"Total liked tracks: {len(tracks)}\n")


def search_liked_tracks(search_text):
    """Search liked tracks by track name, artist, or album"""
    liked_tracks = load_playlist_from_file('liked_tracks')
    tracks = liked_tracks.get('tracks', []) if liked_tracks else []
    
    if not tracks:
        print("No liked tracks found.")
        return
    
    search_lower = search_text.lower()
    results = []
    
    for track in tracks:
        # Search in track name, artists, and album
        if (search_lower in track['name'].lower() or
            any(search_lower in artist.lower() for artist in track['artists']) or
            search_lower in track['album'].lower()):
            results.append(track)
    
    if not results:
        print(f"No tracks found matching '{search_text}'")
        return
    
    print(f"\n{'-' * 110}")
    print(f"Found {len(results)} matching track(s):")
    print(f"{'-' * 110}")
    print(f"{'Track':<25} {'Artist(s)':<25} {'Album':<25} {'ID':<20}")
    print(f"{'-' * 110}")
    
    for track in results:
        track_name = track['name'][:24]
        artists = ", ".join(track['artists'][:2])[:24]
        album = track['album'][:24]
        track_id = track['id'][:19]
        print(f"{track_name:<25} {artists:<25} {album:<25} {track_id:<20}")
    
    print(f"{'-' * 110}\n")


def print_database_stats():
    """Print interesting statistics about the entire database"""
    print("Loading and merging all playlists and liked tracks...")
    all_tracks = merge_all_tracks()
    
    if not all_tracks:
        print("No tracks found in database.")
        return
    
    print(f"\n{'-' * 80}")
    print(f"DATABASE STATISTICS")
    print(f"{'-' * 80}")
    
    # Total tracks
    print(f"Total unique track IDs: {len(set(t['id'] for t in all_tracks))}")
    print(f"Total track entries: {len(all_tracks)}\n")
    
    # Most common artist
    artist_counter = Counter()
    for track in all_tracks:
        for artist in track.get('artists', []):
            artist_counter[artist] += 1
    
    if artist_counter:
        top_artist, count = artist_counter.most_common(1)[0]
        print(f"Most common artist: {top_artist} ({count} appearances)")
    
    # Most common song name
    song_counter = Counter(t['name'] for t in all_tracks)
    if song_counter:
        top_song, count = song_counter.most_common(1)[0]
        print(f"Most common song name: {top_song} ({count} appearances)")
    
    # Oldest and newest songs by release date
    def is_valid_date(date_str):
        """Check if date is valid (not 0000 or similar invalid dates)"""
        if not date_str or date_str.startswith('0000'):
            return False
        return True
    
    tracks_with_valid_dates = [t for t in all_tracks if t.get('release_date') and is_valid_date(t.get('release_date'))]
    if tracks_with_valid_dates:
        oldest = min(tracks_with_valid_dates, key=lambda t: t['release_date'])
        newest = max(tracks_with_valid_dates, key=lambda t: t['release_date'])
        
        print(f"Oldest song: {oldest['name']} by {', '.join(oldest['artists'])} ({oldest['release_date']})")
        print(f"Newest song: {newest['name']} by {', '.join(newest['artists'])} ({newest['release_date']})")
    
    # Most popular songs
    tracks_with_popularity = [t for t in all_tracks if t.get('popularity') is not None]
    if tracks_with_popularity:
        top_10 = sorted(tracks_with_popularity, key=lambda t: t['popularity'], reverse=True)[:10]
        print(f"Top 10 most popular songs:")
        for i, track in enumerate(top_10, 1):
            artists = ", ".join(track['artists'][:2])
            print(f"  {i}. {track['name']} by {artists} (popularity: {track['popularity']})")
    
    print(f"{'-' * 80}\n")



if __name__ == "__main__":
    if len(sys.argv) == 1:
        # No arguments - print stats
        print_database_stats()
    else:
        # Search for the provided text
        search_text = " ".join(sys.argv[1:])
        search_liked_tracks(search_text)
