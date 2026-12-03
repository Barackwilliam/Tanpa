"""Shrink newly uploaded images so pages stay fast (phone photos are often 3-8 MB)."""
import io
import os

from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import models
from django.db.models.signals import pre_save
from PIL import Image, ImageOps

# Longest side in pixels per field; anything else uses DEFAULT_MAX.
LIMITS = {"photo": 900, "logo": 600}
DEFAULT_MAX = 1920


def shrink(field_file, max_side):
    """Return a smaller in-memory copy of an uploaded image, or None to keep it."""
    try:
        field_file.seek(0)
        im = Image.open(field_file)
        im = ImageOps.exif_transpose(im)
    except Exception:
        return None
    size = getattr(field_file, "size", 0) or 0
    if max(im.size) <= max_side and size < 400 * 1024:
        field_file.seek(0)
        return None
    im.thumbnail((max_side, max_side))
    keep_alpha = im.mode in ("RGBA", "LA", "P") and "transparency" in im.info or im.mode in ("RGBA", "LA")
    buf = io.BytesIO()
    name = os.path.splitext(os.path.basename(field_file.name))[0]
    if keep_alpha:
        im.save(buf, "PNG", optimize=True)
        name, ctype = name + ".png", "image/png"
    else:
        im.convert("RGB").save(buf, "JPEG", quality=82, optimize=True, progressive=True)
        name, ctype = name + ".jpg", "image/jpeg"
    buf.seek(0)
    return InMemoryUploadedFile(buf, None, name, ctype, buf.getbuffer().nbytes, None)


def shrink_uploads(sender, instance, **kwargs):
    for f in instance._meta.get_fields():
        if not isinstance(f, models.ImageField):
            continue
        ff = getattr(instance, f.name)
        if not ff or getattr(ff, "_committed", True):
            continue  # nothing new uploaded
        small = shrink(ff.file, LIMITS.get(f.name, DEFAULT_MAX))
        if small is not None:
            ff.save(small.name, small, save=False)


def connect_signals():
    from django.apps import apps

    for model in apps.get_models():
        if model._meta.app_label in {"core", "members", "events"} and any(
            isinstance(f, models.ImageField) for f in model._meta.get_fields()
        ):
            pre_save.connect(shrink_uploads, sender=model, dispatch_uid=f"tp-shrink-{model._meta.label}")
