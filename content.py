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
    unlock_day: int = 1


INGREDIENTS = {
    "mushroom": Ingredient("Mushroom", "vegetable"),
    "basil": Ingredient("Basil", "vegetable"),
    "olive": Ingredient("Olive", "vegetable"),
    "pepper": Ingredient("Bell pepper", "vegetable"),
    "pepperoni": Ingredient("Pepperoni", "meat"),
    "corn": Ingredient("Corn", "vegetable", 3),
    "pineapple": Ingredient("Pineapple", "fruit", 4),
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
RESTOCK_AMOUNT = 5

RESTOCK_PRICES = {
    "mushroom": 8,
    "basil": 7,
    "olive": 8,
    "pepper": 9,
    "pepperoni": 12,
    "corn": 9,
    "pineapple": 11,
}


@dataclass(frozen=True)
class Upgrade:
    name: str
    price: int
    description: str


UPGRADES = {
    "friendly_service": Upgrade(
        "Friendly Service", 45, "+25 seconds of customer patience"
    ),
    "premium_ingredients": Upgrade(
        "Premium Ingredients", 60, "+$3 earned per order"
    ),
}


DAY_GOALS = {
    1: 4,
    2: 4,
    3: 5,
    4: 5,
    5: 6,
}

DAY_EVENTS = {
    1: "Grand Opening",
    2: "Lunch Rush",
    3: "Market Day",
    4: "Busy Evening",
    5: "Final Festival",
}

PATIENCE_MODIFIERS = {
    1: 0,
    2: -15,
    3: 0,
    4: -20,
    5: -10,
}

EARNING_BONUSES = {
    1: 0,
    2: 0,
    3: 2,
    4: 0,
    5: 4,
}
