from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
from panda3d.core import loadPrcFileData
from pathlib import Path
import random
import math
import json
import time

loadPrcFileData('', 'win-size 1280 720')
app = Ursina()

def rgb(r, g, b):
    return color.rgb(r / 255.0, g / 255.0, b / 255.0)

def rgba(r, g, b, a):
    return color.rgba(r / 255.0, g / 255.0, b / 255.0, a / 255.0)

# ---- SETTINGS ----
BASE_DIR = Path(__file__).resolve().parent
SAVE_DIR = BASE_DIR / "saves"
SAVE_DIR.mkdir(exist_ok=True)

window.title = "PythonCraft Alpha INF101a"
window.size = (1280, 720)
window.borderless = False
window.exit_button.visible = False
window.fps_counter.enabled = True

DEFAULT_SEED = 2026
random.seed(DEFAULT_SEED)

CHUNK_SIZE = 8
WORLD_MIN = -64
WORLD_MAX = 64
WORLD_BOTTOM = -64
SEA_LEVEL = 5
RENDER_DISTANCE = 1
MAX_LOADED_CHUNKS = 9
BLOCKS_PER_FRAME = 96

# ---- UI COLORS ----
MENU_BROWN        = rgb(38, 25, 17)
PANEL_BROWN       = rgb(90, 58, 35)
MENU_PANEL_BORDER = rgb(48, 29, 17)
BUTTON_BROWN      = rgb(137, 91, 51)
BUTTON_HOVER      = rgb(170, 119, 70)
BUTTON_PRESS      = rgb(95, 59, 34)
TEXT_DARK         = rgb(35, 20, 10)
TEXT_CREAM        = rgb(255, 232, 190)

# ---- TEXTURES ----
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

# ---- SKY ----
from ursina import Sky
for _e in list(scene.entities):
    if isinstance(_e, Sky):
        destroy(_e)

sky_texture = tex("sky.png")
if sky_texture:
    sky = Entity(parent=scene, model="sphere", texture=sky_texture,
                 scale=1000, double_sided=True, unlit=True, color=color.white)
else:
    sky = Entity(parent=scene, model="sphere", scale=1000,
                 double_sided=True, unlit=True,
                 color=color.rgb(0.45, 0.65, 0.95))

# =========================================================
# BLOCK TYPES & ITEM DEFS
# =========================================================

BLOCK_TYPES = [
    {"name": "Grass", "texture": tex("grass.png"), "drop": "Grass", "fallback": color.green},
    {"name": "Stone", "texture": tex("stone.png"), "drop": "Stone", "fallback": color.gray},
    {"name": "Wood", "texture": tex("wood.png"), "drop": "Wood", "fallback": color.brown},
    {"name": "Water", "texture": tex("water.png"), "drop": None, "fallback": color.azure},
    {"name": "Leaves", "texture": tex("leaf.png", "leaves.png"), "drop": "Leaves", "fallback": color.lime},
    {"name": "Crafting Table", "texture": tex("table.png", "crafting_table.png"), "drop": "CraftingTable", "fallback": color.orange},
    {"name": "Dirt", "texture": tex("dirt.png"), "drop": "Dirt", "fallback": rgb(120, 80, 40)},
    {"name": "Planks", "texture": tex("planks.png"), "drop": "Planks", "fallback": rgb(200, 150, 90)},
    {"name": "Coal Ore", "texture": tex("coal_ore.png"), "drop": "Coal Ore", "fallback": color.dark_gray},
    {"name": "Iron Ore", "texture": tex("iron_ore.png"), "drop": "Iron Ore", "fallback": rgb(190, 145, 105)},
    {"name": "Gold Ore", "texture": tex("gold_ore.png"), "drop": "Gold Ore", "fallback": color.gold},
    {"name": "Diamond Ore", "texture": tex("diamond_ore.png"), "drop": "Diamond", "fallback": color.cyan},
    {"name": "Emerald Ore", "texture": tex("emerald_ore.png"), "drop": "Emerald", "fallback": color.lime},
]

ITEM_DEFS = {
    "Grass": {"type": "block", "idx": 0, "icon": tex("grass.png"), "color": color.green},
    "Stone": {"type": "block", "idx": 1, "icon": tex("stone.png"), "color": color.gray},
    "Wood": {"type": "block", "idx": 2, "icon": tex("wood.png"), "color": color.brown},
    "Leaves": {"type": "block", "idx": 4, "icon": tex("leaf.png", "leaves.png"), "color": color.lime},
    "CraftingTable": {"type": "block", "idx": 5, "icon": tex("table.png", "crafting_table.png"), "color": color.orange},
    "Dirt": {"type": "block", "idx": 6, "icon": tex("dirt.png"), "color": rgb(120, 80, 40)},
    "Planks": {"type": "block", "idx": 7, "icon": tex("planks.png"), "color": rgb(200, 150, 90)},
    "Coal Ore": {"type": "block", "idx": 8, "icon": tex("coal_ore.png"), "color": color.dark_gray},
    "Iron Ore": {"type": "block", "idx": 9, "icon": tex("iron_ore.png"), "color": rgb(190, 145, 105)},
    "Gold Ore": {"type": "block", "idx": 10, "icon": tex("gold_ore.png"), "color": color.gold},
    "Diamond": {"type": "item", "icon": tex("diamond.png"), "color": color.cyan},
    "Emerald": {"type": "item", "icon": tex("emerald.png"), "color": color.lime},
    "Stick": {"type": "item", "icon": tex("stick.png"), "color": rgb(150, 110, 60)},
    "Pickaxe": {"type": "tool", "tool": "pickaxe", "icon": tex("pickaxe.png", "pickexe.png"), "color": rgb(160, 160, 170)},
    "Axe": {"type": "tool", "tool": "axe", "icon": tex("axe.png"), "color": rgb(180, 140, 90)},
    "Sword": {"type": "tool", "tool": "sword", "icon": tex("sword.png"), "color": rgb(220, 220, 240)},
}

# =========================================================
# INVENTORY SYSTEM
# =========================================================

INV_ROWS = 3
INV_COLS = 7
INV_SLOTS = INV_ROWS * INV_COLS
inv_slots = [None] * INV_SLOTS

hotbar = [None] * 5
hotbar_counts = {}
selected_slot = 0
inventory_open = False

hotbar_ui = []
inv_slot_ui = []

SLOT_BG_EMPTY   = rgb(35, 35, 35)
SLOT_BG_FILLED  = rgb(40, 40, 40)
SLOT_BG_SELECT  = rgb(90, 90, 90)
CRAFT_BG_EMPTY  = rgb(70, 70, 80)
RESULT_BG_EMPTY = rgb(90, 80, 50)

def total_count(name):
    c = hotbar_counts.get(name, 0)
    for s in inv_slots:
        if s and s['name'] == name:
            c += s['count']
    return c

