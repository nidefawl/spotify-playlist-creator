"""
Spotify API Wrapper
Common API functions and utilities for Spotify integration
"""

import json
import os
from datetime import datetime, timedelta
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from spotify_api_config import (
    SPOTIFY_CLIENT_ID,
    SPOTIFY_CLIENT_SECRET,
    SPOTIFY_REDIRECT_URI,
    SPOTIFY_SCOPES,
    PLAYLIST_METADATA_FILE,
    LIKED_TRACKS_CACHE_FILE,
    MAX_BATCH_SIZE,
    MAX_PLAYLIST_ADD_SIZE,
)
from file_paths import (
    ensure_data_dir,
    get_playlist_file_path,
)

# Initialize Spotify client
SPOTIFY_CLIENT = spotipy.Spotify(auth_manager=SpotifyOAuth(
    client_id=SPOTIFY_CLIENT_ID,
    client_secret=SPOTIFY_CLIENT_SECRET,
    redirect_uri=SPOTIFY_REDIRECT_URI,
    scope=SPOTIFY_SCOPES
))

# ============================================================================
# CACHE MANAGEMENT FUNCTIONS
# ============================================================================

def load_playlist_metadata():
    """Load playlist creation metadata from file"""
    if os.path.exists(PLAYLIST_METADATA_FILE):
        try:
            with open(PLAYLIST_METADATA_FILE, 'r', encoding='utf-8') as file:
                return json.load(file)
        except Exception:
            return {}
    return {}


def save_playlist_metadata(metadata):
    """Save playlist creation metadata to file"""
    with open(PLAYLIST_METADATA_FILE, 'w', encoding='utf-8') as file:
        json.dump(metadata, file, indent=2)


def load_liked_tracks_cache():
    """Load cached liked tracks from file"""
    if os.path.exists(LIKED_TRACKS_CACHE_FILE):
        try:
            with open(LIKED_TRACKS_CACHE_FILE, 'r', encoding='utf-8') as file:
                return json.load(file)
        except Exception:
            return None
    return None


def save_liked_tracks_cache(tracks):
    """Save liked tracks to cache file"""
    with open(LIKED_TRACKS_CACHE_FILE, 'w', encoding='utf-8') as file:
        json.dump(tracks, file, indent=2)

# ============================================================================
# PLAYLIST METADATA FUNCTIONS
# ============================================================================

def is_playlist_created_this_week(playlist_name):
    """Check if playlist was created within the last 7 days"""
    metadata = load_playlist_metadata()
    if playlist_name in metadata:
        creation_date = datetime.fromisoformat(metadata[playlist_name])
        days_old = (datetime.now() - creation_date).days
        return days_old < 7
    return False


def record_playlist_creation(playlist_name):
    """Record the creation date of a playlist"""
    metadata = load_playlist_metadata()
    metadata[playlist_name] = datetime.now().isoformat()
    save_playlist_metadata(metadata)


# ============================================================================
# USER PLAYLIST FUNCTIONS
# ============================================================================

def get_current_user_id():
    """Get the current user's ID"""
    return SPOTIFY_CLIENT.current_user()['id']


def get_user_playlists():
    """Get all user playlists with pagination"""
    playlists = []
    results = SPOTIFY_CLIENT.current_user_playlists()

    while results:
        playlists.extend(results['items'])
        if results['next']:
            results = SPOTIFY_CLIENT.next(results)
        else:
            break

    return playlists
def create_playlist(playlist_name, public=False, description=""):
    """Create a new playlist"""
    user_id = get_current_user_id()
    playlist = SPOTIFY_CLIENT.user_playlist_create(
        user_id, playlist_name, public=public, description=description
    )
    return playlist


def delete_playlist(playlist_id):
    """Delete a playlist by ID"""
    SPOTIFY_CLIENT.current_user_unfollow_playlist(playlist_id)


def add_tracks_to_playlist(playlist_id, track_ids):
    """Add tracks to a playlist (handles batching automatically)"""
    for i in range(0, len(track_ids), MAX_PLAYLIST_ADD_SIZE):
        batch = track_ids[i:i+MAX_PLAYLIST_ADD_SIZE]
        SPOTIFY_CLIENT.user_playlist_add_tracks(get_current_user_id(), playlist_id, batch)


# ============================================================================
# PLAYLIST STORAGE FUNCTIONS
# ============================================================================

def save_playlist_to_file(playlist_id, playlist_data):
    """Save a playlist to a JSON file in the data directory"""
    ensure_data_dir()
    file_path = get_playlist_file_path(playlist_id)
    with open(file_path, 'w', encoding='utf-8') as file:
        json.dump(playlist_data, file, indent=2)


def load_playlist_from_file(playlist_id):
    """Load a playlist from a JSON file"""
    file_path = get_playlist_file_path(playlist_id)
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return json.load(file)
        except Exception:
            return None
    return None


