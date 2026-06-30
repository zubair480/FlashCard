from io import BytesIO
import qrcode
from PIL import Image, ImageDraw, ImageFont


def composite_card(
    background: Image.Image,
    name: str,
    title: str,
    company: str,
    linkedin_url: str | None = None,
) -> Image.Image:
    card = background.copy().resize((1024, 576))
    draw = ImageDraw.Draw(card)

    overlay = Image.new("RGBA", card.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)

    try:
        font_title = ImageFont.truetype("arial.ttf", 48)
        font_sub = ImageFont.truetype("arial.ttf", 32)
        font_small = ImageFont.truetype("arial.ttf", 24)
    except OSError:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()
        font_small = ImageFont.load_default()

    x_text = 60
    y_start = 180

    _, _, tw, th = overlay_draw.textbbox((0, 0), name, font=font_title)
    overlay_draw.rectangle(
        [x_text - 10, y_start - 10, x_text + tw + 10, y_start + th + 10],
        fill=(0, 0, 0, 160),
    )
    overlay_draw.text((x_text, y_start), name, fill="white", font=font_title)

    y_start += th + 20
    _, _, tw2, th2 = overlay_draw.textbbox((0, 0), title, font=font_sub)
    overlay_draw.rectangle(
        [x_text - 10, y_start - 10, x_text + tw2 + 10, y_start + th2 + 10],
        fill=(0, 0, 0, 140),
    )
    overlay_draw.text((x_text, y_start), title, fill="#C084FC", font=font_sub)

    y_start += th2 + 20
    line3 = f"@{company}"
    _, _, tw3, th3 = overlay_draw.textbbox((0, 0), line3, font=font_sub)
    overlay_draw.rectangle(
        [x_text - 10, y_start - 10, x_text + tw3 + 10, y_start + th3 + 10],
        fill=(0, 0, 0, 140),
    )
    overlay_draw.text((x_text, y_start), line3, fill="#818CF8", font=font_sub)

    qr_data = linkedin_url or "https://flashcard.demo"
    qr_img = qrcode.make(qr_data).convert("RGBA").resize((120, 120))
    qr_x = card.width - qr_img.width - 40
    qr_y = card.height - qr_img.height - 40
    card.paste(qr_img, (qr_x, qr_y), qr_img)

    card = Image.alpha_composite(card.convert("RGBA"), overlay).convert("RGB")
    return card


def image_to_bytes(img: Image.Image, fmt: str = "PNG") -> bytes:
    buf = BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()
