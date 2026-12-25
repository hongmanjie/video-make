"""Conservative blank-margin cropping: never infer that faint content is expendable."""
from PIL import Image, ImageChops


def content_bounds(image):
    image = image.convert('RGB')
    w, h = image.size
    background = image.getpixel((0, 0))
    if any(image.getpixel(p) != background for p in ((w-1, 0), (0, h-1), (w-1, h-1))):
        raise ValueError('Non-uniform margins; retain the full image or obtain a cleaner original.')
    box = ImageChops.difference(image, Image.new('RGB', image.size, background)).getbbox()
    if box is None:
        raise ValueError('Image is entirely blank.')
    return box


def validate_blank_crop(source_path, crop_path, box):
    with Image.open(source_path) as source, Image.open(crop_path) as cropped:
        x0, y0, x1, y1 = box
        if not 0 <= x0 < x1 <= source.width or not 0 <= y0 < y1 <= source.height:
            raise ValueError('Crop lies outside source.')
        left, top, right, bottom = content_bounds(source)
        if x0 > left or y0 > top or x1 < right or y1 < bottom:
            raise ValueError('Crop removes non-background pixels (chart text, edges or other elements).')
        expected = source.crop(box).convert('RGBA')
        actual = cropped.convert('RGBA')
        if actual.size != expected.size or actual.tobytes() != expected.tobytes():
            raise ValueError('Crop pixels differ from the retained source; use a lossless PNG without resizing.')
