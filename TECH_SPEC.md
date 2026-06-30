# FlashCard — Technical Spec (build in 90 min)

**Prize target:** *Best use of RunPod Flash* ($8k). Judges reward ONE clear use case + ONE
believable technical flow + ONE clean demo. So: **the image MUST be generated through a Flash
`@Endpoint`** (visible workers scaling in the terminal), not a ready-made public endpoint.

**Product in one line:** Scan the event QR → drop email + LinkedIn → in seconds get a personalized
hero trading-card (with your own LinkedIn QR baked in) you can post. The marketer running the event
walks away with a database of warm leads.

---

## Architecture (all local for demo)

```
Browser (static frontend, DONE)
  │  POST /generate-card  { email, linkedin_url|null, manual|null }   (event from ?event= param)
  ▼
FastAPI orchestrator  (backend/server.py)   ← NEW, the critical missing piece
  ├─ 1. scrape_linkedin(url)          → Bright Data Web Unlocker      (DONE, drop-in)
  ├─ 2. write_copy(profile, event)    → Runpod LLM (Flash text endpoint)  → tweet + post + art subject
  ├─ 3. generate_image(prompt)        → Flash @Endpoint (GPU, Flux/SDXL)   → card art PNG   ★ the hero
  ├─ 4. composite(art + name + QR)     → Pillow + qrcode (LinkedIn QR)      → final PNG
  ├─ 5. insert_lead(email, li, event) → Supabase REST                       → warm leads table
  └─ return { image_url, name, title, company, tweet, linkedin_post }
```

Every step degrades gracefully: scrape None → manual/email fallback; LLM fail → template caption;
so the card **always** renders.

---

## Contract (extends the existing one — backward compatible)

```
POST /generate-card
request:  { "email": str, "linkedin_url": str|null,
            "manual": { "headline": str, "company": str, "interest": str } | null }
response: { "image_url": str,      // final PNG as data URI (art + name band + LinkedIn QR)
            "name": str, "title": str, "company": str,
            "tweet": str,          // NEW  ≤230 chars
            "linkedin_post": str } // NEW  longer post w/ sponsors
```
Frontend change = small: add two copy blocks (tweet / post) + "Copy" buttons to the result view.
Old fields unchanged, so the frontend keeps working if NEW fields are absent.

---

## Build plan — 90 min, 2 people  (A = Vlad, B = Zubair)

> **Start the longest pole NOW:** B installs Flash + kicks off the first image gen so model weights
> download/cache (network volume) while everyone else works. Cold start is the #1 time risk.

| Time | B (backend / RunPod / Bright Data) | A (frontend / Supabase / glue) |
|------|------------------------------------|--------------------------------|
| 0–10 | `pip install runpod-flash` · `flash login` · scaffold `backend/flash_app.py` · fire 1st image gen to warm weights | Create Supabase project + `leads` table · confirm Bright Data zone name (see tools/README §1) |
| 10–45 | **P0:** Flash image `@Endpoint` returns a PNG | `insert_lead()` (Supabase REST) · orchestrator skeleton + CORS · keep frontend on mock |
| 45–65 | Wire `/generate-card`: scrape → image → composite QR (Pillow) → Supabase | Result view: tweet/post copy blocks · `bash tools/set-backend.sh <url>` → point to real backend |
| 65–80 | **P1:** Runpod LLM caption (`write_copy`); flaky → template fallback | End-to-end test (real LinkedIn + manual path) on the real backend |
| 80–90 | Pre-warm endpoints (`flash dev --auto-provision`) · save a fallback card PNG | Rehearse the 2.5-min demo · check Supabase rows appear live |

**Cut-list if time runs out (drop from the bottom):** P1 caption → template only · then drop the
second LinkedIn QR · NEVER drop: Flash image gen, Supabase insert, download.

---

## Code skeletons (copy-paste starting points)

