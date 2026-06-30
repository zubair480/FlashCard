import csv
import os
import time
import asyncio
from io import BytesIO
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from compositor import composite_card
from scraper.scrape_linkedin import scrape_linkedin

LEADS_CSV = Path(__file__).parent / "leads.csv"
IMAGES_DIR = Path(__file__).parent / "images"
IMAGES_DIR.mkdir(exist_ok=True)

app = FastAPI(title="FlashCard Orchestrator")
app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")

RUNPOD_ENDPOINT_ID = os.environ.get(
    "RUNPOD_ENDPOINT_ID", "https://api.runpod.ai/v2/your-endpoint-id/runsync"
)
RUNPOD_API_KEY = os.environ.get("RUNPOD_API_KEY", "")
ORCHESTRATOR_URL = os.environ.get(
    "ORCHESTRATOR_URL", "http://localhost:8000"
)


class ManualFields(BaseModel):
    headline: str
    company: str
    interest: str


class GenerateCardRequest(BaseModel):
    email: str
    linkedin_url: Optional[str] = None
    manual: Optional[ManualFields] = None


class GenerateCardResponse(BaseModel):
    image_url: str
    name: str
    title: str
    company: str


def log_lead(email: str, name: str, title: str, company: str):
    file_exists = LEADS_CSV.exists()
    with open(LEADS_CSV, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["email", "name", "title", "company", "timestamp"])
        writer.writerow([email, name, title, company, int(time.time())])


async def call_flash_worker(name: str, title: str, company: str) -> bytes:
    payload = {
        "input": {
            "name": name,
            "title": title,
            "company": company,
        }
    }
    headers = {
        "Authorization": f"Bearer {RUNPOD_API_KEY}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            RUNPOD_ENDPOINT_ID, json=payload, headers=headers
        )
        resp.raise_for_status()
        data = resp.json()
        hex_data = data["output"]
        return bytes.fromhex(hex_data)


@app.post("/generate-card", response_model=GenerateCardResponse)
async def generate_card(req: GenerateCardRequest):
    profile = None
    if req.linkedin_url:
        try:
            profile = await asyncio.wait_for(
                asyncio.to_thread(scrape_linkedin, req.linkedin_url),
                timeout=70.0,
            )
        except (asyncio.TimeoutError, Exception):
            profile = None

    if profile is None:
        if req.manual is None:
            raise HTTPException(
                status_code=400,
                detail="LinkedIn scrape failed and no manual fields provided",
            )
        profile = {
            "name": req.email.split("@")[0].replace(".", " ").title(),
            "title": req.manual.headline,
            "company": req.manual.company,
        }
        if req.manual.interest:
            profile.setdefault("interests", []).append(req.manual.interest)

    name = profile.get("name", "Hacker")
    title = profile.get("title", "Builder")
    company = profile.get("company", "RunPod")

    try:
        bg_bytes = await call_flash_worker(name, title, company)
    except Exception:
        bg = BytesIO()
        from PIL import Image as PILImage
        bg_img = PILImage.new("RGB", (1024, 576), (30, 0, 50))
        bg_img.save(bg, format="PNG")
        bg_bytes = bg.getvalue()

    from PIL import Image as PILImage
    background = PILImage.open(BytesIO(bg_bytes))
    card = composite_card(
        background, name, title, company, req.linkedin_url
    )

    image_filename = f"{req.email.replace('@', '_').replace('.', '_')}.png"
    image_path = IMAGES_DIR / image_filename
    card.save(image_path, format="PNG")

    log_lead(req.email, name, title, company)

    return GenerateCardResponse(
        image_url=f"{ORCHESTRATOR_URL}/images/{image_filename}",
        name=name,
        title=title,
        company=company,
    )


@app.get("/worker-status")
async def worker_status():
    headers = {
        "Authorization": f"Bearer {RUNPOD_API_KEY}",
    }
    endpoint_id = RUNPOD_ENDPOINT_ID.rstrip("/").split("/")[-1]
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"https://api.runpod.ai/v2/{endpoint_id}/runs",
                headers=headers,
            )
            resp.raise_for_status()
            return resp.json()
    except Exception as e:
        return {"active_workers": 0, "error": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
