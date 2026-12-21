from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
from panda3d.core import loadPrcFileData
from pathlib import Path
import random
import math

loadPrcFileData('', 'win-size 1280 720')
app = Ursina()

# =========================================================
# SETTINGS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

window.title = "PythonCraft Alpha INF101a"
window.size = (1280, 720)
window.borderless = False
window.exit_button.visible = False
window.fps_counter.enabled = True

SEED = 2026
random.seed(SEED)

CHUNK_SIZE = 8
WORLD_MIN = -64
WORLD_MAX = 64
WORLD_BOTTOM = -64
SEA_LEVEL = 5

RENDER_DISTANCE = 1
MAX_LOADED_CHUNKS = 9
BLOCKS_PER_FRAME = 96

# =========================================================
# UI COLORS
# =========================================================

MENU_BROWN = color.rgb(38, 25, 17)
PANEL_BROWN = color.rgb(90, 58, 35)
MENU_PANEL_BORDER = color.rgb(48, 29, 17)

BUTTON_BROWN = color.rgb(137, 91, 51)
BUTTON_HOVER = color.rgb(170, 119, 70)
BUTTON_PRESS = color.rgb(95, 59, 34)

TEXT_DARK = color.rgb(35, 20, 10)
TEXT_CREAM = color.rgb(255, 232, 190)

# =========================================================
# TEXTURES
# =========================================================

application.asset_folder = BASE_DIR

_png_lookup = {}

for f in BASE_DIR.rglob("*"):
    if f.is_file() and f.suffix.lower() == ".png":
        _png_lookup.setdefault(f.name.lower(), f)


def tex(*names):
    for name in names:
        path = _png_lookup.get(name.lower())

        if path:
            return path.relative_to(BASE_DIR).as_posix()

    print(f"[TEXTURE NOT FOUND] Tried: {names}")
    return None


# =========================================================
# BLOCKS AND ITEMS
# =========================================================

BLOCK_TYPES = [
    {"name": "Grass", "texture": tex("grass.png"), "drop": "Grass", "fallback": color.green},
    {"name": "Stone", "texture": tex("stone.png"), "drop": "Stone", "fallback": color.gray},
    {"name": "Wood", "texture": tex("wood.png"), "drop": "Wood", "fallback": color.brown},
    {"name": "Water", "texture": tex("water.png"), "drop": None, "fallback": color.azure},
    {"name": "Leaves", "texture": tex("leaf.png", "leaves.png"), "drop": "Leaves", "fallback": color.lime},
    {"name": "Crafting Table", "texture": tex("table.png", "crafting_table.png"), "drop": "CraftingTable", "fallback": color.orange},
    {"name": "Dirt", "texture": tex("dirt.png"), "drop": "Dirt", "fallback": color.rgb(120, 80, 40)},
    {"name": "Planks", "texture": tex("planks.png"), "drop": "Planks", "fallback": color.rgb(200, 150, 90)},
    {"name": "Coal Ore", "texture": tex("coal_ore.png"), "drop": "Coal Ore", "fallback": color.dark_gray},
    {"name": "Iron Ore", "texture": tex("iron_ore.png"), "drop": "Iron Ore", "fallback": color.rgb(190, 145, 105)},
    {"name": "Gold Ore", "texture": tex("gold_ore.png"), "drop": "Gold Ore", "fallback": color.gold},
    {"name": "Diamond Ore", "texture": tex("diamond_ore.png"), "drop": "Diamond", "fallback": color.cyan},
    {"name": "Emerald Ore", "texture": tex("emerald_ore.png"), "drop": "Emerald", "fallback": color.lime},
]