def format_playlist_track(track_item):
    """Format a track from playlist for JSON storage"""
    track = track_item.get('track') if isinstance(track_item, dict) and 'track' in track_item else track_item
    if not track:
        return None
    
    return {
        'id': track.get('id'),
        'name': track.get('name'),
        'artists': [artist.get('name') for artist in track.get('artists', [])],
        'artist_ids': [artist.get('id') for artist in track.get('artists', [])],
        'album': track.get('album', {}).get('name'),
        'album_id': track.get('album', {}).get('id'),
        'duration_ms': track.get('duration_ms'),
        'explicit': track.get('explicit'),
        'popularity': track.get('popularity'),
        'release_date': track.get('album', {}).get('release_date'),
        'uri': track.get('uri'),
        'external_url': track.get('external_urls', {}).get('spotify', '')
    }


def download_playlist_tracks(playlist_id):
    """Download all tracks from a playlist and return formatted data"""
    results = SPOTIFY_CLIENT.playlist_tracks(playlist_id)
    tracks = results['items']
    
    while results.get('next'):
        results = SPOTIFY_CLIENT.next(results)
        tracks.extend(results['items'])
    
    formatted_tracks = []
    for track_item in tracks:
        formatted = format_playlist_track(track_item)
        if formatted:
            formatted_tracks.append(formatted)
    
    return formatted_tracks


# ============================================================================
# TRACK FUNCTIONS
# ============================================================================

def get_liked_tracks():
    """Get all liked tracks with pagination"""
    results = SPOTIFY_CLIENT.current_user_saved_tracks()
    tracks = results['items']
    while results['next']:
        results = SPOTIFY_CLIENT.next(results)
        tracks.extend(results['items'])
    return tracks


def get_liked_tracks_recent(years=2):
    """Get liked tracks added within the last N years"""
    cutoff_date = (datetime.now() - timedelta(days=365*years)).isoformat()
    results = SPOTIFY_CLIENT.current_user_saved_tracks()
    tracks = []

    while results:
        for item in results['items']:
            added_at = item['added_at']
            if added_at >= cutoff_date:
                tracks.append(item)

        if results['next']:
            results = SPOTIFY_CLIENT.next(results)
        else:
            break

    return tracks

def get_artist_genres(artist_ids):
    """Fetch genres for multiple artists (batched)"""
    artist_cache = {}
    artist_ids_list = list(artist_ids) if not isinstance(artist_ids, list) else artist_ids

    for i in range(0, len(artist_ids_list), MAX_BATCH_SIZE):
        batch = artist_ids_list[i:i+MAX_BATCH_SIZE]
        try:
            artists_data = SPOTIFY_CLIENT.artists(batch)
            for artist in artists_data['artists']:
                if artist:
                    artist_cache[artist['id']] = artist['genres']
        except Exception:
            pass

    return artist_cache


def get_artist_details(artist_ids):
    """Fetch detailed information for multiple artists (batched)"""
    artist_cache = {}
    artist_ids_list = list(artist_ids) if not isinstance(artist_ids, list) else artist_ids

    for i in range(0, len(artist_ids_list), MAX_BATCH_SIZE):
        batch = artist_ids_list[i:i+MAX_BATCH_SIZE]
        try:
            artists_data = SPOTIFY_CLIENT.artists(batch)
            for artist in artists_data['artists']:
                if artist:
                    # Store all artist data from Spotify API
                    artist_cache[artist['id']] = artist
        except Exception:
            pass

    return artist_cache
def get_new_releases(artists):
    """Get new releases from followed artists"""
    new_releases = []
    for artist in artists:
        try:
            results = SPOTIFY_CLIENT.artist_albums(artist['id'], album_type='album,single')
            albums = results['items']
            while results['next']:
                results = SPOTIFY_CLIENT.next(results)
                albums.extend(results['items'])
            for album in albums:
                date_check = (
                    album['release_date_precision'] == 'day' and
                    album['release_date'] > '2023-01-01'
                )
                if date_check:
                    new_releases.append(album)
        except Exception:
            pass
    return new_releases


# ============================================================================
# LIKED TRACKS FUNCTIONS (Treated as a special playlist)
# ============================================================================

CACHE_VALIDITY_DAYS = 7


def get_spotify_liked_tracks_count():
    """Get the total number of liked tracks from Spotify"""
    try:
        results = SPOTIFY_CLIENT.current_user_saved_tracks(limit=1)
        return results['total']
    except Exception as e:
        print(f"Error getting track count: {e}")
        return None


