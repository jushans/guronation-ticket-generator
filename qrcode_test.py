import qrcode
from PIL import Image

def make_qr(data: str, logo_path=None, logo_ratio=0.22, box_size=20):
    """
    Black QR code with transparent background.
    box_size: higher = bigger image (10=small, 20=medium, 30=large)
    """
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=box_size,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")

    # Make white background transparent
    datas = img.getdata()
    new_data = []
    for item in datas:
        if item[0] > 240 and item[1] > 240 and item[2] > 240:
            new_data.append((255, 255, 255, 0))
        else:
            new_data.append(item)
    img.putdata(new_data)

    # Optional center logo
    if logo_path:
        logo = Image.open(logo_path).convert("RGBA")
        size = int(img.width * logo_ratio)
        logo = logo.resize((size, size), Image.LANCZOS)
        pos = ((img.width - size) // 2, (img.height - size) // 2)
        img.paste(logo, pos, logo)

    return img


# Test
if __name__ == "__main__":
    qr_img = make_qr(
        data="https://bit.ly/G2026e-invites",
        box_size=25,          # bigger
        logo_path="public/qrcenter.png",
    )
    qr_img.save("test_qr.png")
    print(f"Saved test_qr.png ({qr_img.size[0]}x{qr_img.size[1]})")