ITEM_DEFS = {
    "Grass": {"type": "block", "idx": 0, "icon": tex("grass.png")},
    "Stone": {"type": "block", "idx": 1, "icon": tex("stone.png")},
    "Wood": {"type": "block", "idx": 2, "icon": tex("wood.png")},
    "Leaves": {"type": "block", "idx": 4, "icon": tex("leaf.png", "leaves.png")},
    "CraftingTable": {"type": "block", "idx": 5, "icon": tex("table.png", "crafting_table.png")},
    "Dirt": {"type": "block", "idx": 6, "icon": tex("dirt.png")},
    "Planks": {"type": "block", "idx": 7, "icon": tex("planks.png")},
    "Coal Ore": {"type": "block", "idx": 8, "icon": tex("coal_ore.png")},
    "Iron Ore": {"type": "block", "idx": 9, "icon": tex("iron_ore.png")},
    "Gold Ore": {"type": "block", "idx": 10, "icon": tex("gold_ore.png")},
    "Diamond": {"type": "item", "icon": tex("diamond.png")},
    "Emerald": {"type": "item", "icon": tex("emerald.png")},
    "Stick": {"type": "item", "icon": tex("stick.png")},
    "Pickaxe": {"type": "tool", "tool": "pickaxe", "icon": tex("pickaxe.png", "pickexe.png")},
    "Axe": {"type": "tool", "tool": "axe", "icon": tex("axe.png")},
    "Sword": {"type": "tool", "tool": "sword", "icon": tex("sword.png")},
}

# =========================================================
# TERRAIN
# =========================================================

_perm = list(range(256))
random.Random(SEED).shuffle(_perm)
_perm += _perm


def fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


def grad(h, x, y):
    h &= 3
    u = x if h < 2 else y
    v = y if h < 2 else x
    return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)


def perlin(x, y):
    fx = math.floor(x)
    fy = math.floor(y)

    xi = int(fx) & 255
    yi = int(fy) & 255

    xf = x - fx
    yf = y - fy

    u = fade(xf)
    v = fade(yf)

    aa = _perm[_perm[xi] + yi]
    ab = _perm[_perm[xi] + yi + 1]
    ba = _perm[_perm[xi + 1] + yi]
    bb = _perm[_perm[xi + 1] + yi + 1]

    x1 = lerp(grad(aa, xf, yf), grad(ba, xf - 1, yf), u)
    x2 = lerp(grad(ab, xf, yf - 1), grad(bb, xf - 1, yf - 1), u)

    return lerp(x1, x2, v)


def terrain_height(x, z):
    n1 = perlin(x * 0.045, z * 0.045) * 4
    n2 = perlin(x * 0.11, z * 0.11) * 1.5
    n3 = perlin(x * 0.27, z * 0.27) * 0.5
    return max(3, int(round(6 + n1 + n2 + n3)))


def cave_noise(x, y, z):
    return perlin(x * 0.18 + y * 0.07, z * 0.18 - y * 0.05)


def tree_here(x, z):
    return perlin(x * 0.41 + 50, z * 0.41 - 50) > 0.48


# =========================================================
# PLAYER
# =========================================================

player = FirstPersonController()
player.speed = 7
player.jump_height = 1.8
player.gravity = 0.8
player.enabled = False
player.mouse_sensitivity = Vec2(40, 40)
player.cursor.visible = True

# =========================================================
# WORLD DATA
# =========================================================

world_data = {}
blocks = {}

active_chunks = {}
loaded_chunk_keys = set()
chunk_edits = {}

chunk_generation_queue = []
entity_generation_queue = []
queued_chunks = set()

NEIGHBORS = [
    (1, 0, 0),
    (-1, 0, 0),
    (0, 1, 0),
    (0, -1, 0),
    (0, 0, 1),
    (0, 0, -1),
]


def world_to_chunk(x, z):
    return (
        math.floor(x / CHUNK_SIZE),
        math.floor(z / CHUNK_SIZE)
    )


def in_world(x, z):
    return True


def block_is_visible(pos):
    for dx, dy, dz in NEIGHBORS:
        neighbor = (
            pos[0] + dx,
            pos[1] + dy,
            pos[2] + dz,
        )

        if neighbor not in world_data:
            return True

    return False


def make_block_entity(pos):
    if pos in blocks or pos not in world_data:
        return

    if not block_is_visible(pos):
        return

    idx = world_data[pos]
    info = BLOCK_TYPES[idx]

    b = Entity(
        parent=scene,
        model="cube",
        position=pos,
        texture=info["texture"],
        color=color.white if info["texture"] else info["fallback"],
        origin_y=0.5,
        collider="box",
    )

    b.block_index = idx
    b.grid_pos = pos
    blocks[pos] = b


def refresh_block(pos):
    if pos in world_data and block_is_visible(pos):
        make_block_entity(pos)
    else:
        old = blocks.pop(pos, None)
        if old:
            destroy(old)


