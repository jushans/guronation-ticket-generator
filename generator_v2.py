"""
Raffle Ticket Generator v2
--------------------------
Reads Excel (col A = name, col B = institution).
Optional QR code with transparent background.
"""

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, inch
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageDraw, ImageFont
import os
import sys
from io import BytesIO

try:
    import openpyxl
except ImportError:
    openpyxl = None

try:
    import qrcode
except ImportError:
    qrcode = None

FOLIO = (8.5 * inch, 13 * inch)

# =============================================================================
# CONSTANTS
# =============================================================================

TEMPLATE_PATH = "templates/ribbon-rband/emerald.png"
TICKET_BBOX = None

FONT_SIZE_BAND = 60
FONT_SIZE_STUB = 50
FONT_SIZE_NAME = 35

NUMBER_POSITIONS = [
    (91, 520, 90),      # TICKET NO.
    (3497, 630, 90),    # BASKET
    (3748, 630, 90),    # FOOD
    (3995, 630, 90),    # RAFFLE
]
NAME_POS = (4130, 980, 90)
INST_POS = (4206, 785, 90)

# QR
QR_POS = (2920, 1130)
QR_SIZE = 280
QR_ROTATE = False
QR_LOGO = "public/qrcenter.png"

PAGE_SIZE = A4
COLS = 3
ROWS = 2
MARGIN_X = 10 * mm
MARGIN_Y = 10 * mm
GAP_X = 4 * mm
GAP_Y = 4 * mm
ROTATE_TICKET = True

OUTPUT_FILE = "raffle_tickets.pdf"

# =============================================================================
# HELPERS
# =============================================================================

def resource_path(relative: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)