### `backend/flash_app.py` — the Flash endpoints
```python
from runpod_flash import Endpoint, GpuType

_PIPE = None  # cache the model across warm invocations

@Endpoint(name="flashcard-image",
          gpu=[GpuType.NVIDIA_GEFORCE_RTX_4090],
          dependencies=["torch", "diffusers", "transformers", "accelerate", "sentencepiece"])
async def generate_image(prompt: str, negative: str = "") -> dict:
    import torch, io, base64
    global _PIPE
    if _PIPE is None:
        from diffusers import AutoPipelineForText2Image
        _PIPE = AutoPipelineForText2Image.from_pretrained(
            "stabilityai/sdxl-turbo", torch_dtype=torch.float16,
            cache_dir="/runpod-volume/hf",       # ← cache weights on network volume
        ).to("cuda")
    img = _PIPE(prompt=prompt, num_inference_steps=4, guidance_scale=0.0,
                width=768, height=1024).images[0]
    buf = io.BytesIO(); img.save(buf, format="PNG")
    return {"png_b64": base64.b64encode(buf.getvalue()).decode()}

# P1 — keep the WHOLE app in Flash → "we use Flash for both image AND text"
@Endpoint(name="flashcard-copy",
          gpu=[GpuType.NVIDIA_GEFORCE_RTX_4090],
          dependencies=["torch", "transformers", "accelerate"])
async def write_copy(profile: dict, event: str) -> dict:
    # build the guardrail prompt below, run a small instruct model (e.g. Qwen2.5-3B-Instruct),
    # parse the JSON it returns: { image_subject, card_title, tweet, linkedin_post }
    ...
```
> SDXL-Turbo = ~4 steps, sub-10s, no guidance. Swap for Flux-schnell if you prefer.
> **Network volume cache (Dean's tip):** weights download once, reused across cold starts.

### `backend/server.py` — orchestrator
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from scrape_linkedin import scrape_linkedin   # the DONE scraper
# + flash_app.generate_image / write_copy, qrcode, PIL, supabase insert

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.post("/generate-card")
async def generate_card(body: dict, event: str = "RunPod Flash Hack Day"):
    profile = scrape_linkedin(body.get("linkedin_url") or "") or _from_manual(body)
    copy    = await write_copy(profile, event)            # or template fallback
    art     = await generate_image(_build_prompt(copy, event), _NEGATIVE)
    png     = _composite(art["png_b64"], name=profile["name"],
                         qr=_qr_png(body.get("linkedin_url")))   # Pillow + qrcode
    _insert_lead(body["email"], body.get("linkedin_url"), event) # Supabase, never blocks demo
    return {"image_url": "data:image/png;base64," + png,
            "name": profile["name"], "title": profile["title"], "company": profile["company"],
            "tweet": copy["tweet"], "linkedin_post": copy["linkedin_post"]}
```

Run it: `uvicorn server:app --port 8787` → then `bash tools/set-backend.sh http://localhost:8787`.

---

## Image prompt (delegated — paste into `_build_prompt`)

The Flash image is **text-free art**; name + QR are composited on top with Pillow (text renders
unreliably inside diffusion models). `image_subject` comes from the LLM (or a simple template).

**Positive:**
```
Epic collectible trading-card character portrait. The hero is {image_subject}, powers themed around
{interest}. Set at a futuristic tech summit ({event}). Dynamic heroic pose, glowing neon-purple and
magenta energy, holographic GPU/circuit motifs, confetti sparks, cinematic rim lighting, premium
foil trading-card aesthetic, ornate border with empty banner space at the bottom. Vibrant polished
digital illustration, trading-card game art, ultra detailed.
```
**Negative (`_NEGATIVE`):**
```
text, words, letters, typography, watermark, logo, signature, blurry, lowres, deformed hands,
extra fingers, jpeg artifacts, nsfw
```
If no LLM: `image_subject = "a {title} from {company}"`, `interest = profile.interests[0] or "building AI"`.

---

## Post guardrails (delegated — system prompt for `write_copy`)

> Return STRICT JSON only: `{ "image_subject", "card_title", "tweet", "linkedin_post" }`.
> Use only facts from the profile/event provided. No fabricated achievements. PG, upbeat, first-person.

- **`tweet`** — **≤ 230 characters, hard limit.** First person ("I'm at {event} because…"), fun, one
  light flex, ≤2 emoji, end with `@runpodlol @bright_data` + one hashtag. No line breaks.
- **`linkedin_post`** — 3–6 short lines, ~400–600 chars. First person: what I'm excited about / building,
  a thank-you to the sponsors (**RunPod Flash**, **Bright Data**) and the event host, a "let's connect —
  scan my card" CTA, then 3–5 hashtags (e.g. `#RunPodFlash #BrightData #AI #GPU`). Max 5 hashtags.
- **`image_subject`** — a 4–8 word visual hero concept derived from their role/interests (e.g.
  "a lightning-wielding data sorceress").  **`card_title`** — 2–4 word hero alias for the name band.

**Template fallback** (if the LLM is down) — still ships a real post:
```
tweet = f"I'm at {event} forging my hero card with RunPod Flash ⚡ Come connect 👇 @runpodlol @bright_data #RunPodFlash"
linkedin_post = f"Just built my personalized hero card at {event} 🦸\n\nPowered by RunPod Flash (GPU on demand) + Bright Data.\nScan the QR on my card to connect.\n\n#RunPodFlash #BrightData #AI #GPU"
```

---

## The two QR codes (don't confuse them)

| | Where | Encodes | Status |
|--|-------|---------|--------|
| **QR #1 — event entry** | printed/on screen at the event | the site URL (`?event=runpod-flash`) | ✅ `tools/qr` |
| **QR #2 — personal (NEW)** | baked into the generated card image | the person's LinkedIn URL | build in `_composite` |

QR #2: `qrcode` lib → PNG → Pillow `.paste()` into a corner of the card. If no LinkedIn URL given,
skip it (manual path). One clean story: *scan the event QR to make your card; your card carries your
own QR so others connect with you.*

---

## Supabase (warm-leads proof)

Table `leads`:
```sql
create table leads (
  id          bigint generated always as identity primary key,
  email       text not null,
  linkedin_url text,
  event       text,
  created_at  timestamptz default now()
);
```
Insert from backend via REST (service key, server-side only):
```python
import os, requests
def _insert_lead(email, linkedin_url, event):
    try:
        requests.post(f"{os.environ['SUPABASE_URL']}/rest/v1/leads",
            headers={"apikey": os.environ["SUPABASE_KEY"],
                     "Authorization": f"Bearer {os.environ['SUPABASE_KEY']}",
                     "Content-Type": "application/json", "Prefer": "return=minimal"},
            json={"email": email, "linkedin_url": linkedin_url, "event": event}, timeout=3)
    except Exception:
        pass  # never let lead capture break the demo
```
Demo move: keep the Supabase **Table Editor** open in a tab → rows appear live as people generate.

---

## Env vars (`backend/.env`, never commit)

```
RUNPOD_API_KEY=...            # flash login also writes this
BRIGHTDATA_API_KEY=...        # ready
BRIGHTDATA_ZONE=web_unlocker1 # confirm exact name (tools/README §1)
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_KEY=...              # service_role key (server-side only)
```

---

## Demo-safety checklist (last 10 min)

- [ ] Pre-warm BOTH Flash endpoints (`flash dev --auto-provision`) — no live cold start on stage.
- [ ] Save ONE fallback card PNG ("here's one from our test run") in case gen stalls.
- [ ] Confirm `tweet` is actually ≤230 chars on a real run.
- [ ] Supabase Table Editor tab open; do a throwaway run so a row is already visible.
- [ ] Terminal visible during the backend portion → Flash workers scaling = the prize money shot.
```