def add_item(name, count=1):
    if name not in ITEM_DEFS:
        return
    if name in hotbar and hotbar_counts.get(name, 0) > 0:
        hotbar_counts[name] += count
        refresh_hotbar_icons(); refresh_inventory_ui(); return
    for s in inv_slots:
        if s and s['name'] == name:
            s['count'] += count
            refresh_inventory_ui(); refresh_hotbar_icons(); return
    for i in range(5):
        if hotbar[i] is None:
            hotbar[i] = name; hotbar_counts[name] = count
            refresh_hotbar_icons(); refresh_inventory_ui(); return
    for i in range(INV_SLOTS):
        if inv_slots[i] is None:
            inv_slots[i] = {'name': name, 'count': count}
            refresh_inventory_ui(); refresh_hotbar_icons(); return
    if inv_title:
        inv_title.text = "Inventory Full!"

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
    if count > 0:
        for s in inv_slots:
            if count <= 0: break
            if s and s['name'] == name:
                take = min(count, s['count'])
                s['count'] -= take; count -= take
                if s['count'] <= 0:
                    s['name'] = None
        for i in range(INV_SLOTS):
            if inv_slots[i] and inv_slots[i]['name'] is None:
                inv_slots[i] = None
    refresh_hotbar_icons(); refresh_inventory_ui()
    return True

def has_item(name, count=1):
    return total_count(name) >= count

# =========================================================
# TERRAIN
# =========================================================

_perm = list(range(256))
random.Random(DEFAULT_SEED).shuffle(_perm)
_perm += _perm

def fade(t): return t * t * t * (t * (t * 6 - 15) + 10)
def lerp(a, b, t): return a + (b - a) * t
def grad(h, x, y):
    h &= 3
    u = x if h < 2 else y
    v = y if h < 2 else x
    return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)

def perlin(x, y):
    fx = math.floor(x); fy = math.floor(y)
    xi = int(fx) & 255; yi = int(fy) & 255
    xf = x - fx; yf = y - fy
    u = fade(xf); v = fade(yf)
    aa = _perm[_perm[xi] + yi]; ab = _perm[_perm[xi] + yi + 1]
    ba = _perm[_perm[xi + 1] + yi]; bb = _perm[_perm[xi + 1] + yi + 1]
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
mouse.visible = True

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

NEIGHBORS = [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]

def world_to_chunk(x, z):
    return (math.floor(x / CHUNK_SIZE), math.floor(z / CHUNK_SIZE))

def block_is_visible(pos):
    for dx, dy, dz in NEIGHBORS:
        if (pos[0]+dx, pos[1]+dy, pos[2]+dz) not in world_data:
            return True
    return False

def make_block_entity(pos):
    if pos in blocks or pos not in world_data: return
    if not block_is_visible(pos): return
    idx = world_data[pos]
    info = BLOCK_TYPES[idx]
    b = Entity(parent=scene, model="cube", position=pos,
               texture=info["texture"],
               color=color.white if info["texture"] else info["fallback"],
               origin_y=0.5, collider="box")
    b.block_index = idx
    b.grid_pos = pos
    blocks[pos] = b

def refresh_block(pos):
    if pos in world_data and block_is_visible(pos):
        make_block_entity(pos)
    else:
        old = blocks.pop(pos, None)
        if old: destroy(old)

def set_block(pos, idx):
    world_data[pos] = idx
    key = world_to_chunk(pos[0], pos[2])
    active_chunks.setdefault(key, set()).add(pos)
    refresh_block(pos)
    for dx, dy, dz in NEIGHBORS:
        refresh_block((pos[0]+dx, pos[1]+dy, pos[2]+dz))

def remove_block(pos):
    world_data.pop(pos, None)
    old = blocks.pop(pos, None)
    if old: destroy(old)
    key = world_to_chunk(pos[0], pos[2])
    active_chunks.get(key, set()).discard(pos)
    for dx, dy, dz in NEIGHBORS:
        refresh_block((pos[0]+dx, pos[1]+dy, pos[2]+dz))

# =========================================================
# ORES
# =========================================================

ORE_BLOCKS = [(8,-64,40,0.035),(9,-64,32,0.025),(10,-64,16,0.012),(11,-64,8,0.004),(12,-32,16,0.002)]