def set_block(pos, idx):
    world_data[pos] = idx

    key = world_to_chunk(pos[0], pos[2])
    active_chunks.setdefault(key, set()).add(pos)

    refresh_block(pos)

    for dx, dy, dz in NEIGHBORS:
        refresh_block((
            pos[0] + dx,
            pos[1] + dy,
            pos[2] + dz,
        ))


def remove_block(pos):
    world_data.pop(pos, None)

    old = blocks.pop(pos, None)
    if old:
        destroy(old)

    key = world_to_chunk(pos[0], pos[2])
    active_chunks.get(key, set()).discard(pos)

    for dx, dy, dz in NEIGHBORS:
        refresh_block((
            pos[0] + dx,
            pos[1] + dy,
            pos[2] + dz,
        ))


# =========================================================
# ANTI-NOCLIP
# =========================================================

last_safe_position = Vec3(0, 0, 0)


def player_inside_solid_block():
    half_width = 0.35

    px_min = player.x - half_width
    px_max = player.x + half_width
    pz_min = player.z - half_width
    pz_max = player.z + half_width

    py_min = player.y + 0.05
    py_max = player.y + 1.8

    min_x = math.floor(px_min - 0.5)
    max_x = math.floor(px_max + 0.5)
    min_z = math.floor(pz_min - 0.5)
    max_z = math.floor(pz_max + 0.5)

    min_y = math.floor(py_min) - 1
    max_y = math.floor(py_max)

    for x in range(min_x, max_x + 1):
        for y in range(min_y, max_y + 1):
            for z in range(min_z, max_z + 1):
                pos = (x, y, z)

                if pos not in world_data:
                    continue

                overlaps_x = (
                    px_max > x - 0.48
                    and px_min < x + 0.48
                )

                overlaps_y = (
                    py_max > y + 0.02
                    and py_min < y + 0.98
                )

                overlaps_z = (
                    pz_max > z - 0.48
                    and pz_min < z + 0.48
                )

                if overlaps_x and overlaps_y and overlaps_z:
                    return True

    return False


def anti_noclip():
    global last_safe_position

    if player_inside_solid_block():
        player.position = Vec3(last_safe_position)
        player.air_time = 0
        player.velocity = Vec3(0, 0, 0)
    else:
        last_safe_position = Vec3(player.position)


# =========================================================
# ORES
# =========================================================

ORE_BLOCKS = [
    (8, -64, 40, 0.035),
    (9, -64, 32, 0.025),
    (10, -64, 16, 0.012),
    (11, -64, 8, 0.004),
    (12, -32, 16, 0.002),
]


def generate_ore(x, y, z):
    rng = random.Random(
        (x * 73856093) ^
        (y * 19349663) ^
        (z * 83492791) ^
        SEED
    )

    for idx, min_y, max_y, chance in ORE_BLOCKS:
        if min_y <= y <= max_y and rng.random() < chance:
            return idx

    return 1


# =========================================================
# CHUNK GENERATION
# =========================================================

def queue_chunk(cx, cz):
    key = (cx, cz)

    if key in loaded_chunk_keys or key in queued_chunks:
        return

    chunk_generation_queue.append(key)
    queued_chunks.add(key)


