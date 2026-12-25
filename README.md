# ReTurn

[![CI](https://github.com/Azmen1/ReTurn/actions/workflows/ci.yml/badge.svg)](https://github.com/Azmen1/ReTurn/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Azmen1/ReTurn)](https://github.com/Azmen1/ReTurn/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)

**Every turn counts. Every choice can change the outcome of the battle.**

## About the Game

ReTurn is a turn-based combat game built in Python with the Pyxel library. Featuring pixel-art visuals and a medieval setting, the project combines strategy, character progression, and resource management in a roguelike-inspired experience.

The player must survive a sequence of **20 enemy waves**, choosing when to attack, defend, use items, or attempt to flee. Winning encounters awards experience, gold, and possible item drops to help face increasingly difficult challenges.

Common and elite enemies are drawn randomly from the available archetypes, while bosses appear in fixed encounters. This combination provides variety across runs while letting players learn combat patterns.

## Screenshots and Gameplay

<p align="center">
  <img src="docs/media/gameplay_battle.gif" alt="Turn-based combat gameplay in ReTurn" width="520" />
</p>

| Main Menu | Battle (Wave 1) |
| :---: | :---: |
| ![Main menu](docs/media/screen_menu.png) | ![Battle in ReTurn](docs/media/screen_battle.png) |

| Pre-Boss Shop | Colosso Boss (Wave 5) |
| :---: | :---: |
| ![Pre-boss shop](docs/media/screen_shop.png) | ![Colosso boss battle](docs/media/screen_boss.png) |

## Objective and Core Loop

The goal is to survive until the last wave and defeat the final boss.

The campaign is organized into four blocks of five encounters. Each block contains three common enemies, one elite, and one boss.

| Wave | Boss (in-game name) |
|---|---|
| 5 | `Colosso` (Colossus) |
| 10 | `Sentinela` (Sentinel) |
| 15 | `Espadachim` (Swordsman) |
| 20 | `Comandante` (Commander) |

Before each boss, the player can visit the shop to buy, sell, and prepare items. After defeating the bosses on waves 5, 10, and 15, part of the player's HP is restored to continue the journey.

During combat, speed determines turn order, with luck acting as the tiebreaker. Enemies follow action patterns that can include attacks, defense, charging heavy strikes, and recovery between attacks.

Defending reduces damage from the next incoming hit and, if the player survives, grants a bonus to their next attack.

Once enough experience is accumulated, the character levels up and receives points to distribute across HP, attack, defense, speed, and luck.

## Key Features

- Turn-based combat with four actions: attack (`ATACAR`), use item (`ITEM`), defend (`DEFENDER`), and flee (`FUGIR`).
- Randomized common and elite enemies with distinct stats and patterns.
- Fixed boss encounters every five waves.
- Character progression with manual stat point distribution.
- Inventory featuring weapons, armor, consumables, and totems.
- Shop with buy, sell, and item preparation tabs.
- Combat animations and live HP bar updates.
- Dedicated pixel-art backgrounds for the menu, shop, battles, and end screens.
- Menu options to start, review rules, and exit.
- Local logging of match outcomes and statistics.

When a flee attempt succeeds, the battle is suspended and can be resumed from the menu while the game remains open. The match history file records completed outcomes; it does not save an in-progress campaign across restarts.

## Controls

| Screen or situation | Input |
|---|---|
| Navigate the menu | Up and Down arrow keys |
| Confirm a menu option | Enter, Space, or Z |
| Flip through rules pages | Left and Right arrow keys |
| Close the rules screen | Esc or X |
| Start a combat round | Enter, Space, or Z |
| Select a combat action | Arrow keys |
| Confirm a combat action | Enter, Space, or Z |
| Close item selection | Esc or X |
| Switch shop tabs | Left and Right arrow keys |
| Select an item in the shop | Up and Down arrow keys |
| Confirm a shop transaction | Enter, Space, or Z |
| Leave the shop and face the boss | C |
| Pick a stat during level-up | Up and Down arrow keys |
| Add or remove stat points | Right and Left arrow keys |
| Confirm full point allocation | Enter, Space, or Z |
| Advance after a wave victory or return to menu on end screens | Enter, Space, or Z |

## Tech Stack

- **Python:** core game logic and project structure.
- **Pyxel:** window management, input handling, screen rendering, and animations.
- **Pillow:** PNG image processing and palette adaptation.
- **JSON:** local match history storage.

## How to Run

With Python installed, open a terminal in the folder containing `main.py`.

Create and activate a virtual environment on Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies and launch the game:

```bash
python -m pip install -r requirements.txt
python -m return_game
```

You can also run it directly with `python main.py`. To execute the automated test suite:

```bash
python -m unittest discover -s tests -v
```

Keep the repository directory layout intact, including the sprites and four background images inside `assets/`.

## STEAM Concepts Applied

STEAM integrates five disciplines: **Science, Technology, Engineering, Arts, and Mathematics**. In ReTurn, these fields intersect through game rules, programming, visual composition, and match-data analysis.

### S — Science

The scientific aspect comes from investigating game behavior through observation, hypotheses, and experimentation.

One example question is: **does investing in defense allow surviving more waves than investing only in attack?**

To test this hypothesis, players can run multiple matches, vary stat allocation, and compare outcomes. Because random elements exist, repeating trials helps distinguish true trends from luck.

The game records match duration, waves won, actions taken, damage received, and gold flow. These metrics support analysis of difficulty, strategy, and balance.

This makes the project a practical base for applying the scientific method rather than assuming a strategy is optimal before collecting data.

### T — Technology

Technology turns rules and ideas into an interactive system.

Python implements characters, combat math, inventory, and progression. Pyxel connects that logic to player input and visual rendering through a continuous update/draw loop.

Pillow prepares images and adapts their colors to the game palette. JSON stores match results for later inspection.

Together, these tools reinforce programming, data representation, image processing, and human-computer interaction.

### E — Engineering

Engineering is reflected in organizing the project into components with clear responsibilities.

Models represent characters and items; core systems handle combat, progression, and trading; scenes organize individual screens; and configuration modules collect balancing parameters.

This separation makes it easier to locate bugs and tune rules without rewriting the whole game.

Combat rule resolution is also decoupled from visual presentation, so damage calculation and attack animation have independent responsibilities.

Checks for balance, stock, purchase limits, and point allocation illustrate how validation rules keep system state consistent.

### A — Arts

Art drives visual identity, atmosphere, and player feedback.

The pixel-art aesthetic, medieval characters, and environments shape the world of ReTurn. Color choices, text alignment, and selection highlights keep menus readable.

Attack and defense animations, HP bars, and combat logs communicate the consequences of each action, helping the player understand what happened and plan the next turn.

Visual design also involves adapting artwork to the game's resolution and palette constraints, balancing artistic expression with technical limits.

### M — Mathematics

Mathematics underpins combat, progression, and the economy.

During combat, attack and defense feed a damage-reduction formula. For a standard attack, before other modifiers and rounding:

```text
damage = total_attack × 10 / (10 + total_defense)
```

For example, a total attack of 10 against a total defense of 10 deals 5 damage before additional effects.

The result may be adjusted by active defense, heavy strikes, and counterattacks. The system also rounds values and clamps HP loss to remaining health.

Other mathematical concepts used include:

- **Probability:** enemy rolls, item drops, and flee attempts.
- **Percentages:** HP recovery, stat modifiers, and sell values.
- **Arithmetic progression:** experience required to level up scales with the current level.
- **Linear interpolation:** gradual scaling of enemy stats between difficulty anchors.
- **Resource allocation:** choosing how to spend gold and stat points.
- **Geometry and proportion:** positioning, centering, and scaling of visual elements.

These concepts make player decisions mathematically meaningful and allow difficulty to be tuned systematically.

## Project Structure

| Path | Responsibility |
|---|---|
| `main.py` / `return_game/__main__.py` | Game entry points (`python main.py` or `python -m return_game`) |
| `return_game/core/` | Pure rules engine (no Pyxel/Pillow): config, entities, combat, progression, shop, and campaign |
| `return_game/ui/` | Pyxel presentation layer: assets (sprites/backgrounds), animations, battle view, and screens |
| `return_game/app.py` | Glue between `core` and `ui`, Pyxel loop, and scene transitions |
| `assets/` | Sprites and background images |
| `data/` | Local match history (`matches.json`, git-ignored) |
| `tests/` | Automated core unit tests and UI integration tests |

## Educational Purpose

ReTurn brings together programming, logical reasoning, planning, visual design, and data analysis in a hands-on project.

Its development demonstrates how technical and artistic decisions shape player experience, while the interplay between stats, resources, and probability encourages pattern recognition and strategic adaptation.

## Credits and License

### Sprites and Assets

- The medieval pixel-art character sprites (`assets/Black Units/`, `assets/Blue Units/`, `assets/Purple Units/`, `assets/Red Units/`, and `assets/Yellow Units/`) are from the **[Tiny Swords](https://pixelfrog-assets.itch.io/tiny-swords)** asset pack by **Pixel Frog**.

### License

- This project's source code is distributed under the **MIT License** — see [LICENSE](LICENSE).
- Third-party visual assets remain subject to their respective original authors' licenses.
