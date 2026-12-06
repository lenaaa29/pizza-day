import json
import random
from dataclasses import dataclass, field, asdict
from pathlib import Path

from content import (
    CUSTOMERS, INGREDIENTS, INITIAL_STOCK,
    RESTOCK_AMOUNT, RESTOCK_PRICES, UPGRADES,
    DAY_GOALS, PATIENCE_MODIFIERS, EARNING_BONUSES
)


@dataclass
class Pizza:
    sauce: float = 0.0
    cheese: float = 0.0
    toppings: list[tuple[str, float, float]] = field(default_factory=list)
    status: str = "making"
    bake_seconds: float = 0.0


@dataclass
class Order:
    customer: str
    color: tuple[int, int, int]
    style: str  # exact / veggie / spicy / colorful / plain / surprise
    request: tuple[str, ...]
    forbidden: str
    description: str
    patience: float
    remaining: float


@dataclass
class GameState:
    relaxed: bool = True
    pizza: Pizza = field(default_factory=Pizza)
    order: Order | None = None
    inventory: dict[str, int] = field(
        default_factory=lambda: {
            key: INITIAL_STOCK if INGREDIENTS[key].unlock_day == 1 else 0
            for key in INGREDIENTS
        }
    )
    money: int = 50
    reputation: int = 50
    last_result: dict | None = None
    day: int = 1
    served_today: int = 0
    goal_orders: int = 4
    day_results: list[dict] = field(default_factory=list)
    day_complete: bool = False
    upgrades: set[str] = field(default_factory=set)
    campaign_complete: bool = False


def new_game(relaxed: bool = True) -> GameState:
    return GameState(relaxed=relaxed)


def available_ingredients(day: int = 1) -> list[str]:
    return [
        key for key in INGREDIENTS
        if INGREDIENTS[key].unlock_day <= day
    ]


def generate_order(s: GameState, rng: random.Random) -> Order:
    """Generate a varied order from the current ingredient catalogue."""
    name, color = rng.choice(CUSTOMERS)
    pool = available_ingredients(s.day)
    veg = [k for k in pool if INGREDIENTS[k].category == "vegetable"]
    styles = ["plain"]
    if pool:
        styles += ["exact", "exact"]
    if len(pool) >= 3:
        styles.append("surprise")
    if len(veg) >= 2:
        styles += ["veggie", "colorful"]
    if "pepperoni" in pool:
        styles += ["spicy"]
    style = rng.choice(styles)
    request: tuple[str, ...] = ()
    forbidden = ""
    if style == "plain":
        desc = "A classic cheese pizza, please. No toppings!"
    elif style == "exact":
        request = tuple(rng.sample(pool, min(rng.choice([1, 2, 2]), len(pool))))
        available_bans = [k for k in pool if k not in request]
        forbidden = rng.choice(available_bans) if available_bans and rng.random() < 0.3 else ""
        desc = "Could I have " + ", ".join(INGREDIENTS[k].name.lower() for k in request) + "?"
        if forbidden:
            desc += " No " + INGREDIENTS[forbidden].name.lower() + "!"
    elif style == "veggie":
        desc = "I'd love something veggie with at least two fresh toppings!"
    elif style == "colorful":
        desc = "Make me a colorful pizza with two different veggies!"
    elif style == "spicy":
        desc = "Make it spicy, with pepperoni! Feel free to add extras."
    else:
        # Keep at least two currently available options after the forbidden choice.
        forbidden = rng.choice(pool)
        desc = "Surprise me with at least two toppings! But no " + INGREDIENTS[forbidden].name.lower() + "."
    patience = (185.0 if s.relaxed else 105.0) + (
        25.0 if "friendly_service" in s.upgrades else 0.0
    ) + PATIENCE_MODIFIERS[s.day]
    return Order(name, color, style, request, forbidden, desc, patience, patience)


def next_customer(s: GameState, rng: random.Random) -> None:
    s.order = generate_order(s, rng)
    s.pizza = Pizza()