def generate_chunk_data(cx, cz):
    key = (cx, cz)

    if key in loaded_chunk_keys:
        return

    loaded_chunk_keys.add(key)
    active_chunks[key] = set()

    edits = chunk_edits.get(key, {})

    for lx in range(CHUNK_SIZE):
        for lz in range(CHUNK_SIZE):
            wx = cx * CHUNK_SIZE + lx
            wz = cz * CHUNK_SIZE + lz

            h = terrain_height(wx, wz)

            for wy in range(max(WORLD_BOTTOM, h - 16), h + 1):
                pos = (wx, wy, wz)

                if pos in edits:
                    continue

                if wy < h - 2 and cave_noise(wx, wy, wz) > 0.42:
                    continue

                if wy == h:
                    idx = 0
                elif wy >= h - 2:
                    idx = 6
                else:
                    idx = generate_ore(wx, wy, wz)

                world_data[pos] = idx
                active_chunks[key].add(pos)

            if h < SEA_LEVEL:
                for wy in range(h + 1, SEA_LEVEL + 1):
                    pos = (wx, wy, wz)

                    if pos not in edits:
                        world_data[pos] = 3
                        active_chunks[key].add(pos)

            if 1 <= lx <= 6 and 1 <= lz <= 6:
                if h >= SEA_LEVEL and tree_here(wx, wz):
                    for ty in range(1, 5):
                        pos = (wx, h + ty, wz)

                        if pos not in edits:
                            world_data[pos] = 2
                            active_chunks[key].add(pos)

                    top = h + 4

                    for dx in (-1, 0, 1):
                        for dz in (-1, 0, 1):
                            for dy in (0, 1):
                                if dx == 0 and dz == 0 and dy == 0:
                                    continue

                                pos = (wx + dx, top + dy, wz + dz)

                                if pos not in edits:
                                    world_data[pos] = 4
                                    active_chunks[key].add(pos)

    for pos, idx in edits.items():
        if idx is not None:
            world_data[pos] = idx
            active_chunks[key].add(pos)

    for pos in active_chunks[key]:
        entity_generation_queue.append(pos)

        x, y, z = pos

        if (
            x % CHUNK_SIZE == 0
            or x % CHUNK_SIZE == CHUNK_SIZE - 1
            or z % CHUNK_SIZE == 0
            or z % CHUNK_SIZE == CHUNK_SIZE - 1
        ):
            for dx, dy, dz in NEIGHBORS:
                neighbor = (x + dx, y + dy, z + dz)

                if (
                    neighbor in world_data
                    and world_to_chunk(neighbor[0], neighbor[2]) != key
                ):
                    entity_generation_queue.append(neighbor)


def process_chunk_queue():
    if chunk_generation_queue:
        key = chunk_generation_queue.pop(0)
        queued_chunks.discard(key)
        generate_chunk_data(*key)


def process_entity_queue():
    for _ in range(BLOCKS_PER_FRAME):
        if not entity_generation_queue:
            break

        pos = entity_generation_queue.pop(0)
        refresh_block(pos)


def unload_chunk(cx, cz):
    key = (cx, cz)
    positions = active_chunks.pop(key, set())

    boundary_neighbors = set()

    for pos in positions:
        x, y, z = pos

        if (
            x % CHUNK_SIZE == 0
            or x % CHUNK_SIZE == CHUNK_SIZE - 1
            or z % CHUNK_SIZE == 0
            or z % CHUNK_SIZE == CHUNK_SIZE - 1
        ):
            for dx, dy, dz in NEIGHBORS:
                neighbor = (x + dx, y + dy, z + dz)

                if world_to_chunk(neighbor[0], neighbor[2]) != key:
                    boundary_neighbors.add(neighbor)

        old = blocks.pop(pos, None)

        if old:
            destroy(old)

        world_data.pop(pos, None)

    loaded_chunk_keys.discard(key)

    for pos in boundary_neighbors:
        if pos in world_data:
            entity_generation_queue.append(pos)

    entity_generation_queue[:] = [
        pos for pos in entity_generation_queue
        if world_to_chunk(pos[0], pos[2]) != key
    ]

    chunk_generation_queue[:] = [
        queued for queued in chunk_generation_queue
        if queued != key
    ]

    queued_chunks.discard(key)


def update_chunks():
    pcx, pcz = world_to_chunk(player.x, player.z)

    candidates = []

    for dx in range(-RENDER_DISTANCE, RENDER_DISTANCE + 1):
        for dz in range(-RENDER_DISTANCE, RENDER_DISTANCE + 1):
            cx = pcx + dx
            cz = pcz + dz

            distance = dx * dx + dz * dz
            candidates.append((distance, cx, cz))

    candidates.sort()

    desired = {
        (cx, cz)
        for _, cx, cz in candidates[:MAX_LOADED_CHUNKS]
    }

    for key in list(loaded_chunk_keys):
        if key not in desired:
            unload_chunk(*key)

    chunk_generation_queue[:] = [
        key for key in chunk_generation_queue
        if key in desired
    ]

    queued_chunks.intersection_update(chunk_generation_queue)

    for _, cx, cz in candidates[:MAX_LOADED_CHUNKS]:
        key = (cx, cz)

        if key not in loaded_chunk_keys:
            queue_chunk(cx, cz)


# =========================================================
# SPAWN AND BEDROCK FLOOR
# =========================================================

spawn_x = 0
spawn_z = 0
spawn_y = terrain_height(spawn_x, spawn_z) + 3