def get_font(size: int):
    candidates = [
        resource_path("fonts/Cinzel-Bold.ttf"),
        "fonts/Cinzel-Bold.ttf",
        "Cinzel-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def get_ticket_image(path: str, bbox=None) -> Image.Image:
    img = Image.open(path).convert("RGBA")
    if bbox:
        return img.crop(bbox)
    return img


def sample_text_color(img: Image.Image, x: int, y: int, search_down: int = 250) -> tuple:
    """
    Search downward from the point for the nearby text color.
    Handles both light and dark backgrounds.
    """
    w, h = img.size

    def lum(r, g, b):
        return 0.299 * r + 0.587 * g + 0.114 * b

    # Sample background near the point
    bg = []
    for dy in range(-12, 13, 4):
        for dx in range(-12, 13, 4):
            px, py = x + dx, y + dy
            if 0 <= px < w and 0 <= py < h:
                r, g, b, a = img.getpixel((px, py))
                if a > 180:
                    bg.append(lum(r, g, b))
    bg_lum = sum(bg) / len(bg) if bg else 128
    is_light = bg_lum > 120

    # Collect contrasting pixels, searching mostly down
    dark = []
    light = []
    for dy in range(-20, search_down, 2):
        for dx in range(-40, 41, 2):
            px, py = x + dx, y + dy
            if not (0 <= px < w and 0 <= py < h):
                continue
            r, g, b, a = img.getpixel((px, py))
            if a < 180:
                continue
            l = lum(r, g, b)
            if l < 110:
                dark.append((r, g, b, l))
            elif l > 150:
                light.append((r, g, b, l))

    if is_light:
        pool = dark or light
    else:
        pool = light or dark

    if not pool:
        return (122, 15, 30) if is_light else (200, 160, 100)

    if is_light:
        pool.sort(key=lambda p: p[3])
    else:
        pool.sort(key=lambda p: -p[3])
    top = pool[:max(1, len(pool) // 4)]

    n = len(top)
    return (
        sum(p[0] for p in top) // n,
        sum(p[1] for p in top) // n,
        sum(p[2] for p in top) // n,
    )


def draw_rotated_text(img: Image.Image, text: str, x: int, y: int, font, color):
    if not text:
        return
    w, h = img.size
    tmp = Image.new("RGBA", (1, 1))
    d = ImageDraw.Draw(tmp)
    bbox = d.textbbox((0, 0), text, font=font)
    pad = 16
    tw = bbox[2] - bbox[0] + pad * 2
    th = bbox[3] - bbox[1] + pad * 2

    layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((pad, pad), text, font=font, fill=color + (255,))
    layer = layer.rotate(90, expand=True, resample=Image.BICUBIC)

    px = max(0, min(x - layer.width // 2, w - layer.width))
    py = max(0, min(y - layer.height, h - layer.height))
    img.paste(layer, (px, py), layer)


def make_qr(data: str, box_size: int = 8, logo_path: str = None) -> Image.Image:
    if not qrcode or not data:
        return None
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=box_size,
        border=1,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")

    pixels = img.load()
    w, h = img.size
    for yy in range(h):
        for xx in range(w):
            r, g, b, a = pixels[xx, yy]
            if r > 240 and g > 240 and b > 240:
                pixels[xx, yy] = (255, 255, 255, 0)

    if logo_path and os.path.exists(logo_path):
        logo = Image.open(logo_path).convert("RGBA")
        size = int(w * 0.4)
        logo = logo.resize((size, size), Image.LANCZOS)
        pos = ((w - size) // 2, (h - size) // 2)
        img.paste(logo, pos, logo)

    return img


def read_excel(path: str) -> list[dict]:
    if not openpyxl:
        raise ImportError("openpyxl not installed")
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb.active
    rows = []
    for i, row in enumerate(ws.iter_rows(min_row=1, max_col=3, values_only=True)):
        name = str(row[0]).strip() if row[0] else ""
        inst = str(row[1]).strip() if row[1] else ""
        ticket_no = str(row[2]).strip() if len(row) > 2 and row[2] else ""
        if not name and not inst and not ticket_no:
            continue
        if i == 0 and name.lower() in ("name", "nama"):
            continue
        rows.append({
            "name": name.upper(),
            "institution": inst.upper(),
            "ticket_no": ticket_no,
        })
    return rows


def make_ticket(base: Image.Image, number: str, name: str, institution: str,
                qr_data: str = None, qr_size: int = QR_SIZE,
                colors: dict = None, fonts: dict = None) -> Image.Image:
    img = base.copy()
    w, h = img.size

    if colors is None:
        colors = {}
    if fonts is None:
        fonts = {}

    for i, (nx, ny, _) in enumerate(NUMBER_POSITIONS):
        if i == 0:
            font = fonts.get("band", get_font(FONT_SIZE_BAND))
            color = colors.get("band", (122, 15, 30))
        else:
            font = fonts.get("num", get_font(FONT_SIZE_STUB))
            stubs = colors.get("stubs", [])
            color = stubs[i - 1] if i - 1 < len(stubs) else (122, 15, 30)
        draw_rotated_text(img, number, nx, ny, font, color)

    if name:
        font = fonts.get("name", get_font(FONT_SIZE_NAME))
        color = colors.get("name", sample_text_color(img, NAME_POS[0], NAME_POS[1]))
        draw_rotated_text(img, name, NAME_POS[0], NAME_POS[1], font, color)

    if institution:
        font = fonts.get("inst", get_font(FONT_SIZE_NAME))
        color = colors.get("inst", sample_text_color(img, INST_POS[0], INST_POS[1]))
        draw_rotated_text(img, institution, INST_POS[0], INST_POS[1], font, color)

    if qr_data:
        qr_img = make_qr(qr_data, logo_path=QR_LOGO)
        if qr_img:
            qr_img = qr_img.resize((qr_size, qr_size), Image.LANCZOS)
            if QR_ROTATE:
                qr_img = qr_img.rotate(90, expand=True, resample=Image.BICUBIC)
            qx, qy = QR_POS
            qx = max(0, min(qx, w - qr_img.width))
            qy = max(0, min(qy - qr_img.height, h - qr_img.height))
            img.paste(qr_img, (qx, qy), qr_img)

    return img


def generate_from_excel(
    excel_path: str,
    template_path: str = TEMPLATE_PATH,
    qr_link: str = "",
    include_qr: bool = False,
    page_size=PAGE_SIZE,
    cols: int = COLS,
    rows: int = ROWS,
    margin_x: float = MARGIN_X,
    margin_y: float = MARGIN_Y,
    gap_x: float = GAP_X,
    gap_y: float = GAP_Y,
    output_file: str = OUTPUT_FILE,
    progress_callback=None,
    number_length: int = 5,
) -> str:
    people = read_excel(excel_path)
    if not people:
        raise ValueError("No data in Excel")

    base = get_ticket_image(template_path, TICKET_BBOX)
    img_w, img_h = base.size

    fonts = {
        "band": get_font(FONT_SIZE_BAND),
        "num": get_font(FONT_SIZE_STUB),
        "name": get_font(FONT_SIZE_NAME),
        "inst": get_font(FONT_SIZE_NAME),
    }
    colors = {
        "band": sample_text_color(base, NUMBER_POSITIONS[0][0], NUMBER_POSITIONS[0][1]),
        "stubs": [sample_text_color(base, p[0], p[1]) for p in NUMBER_POSITIONS[1:]],
        "name": sample_text_color(base, NAME_POS[0], NAME_POS[1]),
        "inst": sample_text_color(base, INST_POS[0], INST_POS[1]),
    }

    c = canvas.Canvas(output_file, pagesize=page_size)
    page_w, page_h = page_size

    usable_w = page_w - 2 * margin_x - (cols - 1) * gap_x
    usable_h = page_h - 2 * margin_y - (rows - 1) * gap_y
    cell_w = usable_w / cols
    cell_h = usable_h / rows

    if ROTATE_TICKET:
        scale = min(cell_w / img_h, cell_h / img_w)
        draw_w, draw_h = img_h * scale, img_w * scale
    else:
        scale = min(cell_w / img_w, cell_h / img_h)
        draw_w, draw_h = img_w * scale, img_h * scale
    pad_x = (cell_w - draw_w) / 2
    pad_y = (cell_h - draw_h) / 2
    per_page = cols * rows

    for idx, person in enumerate(people):
        pos = idx % per_page
        if pos == 0 and idx > 0:
            c.showPage()

        raw = person["ticket_no"] if person["ticket_no"] else str(idx + 1)
        try:
            num = f"{int(raw):0{number_length}d}"
        except ValueError:
            num = raw.zfill(number_length)
        qr_data = ""
        if include_qr and qr_link:
            qr_data = qr_link
        ticket = make_ticket(
            base, num, person["name"], person["institution"],
            qr_data=qr_data, colors=colors, fonts=fonts,
        )

        if progress_callback:
            progress_callback(idx + 1, len(people))

        buf = BytesIO()
        ticket.save(buf, format="PNG")
        buf.seek(0)
        reader = ImageReader(buf)

        row, col = divmod(pos, cols)
        cell_x = margin_x + col * (cell_w + gap_x)
        cell_y = page_h - margin_y - (row + 1) * cell_h - row * gap_y
        x = cell_x + pad_x
        y = cell_y + pad_y

        if ROTATE_TICKET:
            c.saveState()
            c.translate(x + draw_w / 2, y + draw_h / 2)
            c.rotate(90)
            c.drawImage(reader, -draw_h / 2, -draw_w / 2,
                        width=draw_h, height=draw_w,
                        mask="auto", preserveAspectRatio=True)
            c.restoreState()
        else:
            c.drawImage(reader, x, y, width=draw_w, height=draw_h,
                        mask="auto", preserveAspectRatio=True)

    c.save()
    print(f"Generated {len(people)} tickets → {output_file}")
    return output_file