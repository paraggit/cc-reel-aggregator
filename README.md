# CC Reel Aggregator

A powerful application that finds high-view YouTube videos licensed under Creative Commons, automatically generates short reels from high-engagement moments, and publishes them to multiple social media platforms.

## Features

### Core Features
- **CC Video Search**: Query YouTube for Creative Commons videos with advanced filtering
- **Highlight Detection**: Automatically detect high-engagement moments using audio energy and scene change detection
- **Auto Reel Assembly**: Create 9:16 vertical videos with smart cropping and attribution
- **Cross-Platform Publishing**: Publish to YouTube Shorts, Instagram Reels, Facebook Reels, and Snapchat Spotlight

### Advanced Features
- Interest category filtering (movies, sports, gaming, etc.)
- Duration filtering (short, medium, long)
- Region and language filtering
- Smart crop to keep subjects centered
- Automatic CC-BY attribution
- Loudness normalization
- Optional auto-captions
- Background processing with job queues

## Technology Stack

- **Backend**: Python 3.9+, FastAPI, SQLAlchemy, PostgreSQL
- **Media Processing**: FFmpeg, OpenCV, librosa, PyDub
- **APIs**: YouTube Data API v3, Social Media APIs
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Package Management**: Poetry
- **Background Jobs**: Celery with Redis

## Installation

### Prerequisites

- Python 3.9 or higher
- PostgreSQL
- Redis
- FFmpeg
- yt-dlp (for video downloading)

### Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd CC_Reel_Aggregator
   ```

2. **Install dependencies**
   ```bash
   poetry install
   ```

3. **Set up environment variables**
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

4. **Set up the database**
   ```bash
   # Create PostgreSQL database
   createdb cc_reel_aggregator
   
   # Run migrations (when available)
   poetry run alembic upgrade head
   ```

5. **Install system dependencies**
   ```bash
   # Install FFmpeg (macOS)
   brew install ffmpeg
   
   # Install FFmpeg (Ubuntu/Debian)
   sudo apt update
   sudo apt install ffmpeg
   
   # Install yt-dlp
   pip install yt-dlp
   ```

## Configuration

### Required Environment Variables

- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `YOUTUBE_API_KEY`: YouTube Data API v3 key
- `SECRET_KEY`: JWT secret key for authentication

### Optional Environment Variables

- Social media API credentials (Instagram, Facebook, Snapchat)
- AWS S3 credentials for file storage
- Custom media processing settings

## Usage

### Starting the Application

1. **Start Redis** (in a separate terminal)
   ```bash
   redis-server
   ```

2. **Start the FastAPI server**
   ```bash
   poetry run uvicorn src.cc_reel_aggregator.api.main:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Start Celery worker** (in a separate terminal)
   ```bash
   poetry run celery -A src.cc_reel_aggregator.core.celery worker --loglevel=info
   ```

4. **Access the application**
   - Web UI: http://localhost:8000/static/index.html
   - API Docs: http://localhost:8000/docs

### API Usage

#### Search for Videos
```bash
curl -X POST "http://localhost:8000/api/search/videos" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "cricket highlights",
    "interest_category": "sports",
    "duration": "short",
    "max_results": 20
  }'
```

#### Create a Reel
```bash
curl -X POST "http://localhost:8000/api/reels/compose" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Cricket Reel",
    "project_id": 1,
    "segments": [
      {
        "source_id": "VIDEO_ID",
        "start_seconds": 10.5,
        "end_seconds": 25.0
      }
    ],
    "length_seconds": 30,
    "style": "clean",
    "captioned": false
  }'
```

## Project Structure

```
CC_Reel_Aggregator/
├── src/
│   └── cc_reel_aggregator/
│       ├── api/                 # FastAPI endpoints
│       ├── core/               # Core configuration
│       ├── models/             # Database models
│       ├── services/           # Business logic
│       └── utils/              # Utility functions
├── static/                     # Web UI files
├── tests/                      # Test files
├── pyproject.toml             # Poetry configuration
├── env.example                # Environment variables template
└── README.md                  # This file
```

## Development

### Running Tests
```bash
poetry run pytest
```

### Code Formatting
```bash
poetry run black src/
poetry run isort src/
```

### Type Checking
```bash
poetry run mypy src/
```

## Legal Compliance

This application is designed to respect Creative Commons licensing:

- Only processes videos with `videoLicense=creativeCommon`
- Automatically adds CC-BY attribution to all generated reels
- Maintains provenance logs for all published content
- Respects platform Terms of Service

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions, please open an issue on GitHub.

## Roadmap

- [ ] Advanced AI-powered highlight detection
- [ ] Custom reel templates
- [ ] Analytics dashboard
- [ ] Batch processing
- [ ] Mobile app
- [ ] Advanced scheduling features
