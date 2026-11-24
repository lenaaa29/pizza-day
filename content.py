from dataclasses import dataclass


INTRO_MESSAGES = [
    "Welcome to the cutest little pizzeria in town!",
    "Every pizza is handmade. Every choice matters.",
    "Serve happy customers, grow your shop, and earn five stars!",
]

PALETTE = {
    "background": (255, 247, 239),
    "panel": (255, 253, 247),
    "ink": (69, 56, 59),
    "muted": (141, 123, 126),
    "pink": (236, 128, 147),
    "pink_dark": (204, 89, 118),
    "border": (235, 215, 210),
    "green": (112, 163, 124),
}


@dataclass(frozen=True)
class Ingredient:
    name: str
    category: str


INGREDIENTS = {
    "mushroom": Ingredient("Mushroom", "vegetable"),
    "basil": Ingredient("Basil", "vegetable"),
    "olive": Ingredient("Olive", "vegetable"),
    "pepper": Ingredient("Bell pepper", "vegetable"),
    "pepperoni": Ingredient("Pepperoni", "meat"),
}

CUSTOMERS = [
    ("Mia", (236, 169, 168)),
    ("Luna", (160, 185, 229)),
    ("Olivia", (230, 189, 125)),
    ("Sophie", (198, 167, 212)),
    ("Noah", (151, 195, 170)),
    ("Leo", (232, 168, 115)),
    ("Zoe", (241, 177, 202)),
    ("Emma", (175, 201, 234)),
]

INITIAL_STOCK = 12
