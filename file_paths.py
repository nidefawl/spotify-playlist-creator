"""
Centralized file path management for Spotify API project
All file paths should be generated through this module to ensure consistency
"""

import os

# ============================================================================
# DATA DIRECTORY MANAGEMENT
# ============================================================================

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def ensure_data_dir():
    """Ensure data directory exists"""
    os.makedirs(DATA_DIR, exist_ok=True)


# ============================================================================
# PLAYLIST FILE PATHS
# ============================================================================

def get_playlist_file_path(playlist_id):
    """Get the file path for a playlist JSON file"""
    ensure_data_dir()
    return os.path.join(DATA_DIR, f"spotify_playlist_{playlist_id}.json")


# ============================================================================
# CACHE FILE PATHS
# ============================================================================

def get_liked_tracks_cache_file():
    """Get the file path for liked tracks cache"""
    ensure_data_dir()
    return os.path.join(DATA_DIR, "liked_tracks_cache.json")


def get_playlist_metadata_file():
    """Get the file path for playlist metadata"""
    ensure_data_dir()
    return os.path.join(DATA_DIR, "playlist_metadata.json")


# ============================================================================
# DATABASE FILE PATHS
# ============================================================================

def get_database_file():
    """Get the file path for the music database"""
    ensure_data_dir()
    return os.path.join(DATA_DIR, "spotify_database.json")


# ============================================================================
# CONFIG FILE PATHS
# ============================================================================

def get_weekly_playlist_config():
    """Get the file path for the playlist config"""
    return os.path.join(os.path.dirname(__file__), "config-weekly-playlists.json")


# ============================================================================
# ARTIST LIST FILE PATHS
# ============================================================================

def get_artist_list_file():
    """Get the file path for the artist list"""
    ensure_data_dir()
    return os.path.join(DATA_DIR, "spotify_artist_list.json")
