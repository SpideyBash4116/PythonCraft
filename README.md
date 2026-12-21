# PythonCraft

A survival voxel game built with Python and Ursina Engine.

## Features
- Finite 16x16 chunk world (128x128 blocks) with Perlin noise terrain
- 4-chunk streaming limit to keep CPU/GPU cool
- Chunk edit persistence (placed/broken blocks stay saved when chunks reload)
- Survival crafting: start empty, gather Wood, craft Planks, Sticks, and a Crafting Table
- Tools: Axe, Pickaxe, Sword (require looking at a placed Crafting Table)
- Placeable blocks: Grass, Stone, Wood, Leaves, Dirt, Planks, Crafting Table
- 5-slot hotbar (1-5) with PNG icon support and automatic fallback colors
- Inventory & Crafting UI (E to open, freezes camera/movement)
- 10-heart health system with fall damage, slow regen, and H to heal (testing)
- Yellow wireframe selection outline on targeted blocks

## Requirements
- Python 3.9+
- ursina

Install with:
    pip install ursina
    pip install tkinter

## Running
Keep all PNG textures/icons (grass.png, stone.png, wood.png, planks.png, stick.png, axe.png, pickaxe.png, sword.png, table.png, dirt.png, leaf.png, water.png, heart.png) in the same folder as main.py, then run:

    python main.py

(Alternatively and more recommended, try running the launcher.py file)

Missing textures automatically fall back to solid colors instead of crashing.

## Controls
- WASD: Move
- Space: Jump
- Mouse: Look / aim
- 1-5: Select hotbar slot
- Left Click: Break targeted block and collect item
- Right Click: Place selected block
- E: Open/Close Inventory & Crafting (freezes camera)
- H: Heal 2 HP (testing)

## Crafting Recipes
- Planks x4 = 1 Wood
- Stick x4 = 2 Planks
- Crafting Table x1 = 4 Planks
- Axe = 3 Planks + 2 Sticks (Crafting Table required)
- Pickaxe = 3 Planks + 2 Sticks (Crafting Table required)
- Sword = 2 Planks + 1 Stick (Crafting Table required)

## Project Structure
- main.py: Main game script (find this in the versions to run it, you have to run it through terminal tho)
- requirements.txt: Dependencies
- README.md: Project info
- *.png: Block textures and item icons
