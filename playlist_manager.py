"""
Spotify Playlist Manager
Manage your Spotify playlists (list, delete, download, etc.)
"""

import argparse
from datetime import datetime
from spotify_api import (
    get_user_playlists,
    load_playlist_metadata,
    download_playlist_tracks,
    save_playlist_to_file,
    load_playlist_from_file,
    SPOTIFY_CLIENT,
    sync_liked_tracks,
    get_liked_tracks_playlist_data
)


def format_date(date_string):
    """Format ISO date string to readable format"""
    try:
        date_obj = datetime.fromisoformat(date_string)
        return date_obj.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return date_string


def list_playlists():
    """List all user playlists with name, date, and ID"""
    playlists = get_user_playlists()
    metadata = load_playlist_metadata()

    if not playlists:
        print("No playlists found.")
        return

    # Print header
    name_header = "Playlist Name"
    created_header = "Created"
    id_header = "ID"
    print(f"\n{name_header:<40} {created_header:<20} {id_header:<30}")
    print("-" * 90)

    for playlist in playlists:
        name = playlist['name'][:39]  # Truncate to 39 chars
        playlist_id = playlist['id']

        # Try to get creation date from metadata, otherwise use "Unknown"
        creation_date = metadata.get(playlist['name'], "Unknown")
        if creation_date != "Unknown":
            creation_date = format_date(creation_date)
        else:
            creation_date = "Unknown"

        print(f"{name:<40} {creation_date:<20} {playlist_id:<30}")

    print("-" * 90)
    print(f"Total playlists: {len(playlists)}\n")


def delete_playlist_by_id(playlist_id):
    """Delete a playlist by ID"""
    try:
        SPOTIFY_CLIENT.current_user_unfollow_playlist(playlist_id)
        print(f"✓ Successfully deleted playlist: {playlist_id}")
    except Exception as error:
        print(f"✗ Error deleting playlist: {error}")


def download_playlist(playlist_id):
    """Download a single playlist and save all tracks to JSON file"""
    try:
        # Get playlist info
        playlist_info = SPOTIFY_CLIENT.playlist(playlist_id)
        playlist_name = playlist_info['name']
        
        print(f"Downloading playlist: {playlist_name}...")
        
        # Download all tracks
        tracks = download_playlist_tracks(playlist_id)
        
        # Create playlist data structure
        playlist_data = {
            'id': playlist_id,
            'name': playlist_name,
            'description': playlist_info.get('description', ''),
            'owner': playlist_info.get('owner', {}).get('display_name', 'Unknown'),
            'public': playlist_info.get('public', False),
            'collaborative': playlist_info.get('collaborative', False),
            'total_tracks': len(tracks),
            'timestamp': datetime.now().isoformat(),
            'tracks': tracks
        }
        
        # Save to file
        save_playlist_to_file(playlist_id, playlist_data)
        print(f"✓ Downloaded {len(tracks)} tracks from '{playlist_name}'")
        print(f"✓ Saved to: data/spotify_playlist_{playlist_id}.json")
        
    except Exception as error:
        print(f"✗ Error downloading playlist: {error}")


def download_all_playlists():
    """Download all user playlists and save to JSON files"""
    # First, sync liked tracks
    print("Syncing liked tracks...\n")
    try:
        playlist_data = get_liked_tracks_playlist_data()
        if playlist_data:
            save_playlist_to_file('liked_tracks', playlist_data)
            print(f"✓ Synced {playlist_data['total_tracks']} liked tracks\n")
    except Exception as e:
        print(f"✗ Error syncing liked tracks: {e}\n")
    
    playlists = get_user_playlists()
    
    if not playlists:
        print("No playlists found.")
        return
    
    print(f"Downloading {len(playlists)} playlist(s)...\n")
    
    successful = 0
    failed = 0
    
    for i, playlist in enumerate(playlists, 1):
        playlist_id = playlist['id']
        playlist_name = playlist['name']
        print(f"[{i}/{len(playlists)}] {playlist_name}...", end=' ', flush=True)
        
        try:
            tracks = download_playlist_tracks(playlist_id)
            
            playlist_data = {
                'id': playlist_id,
                'name': playlist_name,
                'description': playlist.get('description', ''),
                'owner': playlist.get('owner', {}).get('display_name', 'Unknown'),
                'public': playlist.get('public', False),
                'collaborative': playlist.get('collaborative', False),
                'total_tracks': len(tracks),
                'timestamp': datetime.now().isoformat(),
                'tracks': tracks
            }
            
            save_playlist_to_file(playlist_id, playlist_data)
            print(f"✓ ({len(tracks)} tracks)")
            successful += 1
            
        except Exception as error:
            print(f"✗ Error: {error}")
            failed += 1
    
    print(f"\n{'='*60}")
    print(f"Download complete: {successful} successful, {failed} failed")
    print(f"All playlists saved to ./data/spotify_playlist_<id>.json")
    print(f"{'='*60}\n")


