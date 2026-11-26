import random
from dataclasses import dataclass, field

from content import CUSTOMERS, INGREDIENTS, INITIAL_STOCK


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
            key: INITIAL_STOCK for key in INGREDIENTS
        }
    )


def new_game(relaxed: bool = True) -> GameState:
    return GameState(relaxed=relaxed)


def available_ingredients() -> list[str]:
    return list(INGREDIENTS)


def generate_order(s: GameState, rng: random.Random) -> Order:
    """Generate a varied order from the current ingredient catalogue."""
    name, color = rng.choice(CUSTOMERS)
    pool = available_ingredients()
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
    patience = 185.0 if s.relaxed else 105.0
    return Order(name, color, style, request, forbidden, desc, patience, patience)


def next_customer(s: GameState, rng: random.Random) -> None:
    s.order = generate_order(s, rng)
    s.pizza = Pizza()


def tick(s: GameState, dt: float) -> None:
    if s.order is not None:
        dt = max(0.0, min(dt, 0.15))
        s.order.remaining = max(0.0, s.order.remaining - dt)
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
