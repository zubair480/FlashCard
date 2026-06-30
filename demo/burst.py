import os
import asyncio
import random
import time

import httpx

TARGET_URL = os.environ.get("TARGET_URL", "http://localhost:8000/generate-card")
CONCURRENCY = int(os.environ.get("CONCURRENCY", "25"))

NAMES = [
    "Alice Chen", "Bob Martinez", "Carol Singh", "Dave Kim",
    "Eve Johnson", "Frank Liu", "Grace Patel", "Henry Brown",
    "Iris Garcia", "Jack Wilson", "Kate Nguyen", "Leo Davis",
    "Mia Thompson", "Noah Anderson", "Olivia Thomas", "Peter White",
    "Quinn Harris", "Rachel Clark", "Sam Lewis", "Tina Walker",
    "Uma Hall", "Victor Allen", "Wendy Young", "Xander King",
    "Yara Wright", "Zack Lopez", "Aisha Scott", "Ben Adams",
    "Clara Hill", "Daniel Green",
]

TITLES = [
    "AI Engineer", "Full-Stack Developer", "ML Researcher",
    "Product Manager", "DevOps Lead", "Data Scientist",
    "Backend Engineer", "Frontend Developer", "Blockchain Dev",
    "Cloud Architect", "Security Engineer", "Mobile Developer",
    "MLOps Engineer", "Technical Writer", "Community Manager",
    "CEO", "CTO", "Founder", "Co-Founder", "Software Engineer",
]

COMPANIES = [
    "RunPod", "OpenAI", "Anthropic", "Hugging Face",
    "Replicate", "Modal", "Together AI", "Fireworks AI",
    "Stability AI", "Mistral", "Perplexity", "Notion",
    "Vercel", "Supabase", "Neon", "Railway",
]

INTERESTS = [
    "AI", "Machine Learning", "Computer Vision", "NLP",
    "DevTools", "Infrastructure", "Open Source", "Web3",
    "Robotics", "Edge Computing", "Data Engineering",
]


def random_email() -> str:
    name = random.choice(NAMES).lower().replace(" ", ".")
    domain = random.choice(["gmail.com", "outlook.com", "proton.me", "runpod.io"])
    return f"{name}@{domain}"


def generate_payload() -> dict:
    return {
        "email": random_email(),
        "linkedin_url": None,
        "manual": {
            "headline": random.choice(TITLES),
            "company": random.choice(COMPANIES),
            "interest": random.choice(INTERESTS),
        },
    }


async def send_request(client: httpx.AsyncClient, idx: int) -> tuple[int, float, int]:
    payload = generate_payload()
    start = time.monotonic()
    try:
        resp = await client.post(TARGET_URL, json=payload, timeout=60.0)
        elapsed = time.monotonic() - start
        return idx, elapsed, resp.status_code
    except Exception as e:
        elapsed = time.monotonic() - start
        return idx, elapsed, 0


async def main():
    print(f"FlashCard Burst Demo")
    print(f"  Target: {TARGET_URL}")
    print(f"  Concurrency: {CONCURRENCY}")
    print(f"  Sending {CONCURRENCY} requests...")
    print()

    async with httpx.AsyncClient() as client:
        tasks = [send_request(client, i) for i in range(CONCURRENCY)]
        start = time.monotonic()
        results = await asyncio.gather(*tasks)
        total_elapsed = time.monotonic() - start

    ok = [r for r in results if r[2] == 200]
    failed = [r for r in results if r[2] != 200]
    times = [r[1] for r in ok]

    print(f"Completed {total_elapsed:.2f}s total wall time")
    print(f"  Successful: {len(ok)}/{CONCURRENCY}")
    print(f"  Failed: {len(failed)}/{CONCURRENCY}")
    if times:
        print(f"  Avg time: {sum(times)/len(times):.2f}s")
        print(f"  Min time: {min(times):.2f}s")
        print(f"  Max time: {max(times):.2f}s")
    print()
    print("Results per request:")
    for idx, elapsed, status in sorted(results, key=lambda x: x[0]):
        mark = "OK" if status == 200 else "FAIL"
        print(f"  [{idx:>2}] {mark} {elapsed:>6.2f}s (HTTP {status})")


if __name__ == "__main__":
    asyncio.run(main())