def generate_ore(x, y, z):
    rng = random.Random((x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ DEFAULT_SEED)
    for idx, min_y, max_y, chance in ORE_BLOCKS:
        if min_y <= y <= max_y and rng.random() < chance:
            return idx
    return 1

# =========================================================
# CHUNK GENERATION
# =========================================================

def queue_chunk(cx, cz):
    key = (cx, cz)
    if key in loaded_chunk_keys or key in queued_chunks: return
    chunk_generation_queue.append(key); queued_chunks.add(key)

def generate_chunk_data(cx, cz):
    key = (cx, cz)
    if key in loaded_chunk_keys: return
    loaded_chunk_keys.add(key); active_chunks[key] = set()
    edits = chunk_edits.get(key, {})
    for lx in range(CHUNK_SIZE):
        for lz in range(CHUNK_SIZE):
            wx = cx * CHUNK_SIZE + lx; wz = cz * CHUNK_SIZE + lz
            h = terrain_height(wx, wz)
            for wy in range(max(WORLD_BOTTOM, h - 16), h + 1):
                pos = (wx, wy, wz)
                if pos in edits: continue
                if wy < h - 2 and cave_noise(wx, wy, wz) > 0.42: continue
                if wy == h: idx = 0
                elif wy >= h - 2: idx = 6
                else: idx = generate_ore(wx, wy, wz)
                world_data[pos] = idx; active_chunks[key].add(pos)
            if h < SEA_LEVEL:
                for wy in range(h + 1, SEA_LEVEL + 1):
                    pos = (wx, wy, wz)
                    if pos not in edits:
                        world_data[pos] = 3; active_chunks[key].add(pos)
            if 1 <= lx <= 6 and 1 <= lz <= 6:
                if h >= SEA_LEVEL and tree_here(wx, wz):
                    for ty in range(1, 5):
                        pos = (wx, h + ty, wz)
                        if pos not in edits:
                            world_data[pos] = 2; active_chunks[key].add(pos)
                    top = h + 4
                    for dx in (-1, 0, 1):
                        for dz in (-1, 0, 1):
                            for dy in (0, 1):
                                if dx == 0 and dz == 0 and dy == 0: continue
                                pos = (wx + dx, top + dy, wz + dz)
                                if pos not in edits:
                                    world_data[pos] = 4; active_chunks[key].add(pos)
    for pos, idx in edits.items():
        if idx is not None:
            world_data[pos] = idx; active_chunks[key].add(pos)
    for pos in active_chunks[key]:
        entity_generation_queue.append(pos)
        x, y, z = pos
        if (x % CHUNK_SIZE == 0 or x % CHUNK_SIZE == CHUNK_SIZE - 1
                or z % CHUNK_SIZE == 0 or z % CHUNK_SIZE == CHUNK_SIZE - 1):
            for dx, dy, dz in NEIGHBORS:
                neighbor = (x + dx, y + dy, z + dz)
                if neighbor in world_data and world_to_chunk(neighbor[0], neighbor[2]) != key:
                    entity_generation_queue.append(neighbor)

def process_chunk_queue():
    if chunk_generation_queue:
        key = chunk_generation_queue.pop(0); queued_chunks.discard(key)
        generate_chunk_data(*key)

def process_entity_queue():
    for _ in range(BLOCKS_PER_FRAME):
        if not entity_generation_queue: break
        pos = entity_generation_queue.pop(0)
        refresh_block(pos)

def unload_chunk(cx, cz):
    key = (cx, cz)
    positions = active_chunks.pop(key, set())
    boundary_neighbors = set()
    for pos in positions:
        x, y, z = pos
        if (x % CHUNK_SIZE == 0 or x % CHUNK_SIZE == CHUNK_SIZE - 1
                or z % CHUNK_SIZE == 0 or z % CHUNK_SIZE == CHUNK_SIZE - 1):
            for dx, dy, dz in NEIGHBORS:
                neighbor = (x + dx, y + dy, z + dz)
                if world_to_chunk(neighbor[0], neighbor[2]) != key:
                    boundary_neighbors.add(neighbor)
        old = blocks.pop(pos, None)
        if old: destroy(old)
        world_data.pop(pos, None)
    loaded_chunk_keys.discard(key)
    for pos in boundary_neighbors:
        if pos in world_data:
            entity_generation_queue.append(pos)
    entity_generation_queue[:] = [p for p in entity_generation_queue
                                 if world_to_chunk(p[0], p[2]) != key]
    chunk_generation_queue[:] = [q for q in chunk_generation_queue if q != key]
    queued_chunks.discard(key)

def update_chunks():
    pcx, pcz = world_to_chunk(player.x, player.z)
    candidates = []
    for dx in range(-RENDER_DISTANCE, RENDER_DISTANCE + 1):
        for dz in range(-RENDER_DISTANCE, RENDER_DISTANCE + 1):
            cx = pcx + dx; cz = pcz + dz
            candidates.append((dx*dx + dz*dz, cx, cz))
    candidates.sort()
    desired = {(cx, cz) for _, cx, cz in candidates[:MAX_LOADED_CHUNKS]}
    for key in list(loaded_chunk_keys):
        if key not in desired: unload_chunk(*key)
    chunk_generation_queue[:] = [k for k in chunk_generation_queue if k in desired]
    queued_chunks.intersection_update(chunk_generation_queue)
    for _, cx, cz in candidates[:MAX_LOADED_CHUNKS]:
        if (cx, cz) not in loaded_chunk_keys: queue_chunk(cx, cz)

# =========================================================
# SPAWN + BEDROCK
# =========================================================

spawn_x = 0; spawn_z = 0
spawn_y = terrain_height(spawn_x, spawn_z) + 3
player.position = Vec3(spawn_x, spawn_y, spawn_z)

bedrock_floor = Entity(parent=scene, model="cube",
                       position=(spawn_x, WORLD_BOTTOM - 9, spawn_z),
                       scale=(64, 18, 64), color=color.clear,
                       collider="box", visible=False)
last_safe_position = Vec3(player.position)

# =========================================================
# HUD (hotbar UI)
# =========================================================

hud = Entity(parent=camera.ui, enabled=False)
slot_size = 0.11
spacing = 0.012
total_width = 5 * slot_size + 4 * spacing
start_x = -total_width / 2 + slot_size / 2

hotbar_ui = []
for i in range(5):
    x = start_x + i * (slot_size + spacing)
    bg = Entity(parent=hud, model="quad", position=(x, -0.42, 0.02),
                scale=slot_size, color=SLOT_BG_EMPTY)
    icon = Entity(parent=hud, model="quad", position=(x, -0.42, 0.01),
                  scale=slot_size * 0.85, color=color.clear)
    count = Text(parent=hud, text="", position=(x + slot_size*0.35, -0.46, 0),
                 scale=0.7, color=color.white)
    hotbar_ui.append({"bg": bg, "icon": icon, "count": count})

def refresh_hotbar_icons():
    for i, s in enumerate(hotbar_ui):
        item = hotbar[i]
        if item is None:
            s["icon"].texture = None
            s["icon"].color = color.clear
            s["bg"].color = SLOT_BG_SELECT if i == selected_slot else SLOT_BG_EMPTY
            s["count"].text = ""
        else:
            info = ITEM_DEFS[item]
            icon_path = info.get("icon")
            if icon_path:
                s["icon"].texture = icon_path
                s["icon"].color = color.white
                s["bg"].color = SLOT_BG_SELECT if i == selected_slot else SLOT_BG_FILLED
            else:
                s["icon"].texture = None
                s["icon"].color = color.clear
                s["bg"].color = info.get("color", color.white)
            s["count"].text = str(hotbar_counts.get(item, 0))
        factor = 1.12 if i == selected_slot else 1.0
        s["bg"].scale = (slot_size * factor,) * 2
        s["icon"].scale = (slot_size * 0.85 * factor,) * 2

# =========================================================
# INVENTORY + CRAFTING UI
# =========================================================

inv_panel = Entity(parent=camera.ui, enabled=False)
inv_bg = Entity(parent=inv_panel, model='quad', color=color.black90,
                scale=(1.0, 0.82), position=(0, 0, 0.10))
inv_title = Text(parent=inv_panel, text='INVENTORY (E to close)',
                 position=(0, 0.39), origin=(0, 0), scale=1.1, color=color.white)
inv_title.z = 0.05

grid_slot_size = 0.068
grid_spacing = 0.006
held_item = None
held_count = 0

inv_grid_left = -0.44
inv_grid_start_x = inv_grid_left + grid_slot_size / 2
inv_grid_start_y = -0.04
inv_slot_ui = []

for r in range(INV_ROWS):
    for c in range(INV_COLS):
        idx = r * INV_COLS + c
        x = inv_grid_start_x + c * (grid_slot_size + grid_spacing)
        y = inv_grid_start_y - r * (grid_slot_size + grid_spacing)
        Entity(parent=inv_panel, model='quad',
               scale=(grid_slot_size + 0.006, grid_slot_size + 0.006),
               position=(x, y, 0.09), color=color.black)
        bg = Button(parent=inv_panel, model='quad',
                    scale=(grid_slot_size, grid_slot_size),
                    position=(x, y, 0.08), color=color.dark_gray,
                    on_click=lambda idx=idx: on_inv_slot_click(idx))
        icon = Entity(parent=inv_panel, model='quad',
                      scale=(grid_slot_size * 0.85, grid_slot_size * 0.85),
                      position=(x, y, 0.07), color=color.clear, texture=None)
        cnt = Text(parent=inv_panel, text='',
                   position=(x + grid_slot_size/2 - 0.004,
                             y - grid_slot_size/2 + 0.004, 0.06),
                   scale=0.55, color=color.white, origin=(0.5, -0.5))
        inv_slot_ui.append({'bg': bg, 'icon': icon, 'count': cnt})

inv_hotbar_ui = []
hotbar_row_y = -0.30
hotbar_row_start_x = inv_grid_start_x
inv_hotbar_ui_label = Text(parent=inv_panel, text='Hotbar',
                           position=(inv_grid_left, hotbar_row_y + 0.055),
                           origin=(-0.5, 0), scale=0.8, color=color.white)
inv_hotbar_ui_label.z = 0.05

for i in range(5):
    x = hotbar_row_start_x + i * (grid_slot_size + grid_spacing)
    y = hotbar_row_y
    Entity(parent=inv_panel, model='quad',
           scale=(grid_slot_size + 0.006, grid_slot_size + 0.006),
           position=(x, y, 0.09), color=color.black)
    bg = Button(parent=inv_panel, model='quad',
                scale=(grid_slot_size, grid_slot_size),
                position=(x, y, 0.08), color=SLOT_BG_EMPTY,
                on_click=lambda idx=i: on_hotbar_slot_click(idx))
    icon = Entity(parent=inv_panel, model='quad',
                  scale=(grid_slot_size * 0.85, grid_slot_size * 0.85),
                  position=(x, y, 0.07), color=color.clear, texture=None)
    cnt = Text(parent=inv_panel, text='',
               position=(x + grid_slot_size/2 - 0.004,
                         y - grid_slot_size/2 + 0.004, 0.06),
               scale=0.55, color=color.white, origin=(0.5, -0.5))
    inv_hotbar_ui.append({'bg': bg, 'icon': icon, 'count': cnt})

craft_ui_container = None
craft_grid = []
craft_slots_ui = []
result_slot_ui = None
craft_result = None

def rebuild_craft_ui(grid_dim):
    global craft_ui_container, craft_grid, craft_slots_ui, result_slot_ui
    if craft_ui_container is not None:
        destroy(craft_ui_container)
    craft_ui_container = Entity(parent=inv_panel)
    craft_grid = [None] * (grid_dim * grid_dim)
    craft_slots_ui = []
    start_x = -0.36 + grid_slot_size / 2
    start_y = 0.28
    for r in range(grid_dim):
        for c in range(grid_dim):
            idx = r * grid_dim + c
            x = start_x + c * (grid_slot_size + grid_spacing)
            y = start_y - r * (grid_slot_size + grid_spacing)
            Entity(parent=craft_ui_container, model='quad',
                   scale=(grid_slot_size + 0.006, grid_slot_size + 0.006),
                   position=(x, y, 0.09), color=color.black)
            bg = Button(parent=craft_ui_container, model='quad',
                        scale=(grid_slot_size, grid_slot_size),
                        position=(x, y, 0.08), color=CRAFT_BG_EMPTY,
                        on_click=lambda idx=idx: on_craft_slot_click(idx))
            icon = Entity(parent=craft_ui_container, model='quad',
                          scale=(grid_slot_size * 0.85, grid_slot_size * 0.85),
                          position=(x, y, 0.07), color=color.clear, texture=None)
            cnt = Text(parent=craft_ui_container, text='',
                       position=(x + grid_slot_size/2 - 0.004,
                                 y - grid_slot_size/2 + 0.004, 0.06),
                       scale=0.55, color=color.white, origin=(0.5, -0.5))
            craft_slots_ui.append({'bg': bg, 'icon': icon, 'count': cnt})
    out_x = start_x + grid_dim * (grid_slot_size + grid_spacing) + 0.06
    out_y = start_y - (grid_dim - 1) * (grid_slot_size + grid_spacing) / 2
    Entity(parent=craft_ui_container, model='quad',
           scale=(grid_slot_size * 1.2 + 0.006, grid_slot_size * 1.2 + 0.006),
           position=(out_x, out_y, 0.09), color=color.black)
    out_bg = Button(parent=craft_ui_container, model='quad',
                    scale=(grid_slot_size * 1.2, grid_slot_size * 1.2),
                    position=(out_x, out_y, 0.08), color=RESULT_BG_EMPTY,
                    on_click=on_result_slot_click)
    out_icon = Entity(parent=craft_ui_container, model='quad',
                      scale=(grid_slot_size * 1.05, grid_slot_size * 1.05),
                      position=(out_x, out_y, 0.07), color=color.clear, texture=None)
    out_cnt = Text(parent=craft_ui_container, text='',
                   position=(out_x + grid_slot_size * 0.55,
                             out_y - grid_slot_size * 0.55, 0.06),
                   scale=0.6, color=color.white, origin=(0.5, -0.5))
    result_slot_ui = {'bg': out_bg, 'icon': out_icon, 'count': out_cnt}
    refresh_craft_ui()

held_icon = Entity(parent=camera.ui, model='quad', scale=0.06,
                   color=color.clear, texture=None, enabled=False)
held_count_text = Text(parent=camera.ui, text='', scale=0.6,
                       color=color.white, origin=(0.5, -0.5), enabled=False)

def refresh_held_icon():
    global held_icon, held_count_text
    if held_item is None or held_count <= 0:
        held_icon.texture = None
        held_icon.color = color.clear
        held_icon.enabled = False
        held_count_text.text = ''
        held_count_text.enabled = False
        return
    info = ITEM_DEFS[held_item]
    icon_path = info.get('icon')
    held_icon.enabled = True
    held_count_text.enabled = True
    if icon_path:
        held_icon.texture = icon_path
        held_icon.color = color.white
    else:
        held_icon.texture = None
        held_icon.color = info.get('color', color.white)
    held_count_text.text = str(held_count)

def check_recipe():
    dim = int(math.sqrt(len(craft_grid)))
    g = craft_grid
    def at(r, c):
        if 0 <= r < dim and 0 <= c < dim: return g[r * dim + c]
        return None
    non_empty = [(r, c, at(r, c)) for r in range(dim) for c in range(dim)
                 if at(r, c) is not None]
    if not non_empty: return None
    if len(non_empty) == 1 and non_empty[0][2] == 'Wood':
        return ('Planks', 4)
    if len(non_empty) == 2 and all(item == 'Planks' for _, _, item in non_empty):
        coords = sorted((r, c) for r, c, _ in non_empty)
        if coords[0][1] == coords[1][1] and coords[1][0] - coords[0][0] == 1:
            return ('Stick', 4)
    if len(non_empty) == 4 and all(item == 'Planks' for _, _, item in non_empty):
        coords = sorted((r, c) for r, c, _ in non_empty)
        rows = {r for r, c in coords}; cols = {c for r, c in coords}
        if len(rows) == 2 and len(cols) == 2:
            return ('CraftingTable', 1)
    if dim == 3:
        if (at(0,0)=='Planks' and at(0,1)=='Planks' and at(0,2)=='Planks'
                and at(1,1)=='Stick' and at(2,1)=='Stick' and len(non_empty)==5):
            return ('Pickaxe', 1)
        if (at(0,0)=='Planks' and at(0,1)=='Planks' and at(1,0)=='Planks'
                and at(1,1)=='Stick' and at(2,1)=='Stick' and len(non_empty)==5):
            return ('Axe', 1)
        if (at(0,1)=='Planks' and at(1,1)=='Planks' and at(2,1)=='Stick'
                and len(non_empty)==3):
            return ('Sword', 1)
    return None

def refresh_craft_ui():
    global craft_result
    for i, s in enumerate(craft_slots_ui):
        item = craft_grid[i]
        if item is None:
            s['icon'].texture = None
            s['icon'].color = color.clear
            s['bg'].color = CRAFT_BG_EMPTY
            s['count'].text = ''
        else:
            info = ITEM_DEFS[item]
            icon_path = info.get('icon')
            if icon_path:
                s['icon'].texture = icon_path
                s['icon'].color = color.white
                s['bg'].color = SLOT_BG_FILLED
            else:
                s['icon'].texture = None
                s['icon'].color = color.clear
                s['bg'].color = info.get('color', color.white)
            s['count'].text = ''
    res = check_recipe()
    craft_result = res
    if res is None:
        result_slot_ui['icon'].texture = None
        result_slot_ui['icon'].color = color.clear
        result_slot_ui['bg'].color = RESULT_BG_EMPTY
        result_slot_ui['count'].text = ''
    else:
        res_name, res_count = res
        info = ITEM_DEFS[res_name]
        icon_path = info.get('icon')
        if icon_path:
            result_slot_ui['icon'].texture = icon_path
            result_slot_ui['icon'].color = color.white
            result_slot_ui['bg'].color = SLOT_BG_FILLED
        else:
            result_slot_ui['icon'].texture = None
            result_slot_ui['icon'].color = color.clear
            result_slot_ui['bg'].color = info.get('color', color.white)
        result_slot_ui['count'].text = str(res_count)

def refresh_inventory_ui():
    for i, s in enumerate(inv_slot_ui):
        data = inv_slots[i]
        if data is None or data['name'] is None:
            s['icon'].texture = None
            s['icon'].color = color.clear
            s['bg'].color = color.dark_gray
            s['count'].text = ''
        else:
            info = ITEM_DEFS[data['name']]
            icon_path = info.get('icon')
            if icon_path:
                s['icon'].texture = icon_path
                s['icon'].color = color.white
                s['bg'].color = SLOT_BG_FILLED
            else:
                s['icon'].texture = None
                s['icon'].color = color.clear
                s['bg'].color = info.get('color', color.white)
            s['count'].text = str(data['count'])

def refresh_inv_hotbar_ui():
    for i, s in enumerate(inv_hotbar_ui):
        item = hotbar[i]
        if item is None:
            s['icon'].texture = None
            s['icon'].color = color.clear
            s['bg'].color = SLOT_BG_EMPTY
            s['count'].text = ''
        else:
            info = ITEM_DEFS[item]
            icon_path = info.get('icon')
            if icon_path:
                s['icon'].texture = icon_path
                s['icon'].color = color.white
                s['bg'].color = SLOT_BG_FILLED
            else:
                s['icon'].texture = None
                s['icon'].color = color.clear
                s['bg'].color = info.get('color', color.white)
            s['count'].text = str(hotbar_counts.get(item, 0))

def pick_from_inv(idx):
    global held_item, held_count
    data = inv_slots[idx]
    if data is None or data['name'] is None: return
    held_item = data['name']; held_count = data['count']
    inv_slots[idx] = None
    refresh_inventory_ui(); refresh_held_icon()

def place_into_inv(idx):
    global held_item, held_count
    data = inv_slots[idx]
    if data is None or data['name'] is None:
        inv_slots[idx] = {'name': held_item, 'count': held_count}
        held_item = None; held_count = 0
    elif data['name'] == held_item:
        data['count'] += held_count
        held_item = None; held_count = 0
    else:
        swap_name = data['name']; swap_count = data['count']
        inv_slots[idx] = {'name': held_item, 'count': held_count}
        held_item = swap_name; held_count = swap_count
    refresh_inventory_ui(); refresh_held_icon()

def pick_from_hotbar(idx):
    global held_item, held_count
    item = hotbar[idx]
    if item is None: return
    held_item = item; held_count = hotbar_counts.get(item, 0)
    hotbar[idx] = None; hotbar_counts.pop(item, None)
    refresh_inv_hotbar_ui(); refresh_hotbar_icons(); refresh_held_icon()

def place_into_hotbar(idx):
    global held_item, held_count
    item = hotbar[idx]
    if item is None:
        hotbar[idx] = held_item; hotbar_counts[held_item] = held_count
        held_item = None; held_count = 0
    elif item == held_item:
        hotbar_counts[item] = hotbar_counts.get(item, 0) + held_count
        held_item = None; held_count = 0
    else:
        swap_name = item; swap_count = hotbar_counts.get(item, 0)
        hotbar[idx] = held_item; hotbar_counts[held_item] = held_count
        held_item = swap_name; held_count = swap_count
    refresh_inv_hotbar_ui(); refresh_hotbar_icons(); refresh_held_icon()

def pick_from_craft(idx):
    global held_item, held_count
    item = craft_grid[idx]
    if item is None: return
    held_item = item; held_count = 1
    craft_grid[idx] = None
    refresh_craft_ui(); refresh_held_icon()

def place_into_craft(idx):
    global held_item, held_count
    if craft_grid[idx] is None:
        craft_grid[idx] = held_item
        held_count -= 1
        if held_count <= 0:
            held_item = None; held_count = 0
    else:
        swap = craft_grid[idx]
        craft_grid[idx] = held_item
        held_item = swap; held_count = 1
    refresh_craft_ui(); refresh_held_icon()

def on_inv_slot_click(idx):
    if held_item is not None: place_into_inv(idx)
    else: pick_from_inv(idx)

def on_hotbar_slot_click(idx):
    if held_item is not None: place_into_hotbar(idx)
    else: pick_from_hotbar(idx)

def on_craft_slot_click(idx):
    if held_item is not None: place_into_craft(idx)
    else: pick_from_craft(idx)

def on_result_slot_click():
    global craft_result, held_item, held_count
    if craft_result is None: return
    if held_item is not None: return
    res_name, res_count = craft_result
    for i in range(len(craft_grid)):
        if craft_grid[i] is not None:
            craft_grid[i] = None
    add_item(res_name, res_count)
    refresh_craft_ui(); refresh_hotbar_icons(); refresh_inv_hotbar_ui()

rebuild_craft_ui(2)
refresh_hotbar_icons()
refresh_inventory_ui()
refresh_inv_hotbar_ui()

# =========================================================
# INVENTORY TOGGLE
# =========================================================

def toggle_inventory():
    global inventory_open, held_item, held_count
    inventory_open = not inventory_open
    inv_panel.enabled = inventory_open
    if inventory_open:
        refresh_inventory_ui()
        refresh_craft_ui()
        refresh_inv_hotbar_ui()
        refresh_held_icon()
        mouse.locked = False
        mouse.visible = True
        player.enabled = False
    else:
        if held_item is not None:
            add_item(held_item, held_count)
            held_item = None; held_count = 0
            refresh_held_icon()
        mouse.locked = True
        mouse.visible = False
        player.enabled = True

# =========================================================
# HEALTH
# =========================================================

hp = 20
MAX_HP = 20
health_text = Text(parent=hud, text="HP: 20/20",
                   position=(-0.85, 0.44), scale=1.2, color=color.red)

def update_health():
    health_text.text = f"HP: {hp}/{MAX_HP}"

# =========================================================
# DROPPED ITEMS
# =========================================================

dropped_items = []

def spawn_drop(name, pos):
    info = ITEM_DEFS.get(name)
    if not info: return
    icon = info.get("icon")
    entity = Entity(parent=scene, model="cube",
                    position=pos + Vec3(0, 0.5, 0),
                    scale=0.25, texture=icon,
                    color=color.white if icon else info.get("color", color.orange),
                    collider=None)
    dropped_items.append({"entity": entity, "name": name,
                         "base_y": entity.y,
                         "phase": random.random() * math.tau})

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
    if name == "Water": return None
    if "Ore" in name: return 2 if tool == "pickaxe" else None
    if name == "Stone": return 2 if tool == "pickaxe" else None
    if name == "Wood": return 1 if tool == "axe" else 3
    return 1

def mine_block(target):
    pos = target.grid_pos
    idx = target.block_index
    required = required_clicks(idx)
    if required is None: return
    click_progress[pos] = click_progress.get(pos, 0) + 1
    if click_progress[pos] < required:
        target.color = rgb(170, 170, 170)
        return
    click_progress.pop(pos, None)
    drop = BLOCK_TYPES[idx]["drop"]
    key = world_to_chunk(pos[0], pos[2])
    chunk_edits.setdefault(key, {})[pos] = None
    remove_block(pos)
    if drop:
        spawn_drop(drop, Vec3(*pos))

def place_block(target):
    item = hotbar[selected_slot]
    if not item: return
    info = ITEM_DEFS.get(item)
    if not info or info["type"] != "block": return
    normal = mouse.normal
    new_pos = (round(target.x + normal.x), round(target.y + normal.y),
               round(target.z + normal.z))
    if new_pos[1] < WORLD_BOTTOM: return
    if (abs(new_pos[0] - player.x) < 1 and abs(new_pos[2] - player.z) < 1
            and abs(new_pos[1] - player.y) < 2): return
    if new_pos not in world_data:
        key = world_to_chunk(new_pos[0], new_pos[2])
        chunk_edits.setdefault(key, {})[new_pos] = info["idx"]
        set_block(new_pos, info["idx"])
        remove_item(item, 1)

# =========================================================
# SAVE / LOAD SYSTEM
# =========================================================

def _chunk_edits_to_json():
    """Convert chunk_edits dict to JSON-friendly nested dict.
    Keys in chunk_edits are (cx, cz) -> { (x,y,z): idx_or_None }
    We serialize as string keys and store as lists.
    """
    out = {}
    for (cx, cz), edits in chunk_edits.items():
        if not edits:
            continue
        chunk_key = f"{cx},{cz}"
        out[chunk_key] = []
        for (x, y, z), idx in edits.items():
            out[chunk_key].append([x, y, z, idx])
    return out

def _chunk_edits_from_json(data):
    """Rebuild chunk_edits dict from saved JSON."""
    out = {}
    for chunk_key, entries in data.items():
        try:
            cx_s, cz_s = chunk_key.split(",")
            cx, cz = int(cx_s), int(cz_s)
        except ValueError:
            continue
        chunk = out.setdefault((cx, cz), {})
        for entry in entries:
            if len(entry) == 4:
                x, y, z, idx = entry
                chunk[(int(x), int(y), int(z))] = idx
    return out

def save_world(world_name):
    """Save current game state to saves/<world_name>.json."""
    if not world_name:
        return
    data = {
        "name": world_name,
        "seed": DEFAULT_SEED,
        "saved_at": time.time(),
        "player": {
            "x": float(player.x),
            "y": float(player.y),
            "z": float(player.z),
            "hp": hp,
        },
        "hotbar": hotbar[:],
        "hotbar_counts": dict(hotbar_counts),
        "inv_slots": inv_slots,
        "selected_slot": selected_slot,
        "chunk_edits": _chunk_edits_to_json(),
    }
    path = SAVE_DIR / f"{world_name}.json"
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"[SAVE] World saved: {path}")
    except Exception as e:
        print(f"[SAVE ERROR] {e}")

