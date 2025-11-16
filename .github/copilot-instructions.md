# AI Coding Instructions for spotify-playlist-creator

## Project Overview

This is a **Spotify music library automation system** that converts playlists into organized artist lists and creates weekly playlists based on AI-categorized artist genres. The project orchestrates a multi-stage data pipeline: download playlists → extract artists → categorize via LLM → create themed playlists.

### Architecture Components

1. **Spotify API Layer** (`spotify_api.py`) - Wraps Spotipy client with caching, batch operations, and smart sync logic
2. **Data Management** (`file_paths.py`, `playlist_manager.py`) - Centralized file path handling and playlist I/O
3. **Playlist Workflows** (`playlists_to_artists_list.py`, `artist_list_to_sorted_playlist.py`, `create_weekly_playlists.py`) - Three-stage data pipeline
4. **Search/Analytics** (`search_lists.py`) - Database queries and statistics

## Critical Patterns & Conventions

### Data Flow Pipeline

The project follows a **linear 3-step workflow**:

1. **Download** → `playlist_manager.py --download all` → Downloads all user playlists + liked tracks to `data/spotify_playlist_*.json`
2. **Extract** → `playlists_to_artists_list.py` → Merges playlists, deduplicates artists, counts tracks, outputs `data/spotify_artist_list.json` with genre enrichment via Spotify API
3. **Categorize** → `artist_list_to_sorted_playlist.py` → Uses OpenRouter LLM to classify artists into playlist buckets (Electronic, Downtempo, Alternate, cantdecide), outputs `config-weekly-playlists.json`
4. **Create** → `create_weekly_playlists.py` → Creates actual Spotify playlists with dated names (e.g., "Electronic_17_11_25") and adds recent tracks from categorized artists

When modifying workflows, preserve this **input → intermediate output → next stage** structure. Never skip stages or re-run intermediate steps without re-running dependents.

### File Path Centralization

**CRITICAL**: All file paths must go through `file_paths.py`, never hardcode paths:

```python
from file_paths import (
    get_playlist_file_path(playlist_id),      # data/spotify_playlist_<id>.json
    get_artist_list_file(),                   # data/spotify_artist_list.json
    get_weekly_playlist_config(),              # config-weekly-playlists.json (root)
    get_liked_tracks_cache_file(),            # data/liked_tracks_cache.json
)
```

This ensures `data/` directory consistency and testability. When adding new persistent data files, add getters to `file_paths.py`.

### Spotify API Batching

The Spotify API has strict rate limits (50 items per batch request). All multi-artist/track operations use batching:

```python
# In spotify_api.py: get_artist_genres(), get_artist_details()
MAX_BATCH_SIZE = 50
for i in range(0, len(artist_ids), MAX_BATCH_SIZE):
    batch = artist_ids_list[i:i+MAX_BATCH_SIZE]
    artists_data = SPOTIFY_CLIENT.artists(batch)  # Batch request
```

When processing many items, split into batches to avoid timeout errors. Use the existing batch functions in `spotify_api.py` rather than writing custom loops.

### Caching & Sync Logic

- **Liked tracks** use intelligent differential sync in `spotify_api.sync_liked_tracks()`:
  - Compares cached count vs. Spotify count
  - Only fetches new/removed tracks instead of full reload
  - This pattern minimizes API calls for large libraries
- **Playlists** are saved as-is to `data/spotify_playlist_*.json` with metadata (timestamp, track count)
- **Config files** (`config-weekly-playlists.json`) are manual/LLM-generated and treated as source-of-truth

When adding new caching, use the same pattern: store count + timestamp, compare on sync.

### JSON Data Structure Standards

Track records across all files follow this schema:

```json
{
  "id": "spotify_track_id",
  "name": "Track Name",
  "artists": ["Artist 1", "Artist 2"],
  "artist_ids": ["id1", "id2"],
  "album": "Album Name",
  "album_id": "album_id",
  "duration_ms": 180000,
  "explicit": false,
  "popularity": 75,
  "release_date": "2024-01-01",
  "uri": "spotify:track:...",
  "external_url": "https://..."
}
```

Artist records include genres array (from Spotify API enrichment). Config playlists map artist IDs to playlist names. Maintain consistency across transformations.

## Developer Workflows

### Running the Pipeline

