"""Pizza Day! - a mouse-controlled 2D cooking game made with Pygame."""

import math
import random
import time
from pathlib import Path

import pygame

from content import (
    INTRO_MESSAGES, PALETTE, INGREDIENTS,
    RESTOCK_AMOUNT, RESTOCK_PRICES, UPGRADES, DAY_EVENTS
)
from engine import (
    Pizza, new_game, next_customer, tick, available_ingredients,
    paint, place_topping, undo_topping, reset_pizza, start_baking,
    stop_baking, serve, advance_after_result, buy_ingredient, buy_upgrade,
    start_next_day, finish_campaign, save_game, load_game
)


W, H = 1280, 800
WINDOW_SIZE = (1100, 688)
P = PALETTE
INK, MUTED, BORDER = P["ink"], P["muted"], P["border"]
WHITE, BG, PANEL = (255, 255, 255), P["background"], P["panel"]
PINK, DARK_PINK = P["pink"], P["pink_dark"]
GREEN = P["green"]


class PizzaDay:
    def __init__(self):
        pygame.init()
        self.display = pygame.display.set_mode(WINDOW_SIZE)
        pygame.display.set_caption("Pizza Day! | A cozy pizza shop")
        try:
            icon_path = Path(__file__).parent / "assets" / "icon.png"
            pygame.display.set_icon(pygame.image.load(icon_path))
        except (OSError, pygame.error):
            pass

        self.canvas = pygame.Surface((W, H))
        self.clock = pygame.time.Clock()
        self.fonts = {}
        self.rng = random.Random()
        self.petals = [
            (self.rng.randrange(W), self.rng.randrange(H), self.rng.random())
            for _ in range(30)
        ]
        self.buttons = []
        self.mouse = (0, 0)
        self.in_main_menu = True
        self.help_visible = False
        self.menu_relaxed = True
        self.state = new_game()
        self.menu_pizza = Pizza(
            sauce=1.0,
            cheese=1.0,
            toppings=[
                ("basil", -0.3, -0.3),
                ("pepperoni", 0.3, 0.1),
                ("mushroom", -0.25, 0.4),
                ("olive", 0.2, -0.4),
                ("pepper", 0.1, 0.45),
                ("corn", -0.2, 0.0),
            ],
            status="ready",
            bake_seconds=5.5,
        )
        self.tool = "sauce"
        self.holding = False
        self.paint_at = 0.0
        self.shop_visible = False
        self.save_available = load_game() is not None
        self.session_started = False
        self.confirm_new = False
        self.save_elapsed = 0.0

    def font(self, size: int, bold: bool = False):
        key = (size, bold)
        if key not in self.fonts:
            for name in ("dejavusans", "arial", "sans"):
                f = pygame.font.SysFont(name, size, bold=bold)
                if f:
                    self.fonts[key] = f
                    break
        return self.fonts[key]

    def text(self, message, x, y, size=20, color=INK, bold=False, align="left"):
        rendered = self.font(size, bold).render(str(message), True, color)
        rect = rendered.get_rect()
        if align == "center":
            rect.midtop = (int(x), int(y))
        elif align == "right":
            rect.topright = (int(x), int(y))
        else:
            rect.topleft = (int(x), int(y))
        self.canvas.blit(rendered, rect)
        return rect

    def wrapped(self, message, x, y, width, size=18, color=INK, line_height=None):
        lh = line_height or size + 9
        words = str(message).split()
        line = ""
        for word in words:
            trial = (line + " " + word).strip()
            if line and self.font(size).size(trial)[0] > width:
                self.text(line, x, y, size, color)
                y += lh
                line = word
            else:
                line = trial
        if line:
            self.text(line, x, y, size, color)
            y += lh
        return y

    def panel(self, r, color=PANEL, radius=23, shadow=True, border=None):
        rect = pygame.Rect(r)
        if shadow:
            pygame.draw.rect(self.canvas, (232, 219, 214), rect.move(0, 6), border_radius=radius)
        pygame.draw.rect(self.canvas, color, rect, border_radius=radius)
        if border is not None:
            pygame.draw.rect(self.canvas, border, rect, width=2, border_radius=radius)

    def button(self, label, rect, action, color=WHITE, text_color=INK, font_size=18,
               border=BORDER, enabled=True, selected=False):
        rect = pygame.Rect(rect)
        hovered = rect.collidepoint(self.mouse)
        paint_color = color
        if selected:
            paint_color = (255, 223, 225)
            border = PINK
        elif hovered and enabled:
            paint_color = (255, 239, 231) if color == WHITE else tuple(max(0, z-9) for z in color)
        if not enabled:
            paint_color = (239, 231, 226)
            text_color = (174, 155, 154)
        pygame.draw.rect(self.canvas, paint_color, rect, border_radius=min(17, rect.h // 3))
        if border:
            pygame.draw.rect(self.canvas, border, rect, 2, border_radius=min(17, rect.h // 3))
        self.text(label, rect.centerx, rect.centery - font_size // 2 - 2,
                  font_size, text_color, bold=True, align="center")
        if enabled:
            self.buttons.append((rect, action))

    def background(self):
        self.canvas.fill(BG)
        pygame.draw.circle(self.canvas, (255, 238, 224), (1135, 50), 235)
        pygame.draw.circle(self.canvas, (255, 229, 229), (25, 725), 220)
        for x in range(20, W, 46):
            for y in range(18, H, 46):
                pygame.draw.circle(self.canvas, (245, 224, 216), (x, y), 2)
        # Animated drifting petals give the static UI a little life.
        t = time.monotonic()
        for x, y, speed in self.petals:
            px = int((x + math.sin(t * (0.3 + speed) + y) * 9) % W)
            py = int((y + t * (4 + speed * 8)) % H)
            pygame.draw.ellipse(self.canvas, (248, 217, 218), (px, py, 8, 5))

    def pizza(self, cx, cy, radius, pizza=None, decor=False):
        p = pizza or self.state.pizza
        radius = int(radius)
        pygame.draw.ellipse(self.canvas, (228, 203, 179), (cx-radius-21, cy+radius-5, 2*radius+42, 32))
        pygame.draw.circle(self.canvas, (242, 221, 194), (cx, cy), radius + 17)
        pygame.draw.circle(self.canvas, (210, 147, 85), (cx, cy), radius + 8)
        pygame.draw.circle(self.canvas, (247, 196, 118), (cx, cy), radius + 2)
        pygame.draw.circle(self.canvas, (255, 223, 154), (cx, cy), radius - 12)
        # Dough freckles are deterministic across frames.
        rnd = random.Random(329)
        for _ in range(45):
            a, d = rnd.random() * math.tau, rnd.random() * (radius - 10)
            px = cx + int(d * math.cos(a)); py = cy + int(d * math.sin(a))
            pygame.draw.circle(self.canvas, (232, 180, 109), (px, py), max(1, radius//70))
        if p.sauce > 0:
            sauce = pygame.Surface((radius*2+4, radius*2+4), pygame.SRCALPHA)
            pygame.draw.circle(sauce, (209, 88, 75, int(225 * p.sauce)),
                               (radius+2, radius+2), radius-18)
            self.canvas.blit(sauce, (cx-radius-2, cy-radius-2))
            for _ in range(int(14*p.sauce)):
                a, d = rnd.random()*math.tau, rnd.random()*(radius-25)
                pygame.draw.circle(self.canvas, (224, 106, 82),
                                   (cx + int(math.cos(a)*d), cy + int(math.sin(a)*d)), radius//14)
        if p.cheese > 0:
            opacity = int(70 + 160 * p.cheese)
            overlay = pygame.Surface((radius*2+4, radius*2+4), pygame.SRCALPHA)
            pygame.draw.circle(overlay, (255, 230, 143, opacity), (radius+2, radius+2), radius-24)
            self.canvas.blit(overlay, (cx-radius-2, cy-radius-2))
            rnd2 = random.Random(883)
            for _ in range(int(13 + 40*p.cheese)):
                a, d = rnd2.random()*math.tau, rnd2.random()*(radius-32)
                xx = cx + int(math.cos(a)*d); yy = cy + int(math.sin(a)*d)
                pygame.draw.ellipse(self.canvas, (255, 248, 196), (xx-6, yy-2, 12, 5))
        for kind, x, y in p.toppings:
            self.ingredient_icon(kind, cx + int(x*radius), cy + int(y*radius), max(9, radius//10))
        if p.status in ("ready", "baking"):
            overlay = pygame.Surface((radius*2+40, radius*2+40), pygame.SRCALPHA)
            tint = min(75, int(10 + p.bake_seconds*6))
            pygame.draw.circle(overlay, (150, 77, 26, tint), (radius+20, radius+20), radius-14)
            self.canvas.blit(overlay, (cx-radius-20, cy-radius-20))
        if not decor:
            pygame.draw.circle(self.canvas, (255, 255, 255), (cx, cy), radius+17, 3)

    def ingredient_icon(self, name, x, y, r=12):
        x, y, r = int(x), int(y), max(5, int(r))
        if name == "pepperoni":
            pygame.draw.circle(self.canvas, (177, 64, 61), (x, y), r)
            pygame.draw.circle(self.canvas, (228, 109, 92), (x-2, y-2), max(3, r-5))
            pygame.draw.circle(self.canvas, (243, 178, 155), (x+4, y-2), 2)
            pygame.draw.circle(self.canvas, (155, 55, 51), (x-3, y+4), 2)
        elif name == "olive":
            pygame.draw.circle(self.canvas, (58, 69, 53), (x,y),r)
            pygame.draw.circle(self.canvas, (232, 179, 90), (x,y),max(2, r//2))
        elif name == "mushroom":
            pygame.draw.rect(self.canvas, (215, 177, 139), (x-r//4,y,r//2,r), border_radius=3)
            pygame.draw.ellipse(self.canvas, (161, 116, 87), (x-r, y-r//2, r*2, r))
            pygame.draw.ellipse(self.canvas, (196, 151, 118), (x-r+2, y-r//2+2, 2*r-4, max(3,r//2)))
        elif name == "basil":
            pygame.draw.ellipse(self.canvas, (66, 145, 75), (x-r, y-r//2, 2*r, r))
            pygame.draw.line(self.canvas, (185, 218, 150), (x-r+3,y+2), (x+r-3,y-2), 2)
        elif name == "pepper":
            pygame.draw.arc(self.canvas, (222, 68, 58), (x-r,y-r,r*2,r*2), 0.2, 5.7, 5)
            pygame.draw.circle(self.canvas, (244, 118, 86), (x-r//2,y+r//2), 3)
        elif name == "corn":
            pygame.draw.ellipse(self.canvas, (255, 221, 92), (x-r//2,y-r,r,2*r))
            pygame.draw.line(self.canvas, (212, 165, 58), (x,y-r+3), (x,y+r-3), 2)
        elif name == "pineapple":
            pygame.draw.polygon(self.canvas, (255, 207, 74),
                                [(x, y-r), (x+r, y), (x, y+r), (x-r,y)])
            pygame.draw.line(self.canvas, (230, 155, 61), (x-r//2,y-r//2), (x+r//2,y+r//2), 2)

    def customer(self, cx, cy, scale=1):
        o = self.state.order
        if o is None:
            return
        color = tuple(o.color)
        r = int(45*scale)
        pygame.draw.circle(self.canvas, (255, 230, 216), (cx, cy-r//2), r+9)
        pygame.draw.ellipse(self.canvas, color, (cx-r-23, cy+25*scale, (r+23)*2, 80*scale))
        pygame.draw.ellipse(self.canvas, (113, 80, 67), (cx-r, cy-r-31*scale, r*2, 65*scale))
        pygame.draw.circle(self.canvas, (251, 218, 189), (cx, cy-r//2), r)
        pygame.draw.ellipse(self.canvas, (117, 80, 70), (cx-r, cy-r-17*scale, r*2, 27*scale))
        for dx in (-14, 14):
            pygame.draw.circle(self.canvas, INK, (cx+int(dx*scale), cy-int(16*scale)), max(2, int(3*scale)))
            pygame.draw.circle(self.canvas, (240, 155, 148), (cx+int(dx*scale*1.8), cy), max(3,int(8*scale)))
        pygame.draw.arc(self.canvas, (155, 91, 91),
                        (cx-int(10*scale),cy-int(4*scale),int(20*scale),int(18*scale)),
                        0.1, math.pi-0.1, 2)

    def menu(self):
        self.text("THE COZIEST PIZZA SHOP", 95, 164, 19, DARK_PINK, True)
        self.text("Make pizza.", 91, 205, 65, INK, True)
        self.text("Make smiles.", 91, 277, 65, DARK_PINK, True)
        y = 373
        for msg in INTRO_MESSAGES:
            self.text(msg, 96, y, 18, MUTED)
            y += 31
        self.panel((770, 141, 425, 490), (255, 235, 226), 49)
        self.pizza(980, 367, 148, pizza=self.menu_pizza, decor=True)
        self.text("100% handmade pizza magic", 979, 553, 19, DARK_PINK, True, "center")
        self.button("NEW GAME", (96, 506, 255, 58), "new", PINK, WHITE, 21, border=None)
        self.button("CONTINUE", (365, 506, 255, 58), "continue", WHITE, INK, 21, enabled=self.save_available)
        self.text("DIFFICULTY", 96, 601, 14, MUTED, True)
        self.button("RELAXED", (96, 627, 130, 43), "relaxed", selected=self.menu_relaxed, font_size=15)
        self.button("BUSY SHOP", (237, 627, 130, 43), "challenge", selected=not self.menu_relaxed, font_size=15)
        self.button("HOW TO PLAY", (96, 694, 174, 44), "help", WHITE, font_size=12)
        self.button("EXIT", (280, 694, 87, 44), "exit", WHITE, font_size=12)
        self.text("Pygame  |  mouse controls  |  5-day challenge", 773, 679, 15, MUTED)

    def confirm_panel(self):
        layer = pygame.Surface((W, H), pygame.SRCALPHA)
        layer.fill((65, 48, 50, 145))
        self.canvas.blit(layer, (0, 0))

        self.panel((345, 245, 590, 290), WHITE, 25)
        self.text("START A NEW GAME?", 640, 285, 27,
                  DARK_PINK, True, "center")
        self.text("Your current saved campaign will be replaced.",
                  640, 354, 17, MUTED, align="center")

        self.button("CANCEL", (390, 438, 245, 55),
                    "cancel_new", WHITE, INK, 18)
        self.button("NEW GAME", (645, 438, 245, 55),
                    "confirm_new", PINK, WHITE, 18, border=None)

    def header(self):
        self.panel((21, 17, 1238, 77), WHITE, 24, shadow=False)
        self.text("pizza day!", 50, 33, 32, DARK_PINK, bold=True)
        self.text("freshly made with love", 253, 47, 15, MUTED)
        if not self.in_main_menu:
            self.text(f"DAY {self.state.day}", 580, 45, 17, DARK_PINK, True)
            self.text(f"MONEY  ${self.state.money}", 700, 45, 17, INK, True)
            self.text(f"REP  {self.state.reputation}/100", 860, 45, 17, INK, True)
            self.button("MENU", (1033, 32, 97, 45), "menu", font_size=14)
            self.button("? HELP", (1140, 32, 100, 45), "help", font_size=14)

    def kitchen(self):
        self.panel((22, 112, 290, 511))
        self.panel((327, 112, 590, 511))
        self.panel((933, 112, 325, 511))
        self.text("TODAY'S CUSTOMER", 45, 140, 18, DARK_PINK, True)
        self.text("THE KITCHEN", 354, 140, 18, DARK_PINK, True)
        self.text(DAY_EVENTS[self.state.day], 354, 170, 15, MUTED)
        self.text(f"ORDER {self.state.served_today + 1}/{self.state.goal_orders}",
                  887, 142, 15, MUTED, True, "right")
        self.text("INGREDIENTS", 958, 140, 18, DARK_PINK, True)
        self.panel((352, 211, 541, 377), (255, 232, 207), 29, False)
        for yy in range(239, 576, 38):
            pygame.draw.line(self.canvas, (247, 220, 193),
                             (367, yy), (879, yy), 2)
        self.pizza(622, 390, 165)
        order = self.state.order
        if order is not None:
            self.panel((48, 177, 238, 162), (255, 234, 220), 25, False)
            self.customer(167, 252, 0.72)
            self.text(order.customer, 166, 347, 27, INK, True, "center")
            self.text("ORDER NOTE", 44, 396, 15, MUTED, True)
            self.wrapped('"' + order.description + '"', 44, 422, 244, 17, INK, 24)
            ratio = order.remaining / order.patience
            self.text("PATIENCE", 44, 548, 14, MUTED, True)
            self.text(f"{math.ceil(order.remaining)}s", 285, 548, 14, MUTED, align="right")
            pygame.draw.rect(self.canvas, (243, 225, 220), (43, 575, 242, 18), border_radius=9)
            color = GREEN if ratio > 0.4 else (234, 153, 103) if ratio > 0.2 else PINK
            if ratio > 0:
                pygame.draw.rect(self.canvas, color, (43, 575, int(242 * ratio), 18), border_radius=9)
        self.text("Choose an ingredient", 958, 166, 14, MUTED)
        self.text("TOPPINGS", 958, 207, 14, MUTED, True)
        for i, key in enumerate(available_ingredients(self.state.day)):
            yy = 238 + i * 38
            stock = self.state.inventory[key]
            self.button(INGREDIENTS[key].name, (951, yy, 285, 34),
                        "tool:" + key, font_size=14,
                        selected=self.tool == key,
                        enabled=stock > 0 and self.state.pizza.status == "making")
            self.ingredient_icon(key, 978, yy + 17, 11)
            self.text(f"x{stock}", 1222, yy + 8, 14,
              GREEN if stock > 0 else DARK_PINK, True, "right")

        stage = self.state.pizza.status
        if stage == "making":
            self.button("BAKE PIZZA", (951, 505, 285, 47), "bake",
                        PINK, WHITE, 17, border=None,
                        enabled=self.state.pizza.sauce >= 0.2
                        and self.state.pizza.cheese >= 0.2)
            if self.state.pizza.sauce < 0.2 or self.state.pizza.cheese < 0.2:
                self.text("Add sauce and cheese before baking.",
                          958, 563, 12, MUTED)
            else:
                self.text("Ready for the oven!", 958, 563, 14, GREEN)
        elif stage in ("baking", "ready"):
            seconds = self.state.pizza.bake_seconds
            progress = min(1.0, seconds / 11.0)

            if seconds < 4.5:
                oven_color = (234, 172, 104)
                oven_label = "UNDERBAKED"
            elif seconds <= 6.5:
                oven_color = GREEN
                oven_label = "PERFECT"
            else:
                oven_color = (202, 104, 91)
                oven_label = "OVERBAKED"

            if stage == "baking":
                self.button("STOP OVEN", (951, 489, 285, 43), "stop",
                            PINK, WHITE, 16, border=None)
            else:
                self.text("PIZZA READY", 958, 492, 19, GREEN, True)

            self.text(f"{seconds:.1f}s / 11s", 958, 545, 15, MUTED)
            self.text(oven_label, 1228, 545, 14, oven_color, True, "right")

            pygame.draw.rect(self.canvas, (239, 225, 217),
                             (951, 584, 285, 12), border_radius=6)

            if progress > 0:
                pygame.draw.rect(self.canvas, oven_color,
                                 (951, 584, int(285 * progress), 12), border_radius=6)

            ideal_x = 951 + int(285 * 5.5 / 11.0)
            pygame.draw.line(self.canvas, INK,
                             (ideal_x, 580), (ideal_x, 600), 3)
        self.panel((22, 637, 1236, 145), WHITE, 24)
        self.text("MAKE YOUR PIZZA", 46, 651, 16, DARK_PINK, True)
        self.button("SAUCE", (46, 687, 111, 56), "tool:sauce",
                    selected=self.tool == "sauce", font_size=16,
                    enabled=self.state.pizza.status == "making")
        self.button("CHEESE", (165, 687, 114, 56), "tool:cheese",
                    selected=self.tool == "cheese", font_size=16,
                    enabled=self.state.pizza.status == "making")
        self.text("SAUCE", 505, 656, 12, MUTED, True)
        self.text(f"{int(self.state.pizza.sauce * 100)}%", 505, 684, 17, INK, True)
        self.text("CHEESE", 595, 656, 12, MUTED, True)
        self.text(f"{int(self.state.pizza.cheese * 100)}%", 595, 684, 17, INK, True)
        self.text("TOPPINGS", 685, 656, 12, MUTED, True)
        self.text(str(len(self.state.pizza.toppings)), 685, 684, 17, INK, True)
        self.button("UNDO", (290, 687, 91, 56), "undo",
            enabled=bool(self.state.pizza.toppings) and self.state.pizza.status == "making",
            font_size=16)
        self.button("RESET", (392, 687, 91, 56), "reset",
            enabled=bool(
                self.state.pizza.toppings
                or self.state.pizza.sauce
                or self.state.pizza.cheese
            ) and self.state.pizza.status == "making", font_size=16)
        if stage == "ready":
            self.button("SERVE PIZZA", (1003, 682, 224, 64), "serve", GREEN, WHITE, 21, border=None)
        else:
            self.text("Bake near 5.5s for a golden pizza!", 958, 746, 13, MUTED)

    def result(self):
        r = self.state.last_result
        if r is None:
            return

        score = r["score"]
        color = GREEN if score >= 80 else (219, 154, 76) if score >= 60 else DARK_PINK

        self.panel((250, 126, 780, 587))
        self.text("PIZZA DELIVERED!", 640, 162, 23, DARK_PINK, True, "center")
        self.text(f"{score}/100", 640, 214, 70, color, True, "center")

        reaction = ("Amazing! You're a pizza artist!" if score >= 85 else
                    "Yummy! Keep practicing." if score >= 65 else
                    "Oops! This one needs some love.")

        self.text(reaction, 640, 310, 22, INK, True, "center")
        self.text(r["note"], 640, 357, 17, MUTED, align="center")

        labels = (("RECIPE", "topping_score", 60),
                  ("SAUCE", "sauce_score", 10),
                  ("CHEESE", "cheese_score", 10),
                  ("BAKING", "bake_score", 20))

        for i, (label, key, maximum) in enumerate(labels):
            x = 325 + i * 160
            self.text(label, x, 418, 14, MUTED, True)
            pygame.draw.rect(self.canvas, (245, 227, 219),
                             (x, 451, 130, 14), border_radius=7)
            pygame.draw.rect(self.canvas, GREEN,
                             (x, 451, round(130 * r[key] / maximum), 14),
                             border_radius=7)
            self.text(f"{r[key]}/{maximum}", x, 476, 16, INK, True)

        self.text(f"EARNED  +${r['earned']}", 350, 522, 16, GREEN, True)
        self.text("PREPARATION COST  -$5", 350, 551, 16, DARK_PINK, True)
        self.text(f"NET PROFIT  +${r['earned'] - 5}", 350, 580, 16, INK, True)
        self.text(f"REPUTATION  {r['reputation_delta']:+}", 735, 551, 16, DARK_PINK, True)

        label = ("FINISH DAY" if self.state.served_today >= self.state.goal_orders
                 else "NEXT CUSTOMER")
        self.button(label, (452, 634, 376, 53), "next_customer",
                    PINK, WHITE, 19, border=None)

    def day_summary(self):
        results = self.state.day_results
        average = round(sum(r["score"] for r in results) / len(results)) if results else 0
        revenue = sum(r["earned"] for r in results)

        self.panel((250, 126, 780, 587))
        self.text("DAY COMPLETE!", 640, 169, 32, DARK_PINK, True, "center")
        self.text(f"Day {self.state.day} is finished!",
                  640, 232, 21, MUTED, align="center")
        self.text(DAY_EVENTS[self.state.day],
                  640, 268, 17, DARK_PINK, align="center")

        cards = (
            ("PIZZAS SERVED", len(results)),
            ("AVERAGE SCORE", f"{average}/100"),
            ("REVENUE", f"${revenue}"),
        )

        for i, (label, value) in enumerate(cards):
            x = 290 + i * 238
            self.panel((x, 333, 220, 127), (255, 243, 231), 19, False)
            self.text(label, x + 110, 352, 13, MUTED, True, "center")
            self.text(str(value), x + 110, 397, 29, INK, True, "center")

        self.text(f"Current reputation: {self.state.reputation}/100",
                  640, 513, 20, INK, True, "center")
        self.text("Restock ingredients and improve your shop.",
                  640, 578, 16, MUTED, align="center")

        self.button("BACK TO MENU", (380, 634, 220, 53), "menu",
                    WHITE, INK, 19, border=None)

        if self.state.day == 5:
            self.button("FINISH CAMPAIGN", (680, 634, 220, 53),
                        "finish_campaign", PINK, WHITE, 16, border=None)
        else:
            self.button("OPEN SHOP", (680, 634, 220, 53), "shop",
                    PINK, WHITE, 19, border=None)

    def shop(self):
        self.panel((22, 112, 1236, 670))
        self.text("THE LITTLE SHOP", 58, 143, 30, DARK_PINK, True)
        self.text("Restock your pantry and make your pizzeria even better!",
                  58, 191, 17, MUTED)

        self.panel((48, 236, 580, 397), (255, 246, 238), 22, False)
        self.panel((652, 236, 580, 397), (255, 246, 238), 22, False)

        self.text("INGREDIENT RESTOCK", 75, 249, 17, DARK_PINK, True)

        for i, key in enumerate(available_ingredients(self.state.day)):
            y = 287 + i * 46
            price = RESTOCK_PRICES[key]
            stock = self.state.inventory[key]

            self.ingredient_icon(key, 95, y + 14, 12)
            self.text(INGREDIENTS[key].name, 125, y, 15, INK, True)
            self.text(f"In stock: {stock}", 125, y + 20, 12, MUTED)

            self.button(f"+{RESTOCK_AMOUNT}  ${price}",
                        (464, y, 139, 37), "stock:" + key,
                        font_size=15, enabled=self.state.money >= price)

        self.text("SHOP UPGRADES", 679, 249, 17, DARK_PINK, True)

        for i, (key, upgrade) in enumerate(UPGRADES.items()):
            y = 287 + i * 140
            owned = key in self.state.upgrades

            self.panel((677, y, 526, 122), WHITE, 18, False)
            self.text(upgrade.name, 697, y + 15, 20, INK, True)
            self.text(upgrade.description, 697, y + 50, 14, MUTED)

            label = "OWNED" if owned else f"BUY  ${upgrade.price}"
            self.button(label, (1036, y + 76, 148, 38),
                        "upgrade:" + key, font_size=14,
                        enabled=not owned
                        and self.state.money >= upgrade.price)

        self.text(f"AVAILABLE MONEY: ${self.state.money}",
                  58, 695, 22, DARK_PINK, True)

        self.button("BACK TO SUMMARY", (660, 694, 252, 56),
                    "summary", PINK, WHITE, 16, border=None)
        self.button("NEXT DAY", (936, 694, 262, 56),
                    "next_day", PINK, WHITE, 18, border=None)

    def campaign_result(self):
        self.panel((250, 126, 780, 587))

        self.text("PIZZA DAY COMPLETE!", 640, 166, 29,
                  DARK_PINK, True, "center")
        self.text("You made it through all five days!",
                  640, 226, 20, MUTED, align="center")

        self.pizza(640, 369, 105, pizza=self.menu_pizza, decor=True)

        self.text(f"FINAL MONEY  ${self.state.money}",
                  640, 502, 21, INK, True, "center")
        self.text(f"FINAL REPUTATION  {self.state.reputation}/100",
                  640, 544, 21, INK, True, "center")

        self.button("BACK TO MENU", (452, 634, 376, 53), "menu",
                    PINK, WHITE, 19, border=None)

    def help_panel(self):
        layer = pygame.Surface((W, H), pygame.SRCALPHA)
        layer.fill((65, 48, 50, 145))
        self.canvas.blit(layer, (0, 0))
        self.panel((255, 161, 770, 480), WHITE, 24)
        self.text("HOW TO PLAY", 640, 194, 32, DARK_PINK, True, "center")
        lines = (
            "Choose RELAXED or BUSY SHOP to set the difficulty.",
            "NEW GAME starts a campaign; CONTINUE loads your saved game.",
            "Select sauce, cheese or toppings, then click or drag on the pizza.",
            "UNDO removes the last topping; RESET clears the uncooked pizza.",
            "BAKE PIZZA starts the oven; STOP OVEN takes the pizza out.",
            "SERVE PIZZA to earn money and reputation based on your score.",
            "Complete daily orders, restock and buy upgrades in the shop.",
            "Finish all five days! MENU pauses and saves your progress.",
        )
        for i, line in enumerate(lines):
            self.text(line, 309, 265 + i * 34, 16, INK)
        self.button("GOT IT!", (511, 565, 257, 55), "help", PINK, WHITE, 19, border=None)

    def draw(self):
        self.buttons.clear()
        self.background()
        self.header()
        if self.in_main_menu:
            self.menu()
        elif self.state.campaign_complete:
            self.campaign_result()
        elif self.shop_visible:
            self.shop()
        elif self.state.day_complete:
            self.day_summary()
        elif self.state.last_result is not None:
            self.result()
        else:
            self.kitchen()
        if self.help_visible:
            self.buttons.clear()
            self.help_panel()
        if self.confirm_new:
            self.buttons.clear()
            self.confirm_panel()
        scaled = pygame.transform.smoothscale(self.canvas, WINDOW_SIZE)
        self.display.blit(scaled, (0, 0))
        pygame.display.flip()

    def to_virtual(self, pos):
        return (
            int(pos[0] * W / WINDOW_SIZE[0]),
            int(pos[1] * H / WINDOW_SIZE[1]),
        )

    def apply_canvas(self, pos):
        if (self.in_main_menu or self.help_visible 
            or self.state.last_result is not None
            or self.state.pizza.status != "making"):
            return False
        dx, dy = pos[0] - 622, pos[1] - 390
        radius = 165
        if dx * dx + dy * dy > (radius - 8) ** 2:
            return False
        if self.tool in ("sauce", "cheese"):
            paint(self.state, self.tool, 0.055)
        else:
            place_topping(self.state, self.tool, dx / radius, dy / radius)
        return True

    def autosave(self):
        if self.session_started:
            save_game(self.state)
            self.save_available = True
            self.save_elapsed = 0.0

    def action(self, name):
        if name == "cancel_new":
            self.confirm_new = False
        elif self.confirm_new and name != "confirm_new":
            return
        elif name == "help":
            self.help_visible = not self.help_visible
        elif self.help_visible:
            return
        elif name == "relaxed" and self.in_main_menu:
            self.menu_relaxed = True
        elif name == "challenge" and self.in_main_menu:
            self.menu_relaxed = False
        elif name == "new" and self.in_main_menu and self.save_available:
            self.confirm_new = True
        elif name in ("new", "confirm_new") and self.in_main_menu:
            self.state = new_game(self.menu_relaxed)
            next_customer(self.state, self.rng)
            self.tool = "sauce"
            self.holding = False
            self.in_main_menu = False
            self.shop_visible = False
            self.confirm_new = False
            self.session_started = True
            self.autosave()
        elif name == "continue" and self.in_main_menu:
            saved = load_game()
            if saved is not None:
                self.state = saved
                self.in_main_menu = False
                self.shop_visible = saved.day_complete and not saved.campaign_complete
                self.help_visible = False
                self.tool = "sauce"
                self.holding = False
                self.session_started = True
            else:
                self.save_available = False
        elif name == "menu":
            self.holding = False
            self.in_main_menu = True
            self.shop_visible = False
            self.autosave()
        elif name == "exit":
            pygame.event.post(pygame.event.Event(pygame.QUIT))
        elif name.startswith("tool:") and not self.in_main_menu:
            self.tool = name.split(":", 1)[1]
        elif name == "undo" and not self.in_main_menu:
            undo_topping(self.state)
        elif name == "reset" and not self.in_main_menu:
            reset_pizza(self.state)
        elif name == "bake" and not self.in_main_menu:
            start_baking(self.state)
        elif name == "stop" and not self.in_main_menu:
            stop_baking(self.state)
        elif name == "serve" and not self.in_main_menu:
            self.holding = False
            serve(self.state)
        elif name == "next_customer" and not self.in_main_menu:
            advance_after_result(self.state, self.rng)
            self.tool = "sauce"
            self.holding = False
        elif name == "shop" and self.state.day_complete:
            self.shop_visible = True
        elif name == "summary" and self.state.day_complete:
            self.shop_visible = False
        elif name.startswith("stock:") and self.shop_visible:
            buy_ingredient(self.state, name.split(":", 1)[1])
        elif name.startswith("upgrade:") and self.shop_visible:
            buy_upgrade(self.state, name.split(":", 1)[1])
        elif name == "next_day" and self.shop_visible:
            if start_next_day(self.state, self.rng):
                self.shop_visible = False
                self.tool = "sauce"
                self.holding = False
        elif name == "finish_campaign" and self.state.day_complete:
            if finish_campaign(self.state):
                self.shop_visible = False
        if (name in ("undo", "reset", "bake", "stop", "serve",
                     "next_customer", "next_day", "finish_campaign")
                or name.startswith(("stock:", "upgrade:"))):
            self.autosave()

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0
            if (not self.in_main_menu and not self.help_visible
                and self.state.last_result is None):
                tick(self.state, dt)
                self.save_elapsed += dt
                if self.save_elapsed >= 15.0:
                    self.autosave()
            self.mouse = self.to_virtual(pygame.mouse.get_pos())
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.autosave()
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    if self.confirm_new:
                        self.confirm_new = False
                    elif self.help_visible:
                        self.help_visible = False
                    elif not self.in_main_menu:
                        self.action("menu")
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    pos = self.to_virtual(event.pos)
                    for rect, action in reversed(self.buttons):
                        if rect.collidepoint(pos):
                            self.action(action)
                            break
                    else:
                        if self.apply_canvas(pos) and self.tool in ("sauce", "cheese"):
                            self.holding = True
                            self.paint_at = time.monotonic()
                elif event.type == pygame.MOUSEMOTION and self.holding:
                    if event.buttons[0]:
                        now = time.monotonic()
                        if now - self.paint_at >= 0.065:
                            self.apply_canvas(self.to_virtual(event.pos))
                            self.paint_at = now
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    if self.holding:
                        self.autosave()
                    self.holding = False
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    PizzaDay().run()