player.position = Vec3(spawn_x, spawn_y, spawn_z)

generate_chunk_data(0, 0)

bedrock_floor = Entity(
    parent=scene,
    model="cube",
    position=(spawn_x, WORLD_BOTTOM - 9, spawn_z),
    scale=(64, 18, 64),
    color=color.clear,
    collider="box",
    visible=False,
)

last_safe_position = Vec3(player.position)


# =========================================================
# INVENTORY AND HOTBAR
# =========================================================

hotbar = [None] * 5
hotbar_counts = {}
inventory = {}

selected_slot = 0
inventory_open = False


def total_count(name):
    return hotbar_counts.get(name, 0) + inventory.get(name, 0)


def add_item(name, count=1):
    if name not in ITEM_DEFS:
        return

    if name in hotbar:
        hotbar_counts[name] = hotbar_counts.get(name, 0) + count
    else:
        empty = next(
            (i for i, item in enumerate(hotbar) if item is None),
            None
        )

        if empty is not None:
            hotbar[empty] = name
            hotbar_counts[name] = hotbar_counts.get(name, 0) + count
        else:
            inventory[name] = inventory.get(name, 0) + count

    refresh_hotbar()
    refresh_inventory()


def remove_item(name, count=1):
    if total_count(name) < count:
        return False

    take = min(count, hotbar_counts.get(name, 0))
    hotbar_counts[name] = hotbar_counts.get(name, 0) - take
    count -= take

    if hotbar_counts.get(name, 0) <= 0:
        hotbar_counts.pop(name, None)

        for i in range(5):
            if hotbar[i] == name:
                hotbar[i] = None

    if count:
        inventory[name] = inventory.get(name, 0) - count

        if inventory[name] <= 0:
            inventory.pop(name, None)

    refresh_hotbar()
    refresh_inventory()
    return True


def select_slot(index):
    global selected_slot
    selected_slot = index % 5
    refresh_hotbar()


def switch_slot(direction):
    select_slot(selected_slot + direction)


# =========================================================
# HUD
# =========================================================

hud = Entity(parent=camera.ui, enabled=False)

hotbar_ui = []

for i in range(5):
    x = (i - 2) * 0.125

    bg = Entity(
        parent=hud,
        model="quad",
        position=(x, -0.42),
        scale=0.11,
        color=color.rgb(35, 35, 35),
    )

    icon = Entity(
        parent=hud,
        model="quad",
        position=(x, -0.42),
        scale=0.085,
        color=color.clear,
    )

    count = Text(
        parent=hud,
        text="",
        position=(x + 0.035, -0.46),
        scale=0.7,
        color=color.white,
    )

    hotbar_ui.append({
        "bg": bg,
        "icon": icon,
        "count": count,
    })


def refresh_hotbar():
    for i, item in enumerate(hotbar):
        ui = hotbar_ui[i]

        if item is None:
            ui["icon"].texture = None
            ui["icon"].color = color.clear
            ui["count"].text = ""
        else:
            icon = ITEM_DEFS[item].get("icon")
            ui["icon"].texture = icon
            ui["icon"].color = color.white if icon else color.clear
            ui["count"].text = str(hotbar_counts.get(item, 0))

        ui["bg"].color = (
            color.rgb(90, 90, 90)
            if i == selected_slot
            else color.rgb(35, 35, 35)
        )


hp = 20
MAX_HP = 20

health_text = Text(
    parent=hud,
    text="HP: 20/20",
    position=(-0.85, 0.44),
    scale=1.2,
    color=color.red,
)


def update_health():
    health_text.text = f"HP: {hp}/{MAX_HP}"


# =========================================================
# DROPPED ITEMS
# =========================================================

dropped_items = []


def spawn_drop(name, pos):
    info = ITEM_DEFS.get(name)

    if not info:
        return

    icon = info.get("icon")

    entity = Entity(
        parent=scene,
        model="cube",
        position=pos + Vec3(0, 0.5, 0),
        scale=0.25,
        texture=icon,
        color=color.white if icon else color.orange,
        collider=None,
    )

    dropped_items.append({
        "entity": entity,
        "name": name,
        "base_y": entity.y,
        "phase": random.random() * math.tau,
    })


# =========================================================
# INVENTORY UI
# =========================================================

inventory_panel = Entity(parent=camera.ui, enabled=False)