def list_saved_worlds():
    """Return list of dicts: {name, seed, saved_at, path}"""
    worlds = []
    for p in SAVE_DIR.glob("*.json"):
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            worlds.append({
                "name": d.get("name", p.stem),
                "saved_at": d.get("saved_at", 0),
                "path": p,
            })
        except Exception as e:
            print(f"[LOAD ERROR] {p}: {e}")
    worlds.sort(key=lambda w: w["saved_at"], reverse=True)
    return worlds

def load_world_into_game(world_name):
    """Load saves/<world_name>.json and apply to game state.
    Caller must then call start_game().
    """
    global chunk_edits, hp, selected_slot
    path = SAVE_DIR / f"{world_name}.json"
    if not path.exists():
        print(f"[LOAD] No such world: {world_name}")
        return False
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"[LOAD ERROR] {e}")
        return False

    # Reset world
    world_data.clear()
    blocks.clear()
    active_chunks.clear()
    loaded_chunk_keys.clear()
    chunk_generation_queue.clear()
    entity_generation_queue.clear()
    queued_chunks.clear()
    for b in list(blocks.values()):
        try: destroy(b)
        except Exception: pass
    for d in list(dropped_items):
        try: destroy(d["entity"])
        except Exception: pass
    dropped_items.clear()

    # Restore edits
    chunk_edits = _chunk_edits_from_json(data.get("chunk_edits", {}))

    # Restore hotbar / inventory
    hb = data.get("hotbar", [None] * 5)
    hb_counts = data.get("hotbar_counts", {})
    for i in range(5):
        hotbar[i] = hb[i] if i < len(hb) else None
    hotbar_counts.clear()
    hotbar_counts.update(hb_counts)
    inv = data.get("inv_slots", [None] * INV_SLOTS)
    for i in range(INV_SLOTS):
        inv_slots[i] = inv[i] if i < len(inv) else None

    # Restore player
    p = data.get("player", {})
    px = p.get("x", spawn_x)
    py = p.get("y", spawn_y)
    pz = p.get("z", spawn_z)
    player.position = Vec3(px, py, pz)
    hp = p.get("hp", 20)
    update_health()
    selected_slot = data.get("selected_slot", 0) % 5

    # Rebuild chunks around player
    pcx, pcz = world_to_chunk(player.x, player.z)
    for dx in range(-RENDER_DISTANCE - 1, RENDER_DISTANCE + 2):
        for dz in range(-RENDER_DISTANCE - 1, RENDER_DISTANCE + 2):
            cx, cz = pcx + dx, pcz + dz
            key = (cx, cz)
            if key not in loaded_chunk_keys:
                generate_chunk_data(cx, cz)

    refresh_hotbar_icons()
    refresh_inventory_ui()
    refresh_inv_hotbar_ui()
    refresh_craft_ui()
    return True

