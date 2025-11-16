#!/usr/bin/env python3
"""
Script to categorize artists into playlists using OpenRouter LLM.
Reads all artists from the artist list and uses LLM to decide
which playlist they should go into based on their genres.
Outputs a config file for the weekly playlist creation script.
"""

import json
import os
import sys
from typing import List, Dict, Any
import requests
from datetime import datetime
from file_paths import get_artist_list_file, get_weekly_playlist_config

# Configuration
TEST_MODE = False  # Set to True to process only the first artist

# OpenRouter API configuration
OPENROUTER_API_KEY = "INSERT_YOUR_API_KEY_HERE"
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"

# Playlist categories with descriptions
PLAYLISTS = {
    "Electronic": "Electronic, house, EDM, and synthetic music",
    "Downtempo": "Downtempo, trip-hop, lo-fi, and ambient music",
    "Alternate": "Rock/Pop/RnB/Rap",
    "cantdecide": "Artists that don't fit well into other categories"
}

def fetch_available_models() -> List[str]:
    """Fetch available models from OpenRouter API."""
    print("Fetching available models from OpenRouter...")
    
    try:
        response = requests.get(
            OPENROUTER_MODELS_URL,
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            }
        )
        
        if response.status_code == 200:
            models_data = response.json()
            # Extract model IDs and filter for chat models
            models = [model["id"] for model in models_data.get("data", [])]
            print(f"✓ Fetched {len(models)} models from OpenRouter")
            return models
        else:
            print(f"✗ Failed to fetch models (status {response.status_code})")
            sys.exit(1)
    except Exception as e:
        print(f"✗ Error fetching models: {e}")
        sys.exit(1)


def select_model(model_override: str = None) -> str:
    """
    Select a model. If model_override is provided, use it directly.
    Otherwise, prompt user to select a model.
    """
    if model_override:
        print(f"✓ Using model: {model_override}")
        return model_override
    
    # Fetch available models from OpenRouter
    models = fetch_available_models()
    
    print("\nAvailable models:")
    for idx, model in enumerate(models, 1):
        print(f"  {idx}. {model}")
    
    while True:
        try:
            choice = input(f"\nSelect model (1-{len(models)}): ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(models):
                selected = models[idx]
                print(f"✓ Selected: {selected}")
                return selected
            else:
                print(f"Invalid choice. Please enter a number between 1 and {len(models)}")
        except ValueError:
            print("Invalid input. Please enter a number.")


def categorize_artist_with_llm(
    artist_name: str,
    genres: List[str],
    model: str = "openai/gpt-3.5-turbo"
) -> str:
    """
    Use OpenRouter LLM to categorize an artist based on genres.
    Returns the playlist name or "cantdecide" if undecidable.
    """
    
    if not genres:
        return "cantdecide"
    
    # Build the prompt
    playlist_info = "\n".join([
        f"- {name}: {desc}"
        for name, desc in PLAYLISTS.items()
    ])
    
    prompt = f"""You are a music curator helping to categorize artists into playlists.

Available playlists:
{playlist_info}

Artist Name: {artist_name}
Genres: {', '.join(genres)}

Based on the artist "{artist_name}" and their genres {genres}, which playlist should this artist go into?
Consider the artist's style, reputation, and typical audience when making your decision.

Respond with ONLY the playlist name (exactly as listed above) or "cantdecide" if it's unclear.
Do not include any other text."""

    try:
        response = requests.post(
            OPENROUTER_API_URL,
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "HTTP-Referer": "https://github.com/user/project",
                "X-Title": "Artist Categorizer",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.3,  # Low temperature for consistent categorization
                "max_tokens": 50,
            }
        )
        
        if response.status_code != 200:
            print(f"API Error for {artist_name}: {response.status_code}")
            print(f"Response: {response.text}")
            return "cantdecide"
        
        result = response.json()
        decision = result["choices"][0]["message"]["content"].strip()
        
        # Validate the response
        if decision in PLAYLISTS:
            return decision
        else:
            print(f"Invalid response for {artist_name}: {decision}")
            return "cantdecide"
    
    except Exception as e:
        print(f"Error calling API for {artist_name}: {e}")
        return "cantdecide"