def tick(s: GameState, dt: float) -> None:
    if s.order is not None:
        dt = max(0.0, min(dt, 0.15))
        s.order.remaining = max(0.0, s.order.remaining - dt)
        if s.pizza.status == "baking":
            s.pizza.bake_seconds = min(11.0, s.pizza.bake_seconds + dt)
            if s.pizza.bake_seconds >= 11.0:
                stop_baking(s)


def paint(s: GameState, layer: str, amount: float) -> None:
    if s.pizza.status != "making":
        return
    if layer == "sauce":
        s.pizza.sauce = min(1.0, s.pizza.sauce + max(0.0, amount))
    elif layer == "cheese":
        s.pizza.cheese = min(1.0, s.pizza.cheese + max(0.0, amount))


def place_topping(s: GameState, ingredient: str, x: float, y: float) -> bool:
    if s.pizza.status != "making" or ingredient not in INGREDIENTS:
        return False
    if x * x + y * y > 0.96 * 0.96:
        return False
    if s.inventory[ingredient] <= 0:
        return False
    s.pizza.toppings.append((ingredient, x, y))
    s.inventory[ingredient] -= 1
    return True


def undo_topping(s: GameState) -> bool:
    if s.pizza.status != "making" or not s.pizza.toppings:
        return False
    ingredient, _, _ = s.pizza.toppings.pop()
    s.inventory[ingredient] += 1
    return True


def reset_pizza(s: GameState) -> None:
    if s.pizza.status != "making":
        return
    for ingredient, _, _ in s.pizza.toppings:
        s.inventory[ingredient] += 1
    s.pizza = Pizza()


def start_baking(s: GameState) -> bool:
    if s.order is None or s.pizza.status != "making":
        return False
    if s.pizza.sauce < 0.2 or s.pizza.cheese < 0.2:
        return False
    s.pizza.status = "baking"
    s.pizza.bake_seconds = 0.0
    return True


def stop_baking(s: GameState) -> bool:
    if s.pizza.status != "baking":
        return False
    s.pizza.status = "ready"
    return True


def topping_matches(order: Order, toppings: list[str]) -> tuple[int, str]:
    distinct = set(toppings)

    if order.style == "plain":
        return (60, "Perfect classic!") if not toppings else (
            max(0, 60 - 16 * len(distinct)), "Too many toppings")

    if order.style == "exact":
        missing = set(order.request) - distinct
        extras = distinct - set(order.request)
        score = max(0, 60 - 24 * len(missing) - 9 * len(extras))
        if order.forbidden and order.forbidden in distinct:
            score = max(0, score - 20)
        return score, ("Recipe matched" if not missing and not extras
                       and order.forbidden not in distinct
                       else "Check the requested toppings")

    if order.style in ("veggie", "colorful"):
        count = sum(INGREDIENTS[k].category == "vegetable" for k in distinct)
        unwanted = any(INGREDIENTS[k].category != "vegetable" for k in distinct)
        score = 60 if count >= 2 and not unwanted else max(
            0, 25 + 12 * min(count, 2) - 30 * unwanted)
        return score, "Veggie challenge"

    if order.style == "spicy":
        return (60 if "pepperoni" in distinct else 20), "Pepperoni wanted"

    if order.style == "surprise":
        good = len(distinct) >= 2 and order.forbidden not in distinct
        score = 60 if good else max(
            0, 18 + 12 * min(len(distinct), 2)
            - 25 * (order.forbidden in distinct))
        return score, "Surprise order"

    return 0, "Unknown request"