def delete_world(world_name):
    path = SAVE_DIR / f"{world_name}.json"
    if path.exists():
        try:
            path.unlink()
            print(f"[DELETE] Removed world: {world_name}")
        except Exception as e:
            print(f"[DELETE ERROR] {e}")

# =========================================================
# MAIN MENU (world selection)
# =========================================================

menu = Entity(parent=camera.ui)
_dirt_bg_texture = tex("dirt.png", "dirt_block.png", "grass.png")

menu_background = Entity(parent=menu, model="quad",
                         position=(0, 0, 0.1), scale=(3.2, 2.2),
                         texture=_dirt_bg_texture,
                         color=rgb(90, 90, 90) if _dirt_bg_texture else MENU_BROWN)
menu_shade = Entity(parent=menu, model="quad",
                    position=(0, 0, 0.08), scale=(3.2, 2.2),
                    color=rgba(10, 6, 3, 160))
menu_panel_border = Entity(parent=menu, model="quad",
                           position=(0, 0, 0.05), scale=(1.0, 0.92),
                           color=MENU_PANEL_BORDER)
menu_panel = Entity(parent=menu, model="quad",
                    position=(0, 0, 0.04), scale=(0.97, 0.89),
                    color=PANEL_BROWN)

def make_menu_text(text, y, scale, col):
    t = Text(parent=menu, text=text, origin=(0, 0),
             position=(0, y), scale=scale, color=col)
    t.z = 0
    return t