def display_playlist_from_file(playlist_id):
    """Display tracks from a saved playlist file"""
    playlist_data = load_playlist_from_file(playlist_id)
    
    if not playlist_data:
        print(f"Playlist file not found for ID: {playlist_id}")
        print("Use --download to download the playlist first")
        return
    
    playlist_name = playlist_data.get('name', 'Unknown')
    tracks = playlist_data.get('tracks', [])
    saved_time = playlist_data.get('timestamp', 'Unknown')
    
    print(f"\n{'='*100}")
    print(f"Playlist: {playlist_name}")
    print(f"Saved: {saved_time}")
    print(f"{'='*100}")
    print(f"{'Track':<40} {'Artist(s)':<35} {'Album':<20}")
    print(f"{'-'*100}")
    
    for track in tracks:
        track_name = track['name'][:39]
        artists = ", ".join(track['artists'][:2])[:34]
        album = track['album'][:19]
        print(f"{track_name:<40} {artists:<35} {album:<20}")
    
    print(f"{'-'*100}")
    print(f"Total tracks: {len(tracks)}\n")


def sync_liked_tracks_command():
    """Sync liked tracks with Spotify (intelligently fetch only changes)"""
    try:
        tracks = sync_liked_tracks()
        if tracks:
            print(f"✓ Liked tracks synced successfully ({len(tracks)} tracks)")
        else:
            print("✗ Failed to sync liked tracks")
    except Exception as e:
        print(f"✗ Error syncing liked tracks: {e}")


def download_liked_tracks_command():
    """Download liked tracks and save as a special playlist"""
    try:
        print("Downloading liked tracks...")
        playlist_data = get_liked_tracks_playlist_data()
        
        if not playlist_data:
            print("✗ Failed to download liked tracks")
            return
        
        # Save to file with special 'liked_tracks' ID
        save_playlist_to_file('liked_tracks', playlist_data)
        print(f"✓ Downloaded {playlist_data['total_tracks']} liked tracks")
        print(f"✓ Saved to: data/spotify_playlist_liked_tracks.json")
        
    except Exception as e:
        print(f"✗ Error downloading liked tracks: {e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Manage Spotify playlists")
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all playlists (name, date, ID)"
    )
    parser.add_argument(
        "--delete",
        type=str,
        metavar="ID",
        help="Delete a playlist by ID"
    )
    parser.add_argument(
        "--download",
        type=str,
        nargs='?',
        const='all',
        metavar="ID",
        help="Download all playlists or a specific playlist by ID (default: all)"
    )
    parser.add_argument(
        "--view",
        type=str,
        metavar="ID",
        help="View a downloaded playlist from JSON file"
    )
    parser.add_argument(
        "--liked-tracks",
        action="store_true",
        help="Download and sync your liked tracks as a playlist"
    )
    parser.add_argument(
        "--sync-liked",
        action="store_true",
        help="Intelligently sync liked tracks with Spotify (fetch only changes)"
    )

    args = parser.parse_args()

    if args.list:
        list_playlists()
    elif args.delete:
        delete_playlist_by_id(args.delete)
    elif args.download:
        if args.download == 'all':
            download_all_playlists()
        else:
            download_playlist(args.download)
    elif args.view:
        display_playlist_from_file(args.view)
    elif args.liked_tracks:
        download_liked_tracks_command()
    elif args.sync_liked:
        sync_liked_tracks_command()
    else:
        parser.print_help()
        list_playlists()
