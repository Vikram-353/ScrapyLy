# Universal Website Scraper

A full-stack web scraper that extracts structured data from any website, handling both static and JavaScript-rendered content with intelligent section detection, click flows, and scroll/pagination support.

## Features

- **Static Scraping**: Fast extraction from static HTML pages
- **JS Rendering**: Automatic fallback to Playwright for JavaScript-heavy sites
- **Smart Section Detection**: Identifies page sections by semantic HTML and content structure
- **Click Flows**: Handles tabs and "Load more" buttons
- **Scroll/Pagination**: Supports infinite scroll and pagination to depth ≥ 3
- **Noise Filtering**: Removes cookie banners, modals, and other overlay elements
- **JSON Viewer**: Beautiful frontend to view and download scraped data

## Tech Stack

### Backend
- **Python 3.10+**
- **FastAPI** - Modern web framework
- **httpx** - HTTP client for static scraping
- **selectolax** - Fast HTML parser
- **Playwright** - Browser automation for JS rendering

### Frontend
- **React 18** with **Vite**
- **TypeScript**
- **Tailwind CSS**
- **Lucide React** - Icon library

## Setup and Run

### Prerequisites
- Python 3.10 or higher
- Node.js 16 or higher
- npm

### Quick Start

1. Clone the repository
2. Make the run script executable:
```bash
chmod +x run.sh
```

3. Run the application:
```bash
./run.sh
```

The script will:
- Create a Python virtual environment
- Install all Python dependencies
- Install Playwright browsers
- Build the frontend
- Start the server on http://localhost:8000

### Manual Setup (Alternative)

If you prefer to set up manually:

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Build frontend
npm install
npm run build

# Start server
cd backend && python main.py
```

## API Endpoints

### GET /healthz
Health check endpoint.

**Response:**
```json
{
  "status": "ok"
}
```

### POST /scrape
Scrape a URL and return structured JSON data.

**Request:**
```json
{
  "url": "https://example.com"
}
```

**Response:**
```json
{
  "result": {
    "url": "https://example.com",
    "scrapedAt": "2025-12-05T00:00:00Z",
    "meta": {
      "title": "Page Title",
      "description": "Page description",
      "language": "en",
      "canonical": "https://example.com",
      "strategy": "static"
    },
    "sections": [...],
    "interactions": {
      "clicks": [],
      "scrolls": 0,
      "pages": ["https://example.com"]
    },
    "errors": []
  }
}
```

## Testing URLs

The scraper has been tested with the following URLs:

### 1. Static Page
**URL:** https://en.wikipedia.org/wiki/Artificial_intelligence

Well-structured static HTML page with clear sections, headings, and semantic markup. Tests basic static scraping capabilities.

### 2. JS-Rendered Marketing Page
**URL:** https://vercel.com/

JavaScript-heavy marketing page with dynamic content loading. Tests the JS fallback strategy and ability to extract content after client-side rendering.

### 3. Pagination
**URL:** https://news.ycombinator.com/

Classic pagination example with "More" links. Tests the ability to follow pagination links and scrape multiple pages to the required depth of 3.

## Usage

1. Open http://localhost:8000 in your browser
2. Enter a URL in the input field
3. Click "Scrape" to start the scraping process
4. View the structured results in an expandable accordion
5. Download the full JSON data using the "Download JSON" button

## Project Structure

```
.
├── backend/
│   ├── main.py              # FastAPI application
│   └── scraper/
│       ├── __init__.py
│       ├── static_scraper.py   # Static HTML scraping
│       ├── js_scraper.py       # Playwright JS rendering
│       └── parser.py           # HTML parsing and section detection
├── src/
│   ├── components/
│   │   ├── ScraperForm.tsx     # URL input form
│   │   └── ResultsDisplay.tsx  # Results viewer
│   ├── App.tsx
│   └── main.tsx
├── run.sh                   # Setup and run script
├── requirements.txt         # Python dependencies
├── package.json            # Node.js dependencies
├── README.md               # This file
├── design_notes.md         # Design decisions and strategies
└── capabilities.json       # Feature flags
```

## Known Limitations

- Only HTTP(S) URLs are supported (file:// and other schemes are rejected)
- Scraping is limited to a single domain (same origin policy)
- Some sites may block automation (403/bot detection)
- Very large pages may take longer to process
- Infinite scroll detection may not work on all sites
- Some heavily obfuscated JavaScript sites may not render correctly

## Error Handling

The scraper implements graceful error handling:
- Timeouts return partial data when possible
- Network errors are reported in the `errors` array
- Invalid URLs return clear error messages
- JS rendering failures fall back to static content when available

## Performance

- Static scraping: Fast (< 2 seconds for most pages)
- JS rendering: Moderate (5-15 seconds depending on page complexity)
- Pagination depth 3: Variable (depends on site response times)
