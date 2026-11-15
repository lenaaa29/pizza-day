
from dataclasses import dataclass, field


@dataclass
class Pizza:
    sauce: float = 0.0
    cheese: float = 0.0
    toppings: list[tuple[str, float, float]] = field(default_factory=list)
    status: str = "making"
    bake_seconds: float = 0.0


@dataclass
class GameState:
    relaxed: bool = True
    pizza: Pizza = field(default_factory=Pizza)


def new_game(relaxed: bool = True) -> GameState:
    return GameState(relaxed=relaxed)
