"""
Raffle Ticket Generator
-----------------------
Draws numbers directly onto a temporary copy of the ticket image,
then places the finished image on the PDF. Temp files are deleted.
"""

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import mm, inch
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageDraw, ImageFont
import os
from io import BytesIO

FOLIO = (8.5 * inch, 13 * inch)

# =============================================================================
# CONSTANTS
# =============================================================================

TEMPLATE_PATH = "templates/ribbon-and-rband/14.png"
TICKET_BBOX = (49, 1726, 2957, 2526)

NUMBER_LIST = "1, 2, 44, 100"
NUMBER_LENGTH = 5
PREFIX = ""
SUFFIX = ""

# Font sizes (hardcoded)
FONT_SIZE_BAND = 40          # left maroon tab (TICKET NO.)
FONT_SIZE_STUB = 30          # tear-off stubs (BASKET / FOOD / RAFFLE)

# Colors are sampled from the image (no hardcoding)

# Positions measured from the template
# Numbers sit just LEFT of each vertical label
NUMBER_POSITIONS = [
    (65, 350, 90),           # TICKET NO.
    (2502, 430, 90),         # BASKET
    (2679, 430, 90),         # FOOD
    (2857, 430, 90),         # RAFFLE
]

[(83, 1321, 90),
(1575, 1377, 90),
(1678, 1372, 90),
(1803, 1377, 90),
(1855, 1523, 90),
(1885, 1441, 90)]

PAGE_SIZE = A4
COLS = 3
ROWS = 2
MARGIN_X = 8 * mm
MARGIN_Y = 8 * mm
GAP_X = 4 * mm
GAP_Y = 4 * mm
ROTATE_TICKET = True

OUTPUT_FILE = "raffle_tickets.pdf"

# =============================================================================
# HELPERS
# =============================================================================

def parse_number_list(text: str) -> list[int]:
    if not text or not text.strip():
        return []
    numbers = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part and part.count("-") == 1:
            try:
                a, b = map(int, part.split("-"))
                numbers.extend(range(a, b + 1))
            except ValueError:
                continue
        else:
            try:
                numbers.append(int(part))
            except ValueError:
                continue
    return numbers


def format_number(n: int, length: int, prefix: str, suffix: str) -> str:
    s = f"{n:0{length}d}" if length > 0 else str(n)
    return f"{prefix}{s}{suffix}"


def get_ticket_image(path: str, bbox: tuple) -> Image.Image:
    img = Image.open(path).convert("RGBA")
    if bbox:
        return img.crop(bbox)
    return img


import sys

