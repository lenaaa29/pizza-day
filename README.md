# Pizza Day!

**Repository:** https://github.com/lenaaa29/pizza-day

## About the project

Pizza Day! is a small 2D cooking and shop-management game made with Python and Pygame.
The player runs a pizzeria for five in-game days, prepares pizzas for customers,
and tries to earn money and keep a good reputation.

Each customer has a different order, and the player needs to choose the right ingredients,
bake the pizza, and serve it. The money earned can be used to buy more ingredients and upgrades.
New ingredients become available as the game progresses.

## Technologies used

- Python 3.10+
- pygame-ce for graphics, mouse input, and the game loop
- JSON for saving game progress
- Git for version control

The game runs locally and does not need an internet connection during gameplay.

## How to run

You need Python 3.10 or newer. The required Python package is listed in `requirements.txt`.

### Linux / WSL

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python game.py
```

### Windows (Command Prompt)

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python game.py
```

## How to play

1. Choose **RELAXED** or **BUSY SHOP**, then select **NEW GAME**. Use **CONTINUE** to resume a saved game.
2. Read the customer's order and select sauce, cheese, or a topping. Click or drag on the pizza to prepare it.
3. Use **UNDO** to remove the last topping or **RESET** to clear an uncooked pizza.
4. Select **BAKE PIZZA** and use **STOP OVEN** when you think it is ready. Around 5.5 seconds is the ideal baking time.
5. Select **SERVE PIZZA** to see the score and earnings. The score depends on the recipe, sauce, cheese, and baking time.
6. Finish the daily orders, buy ingredients and upgrades in the shop, and continue to the next day. The campaign lasts five days.

**MENU** pauses the game and saves progress. The game also saves automatically.
**NEW GAME** asks for confirmation if there is already a saved game.

## Project files

- `game.py` - Pygame interface, drawing, menus, and player input
- `engine.py` - game state, orders, cooking rules, scoring, shop, and saving/loading
- `content.py` - ingredients, customers, prices, upgrades, and daily events
- `requirements.txt` - Python dependency
- `assets/icon.png` - game window icon
- `docs/ARCHITECTURE.pdf` - architecture description

The saved progress is stored locally in `savegame.json`. This file and
the `.venv` folder are not included in the repository or submission archive.

## Individual contribution

This project was developed individually. I designed the game idea and interface, implemented the Python and Pygame code,
added the cooking and shop mechanics, worked on saving/loading, and wrote the documentation. I also tested the gameplay manually.

## Difficulties encountered

One difficulty was keeping the game state consistent when moving between customers, days, and the main menu. I separated the gameplay rules into `engine.py` and kept the interface code in `game.py`.

I also had to adjust the layout several times so that the buttons, ingredient list, and baking indicator would not overlap, especially after unlocking more ingredients.

Another challenge was saving and restoring an unfinished game. I used a JSON file to store the game state and added automatic saving so the player could continue later. I also checked the game manually while adding each feature.