Entity(
    parent=inventory_panel,
    model="quad",
    scale=(0.95, 0.8),
    color=PANEL_BROWN,
)

Text(
    parent=inventory_panel,
    text="INVENTORY",
    origin=(0, 0),
    position=(0, 0.34),
    scale=1.5,
    color=TEXT_CREAM,
)

inventory_text = Text(
    parent=inventory_panel,
    text="Empty",
    position=(-0.42, 0.22),
    scale=0.9,
    color=TEXT_CREAM,
)

Text(
    parent=inventory_panel,
    text="CRAFTING",
    position=(0.12, 0.22),
    scale=1,
    color=TEXT_CREAM,
)

craft_status = Text(
    parent=inventory_panel,
    text="",
    position=(0.12, -0.29),
    scale=0.7,
    color=color.yellow,
)


def refresh_inventory():
    lines = []

    for name, count in inventory.items():
        lines.append(f"{name}: {count}")

    for name, count in hotbar_counts.items():
        lines.append(f"{name}: {count} (Hotbar)")

    inventory_text.text = "\n".join(lines) if lines else "Empty"


def craft_item(recipe_name):
    recipes = {
        "Planks": ({"Wood": 1}, "Planks", 4),
        "Sticks": ({"Planks": 2}, "Stick", 4),
        "Crafting Table": ({"Planks": 4}, "CraftingTable", 1),
        "Pickaxe": ({"Planks": 3, "Stick": 2}, "Pickaxe", 1),
        "Axe": ({"Planks": 3, "Stick": 2}, "Axe", 1),
        "Sword": ({"Planks": 2, "Stick": 1}, "Sword", 1),
    }

    recipe = recipes.get(recipe_name)

    if not recipe:
        return

    ingredients, output, amount = recipe

    if any(total_count(item) < needed for item, needed in ingredients.items()):
        craft_status.text = "Not enough materials!"
        return

    for item, needed in ingredients.items():
        remove_item(item, needed)

    add_item(output, amount)
    craft_status.text = f"Crafted {amount} {output}!"


craft_buttons = []

for i, recipe_name in enumerate([
    "Planks",
    "Sticks",
    "Crafting Table",
    "Pickaxe",
    "Axe",
    "Sword",
]):
    button = Button(
        parent=inventory_panel,
        text=recipe_name,
        position=(0.25, 0.12 - i * 0.075),
        scale=(0.32, 0.055),
        color=BUTTON_BROWN,
        highlight_color=BUTTON_HOVER,
        pressed_color=BUTTON_PRESS,
    )

    button.text_color = TEXT_DARK
    button.on_click = lambda name=recipe_name: craft_item(name)
    craft_buttons.append(button)


def toggle_inventory():
    global inventory_open

    inventory_open = not inventory_open
    inventory_panel.enabled = inventory_open

    if inventory_open:
        player.enabled = False
        mouse.locked = False
        mouse.visible = True
        refresh_inventory()
    else:
        player.enabled = True
        mouse.locked = True
        mouse.visible = False


# =========================================================
# MINING
# =========================================================

click_progress = {}


def current_tool():
    item = hotbar[selected_slot]

    if item:
        return ITEM_DEFS.get(item, {}).get("tool")

    return None


def required_clicks(idx):
    name = BLOCK_TYPES[idx]["name"]
    tool = current_tool()

    if name == "Water":
        return None

    if "Ore" in name:
        return 2 if tool == "pickaxe" else None

    if name == "Stone":
        return 2 if tool == "pickaxe" else None

    if name == "Wood":
        return 1 if tool == "axe" else 3

    return 1


def mine_block(target):
    pos = target.grid_pos
    idx = target.block_index

    required = required_clicks(idx)

    if required is None:
        return

    click_progress[pos] = click_progress.get(pos, 0) + 1

    if click_progress[pos] < required:
        target.color = color.rgb(170, 170, 170)
        return

    click_progress.pop(pos, None)

    drop = BLOCK_TYPES[idx]["drop"]

    key = world_to_chunk(pos[0], pos[2])
    chunk_edits.setdefault(key, {})[pos] = None

    remove_block(pos)

    if drop:
        spawn_drop(drop, Vec3(*pos))


# =========================================================
# BLOCK PLACING
# =========================================================

