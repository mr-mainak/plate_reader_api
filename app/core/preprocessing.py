import io

from PIL import Image


def create_black_only_image(image_bytes: bytes, threshold: int) -> bytes:
    """
    Keep dark pixels (registration text) and whiten brighter pixels.
    Returns a PNG byte stream for lossless transfer of the binary image.
    """
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    value_channel = image.convert("HSV").getchannel("V")
    mask = value_channel.point(lambda pixel: 255 if pixel < threshold else 0)

    output = Image.new("RGB", image.size, (255, 255, 255))
    output.paste((0, 0, 0), mask=mask)

    buffer = io.BytesIO()
    output.save(buffer, format="PNG")
    return buffer.getvalue()
