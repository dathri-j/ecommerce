from django.core.exceptions import ValidationError
from PIL import Image

MAX_BYTES = 3 * 1024 * 1024

def validate_image(f):
    if f.size > MAX_BYTES:
        raise ValidationError("Image too large (max 3MB).")
    try:
        img = Image.open(f); img.verify(); fmt = img.format
    except Exception:
        raise ValidationError("Invalid image file.")
    finally:
        f.seek(0)
    if fmt not in ("JPEG", "PNG", "WEBP"):
        raise ValidationError("Only JPEG, PNG or WEBP allowed.")
    return f
