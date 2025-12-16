from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, HttpUrl
from datetime import datetime
import os

from scraper.static_scraper import StaticScraper
from scraper.js_scraper import JSScraper
from scraper.parser import PageParser

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ScrapeRequest(BaseModel):
    url: HttpUrl
    rawHTML: bool = False

@app.get("/healthz")
async def health_check():
    return {"status": "ok"}

@app.post("/scrape")
async def scrape_url(request: ScrapeRequest):
    url = str(request.url)

    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Only http(s) URLs are supported")

    errors = []
    result = None

    try:
        static_scraper = StaticScraper()
        html_content = await static_scraper.fetch(url)

        parser = PageParser(url)
        result = parser.parse(html_content)

        if parser.should_use_js_rendering(result):
            try:
                js_scraper = JSScraper()
                js_result = await js_scraper.scrape(url)
                result = js_result
                if result.get("meta"):
                    result["meta"]["strategy"] = "js"
            except Exception as e:
                errors.append({
                    "message": f"JS rendering failed: {str(e)}",
                    "phase": "render"
                })
                if result.get("meta"):
                    result["meta"]["strategy"] = "static"
        else:
            if result.get("meta"):
                result["meta"]["strategy"] = "static"

        result["scrapedAt"] = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        result["errors"] = errors

        # If client did not request raw HTML, remove rawHtml fields from result
        if not request.rawHTML:
            def remove_raw_html(obj):
                if isinstance(obj, dict):
                    # Create list of keys to avoid modification during iteration
                    keys_to_remove = [k for k in obj.keys() if k == "rawHtml"]
                    for k in keys_to_remove:
                        del obj[k]
                    # Recursively process remaining values
                    for v in obj.values():
                        remove_raw_html(v)
                elif isinstance(obj, list):
                    for item in obj:
                        remove_raw_html(item)
            
            remove_raw_html(result)

        # Ensure all required fields are present
        if "url" not in result:
            result["url"] = url
        if "meta" not in result:
            result["meta"] = {}
        if "sections" not in result:
            result["sections"] = []
        if "interactions" not in result:
            result["interactions"] = {"clicks": [], "scrolls": 0, "pages": [url]}
        if "errors" not in result:
            result["errors"] = []

        # Ensure sections is non-empty array 
        if not result["sections"]:
            result["sections"] = [{
                "id": "fallback-0",
                "type": "unknown",
                "label": "Page Content",
                "sourceUrl": url,
                "content": {
                    "headings": [],
                    "text": "No sections extracted",
                    "links": [],
                    "images": [],
                    "lists": [],
                    "tables": []
                },
                "rawHtml": "",
                "truncated": False
            }]

        return {"result": result}

    except Exception as e:
        errors.append({
            "message": str(e),
            "phase": "fetch"
        })
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")

dist_path = os.path.join(os.path.dirname(__file__), "..", "dist")
if os.path.exists(dist_path):
    app.mount("/assets", StaticFiles(directory=os.path.join(dist_path, "assets")), name="assets")

    @app.get("/")
    async def serve_frontend():
        return FileResponse(os.path.join(dist_path, "index.html"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
