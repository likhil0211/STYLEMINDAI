"""Fashion vocabulary shared by catalogue search, image analysis and the assistant."""

# slug, label, group, synonyms (text search / assistant parsing), CLIP prompt noun phrase
CATEGORIES = [
    ("dress", "Dress", "full", ["dress", "dresses", "gown", "frock", "maxi", "midi"], "a dress"),
    ("saree", "Saree", "full", ["saree", "sari", "sarees"], "a saree"),
    ("lehenga", "Lehenga", "full", ["lehenga", "lehengas", "ghagra", "choli"], "a lehenga"),
    ("kurta-set", "Kurta set", "full", ["kurta set", "salwar", "salwar suit", "suit set", "anarkali", "sharara"], "a salwar kurta set"),
    ("jumpsuit", "Jumpsuit", "full", ["jumpsuit", "playsuit", "romper"], "a jumpsuit"),
    ("co-ord-set", "Co-ord set", "full", ["co-ord", "coord", "co ord", "two piece"], "a matching co-ord set"),
    ("top", "Top", "top", ["top", "tops", "blouse", "crop top", "tunic"], "a top"),
    ("shirt", "Shirt", "top", ["shirt", "shirts", "button down"], "a button-up shirt"),
    ("t-shirt", "T-shirt", "top", ["t-shirt", "tshirt", "tee", "t shirt"], "a t-shirt"),
    ("kurta", "Kurta", "top", ["kurta", "kurti", "kurtas", "kurtis"], "a kurta"),
    ("sweater", "Sweater & hoodie", "top", ["sweater", "hoodie", "sweatshirt", "pullover", "cardigan"], "a sweater or hoodie"),
    ("jeans", "Jeans", "bottom", ["jeans", "denim"], "jeans"),
    ("trousers", "Trousers", "bottom", ["trousers", "pants", "chinos", "cargo", "palazzo", "leggings"], "trousers"),
    ("skirt", "Skirt", "bottom", ["skirt", "skirts"], "a skirt"),
    ("shorts", "Shorts", "bottom", ["shorts"], "shorts"),
    ("jacket", "Jacket", "outer", ["jacket", "jackets", "bomber", "windcheater"], "a jacket"),
    ("blazer", "Blazer", "outer", ["blazer", "blazers", "coat", "overcoat"], "a blazer"),
    ("sneakers", "Sneakers", "footwear", ["sneakers", "sneaker", "trainers", "shoes"], "sneakers"),
    ("heels", "Heels", "footwear", ["heels", "pumps", "stilettos", "wedges"], "high heels"),
    ("flats", "Flats", "footwear", ["flats", "ballerinas", "loafers", "mojari", "jutti", "juttis"], "flat shoes"),
    ("sandals", "Sandals", "footwear", ["sandals", "slides", "kolhapuri", "chappals"], "sandals"),
    ("boots", "Boots", "footwear", ["boots", "boot"], "boots"),
    ("handbag", "Handbag", "accessory", ["bag", "bags", "handbag", "clutch", "tote", "sling", "purse"], "a handbag"),
    ("jewellery", "Jewellery", "accessory", ["jewellery", "jewelry", "earrings", "necklace", "bracelet", "bangles"], "jewellery"),
    ("sunglasses", "Sunglasses", "accessory", ["sunglasses", "shades"], "sunglasses"),
    ("watch", "Watch", "accessory", ["watch", "watches"], "a wrist watch"),
    ("dupatta", "Dupatta & scarf", "accessory", ["dupatta", "scarf", "stole", "shawl"], "a dupatta or scarf"),
]
CATEGORY_BY_SLUG = {c[0]: {"slug": c[0], "label": c[1], "group": c[2], "synonyms": c[3], "prompt": c[4]} for c in CATEGORIES}
GROUP_LABELS = {"full": "Dresses & ethnic wear", "top": "Tops", "bottom": "Bottoms", "outer": "Layers", "footwear": "Footwear", "accessory": "Accessories"}

# Named colours (RGB). Image colours are mapped to the nearest of these in CIE Lab space.
COLOURS = {
    "black": (25, 25, 28), "white": (245, 245, 245), "grey": (135, 135, 140), "beige": (222, 205, 175),
    "brown": (110, 72, 45), "maroon": (110, 25, 40), "red": (200, 30, 40), "pink": (235, 140, 170),
    "orange": (235, 125, 35), "yellow": (240, 205, 50), "green": (45, 140, 70), "olive": (110, 115, 50),
    "teal": (25, 125, 130), "blue": (50, 100, 200), "navy": (25, 35, 90), "purple": (115, 55, 150),
}
COLOUR_ALIASES = {"cream": "beige", "ivory": "beige", "off-white": "white", "offwhite": "white", "gray": "grey", "charcoal": "grey",
                  "khaki": "beige", "tan": "beige", "nude": "beige", "burgundy": "maroon", "wine": "maroon", "mustard": "yellow",
                  "lavender": "purple", "violet": "purple", "mint": "green", "sky blue": "blue", "light blue": "blue", "rust": "orange"}
NEUTRAL_COLOURS = {"black", "white", "grey", "beige", "navy", "brown"}

PATTERNS = ["solid", "striped", "checked", "floral", "polka dot", "printed", "embroidered", "animal print"]
STYLES = ["casual", "formal", "ethnic", "party", "streetwear", "sporty", "minimalist", "bohemian"]
OCCASIONS = ["casual", "college", "office", "party", "wedding", "festive", "date", "travel", "formal"]
FABRICS = ["cotton", "denim", "silk", "linen", "knit", "leather", "chiffon", "velvet"]
SILHOUETTES = ["fitted", "relaxed", "a-line", "flared", "straight", "oversized", "bodycon"]

OCCASION_SYNONYMS = {"wedding": ["wedding", "sangeet", "reception", "mehendi", "shaadi", "engagement"], "festive": ["festive", "diwali", "puja", "eid", "festival", "navratri"],
                     "college": ["college", "campus", "university"], "office": ["office", "work", "workwear", "interview", "professional"],
                     "party": ["party", "club", "night out", "cocktail"], "date": ["date", "dinner"], "travel": ["travel", "vacation", "holiday", "trip"],
                     "formal": ["formal", "business"], "casual": ["casual", "everyday", "daily"]}

# Which garment groups complement which (used by Complete the Look)
COMPLEMENTS = {"full": ["footwear", "accessory", "outer"], "top": ["bottom", "footwear", "accessory"], "bottom": ["top", "footwear", "outer"],
               "outer": ["top", "bottom", "footwear"], "footwear": ["full", "top", "bottom"], "accessory": ["full", "top", "bottom"]}