```bash
# Full pipeline (sequential - later stages depend on earlier):
python playlist_manager.py --download all        # Stage 1: Download all playlists
python playlists_to_artists_list.py              # Stage 2: Extract + enrich artists
python artist_list_to_sorted_playlist.py         # Stage 3: Categorize (uses LLM via OpenRouter)
python create_weekly_playlists.py                # Stage 4: Create Spotify playlists

# Test/simulate without Spotify side effects:
python create_weekly_playlists.py --simulate     # Dry run - don't create playlists
python artist_list_to_sorted_playlist.py --check # Verify OpenRouter API connectivity

# Alternative model for categorization (default is Claude Haiku):
python artist_list_to_sorted_playlist.py --model="openai/gpt-4"
```

### Configuration

- **Spotify credentials**: `spotify_api_config.py` (SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, SPOTIFY_REDIRECT_URI)
- **OpenRouter API key**: `artist_list_to_sorted_playlist.py` top level (OPENROUTER_API_KEY)
- **Playlist categories**: `artist_list_to_sorted_playlist.py` PLAYLISTS dict (Electronic, Downtempo, Alternate, cantdecide)
- **Top-N artists limit**: `spotify_api_config.py` MAX_ARTISTS (default 140)
- **Weekly playlist cycle**: `create_weekly_playlists.py` PLAYLIST_DURATION_DAYS (default 180)

### Testing

No dedicated test suite yet. Manual validation:
- Check `data/spotify_database.json` record counts via `search_lists.py` (prints stats)
- Verify stage outputs before running next stage: `playlist_manager.py --view <id>` for track review
- Use `--simulate` flag on `create_weekly_playlists.py` to preview without side effects

## Integration Points & Dependencies

### External APIs

1. **Spotify API** (spotipy client):
   - OAuth2 flow via .cache token file
   - Rate limits: 50 items/batch, ~60 requests/min global
   - Handles track/artist/album/playlist endpoints
   
2. **OpenRouter API** (artist categorization):
   - HTTP requests with Bearer token auth
   - Routes to multiple LLM providers (Claude, GPT, etc.)
   - Used in Stage 3 with `temperature=0.3` for consistent categorization

### Dependencies

- `spotipy==2.22.1` - Spotify API client
- `requests` - HTTP for OpenRouter calls
- No external DB; all data stored as JSON files

## Code Style & Patterns

- **Linting**: `pylintrc` enforces max-line-length=120, requires 3+ char var names, disables generic warnings (too-many-*). Run: `pylint <file.py>`
- **Error handling**: Broad `try/except` with print feedback (no custom exceptions)
- **Docstrings**: Present on all functions/modules but not enforced by linter
- **Progress feedback**: Print `✓` for success, `✗` for failure, `=====` separators for section headers (visual CLI UX)
- **Constants**: All-caps naming (SPOTIFY_CLIENT_ID, MAX_BATCH_SIZE)
- **Functions**: snake_case, self-documenting names (`extract_artists_with_track_count`, `sync_liked_tracks`)

## Adding Features

**Before implementing, check**:
1. Which stage(s) need modification? (Download, Extract, Categorize, Create)
2. Will it require new persistent data? → Add getter to `file_paths.py`
3. Does it fetch from Spotify? → Use existing batch functions, don't make raw API calls
4. Update `config-weekly-playlists.json` config? → Run full pipeline afterward

**Example: Adding a new playlist category**:
1. Add to PLAYLISTS dict in `artist_list_to_sorted_playlist.py`
2. Re-run Stage 3 to recategorize
3. Update any LLM prompts if genre description needed
4. Run Stage 4 to create new playlists

## Key Files Quick Reference

- `spotify_api.py` - Spotify client wrapper, caching, sync logic (300+ lines)
- `spotify_api_config.py` - API credentials & scopes
- `file_paths.py` - Centralized path management (don't hardcode paths!)
- `playlist_manager.py` - CLI for download/view/sync operations
- `playlists_to_artists_list.py` - Stage 2: extract + deduplicate + enrich
- `artist_list_to_sorted_playlist.py` - Stage 3: LLM categorization
- `create_weekly_playlists.py` - Stage 4: playlist creation
- `search_lists.py` - Analytics/queries on merged database
- `config-weekly-playlists.json` - Artist → playlist mapping (output of Stage 3, input to Stage 4)
- `data/` - All JSON files (playlists, artist list, cache, database)
