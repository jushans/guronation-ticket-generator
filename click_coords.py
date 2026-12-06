"""
Click-to-coordinate helper.
Opens the ticket image. Click where you want a number.
Prints the pixel coordinates. Close the window when done.
"""

import matplotlib.pyplot as plt
import matplotlib.image as mpimg

TEMPLATE_PATH = "templates/ribbon-rband/emerald.png"   # or your preview image
# TICKET_BBOX = (49, 1726, 2957, 2526)       # set to None to use full image
TICKET_BBOX = None

def on_click(event):
    if event.xdata is not None and event.ydata is not None:
        x, y = int(event.xdata), int(event.ydata)
        print(f"Clicked: ({x}, {y})")
        print(f"  → ({x}, {y}, 90),")

# Load image
img = mpimg.imread(TEMPLATE_PATH)

# Crop if bbox given
if TICKET_BBOX:
    from PIL import Image
    pil = Image.open(TEMPLATE_PATH).crop(TICKET_BBOX)
    import numpy as np
    img = np.array(pil)

fig, ax = plt.subplots(figsize=(16, 5))
ax.imshow(img)
ax.set_title("Click to get coordinates — close window when done")
ax.axis("on")

fig.canvas.mpl_connect("button_press_event", on_click)
plt.tight_layout()
plt.show()

print("\nDone. Copy the coordinates into NUMBER_POSITIONS.")