make_menu_text("PYTHONCRAFT", 0.34, 2, TEXT_CREAM)
make_menu_text("Select a World", 0.24, 1.2, rgb(190, 150, 100))
# Copyright / joke footer
copyright_text = Text(
    parent=menu,
    text="copyright spideybash4116. please don't sue. please.",
    origin=(0, 0),
    position=(0, -0.42),          # sits near the bottom of the brown panel
    scale=0.65,                   # small and unobtrusive
    color=rgb(150, 120, 90)       # muted tan, blends with the panel
)
copyright_text.z = 0

# World list container (rebuilt on demand)
world_list_container = Entity(parent=menu, enabled=True)

def refresh_world_list():
    """Destroy and rebuild the list of saved worlds."""
    for e in list(world_list_container.children):
        destroy(e)

    worlds = list_saved_worlds()
    y = 0.12
    row_h = 0.075

    if not worlds:
        Text(parent=world_list_container,
             text="No saved worlds yet. Click 'New World' to start.",
             origin=(0, 0), position=(0, 0.10), scale=0.9,
             color=rgb(210, 190, 160))
    else:
        for w in worlds:
            row = Entity(parent=world_list_container)
            row.z = 0

            # World name label
            Text(parent=row, text=w["name"],
                 origin=(-0.5, 0), position=(-0.38, y), scale=0.9,
                 color=TEXT_CREAM)

            # Play button
            play_b = Button(parent=row, text="Play",
                            position=(-0.06, y), scale=(0.14, 0.06),
                            color=BUTTON_BROWN,
                            highlight_color=BUTTON_HOVER,
                            pressed_color=BUTTON_PRESS)
            play_b.text_entity.color = TEXT_CREAM
            play_b.on_click = (lambda wn=w["name"]: start_loaded_world(wn))

            # Delete button
            del_b = Button(parent=row, text="Delete",
                           position=(0.10, y), scale=(0.14, 0.06),
                           color=rgb(140, 60, 60),
                           highlight_color=rgb(180, 80, 80),
                           pressed_color=rgb(100, 40, 40))
            del_b.text_entity.color = TEXT_CREAM
            del_b.on_click = (lambda wn=w["name"]: on_delete_world(wn))

            y -= row_h