def place_block(target):
    item = hotbar[selected_slot]

    if not item:
        return

    info = ITEM_DEFS.get(item)

    if not info or info["type"] != "block":
        return

    normal = mouse.normal

    new_pos = (
        round(target.x + normal.x),
        round(target.y + normal.y),
        round(target.z + normal.z),
    )

    if new_pos[1] < WORLD_BOTTOM:
        return

    if (
        abs(new_pos[0] - player.x) < 1
        and abs(new_pos[2] - player.z) < 1
        and abs(new_pos[1] - player.y) < 2
    ):
        return

    if new_pos not in world_data:
        key = world_to_chunk(new_pos[0], new_pos[2])

        chunk_edits.setdefault(key, {})[new_pos] = info["idx"]

        set_block(new_pos, info["idx"])
        remove_item(item, 1)


# =========================================================
# MAIN MENU
# =========================================================

menu = Entity(parent=camera.ui)

# Fullscreen background: tiled dirt texture, darkened so UI stays readable.
# Scale it from the real window aspect ratio so it always covers the screen.
_dirt_bg_texture = tex("dirt.png", "dirt_block.png", "grass.png")

menu_background = Entity(
    parent=menu,
    model="quad",
    position=(0, 0, 0.1),
    scale=(3.2, 2.2),
    texture=_dirt_bg_texture,
    texture_scale=(10, 7),
    color=color.rgb(90, 90, 90) if _dirt_bg_texture else MENU_BROWN,
    z=0.1,
)

# Dark overlay on top of the dirt so the panel and text pop.
menu_shade = Entity(
    parent=menu,
    model="quad",
    position=(0, 0, 0.08),
    scale=(3.2, 2.2),
    color=color.rgba(10, 6, 3, 160),
    z=0.08,
)

menu_panel = Entity(
    parent=menu,
    model="quad",
    position=(0, 0, 0.04),
    scale=(0.85, 0.75),
    color=PANEL_BROWN,
    z=0.04,
)

menu_panel_border = Entity(
    parent=menu,
    model="quad",
    position=(0, 0, 0.05),
    scale=(0.88, 0.78),
    color=MENU_PANEL_BORDER,
    z=0.05,
)


def make_menu_text(text, y, scale, col):
    t = Text(
        parent=menu,
        text=text,
        origin=(0, 0),
        position=(0, y, 0),
        scale=scale,
        color=col,
    )
    t.z = 0
    return t


make_menu_text("PYTHONCRAFT", 0.22, 2, TEXT_CREAM)
make_menu_text("Alpha INF101a", 0.12, 1, color.rgb(190, 150, 100))


def make_menu_button(text, y):
    b = Button(
        parent=menu,
        text=text,
        position=(0, y, -0.02),
        scale=(0.4, 0.085),
        color=BUTTON_BROWN,
        highlight_color=BUTTON_HOVER,
        pressed_color=BUTTON_PRESS,
    )
    b.z = -0.02
    b.text_entity.color = TEXT_CREAM
    return b


start_button = make_menu_button("Start Game", -0.04)
quit_button = make_menu_button("Quit Game", -0.16)


# =========================================================
# PAUSE MENU
# =========================================================

pause_panel = Entity(parent=camera.ui, enabled=False)

Entity(
    parent=pause_panel,
    model="quad",
    position=(0, 0, 0.1),
    scale=(2.2, 2.2),
    color=color.rgba(15, 10, 7, 220),
)

Entity(
    parent=pause_panel,
    model="quad",
    position=(0, 0, 0),
    scale=(0.85, 0.65),
    color=MENU_PANEL_BORDER,
)

Entity(
    parent=pause_panel,
    model="quad",
    position=(0, 0, -0.01),
    scale=(0.82, 0.62),
    color=PANEL_BROWN,
)

Text(
    parent=pause_panel,
    text="GAME PAUSED",
    origin=(0, 0),
    position=(0, 0.17, -0.02),
    scale=2,
    color=TEXT_CREAM,
)

resume_button = Button(
    parent=pause_panel,
    text="Resume",
    position=(0, 0.02, -0.03),
    scale=(0.4, 0.085),
    color=BUTTON_BROWN,
    highlight_color=BUTTON_HOVER,
    pressed_color=BUTTON_PRESS,
)