def sync_liked_tracks():
    """Intelligently sync liked tracks - only fetch new/removed tracks"""
    print("Syncing liked tracks...")
    ensure_data_dir()
    
    try:
        cached_data = load_liked_tracks_cache()
        spotify_count = get_spotify_liked_tracks_count()
        
        if spotify_count is None:
            return download_liked_tracks_internal()
        
        # If no cache or track counts match, do full download
        if not cached_data:
            print(f"No cache found. Downloading all {spotify_count} tracks...")
            return download_liked_tracks_internal()
        
        cached_tracks = cached_data if isinstance(cached_data, list) else cached_data.get('tracks', [])
        cached_count = len(cached_tracks)
        
        # If counts match, we're in sync
        if cached_count == spotify_count:
            print(f"✓ Already in sync ({cached_count} tracks)")
            return cached_tracks
        
        # If Spotify has more tracks, only fetch new ones
        if spotify_count > cached_count:
            new_count = spotify_count - cached_count
            print(f"Fetching {new_count} new track(s)...")
            
            # Fetch recent tracks to get the new ones
            results = SPOTIFY_CLIENT.current_user_saved_tracks(limit=50)
            new_items = results['items']
            
            # Format and add new tracks
            new_tracks = []
            for item in new_items:
                formatted = format_playlist_track(item)
                if formatted and formatted['id'] not in [t['id'] for t in cached_tracks]:
                    new_tracks.append(formatted)
                if len(new_tracks) >= new_count:
                    break
            
            # Combine with cached tracks
            updated_tracks = new_tracks + cached_tracks
            save_liked_tracks_cache(updated_tracks)
            print(f"✓ Synced {len(new_tracks)} new track(s)")
            return updated_tracks
        
        # If Spotify has fewer tracks, some were unliked
        else:
            removed_count = cached_count - spotify_count
            print(f"Detected {removed_count} unliked track(s). Removing from cache...")
            
            # Get current liked tracks and filter out unliked ones
            current_liked = SPOTIFY_CLIENT.current_user_saved_tracks(limit=50)
            current_ids = set()
            for item in current_liked['items']:
                if item.get('track'):
                    current_ids.add(item['track']['id'])
            
            # Keep only tracks that are still liked
            updated_tracks = [t for t in cached_tracks if t['id'] in current_ids]
            save_liked_tracks_cache(updated_tracks)
            print(f"✓ Removed {removed_count} unliked track(s)")
            return updated_tracks
            
    except Exception as e:
        print(f"✗ Error syncing tracks: {e}")
        return download_liked_tracks_internal()


def download_liked_tracks_internal():
    """Download all liked tracks from Spotify and save to cache"""
    print("Downloading all liked tracks from Spotify...")
    ensure_data_dir()
    
    try:
        liked_tracks = get_liked_tracks()
        
        # Format tracks into clean JSON structure
        formatted_tracks = []
        for track_item in liked_tracks:
            formatted = format_playlist_track(track_item)
            if formatted:
                formatted_tracks.append(formatted)
        
        # Save to cache
        save_liked_tracks_cache(formatted_tracks)
        print(f"✓ Downloaded and cached {len(formatted_tracks)} liked tracks")
        return formatted_tracks
    except Exception as e:
        print(f"✗ Error downloading liked tracks: {e}")
        return None


def get_liked_tracks_playlist_data():
    """Get liked tracks as a playlist data structure with metadata"""
    tracks = sync_liked_tracks()
    
    if tracks is None:
        return None
    
    return {
        'id': 'liked_tracks',
        'name': 'Liked Tracks',
        'description': 'Your liked tracks from Spotify',
        'owner': 'You',
        'public': False,
        'collaborative': False,
        'total_tracks': len(tracks),
        'timestamp': datetime.now().isoformat(),
        'tracks': tracks
    }


# ============================================================================
# MERGED TRACKS FUNCTIONS
# ============================================================================

def load_all_playlists():
    """Load all saved playlist files from the data directory"""
    ensure_data_dir()
    from file_paths import DATA_DIR
    
    playlists = []
    try:
        for filename in os.listdir(DATA_DIR):
            if filename.startswith('spotify_playlist_') and filename.endswith('.json'):
                file_path = os.path.join(DATA_DIR, filename)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        playlist_data = json.load(f)
                        if playlist_data and 'tracks' in playlist_data:
                            playlists.append(playlist_data)
                except Exception as e:
                    print(f"Warning: Could not load {filename}: {e}")
                    continue
    except Exception as e:
        print(f"Error reading data directory: {e}")
    
    return playlists


def merge_all_tracks():
    """Load all playlists and liked tracks, then merge and deduplicate them"""
    all_tracks = {}  # Use dict keyed by track ID for deduplication
    
    # Load all playlists
    playlists = load_all_playlists()
    playlist_count = 0
    
    for playlist in playlists:
        playlist_tracks = playlist.get('tracks', [])
        for track in playlist_tracks:
            track_id = track.get('id')
            if track_id and track_id not in all_tracks:
                all_tracks[track_id] = track
        if playlist_tracks:
            playlist_count += 1
    
    # Load and merge liked tracks
    try:
        liked_playlist = get_liked_tracks_playlist_data()
        if liked_playlist:
            for track in liked_playlist.get('tracks', []):
                track_id = track.get('id')
                if track_id and track_id not in all_tracks:
                    all_tracks[track_id] = track
    except Exception as e:
        print(f"Warning: Could not load liked tracks: {e}")
    
    return list(all_tracks.values())
