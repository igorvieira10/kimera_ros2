"""ADE20K-150 class names + a deterministic color palette.

Single source of truth shared by the SegFormer node (to color points) and by
the CSV generator (that Kimera loads). Colors are produced by the classic
PASCAL-VOC colormap, which yields visually-distinct, deterministic RGB triplets.

Convention for Kimera:
  - SegFormer outputs class indices 0..149.
  - Kimera semantic label = class_index + 1  (label 0 is reserved = "unknown").
  - Color of a class = PALETTE[label]  (i.e. colormap index = class_index + 1),
    so index 0 (black) is never used by a real class.
"""

ADE20K_NAMES = [
    "wall", "building", "sky", "floor", "tree", "ceiling", "road", "bed",
    "windowpane", "grass", "cabinet", "sidewalk", "person", "earth", "door",
    "table", "mountain", "plant", "curtain", "chair", "car", "water",
    "painting", "sofa", "shelf", "house", "sea", "mirror", "rug", "field",
    "armchair", "seat", "fence", "desk", "rock", "wardrobe", "lamp", "bathtub",
    "railing", "cushion", "base", "box", "column", "signboard",
    "chest_of_drawers", "counter", "sand", "sink", "skyscraper", "fireplace",
    "refrigerator", "grandstand", "path", "stairs", "runway", "case",
    "pool_table", "pillow", "screen_door", "stairway", "river", "bridge",
    "bookcase", "blind", "coffee_table", "toilet", "flower", "book", "hill",
    "bench", "countertop", "stove", "palm", "kitchen_island", "computer",
    "swivel_chair", "boat", "bar", "arcade_machine", "hovel", "bus", "towel",
    "light", "truck", "tower", "chandelier", "awning", "streetlight", "booth",
    "television_receiver", "airplane", "dirt_track", "apparel", "pole", "land",
    "bannister", "escalator", "ottoman", "bottle", "buffet", "poster", "stage",
    "van", "ship", "fountain", "conveyer_belt", "canopy", "washer",
    "plaything", "swimming_pool", "stool", "barrel", "basket", "waterfall",
    "tent", "bag", "minibike", "cradle", "oven", "ball", "food", "step",
    "tank", "trade_name", "microwave", "pot", "animal", "bicycle", "lake",
    "dishwasher", "screen", "blanket", "sculpture", "hood", "sconce", "vase",
    "traffic_light", "tray", "ashcan", "fan", "pier", "crt_screen", "plate",
    "monitor", "bulletin_board", "shower", "radiator", "glass", "clock",
    "flag",
]


def voc_colormap(n=256):
    """Classic PASCAL-VOC colormap: deterministic, distinct RGB per index."""
    def bitget(byteval, idx):
        return (byteval & (1 << idx)) != 0

    cmap = []
    for i in range(n):
        r = g = b = 0
        c = i
        for j in range(8):
            r |= bitget(c, 0) << (7 - j)
            g |= bitget(c, 1) << (7 - j)
            b |= bitget(c, 2) << (7 - j)
            c >>= 3
        cmap.append((r, g, b))
    return cmap


# PALETTE[label] with label = class_index + 1 (label 0 reserved for unknown).
PALETTE = voc_colormap(256)


# Hand-picked colors for the most common indoor classes, to give the map a
# clean "Kimera-style" look (teal walls, light floor, vivid objects) instead of
# the arbitrary VOC colors. Any class not listed keeps its VOC colormap color.
# Keyed by ADE20K class name (see ADE20K_NAMES).
COLOR_OVERRIDES = {
    "wall": (70, 130, 130),          # teal
    "floor": (205, 205, 200),        # light gray
    "ceiling": (175, 190, 200),      # soft blue-gray
    "windowpane": (140, 205, 225),   # light cyan
    "door": (150, 95, 45),           # brown
    "table": (210, 160, 80),         # warm tan
    "coffee_table": (210, 160, 80),
    "desk": (200, 150, 90),
    "chair": (225, 205, 60),         # yellow
    "swivel_chair": (225, 190, 70),
    "armchair": (230, 150, 60),
    "sofa": (205, 95, 150),          # pink
    "bed": (180, 120, 200),          # purple
    "cabinet": (120, 100, 170),
    "shelf": (160, 120, 80),
    "bookcase": (150, 110, 70),
    "person": (230, 40, 40),         # bright red
    "plant": (60, 180, 70),          # green
    "curtain": (180, 170, 210),
    "rug": (150, 140, 120),
    "stairs": (120, 120, 120),
    "railing": (100, 100, 110),
    "column": (140, 140, 150),
    "sink": (90, 200, 200),
    "refrigerator": (200, 200, 210),
    "toilet": (230, 230, 235),
    "lamp": (240, 220, 120),
    "light": (240, 230, 150),
    "box": (170, 140, 90),
    "monitor": (60, 70, 90),
    "computer": (70, 80, 100),
    "television_receiver": (55, 60, 75),
}


def build_label_palette():
    """Return a list where row `label` = (r, g, b) for that Kimera label.

    Row 0 (unknown) is white to match Kimera's internal unknown = white.
    Rows 1..150 map to ADE classes 0..149, using COLOR_OVERRIDES where defined
    and the VOC colormap otherwise.
    """
    palette = [(255, 255, 255)]  # label 0 = unknown = white
    for class_idx, name in enumerate(ADE20K_NAMES):
        if name in COLOR_OVERRIDES:
            palette.append(COLOR_OVERRIDES[name])
        else:
            palette.append(PALETTE[class_idx + 1])
    return palette


def write_csv(path):
    """Write Kimera's semantic label<->color CSV: name,red,green,blue,alpha,id."""
    palette = build_label_palette()
    lines = ["name,red,green,blue,alpha,id"]
    # label 0 = unknown
    r, g, b = palette[0]
    lines.append("unknown,{},{},{},255,0".format(r, g, b))
    for class_idx, name in enumerate(ADE20K_NAMES):
        label = class_idx + 1
        r, g, b = palette[label]
        lines.append("{},{},{},{},255,{}".format(name, r, g, b, label))
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return len(lines) - 1
