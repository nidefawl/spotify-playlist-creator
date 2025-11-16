"""
Convert all playlists in data/ to a unique artist list
Merges playlists, deduplicates artists, counts tracks per artist,
and fetches complete Spotify artist data including genres.
"""

import json
from datetime import datetime
from collections import defaultdict
from spotify_api import get_artist_details, load_all_playlists
from spotify_api_config import MAX_ARTISTS
from file_paths import get_artist_list_file


# ============================================================================
# ARTIST EXTRACTION AND COUNTING FUNCTIONS
# ============================================================================

def extract_artists_with_track_count():
    """
    Extract unique artists from all playlists and count their tracks.
    Returns a dict mapping artist_id to artist info with track count.
    """
    playlists = load_all_playlists()
    
    if not playlists:
        print("  ✗ No playlists found in data directory!")
        return {}
    
    # Track artists and their track counts
    artist_track_count = defaultdict(int)
    artist_ids = set()
    
    print(f"  Found {len(playlists)} playlist(s)")
    
    # Iterate through all playlists and collect artist info
    for playlist in playlists:
        tracks = playlist.get('tracks', [])
        for track in tracks:
            # Each track can have multiple artists
            artist_ids_in_track = track.get('artist_ids', [])
            for artist_id in artist_ids_in_track:
                artist_track_count[artist_id] += 1
                artist_ids.add(artist_id)
    
    print(f"  ✓ Found {len(artist_ids)} unique artist(s)")
    print(f"  ✓ Total track-artist associations: {sum(artist_track_count.values())}")
    
    return dict(artist_track_count)


# ============================================================================
# SPOTIFY DATA ENRICHMENT FUNCTIONS
# ============================================================================

def filter_and_sort_artists(artist_track_count):
    """
    Sort artists by track count and keep only the top MAX_ARTISTS.
    Returns a list of (artist_id, track_count) tuples.
    """
    if not artist_track_count:
        return []
    
    # Sort by track count descending
    sorted_artists = sorted(
        artist_track_count.items(),
        key=lambda x: x[1],
        reverse=True
    )
    
    # Keep only top MAX_ARTISTS
    filtered_artists = sorted_artists[:MAX_ARTISTS]
    
    total_artists = len(artist_track_count)
    kept_artists = len(filtered_artists)
    print(f"  ✓ Filtered to top {kept_artists} artists (from {total_artists} total)")
    
    return filtered_artists


def enrich_artists_with_spotify_data(filtered_artists):
    """
    Fetch complete Spotify artist data for filtered artists and add track counts.
    """
    if not filtered_artists:
        print("  ✗ No artists to enrich!")
        return []
    
    # Extract artist IDs from filtered list
    artist_ids = [artist_id for artist_id, _ in filtered_artists]
    
    print(f"  Fetching Spotify data for {len(artist_ids)} artist(s)...")
    
    # Fetch all artist details from Spotify API
    artist_details = get_artist_details(artist_ids)
    
    # Combine Spotify data with track counts
    enriched_artists = []
    for artist_id, track_count in filtered_artists:
        if artist_id in artist_details:
            artist_data = artist_details[artist_id].copy()
            # Add num_tracks_in_library at the beginning
            artist_data['num_tracks_in_library'] = track_count
            enriched_artists.append(artist_data)
        else:
            print(f"  ⚠ Warning: Could not fetch data for artist {artist_id}")
    
    print(f"  ✓ Enriched {len(enriched_artists)} artist(s) with Spotify data")
    return enriched_artists


# ============================================================================
# ARTIST LIST FORMATTING AND SAVING FUNCTIONS
# ============================================================================

def create_artist_list(enriched_artists):
    """Create the artist list structure matching the reference format"""
    # Sort artists by number of tracks (descending)
    sorted_artists = sorted(
        enriched_artists,
        key=lambda a: a.get('num_tracks_in_library', 0),
        reverse=True
    )
    
    return {
        "name": "artist-list",
        "created": datetime.now().isoformat(),
        "artists": sorted_artists
    }


def save_artist_list(artist_list):
    """Save artist list to JSON file"""
    output_file = get_artist_list_file()
    
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(artist_list, f, indent=2, ensure_ascii=False)
        print(f"  ✓ Artist list saved to {output_file}")
        return True
    except Exception as e:
        print(f"  ✗ Error saving artist list: {e}")
        return False


# ============================================================================
# MAIN FUNCTION
# ============================================================================

def main():
    """Main function to convert playlists to artist list"""
    print("=" * 70)
    print("Converting Playlists to Artist List")
    print("=" * 70)
    
    # Step 1: Extract artists and count tracks
    print("\n1. Extracting unique artists and counting tracks...")
    artist_track_count = extract_artists_with_track_count()
    
    if not artist_track_count:
        print("  ✗ No artists found! Exiting.")
        print("=" * 70)
        return
    
    # Step 2: Filter and sort artists by track count
    print("\n2. Filtering to top MAX_ARTISTS...")
    filtered_artists = filter_and_sort_artists(artist_track_count)
    
    if not filtered_artists:
        print("  ✗ No artists after filtering! Exiting.")
        print("=" * 70)
        return
    
    # Step 3: Enrich with Spotify data
    print("\n3. Enriching with Spotify API data...")
    enriched_artists = enrich_artists_with_spotify_data(filtered_artists)
    
    if not enriched_artists:
        print("  ✗ Failed to enrich artist data! Exiting.")
        print("=" * 70)
        return
    
    # Step 4: Create artist list structure
    print("\n4. Creating artist list structure...")
    artist_list = create_artist_list(enriched_artists)
    print(f"  ✓ Created artist list with {len(artist_list['artists'])} artist(s)")
    
    # Step 5: Save to file
    print("\n5. Saving artist list...")
    if save_artist_list(artist_list):
        print("\n" + "=" * 70)
        print("✓ Successfully converted playlists to artist list!")
        print(f"✓ Total artists: {len(artist_list['artists'])}")
        print(f"✓ File: {get_artist_list_file()}")
        print("=" * 70)
    else:
        print("\n" + "=" * 70)
        print("✗ Failed to save artist list")
        print("=" * 70)


if __name__ == "__main__":
    main()