# New world button (bottom of panel)
new_world_button = Button(parent=menu, text="New World",
                          position=(-0.15, -0.30), scale=(0.28, 0.08),
                          color=BUTTON_BROWN,
                          highlight_color=BUTTON_HOVER,
                          pressed_color=BUTTON_PRESS)
new_world_button.text_entity.color = TEXT_CREAM

quit_button = Button(parent=menu, text="Quit Game",
                     position=(0.15, -0.30), scale=(0.28, 0.08),
                     color=BUTTON_BROWN,
                     highlight_color=BUTTON_HOVER,
                     pressed_color=BUTTON_PRESS)
quit_button.text_entity.color = TEXT_CREAM
quit_button.on_click = application.quit

# New world name entry
new_world_input = InputField(parent=menu, default_value="New World",
                             position=(-0.15, -0.19), scale=(0.55, 0.07),
                             color=rgb(50, 35, 22))
new_world_input.enabled = False
try:
    new_world_input.text_field.text_entity.color = TEXT_CREAM
except Exception:
    pass

new_world_confirm = Button(parent=menu, text="Create",
                           position=(0.25, -0.19), scale=(0.16, 0.07),
                           color=BUTTON_BROWN,
                           highlight_color=BUTTON_HOVER,
                           pressed_color=BUTTON_PRESS)
new_world_confirm.text_entity.color = TEXT_CREAM
new_world_confirm.enabled = False

new_world_name_label = Text(parent=menu, text="World name:",
                            origin=(-0.5, 0), position=(-0.42, -0.19),
                            scale=0.8, color=TEXT_CREAM)
new_world_name_label.enabled = False

def on_new_world_click():
    """Reveal the name input and Create button."""
    new_world_input.enabled = True
    new_world_confirm.enabled = True
    new_world_name_label.enabled = True
    new_world_input.text = f"World {len(list_saved_worlds()) + 1}"
    new_world_input.active = True

def on_create_world_click():
    """Create a fresh world with the typed name and start playing."""
    name = (new_world_input.text or "").strip() or f"World {int(time.time())}"
    # sanitize for filename
    safe = "".join(c for c in name if c.isalnum() or c in " _-").strip()
    if not safe:
        safe = f"World_{int(time.time())}"
    new_world_input.enabled = False
    new_world_confirm.enabled = False
    new_world_name_label.enabled = False

    # Reset state to fresh world
    reset_world_state()
    # Save immediately so it appears in the list
    save_world(safe)
    start_game()

def on_delete_world(world_name):
    delete_world(world_name)
    refresh_world_list()

def start_loaded_world(world_name):
    """Load a saved world and enter the game."""
    if load_world_into_game(world_name):
        start_game()

