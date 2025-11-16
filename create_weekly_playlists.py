"""
Create weekly playlists based on artist-to-playlist mappings from config
"""

import json
import os
import argparse
from datetime import datetime, timedelta
from collections import defaultdict
from spotify_api import (
    get_current_user_id,
    create_playlist,
    add_tracks_to_playlist,
    SPOTIFY_CLIENT,
)
from file_paths import get_weekly_playlist_config

CONFIG_FILE = get_weekly_playlist_config()
PLAYLIST_DURATION_DAYS = 7  # Config parameter for cycle duration


def get_new_tracks_from_artists(artist_ids, days=14):
    """Get new tracks from specified artists released in the last N days"""
    cutoff_date = datetime.now() - timedelta(days=days)
    tracks_by_artist = defaultdict(list)
    added_track_uris = set()  # Prevent duplicates
    
    batch_size = 10
    total_batches = (len(artist_ids) + batch_size - 1) // batch_size
    
    for batch_num in range(total_batches):
        start_idx = batch_num * batch_size
        end_idx = min(start_idx + batch_size, len(artist_ids))
        batch_artists = artist_ids[start_idx:end_idx]
        
        print(f"Processing batch {batch_num + 1}/{total_batches} ({len(batch_artists)} artists)...")
        
        for idx, artist_id in enumerate(batch_artists, 1):
            try:
                # Get artist albums - only recent ones
                results = SPOTIFY_CLIENT.artist_albums(artist_id, album_type='album,single', limit=20)
                albums = results.get('items', [])
                
                for album in albums:
                    try:
                        album_release_date_str = album.get('release_date', '')
                        if not album_release_date_str or album_release_date_str.startswith('0000'):
                            continue
                        
                        # Parse release date
                        if len(album_release_date_str) == 4:
                            release_date = datetime.strptime(album_release_date_str, '%Y')
                        elif len(album_release_date_str) == 7:
                            release_date = datetime.strptime(album_release_date_str, '%Y-%m')
                        else:
                            release_date = datetime.strptime(album_release_date_str, '%Y-%m-%d')
                        
                        # Check if within time window
                        if release_date < cutoff_date:
                            continue
                        
                        # Get tracks from this album
                        album_id = album['id']
                        album_tracks = SPOTIFY_CLIENT.album_tracks(album_id, limit=50)
                        
                        for track in album_tracks.get('items', []):
                            track_uri = track.get('uri')
                            if track_uri and track_uri not in added_track_uris:
                                tracks_by_artist[artist_id].append({
                                    'uri': track_uri,
                                    'name': track.get('name', 'Unknown'),
                                    'artists': [a.get('name', 'Unknown') for a in track.get('artists', [])],
                                })
                                added_track_uris.add(track_uri)
                    
                    except Exception:
                        continue
            
            except Exception:
                continue
        
        print(f"  ✓ Batch {batch_num + 1}/{total_batches} complete\n")
    
    return tracks_by_artist


def get_dated_playlist_name(playlist_name):
    """Get playlist name with current date in format: playlist_day_month_yy"""
    today = datetime.now()
    date_str = today.strftime("%y_%m_%d")
    return f"{playlist_name}_{date_str}"


def create_weekly_playlists(simulate=False):
    """Create weekly playlists based on artist-to-playlist mapping configuration"""
    
    # Load configuration
    if not os.path.exists(CONFIG_FILE):
        print(f"Config file not found: {CONFIG_FILE}")
        return
    
    try:
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
    except Exception as e:
        print(f"Error loading config: {e}")
        return
    
    # Get current user
    try:
        user_id = get_current_user_id()
        print(f"✓ Authenticated as user: {user_id}\n")
    except Exception as e:
        print(f"Failed to get current user: {e}")
        return
    
    
    # Process each playlist configuration
    for playlist_config in config['playlists']:
        playlist_name = playlist_config['name']
        
        # Skip "cantdecide" playlist
        if playlist_name == "cantdecide":
            print(f"Skipping '{playlist_name}' playlist\n")
            continue
        
        artists_config = playlist_config.get('artists', [])
        
        # Extract artist IDs from configured artists
        artist_ids = []
        for artist in artists_config:
            # Extract artist ID from object format {"name": "...", "id": "..."}
            artist_id = artist['id'] if isinstance(artist, dict) else artist
            artist_ids.append(artist_id)
        
        print(f"Fetching new releases for '{playlist_name}' ({len(artist_ids)} artists)...\n")
        
        # Get new tracks from this playlist's artists
        tracks_by_artist = get_new_tracks_from_artists(artist_ids, PLAYLIST_DURATION_DAYS)
        
        if not tracks_by_artist:
            print(f"No new tracks found for '{playlist_name}' in the last {PLAYLIST_DURATION_DAYS} days\n")
            continue
        
        # Collect tracks from configured artists
        playlist_tracks = []
        for artist_id in artist_ids:
            if artist_id in tracks_by_artist:
                playlist_tracks.extend(tracks_by_artist[artist_id])
        
        if not playlist_tracks:
            print(f"Skipping '{playlist_name}' - no tracks from configured artists")
            continue
        
        # Generate playlist name with date
        numbered_playlist_name = get_dated_playlist_name(playlist_name)
        
        print(f"Creating playlist '{numbered_playlist_name}' with {len(playlist_tracks)} tracks...")
        
        if simulate:
            print(f"[SIMULATE] Would create playlist '{numbered_playlist_name}'")
            artist_names = [a['name'] if isinstance(a, dict) else a for a in artists_config]
            print(f"[SIMULATE] Artists: {', '.join(artist_names[:5])}")
            if len(artist_names) > 5:
                print(f"[SIMULATE] ... and {len(artist_names) - 5} more artists")
            print(f"[SIMULATE] Tracks:")
            for track in playlist_tracks[:5]:
                print(f"  - {track['name']} by {', '.join(track['artists'][:2])}")
            if len(playlist_tracks) > 5:
                print(f"  ... and {len(playlist_tracks) - 5} more tracks")
            print()
            continue
        
        try:
            description = playlist_config.get('description', '')
            playlist = create_playlist(numbered_playlist_name, public=True, description=description)
            playlist_id = playlist['id']
            print(f"✓ Playlist created (ID: {playlist_id})")
        except Exception as e:
            print(f"✗ Failed to create playlist: {e}")
            continue
        
        # Add tracks
        print(f"Adding {len(playlist_tracks)} tracks...")
        track_uris = [track['uri'] for track in playlist_tracks]
        
        try:
            add_tracks_to_playlist(playlist_id, track_uris)
            print(f"✓ Added {len(playlist_tracks)} tracks to '{numbered_playlist_name}'\n")
        except Exception as e:
            print(f"✗ Error adding tracks: {e}\n")
            continue
    
    print(f"{'-' * 80}")
    if simulate:
        print(f"[SIMULATE] Weekly playlists simulation complete")
    else:
        print(f"✓ Weekly playlists created successfully")
    print(f"{'-' * 80}\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create weekly playlists from recent releases")
    parser.add_argument(
        "-s", "--simulate",
        action="store_true",
        help="Simulate mode - only print playlists without creating them"
    )
    args = parser.parse_args()
    
    create_weekly_playlists(simulate=args.simulate)
