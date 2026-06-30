import io
import runpod
import torch
from diffusers import StableDiffusionXLPipeline, EulerAncestralDiscreteScheduler
from PIL import Image

MODEL_ID = "stabilityai/sdxl-turbo"
STYLE_PROMPT = (
    "trading card background, electric purple and violet palette, "
    "cyberpunk neon glow, dark background with bright purple energy waves, "
    "hackathon theme, futuristic grid lines, vibrant magenta accents, "
    "8k resolution, game card art style"
)
NEGATIVE_PROMPT = (
    "text, watermark, signature, blurry, low quality, distorted, "
    "cropped, ugly, oversaturated"
)

pipe = None

def load_pipeline():
    global pipe
    if pipe is not None:
        return pipe
    pipe = StableDiffusionXLPipeline.from_pretrained(
        MODEL_ID,
        torch_dtype=torch.float16,
        variant="fp16",
        use_safetensors=True,
    )
    pipe.scheduler = EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
    pipe = pipe.to("cuda")
    pipe.enable_model_cpu_offload()
    pipe.enable_xformers_memory_efficient_attention()
    return pipe


@torch.inference_mode()
def generate_background(job):
    job_input = job["input"]
    style_prompt = job_input.get("style_prompt", STYLE_PROMPT)
    name = job_input.get("name", "")
    title = job_input.get("title", "")
    company = job_input.get("company", "")

    load_pipeline()

    full_prompt = (
        f"{style_prompt}. "
        f"Card for: {name}, {title} at {company}. "
        f"Abstract background suitable for text overlay on right side"
    )

    image = pipe(
        prompt=full_prompt,
        negative_prompt=NEGATIVE_PROMPT,
        num_inference_steps=4,
        guidance_scale=0.0,
        width=1024,
        height=576,
    ).images[0]

    buf = io.BytesIO()
    image.save(buf, format="PNG")
    buf.seek(0)

    return buf.getvalue().hex()


runpod.serverless.start(
    {
        "handler": generate_background,
    }
)