def reset_world_state():
    """Wipe world data, inventory, player position for a fresh world."""
    global hp, selected_slot
    world_data.clear()
    blocks.clear()
    active_chunks.clear()
    loaded_chunk_keys.clear()
    chunk_generation_queue.clear()
    entity_generation_queue.clear()
    queued_chunks.clear()
    chunk_edits.clear()
    for b in list(blocks.values()):
        try: destroy(b)
        except Exception: pass
    blocks.clear()
    for d in list(dropped_items):
        try: destroy(d["entity"])
        except Exception: pass
    dropped_items.clear()

    for i in range(5):
        hotbar[i] = None
    hotbar_counts.clear()
    for i in range(INV_SLOTS):
        inv_slots[i] = None
    selected_slot = 0
    hp = 20
    update_health()

    player.position = Vec3(spawn_x, spawn_y, spawn_z)
    player.air_time = 0
    last_safe_position = Vec3(player.position)

    generate_chunk_data(0, 0)

new_world_button.on_click = on_new_world_click
new_world_confirm.on_click = on_create_world_click

refresh_world_list()

# =========================================================
# PAUSE MENU
# =========================================================

pause_panel = Entity(parent=camera.ui, enabled=False)
Entity(parent=pause_panel, model="quad", position=(0, 0, 0.1),
       scale=(2.2, 2.2), color=rgba(15, 10, 7, 220))
Entity(parent=pause_panel, model="quad", position=(0, 0, 0),
       scale=(0.85, 0.65), color=MENU_PANEL_BORDER)
Entity(parent=pause_panel, model="quad", position=(0, 0, -0.01),
       scale=(0.82, 0.62), color=PANEL_BROWN)
Text(parent=pause_panel, text="GAME PAUSED", origin=(0, 0),
     position=(0, 0.20, -0.02), scale=2, color=TEXT_CREAM)

resume_button = Button(parent=pause_panel, text="Resume",
                       position=(0, 0.06, -0.03), scale=(0.4, 0.08),
                       color=BUTTON_BROWN, highlight_color=BUTTON_HOVER,
                       pressed_color=BUTTON_PRESS)
save_quit_button = Button(parent=pause_panel, text="Save & Quit to Menu",
                          position=(0, -0.04, -0.03), scale=(0.4, 0.08),
                          color=BUTTON_BROWN, highlight_color=BUTTON_HOVER,
                          pressed_color=BUTTON_PRESS)
quit_nosave_button = Button(parent=pause_panel, text="Quit (no save)",
                            position=(0, -0.14, -0.03), scale=(0.4, 0.08),
                            color=rgb(120, 50, 50),
                            highlight_color=rgb(160, 70, 70),
                            pressed_color=rgb(80, 30, 30))
for b in (resume_button, save_quit_button, quit_nosave_button):
    b.text_entity.color = TEXT_CREAM

# =========================================================
# GAME STATE
# =========================================================

game_started = False
paused = False
current_world_name = None

def start_game():
    global game_started, paused, last_safe_position, inventory_open
    game_started = True
    paused = False
    inventory_open = False
    menu.enabled = False
    pause_panel.enabled = False
    inv_panel.enabled = False
    hud.enabled = True
    player.enabled = True
    player.air_time = 0
    last_safe_position = Vec3(player.position)
    mouse.locked = True
    mouse.visible = False

def toggle_pause():
    global paused
    if not game_started or inventory_open: return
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

def save_and_quit_to_menu():
    global paused, game_started, inventory_open, current_world_name
    if current_world_name:
        save_world(current_world_name)
    paused = False; game_started = False; inventory_open = False
    pause_panel.enabled = False; inv_panel.enabled = False
    hud.enabled = False; menu.enabled = True
    player.enabled = False
    mouse.locked = False; mouse.visible = True
    refresh_world_list()

def quit_to_menu_nosave():
    global paused, game_started, inventory_open
    paused = False; game_started = False; inventory_open = False
    pause_panel.enabled = False; inv_panel.enabled = False
    hud.enabled = False; menu.enabled = True
    player.enabled = False
    mouse.locked = False; mouse.visible = True
    refresh_world_list()

resume_button.on_click = resume_game
save_quit_button.on_click = save_and_quit_to_menu
quit_nosave_button.on_click = quit_to_menu_nosave

# =========================================================
# INPUT
# =========================================================

def input(key):
    global hp, selected_slot
    if not game_started: return
    if key in ("escape", "esc"):
        if inventory_open: toggle_inventory()
        else: toggle_pause()
        return
    if paused: return
    if key == "e":
        toggle_inventory(); return
    if inventory_open: return
    if key in ("1", "2", "3", "4", "5"):
        selected_slot = int(key) - 1
        refresh_hotbar_icons(); return
    if key == "scroll up":
        selected_slot = (selected_slot - 1) % 5
        refresh_hotbar_icons(); return
    if key == "scroll down":
        selected_slot = (selected_slot + 1) % 5
        refresh_hotbar_icons(); return
    if key == "h":
        hp = min(MAX_HP, hp + 2); update_health(); return
    if key == "q":
        item = hotbar[selected_slot]
        if item and remove_item(item, 1):
            spawn_drop(item, player.position + player.forward * 1.5)
        return
    if key in ("left mouse down", "right mouse down"):
        hit = raycast(camera.world_position, camera.forward,
                      distance=6, ignore=[player])
        if not hit.hit or not hasattr(hit.entity, "grid_pos"): return
        if key == "left mouse down": mine_block(hit.entity)
        else: place_block(hit.entity)

# =========================================================
# UPDATE
# =========================================================

chunk_update_timer = 0

def update():
    global chunk_update_timer, last_safe_position
    if game_started and inventory_open and held_item is not None:
        mp = mouse.position
        held_icon.position = (mp.x, mp.y, 0)
        held_count_text.position = (mp.x + 0.02, mp.y - 0.02, 0)
    if not game_started or paused or inventory_open: return
    bedrock_floor.x = player.x
    bedrock_floor.z = player.z
    chunk_update_timer += time.dt
    if chunk_update_timer >= 0.2:
        update_chunks(); chunk_update_timer = 0
    process_chunk_queue()
    process_entity_queue()
    if player.y < WORLD_BOTTOM - 20:
        player.position = Vec3(spawn_x, terrain_height(spawn_x, spawn_z) + 5, spawn_z)
        player.air_time = 0
        last_safe_position = Vec3(player.position)
    for d in list(dropped_items):
        entity = d["entity"]
        if not entity or entity.parent is None:
            dropped_items.remove(d); continue
        entity.y = d["base_y"] + math.sin(time.time() * 3 + d["phase"]) * 0.08
        entity.rotation_y += 90 * time.dt
        distance = math.sqrt((player.x - entity.x)**2 + (player.z - entity.z)**2)
        if distance < 1.4:
            add_item(d["name"], 1)
            destroy(entity)
            dropped_items.remove(d)

# =========================================================
# INITIALIZATION
# =========================================================

refresh_hotbar_icons()
update_health()
refresh_inventory_ui()
refresh_inv_hotbar_ui()

player.enabled = False
mouse.locked = False
mouse.visible = True

app.run()