def check_api():
    """Test if OpenRouter API is working with a simple request."""
    if not OPENROUTER_API_KEY:
        print("Error: OPENROUTER_API_KEY environment variable not set")
        sys.exit(1)
    
    print("Testing OpenRouter API...")
    print(f"Endpoint: {OPENROUTER_API_URL}")
    
    # Simple test prompt
    test_prompt = """You are a music curator. Given these playlist options:
- Electronic
- Downtempo
- Alternate

Which playlist should "Daft Punk" (genres: house, electronic, synthpop) go into?
Respond with ONLY the playlist name or "cantdecide".
Do not include any other text."""
    
    try:
        response = requests.post(
            OPENROUTER_API_URL,
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "HTTP-Referer": "https://github.com/user/project",
                "X-Title": "Artist Categorizer",
            },
            json={
                "model": "openai/gpt-3.5-turbo",
                "messages": [
                    {"role": "user", "content": test_prompt}
                ],
                "temperature": 0.3,
                "max_tokens": 50,
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            decision = result["choices"][0]["message"]["content"].strip()
            print(f"✓ API is working!")
            print(f"  Response: {decision}")
            print(f"  Status: {response.status_code}")
            return True
        else:
            print(f"✗ API returned status code: {response.status_code}")
            print(f"  Response: {response.text}")
            return False
    
    except Exception as e:
        print(f"✗ Error connecting to API: {e}")
        return False


def load_or_create_config() -> Dict[str, Any]:
    """Load existing config or create a new one."""
    config_path = get_weekly_playlist_config()
    
    if os.path.exists(config_path):
        print(f"Loading existing config from {config_path}...")
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            print("Creating new config...")
    
    # Create new config
    return {
        "created": datetime.now().isoformat(),
        "playlists": [
            {
                "name": name,
                "description": desc,
                "artists": []
            }
            for name, desc in PLAYLISTS.items()
        ]
    }


def find_artist_in_config(artist_id: str, playlists_config: Dict[str, Any]) -> tuple:
    """
    Find if an artist is already in any playlist.
    Returns (playlist_name, artist_data) or (None, None) if not found.
    """
    for playlist in playlists_config["playlists"]:
        for artist in playlist["artists"]:
            if artist["id"] == artist_id:
                return (playlist["name"], artist)
    return (None, None)


def main():
    if not OPENROUTER_API_KEY:
        print("Error: OPENROUTER_API_KEY environment variable not set")
        sys.exit(1)
    
    if TEST_MODE:
        print("TEST MODE ENABLED - Will process only the first artist in cantdecide")
    
    # Parse command line arguments
    model_override = "anthropic/claude-haiku-4.5"
    for arg in sys.argv[1:]:
        if arg.startswith("--model="):
            model_override = arg.split("=", 1)[1]
        elif arg.startswith("--model"):
            model_override = None
        elif arg == "--check":
            # This is handled separately, skip it here
            pass
    
    selected_model = select_model(model_override)
    
    # Load existing config or create new one
    playlists_config = load_or_create_config()
    print()
    
    # Load artist list
    artist_list_path = get_artist_list_file()
    print(f"Loading artist list from {artist_list_path}...")
    try:
        with open(artist_list_path, 'r') as f:
            artist_data = json.load(f)
    except Exception as e:
        print(f"Error loading artist list: {e}")
        sys.exit(1)
    
    artists = artist_data.get("artists", [])
    print(f"Found {len(artists)} artists\n")
    
    # Step 1: Check which artists are already categorized and which need review
    print("="*60)
    print("STEP 1: Checking existing categorizations")
    print("="*60)
    
    already_categorized = []
    needs_categorization = []
    
    for artist in artists:
        artist_id = artist["id"]
        artist_name = artist["name"]
        
        playlist_name, _ = find_artist_in_config(artist_id, playlists_config)
        if playlist_name:
            already_categorized.append((artist_id, artist_name, playlist_name))
        else:
            needs_categorization.append(artist)
    
    print(f"Already categorized: {len(already_categorized)}")
    print(f"Need categorization: {len(needs_categorization)}\n")
    
    # Step 2: Add uncategorized artists to cantdecide
    print("="*60)
    print("STEP 2: Adding uncategorized artists to 'cantdecide'")
    print("="*60)
    
    for artist in needs_categorization:
        artist_id = artist["id"]
        artist_name = artist["name"]
        genres = artist.get("genres", [])
        
        # Find cantdecide playlist
        for playlist in playlists_config["playlists"]:
            if playlist["name"] == "cantdecide":
                playlist["artists"].append({
                    "id": artist_id,
                    "name": artist_name,
                    "genres": genres
                })
                print(f"  Added: {artist_name}")
                break
    
    print()
    
    # Step 3: Run LLM categorization on cantdecide entries
    print("="*60)
    print("STEP 3: LLM Categorization of 'cantdecide' entries")
    print("="*60)
    
    # Find cantdecide playlist
    cantdecide_playlist = None
    for playlist in playlists_config["playlists"]:
        if playlist["name"] == "cantdecide":
            cantdecide_playlist = playlist
            break
    
    if not cantdecide_playlist:
        print("Error: cantdecide playlist not found")
        sys.exit(1)
    
    cantdecide_artists = cantdecide_playlist["artists"][:]  # Make a copy
    processed_count = 0
    
    print(f"Processing {len(cantdecide_artists)} artists in cantdecide...\n")
    
    for idx, artist in enumerate(cantdecide_artists, 1):
        artist_name = artist["name"]
        artist_id = artist["id"]
        genres = artist.get("genres", [])
        
        print(f"[{idx}/{len(cantdecide_artists)}] Processing: {artist_name}")
        if genres:
            print(f"  Genres: {', '.join(genres)}")
        
        # Get LLM categorization
        category = categorize_artist_with_llm(artist_name, genres, selected_model)
        print(f"  → Categorized as: {category}")
        
        # Remove from cantdecide if a better category was found
        if category != "cantdecide":
            cantdecide_playlist["artists"].remove(artist)
            # Add to new playlist
            for playlist in playlists_config["playlists"]:
                if playlist["name"] == category:
                    playlist["artists"].append(artist)
                    print(f"  → Moved to: {category}")
                    break
        
        processed_count += 1
        
        # Exit after first artist in test mode
        if TEST_MODE:
            break
        
        print()
    
    # Save config file
    config_path = get_weekly_playlist_config()
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    
    with open(config_path, 'w') as f:
        json.dump(playlists_config, f, indent=2)
    
    # Print summary
    print("\n" + "="*60)
    print("CATEGORIZATION COMPLETE")
    print("="*60)
    print("Playlist sizes:")
    for playlist in playlists_config["playlists"]:
        count = len(playlist["artists"])
        print(f"  {playlist['name']}: {count} artists")
    print(f"\nProcessed: {processed_count} artists from cantdecide")
    print(f"Config saved to: {config_path}")
    print("="*60 + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        check_api()
    else:
        main()
