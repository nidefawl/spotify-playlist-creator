"""
Spotify API Configuration
Contains API credentials and configuration constants
"""

from file_paths import get_playlist_metadata_file, get_liked_tracks_cache_file

# ============================================================================
# SPOTIFY API CREDENTIALS
# ============================================================================
SPOTIFY_CLIENT_ID = "INSERT_YOUR_CLIENT_ID_HERE"
SPOTIFY_CLIENT_SECRET = "INSERT_YOUR_CLIENT_SECRET_HERE"
SPOTIFY_REDIRECT_URI = "http://localhost:8888/callback"

# ============================================================================
# SPOTIFY API SCOPES
# ============================================================================
# Required scopes:
#   - playlist-modify-private: Write access to create and modify private playlists
#   - playlist-modify-public: Write access to modify public playlists
#   - user-library-read: Read access to user's saved tracks and liked content
#   - user-follow-read: Read access to list of followed artists
#   - playlist-read-private: Read access to user's private playlists
#   - playlist-read-collaborative: Read access to user's collaborative playlists

SPOTIFY_SCOPES = (
    "playlist-modify-private playlist-modify-public user-library-read "
    "user-follow-read playlist-read-private playlist-read-collaborative"
)


# Maximum number of genres/artists to display
MAX_GENRES = 20
MAX_ARTISTS = 140

# ============================================================================
# CACHE FILES (generated through file_paths module)
# ============================================================================
PLAYLIST_METADATA_FILE = get_playlist_metadata_file()
LIKED_TRACKS_CACHE_FILE = get_liked_tracks_cache_file()

# ============================================================================
# API LIMITS
# ============================================================================
MAX_BATCH_SIZE = 50  # Maximum artists to fetch in a single batch request
MAX_PLAYLIST_ADD_SIZE = 100  # Maximum tracks to add to playlist in a single request