menu_button = Button(
    parent=pause_panel,
    text="Quit to Menu",
    position=(0, -0.11, -0.03),
    scale=(0.4, 0.085),
    color=BUTTON_BROWN,
    highlight_color=BUTTON_HOVER,
    pressed_color=BUTTON_PRESS,
)

resume_button.text_color = TEXT_CREAM
menu_button.text_color = TEXT_CREAM


# =========================================================
# GAME STATE
# =========================================================

game_started = False
paused = False


def start_game():
    global game_started, paused, last_safe_position

    game_started = True
    paused = False

    menu.enabled = False
    pause_panel.enabled = False
    inventory_panel.enabled = False

    hud.enabled = True
    player.enabled = True

    player.position = Vec3(spawn_x, spawn_y, spawn_z)
    player.air_time = 0

    last_safe_position = Vec3(player.position)

    mouse.locked = True
    mouse.visible = False


def toggle_pause():
    global paused

    if not game_started or inventory_open:
        return

    paused = not paused

    pause_panel.enabled = paused
    player.enabled = not paused

    mouse.locked = not paused
    mouse.visible = paused


def resume_game():
    global paused

    paused = False

    pause_panel.enabled = False
    player.enabled = True

    mouse.locked = True
    mouse.visible = False


def quit_to_menu():
    global paused, game_started, inventory_open

    paused = False
    game_started = False
    inventory_open = False

    pause_panel.enabled = False
    inventory_panel.enabled = False
    hud.enabled = False

    menu.enabled = True
    player.enabled = False

    mouse.locked = False
    mouse.visible = True


# =========================================================
# BUTTON CALLBACKS
# =========================================================

start_button.on_click = start_game
quit_button.on_click = application.quit
resume_button.on_click = resume_game
menu_button.on_click = quit_to_menu


# =========================================================
# INPUT
# =========================================================

def input(key):
    global hp

    if not game_started:
        return

    if key in ("escape", "esc"):
        if inventory_open:
            toggle_inventory()
        else:
            toggle_pause()
        return

    if paused:
        return

    if key == "e":
        toggle_inventory()
        return

    if inventory_open:
        return

    if key in ("1", "2", "3", "4", "5"):
        select_slot(int(key) - 1)
        return

    if key == "scroll up":
        switch_slot(-1)
        return

    if key == "scroll down":
        switch_slot(1)
        return

    if key == "h":
        hp = min(MAX_HP, hp + 2)
        update_health()
        return

    if key == "q":
        item = hotbar[selected_slot]

        if item and remove_item(item, 1):
            spawn_drop(item, player.position + player.forward * 1.5)
        return

    if key in ("left mouse down", "right mouse down"):
        hit = raycast(
            camera.world_position,
            camera.forward,
            distance=6,
            ignore=[player],
        )

        if not hit.hit or not hasattr(hit.entity, "grid_pos"):
            return

        if key == "left mouse down":
            mine_block(hit.entity)
        else:
            place_block(hit.entity)


# =========================================================
# UPDATE
# =========================================================

chunk_update_timer = 0


def update():
    global chunk_update_timer, last_safe_position

    if not game_started or paused or inventory_open:
        return

    bedrock_floor.x = player.x
    bedrock_floor.z = player.z

    anti_noclip()

    chunk_update_timer += time.dt

    if chunk_update_timer >= 0.2:
        update_chunks()
        chunk_update_timer = 0

    process_chunk_queue()
    process_entity_queue()

    if player.y < WORLD_BOTTOM - 20:
        player.position = Vec3(
            spawn_x,
            terrain_height(spawn_x, spawn_z) + 5,
            spawn_z,
        )
        player.air_time = 0
        last_safe_position = Vec3(player.position)

    for d in list(dropped_items):
        entity = d["entity"]

        if not entity or entity.parent is None:
            dropped_items.remove(d)
            continue

        entity.y = (
            d["base_y"]
            + math.sin(time.time() * 3 + d["phase"]) * 0.08
        )

        entity.rotation_y += 90 * time.dt

        distance = math.sqrt(
            (player.x - entity.x) ** 2
            + (player.z - entity.z) ** 2
        )

        if distance < 1.4:
            add_item(d["name"], 1)
            destroy(entity)
            dropped_items.remove(d)


# =========================================================
# INITIALIZATION
# =========================================================

refresh_hotbar()
update_health()
refresh_inventory()

player.enabled = False
mouse.locked = False
mouse.visible = True

app.run()