def resource_path(relative: str) -> str:
    """Get absolute path to resource. Works for dev and PyInstaller exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)


def get_font(size: int, bold: bool = True):
    """Load Cinzel Bold. Works in script and in exe."""
    candidates = [
        resource_path("fonts/Cinzel-Bold.ttf"),
        resource_path("Cinzel-Bold.ttf"),
        "fonts/Cinzel-Bold.ttf",
        "Cinzel-Bold.ttf",
        "/workspace/attachments/Cinzel-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def sample_text_color(img: Image.Image, x: int, y: int, search_down: int = 150) -> tuple:
    """
    Sample nearby pixels.
    - Light background → return the darkest text color found (matches labels).
    - Dark background → return the lightest text color found.
    """
    w, h = img.size
    pixels = []

    for dy in range(-20, search_down, 2):
        for dx in range(-20, 21, 3):
            px, py = x + dx, y + dy
            if not (0 <= px < w and 0 <= py < h):
                continue
            r, g, b, a = img.getpixel((px, py))
            if a < 128:
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            pixels.append((r, g, b, lum))

    if not pixels:
        return (122, 15, 30)

    avg_lum = sum(p[3] for p in pixels) / len(pixels)

    if avg_lum > 140:
        # Light background → darkest pixels (the text)
        pixels.sort(key=lambda p: p[3])
        darkest = pixels[:max(1, len(pixels)//10)]
        avg = tuple(sum(p[i] for p in darkest)//len(darkest) for i in range(3))
        return avg
    else:
        # Dark background → lightest pixels (the text)
        pixels.sort(key=lambda p: -p[3])
        lightest = pixels[:max(1, len(pixels)//10)]
        avg = tuple(sum(p[i] for p in lightest)//len(lightest) for i in range(3))
        return avg


def make_numbered_ticket(base_img: Image.Image, text: str, positions: list,
                         colors: list = None, fonts: list = None) -> Image.Image:
    """Draw the number onto a copy of the ticket image.
    Pass precomputed colors/fonts to skip repeated work.
    """
    img = base_img.copy()
    w, h = img.size

    for i, (nx, ny, rotation) in enumerate(positions):
        nx = max(0, min(int(nx), w - 1))
        ny = max(0, min(int(ny), h - 1))

        font_size = FONT_SIZE_BAND if i == 0 else FONT_SIZE_STUB
        color = colors[i] if colors else sample_text_color(img, nx, ny)
        font = fonts[i] if fonts else get_font(font_size, bold=True)

        if rotation == 90:
            tmp = Image.new("RGBA", (1, 1))
            tmp_draw = ImageDraw.Draw(tmp)
            bbox = tmp_draw.textbbox((0, 0), text, font=font)
            pad = 12
            tw = bbox[2] - bbox[0] + pad * 2
            th = bbox[3] - bbox[1] + pad * 2

            txt_layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            ImageDraw.Draw(txt_layer).text((pad, pad), text, font=font, fill=color + (255,))
            txt_layer = txt_layer.rotate(90, expand=True, resample=Image.BICUBIC)

            px = nx - txt_layer.width // 2
            py = ny - txt_layer.height
            px = max(0, min(px, w - txt_layer.width))
            py = max(0, min(py, h - txt_layer.height))

            img.paste(txt_layer, (px, py), txt_layer)
        else:
            draw = ImageDraw.Draw(img)
            draw.text((nx, ny), text, font=font, fill=color + (255,))

    return img


def generate_tickets(
    template_path: str = TEMPLATE_PATH,
    number_text: str = NUMBER_LIST,
    number_length: int = NUMBER_LENGTH,
    prefix: str = PREFIX,
    suffix: str = SUFFIX,
    page_size=PAGE_SIZE,
    cols: int = COLS,
    rows: int = ROWS,
    margin_x: float = MARGIN_X,
    margin_y: float = MARGIN_Y,
    gap_x: float = GAP_X,
    gap_y: float = GAP_Y,
    rotate_ticket: bool = ROTATE_TICKET,
    number_positions: list = None,
    output_file: str = OUTPUT_FILE,
    ticket_bbox: tuple = TICKET_BBOX,
    progress_callback=None,
) -> str:
    if number_positions is None:
        number_positions = NUMBER_POSITIONS

    numbers = parse_number_list(number_text)
    if not numbers:
        raise ValueError("No valid numbers")

    base = get_ticket_image(template_path, ticket_bbox)
    img_w, img_h = base.size

    # Precompute colors and fonts once
    colors = []
    fonts = []
    for i, (nx, ny, _) in enumerate(number_positions):
        colors.append(sample_text_color(base, int(nx), int(ny)))
        size = FONT_SIZE_BAND if i == 0 else FONT_SIZE_STUB
        fonts.append(get_font(size, bold=True))

    c = canvas.Canvas(output_file, pagesize=page_size)
    page_w, page_h = page_size

    usable_w = page_w - 2 * margin_x - (cols - 1) * gap_x
    usable_h = page_h - 2 * margin_y - (rows - 1) * gap_y
    cell_w = usable_w / cols
    cell_h = usable_h / rows

    if rotate_ticket:
        scale = min(cell_w / img_h, cell_h / img_w)
        draw_w, draw_h = img_h * scale, img_w * scale
    else:
        scale = min(cell_w / img_w, cell_h / img_h)
        draw_w, draw_h = img_w * scale, img_h * scale

    pad_x = (cell_w - draw_w) / 2
    pad_y = (cell_h - draw_h) / 2
    per_page = cols * rows

    for idx, num in enumerate(numbers):
        pos = idx % per_page
        if pos == 0 and idx > 0:
            c.showPage()

        text = format_number(num, number_length, prefix, suffix)
        numbered = make_numbered_ticket(base, text, number_positions, colors, fonts)

        if progress_callback:
            progress_callback(idx + 1, len(numbers))

        # In-memory image (no temp file)
        buf = BytesIO()
        numbered.save(buf, format="PNG")
        buf.seek(0)
        img_reader = ImageReader(buf)

        row, col = divmod(pos, cols)
        cell_x = margin_x + col * (cell_w + gap_x)
        cell_y = page_h - margin_y - (row + 1) * cell_h - row * gap_y
        x = cell_x + pad_x
        y = cell_y + pad_y

        if rotate_ticket:
            c.saveState()
            c.translate(x + draw_w / 2, y + draw_h / 2)
            c.rotate(90)
            c.drawImage(img_reader, -draw_h / 2, -draw_w / 2,
                        width=draw_h, height=draw_w,
                        mask="auto", preserveAspectRatio=True)
            c.restoreState()
        else:
            c.drawImage(img_reader, x, y, width=draw_w, height=draw_h,
                        mask="auto", preserveAspectRatio=True)

    c.save()

    print(f"Generated {len(numbers)} tickets → {output_file}")
    return output_file


if __name__ == "__main__":
    PREVIEW = True

    if PREVIEW:
        base = get_ticket_image(TEMPLATE_PATH, TICKET_BBOX)
        sample = make_numbered_ticket(base, "00001", NUMBER_POSITIONS)
        sample.save("preview_ticket.png")
        print("Saved preview_ticket.png")
    else:
        generate_tickets(
            number_text="1, 2, 44",
            prefix="REG1-",
            number_length=5,
            output_file="test_tickets.pdf",
        )
