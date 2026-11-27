from io import BytesIO
from typing import BinaryIO

from PIL import Image, ImageOps


class ImageTransformations:
    SQUARE_SIZE = (1080, 1080)      # 1:1
    PORTRAIT_SIZE = (1080, 1350)    # 4:5
    VERTICAL_SIZE = (1080, 1920)    # 9:16
    LANDSCAPE_SIZE = (1920, 1080)   # 16:9

    @staticmethod
    def _open(stream: BinaryIO) -> tuple[Image.Image, str]:
        stream.seek(0)
        image = Image.open(stream)
        fmt = image.format                      # lost after transforms, so save it now
        image = ImageOps.exif_transpose(image)  # respect phone-camera rotation
        return image, fmt

    @staticmethod
    def _to_stream(image: Image.Image, fmt: str) -> BytesIO:
        if fmt == "JPEG" and image.mode != "RGB":
            image = image.convert("RGB")        # JPEG can't store alpha
        out = BytesIO()
        image.save(out, format=fmt)
        out.seek(0)                             # so the next reader starts at byte 0
        return out

    @staticmethod
    def _fit(stream: BinaryIO, size: tuple[int, int]) -> BytesIO:
        image, fmt = ImageTransformations._open(stream)
        fitted = ImageOps.fit(image, size, Image.Resampling.LANCZOS)  # crop to fill
        return ImageTransformations._to_stream(fitted, fmt)

    @staticmethod
    def base(stream: BinaryIO) -> BytesIO:
        image, fmt = ImageTransformations._open(stream)
        return ImageTransformations._to_stream(image, fmt)

    @staticmethod
    def square(stream: BinaryIO) -> BytesIO:
        return ImageTransformations._fit(stream, ImageTransformations.SQUARE_SIZE)

    @staticmethod
    def portrait(stream: BinaryIO) -> BytesIO:
        return ImageTransformations._fit(stream, ImageTransformations.PORTRAIT_SIZE)

    @staticmethod
    def vertical(stream: BinaryIO) -> BytesIO:
        return ImageTransformations._fit(stream, ImageTransformations.VERTICAL_SIZE)

    @staticmethod
    def landscape(stream: BinaryIO) -> BytesIO:
        return ImageTransformations._fit(stream, ImageTransformations.LANDSCAPE_SIZE)