def calculate_score(s: GameState) -> dict:
    if s.order is None:
        raise ValueError("No active order")

    toppings = [kind for kind, _, _ in s.pizza.toppings]
    recipe, note = topping_matches(s.order, toppings)
    sauce = round(10 * min(1.0, s.pizza.sauce / 0.65))
    cheese = round(10 * min(1.0, s.pizza.cheese / 0.65))
    baking = round(20 * max(0.0, 1.0 - abs(s.pizza.bake_seconds - 5.5) / 3.0))

    score = recipe + sauce + cheese + baking
    if s.order.remaining == 0:
        score = max(0, score - 15)

    tip = 4 if score >= 85 and s.order.remaining > 0 else 0
    base_price = 18 + 2 * len(set(toppings)) + max(0, (s.reputation - 50) // 15)
    earned = (round(base_price * (0.35 + 0.65 * score / 100)) + tip
              + (3 if "premium_ingredients" in s.upgrades else 0)
              + EARNING_BONUSES[s.day])
    reputation_delta = 5 if score >= 85 else (2 if score >= 65 else -5)

    return {
        "score": score,
        "topping_score": recipe,
        "sauce_score": sauce,
        "cheese_score": cheese,
        "bake_score": baking,
        "tip": tip,
        "earned": earned,
        "reputation_delta": reputation_delta,
        "note": note,
    }


def serve(s: GameState) -> bool:
    if s.order is None or s.pizza.status != "ready" or s.last_result is not None:
        return False

    result = calculate_score(s)
    result["customer"] = s.order.customer

    s.money += result["earned"] - 5
    s.reputation = max(0, min(100, s.reputation + result["reputation_delta"]))
    s.last_result = result
    s.served_today += 1
    s.day_results.append(result)
    return True


def advance_after_result(s: GameState, rng: random.Random) -> None:
    if s.last_result is None or s.day_complete:
        return

    if s.served_today >= s.goal_orders:
        s.day_complete = True
        s.order = None
    else:
        s.last_result = None
        next_customer(s, rng)


def buy_ingredient(s: GameState, ingredient: str) -> bool:
    if not s.day_complete or ingredient not in RESTOCK_PRICES:
        return False

    if ingredient not in available_ingredients(s.day):
        return False

    price = RESTOCK_PRICES[ingredient]
    if s.money < price:
        return False

    s.money -= price
    s.inventory[ingredient] += RESTOCK_AMOUNT
    return True


def buy_upgrade(s: GameState, upgrade: str) -> bool:
    if not s.day_complete or upgrade not in UPGRADES:
        return False

    if upgrade in s.upgrades:
        return False

    price = UPGRADES[upgrade].price
    if s.money < price:
        return False

    s.money -= price
    s.upgrades.add(upgrade)
    return True


def start_next_day(s: GameState, rng: random.Random) -> bool:
    if not s.day_complete or s.day >= 5 or s.campaign_complete:
        return False

    s.day += 1
    s.served_today = 0
    s.goal_orders = DAY_GOALS[s.day]
    s.day_results.clear()
    s.day_complete = False
    s.last_result = None

    for key in available_ingredients(s.day):
        if INGREDIENTS[key].unlock_day == s.day:
            s.inventory[key] += INITIAL_STOCK

    next_customer(s, rng)
    return True


def finish_campaign(s: GameState) -> bool:
    if not s.day_complete or s.day != 5:
        return False

    s.campaign_complete = True
    return True


SAVE_FILE = Path(__file__).with_name("savegame.json")


def save_game(s: GameState) -> None:
    data = asdict(s)
    data["upgrades"] = sorted(s.upgrades)

    temporary = SAVE_FILE.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temporary.replace(SAVE_FILE)


def load_game() -> GameState | None:
    if not SAVE_FILE.exists():
        return None

    try:
        data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))

        pizza = data["pizza"]
        pizza["toppings"] = [tuple(t) for t in pizza["toppings"]]
        data["pizza"] = Pizza(**pizza)

        if data["order"] is not None:
            order = data["order"]
            order["color"] = tuple(order["color"])
            order["request"] = tuple(order["request"])
            data["order"] = Order(**order)

        data["upgrades"] = set(data["upgrades"])

        return GameState(**data)

    except (OSError, ValueError, TypeError, KeyError):
        return None
    