from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
from pathlib import Path
import math, random, os
from panda3d.core import loadPrcFileData

loadPrcFileData('', 'win-size 1280 720')

app = Ursina()

# --- Asset lookup ---
BASE_DIR = Path(__file__).resolve().parent
_png_lookup = {}
for f in os.listdir(BASE_DIR):
    if f.lower().endswith('.png'):
        _png_lookup[f.lower()] = f

def tex(*candidates):
    for name in candidates:
        key = name.lower()
        if key in _png_lookup:
            return _png_lookup[key]
    return None

window.title = "PyCraft Alpha INF101a"
window.size = (1280, 720)
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = True

if hasattr(window, "cog_button"):
    window.cog_button.enabled = False

window.color = color.rgb(44, 30, 20)
camera.background_color = color.rgb(44, 30, 20)

player = FirstPersonController()
player.speed = 8
player.jump_height = 1.9
player.enabled = False

mouse.visible = True
player.cursor.visible = True
player.mouse_sensitivity = Vec2(40, 40)

# =========================================================
# BLOCK TYPES
# =========================================================
BLOCK_TYPES = [
    {'name': 'Grass', 'texture': tex('grass.png'), 'hardness': 1.0, 'drop': 'Grass', 'fallback': color.green},
    {'name': 'Stone', 'texture': tex('stone.png'), 'hardness': 2.5, 'drop': 'Stone', 'fallback': color.gray},
    {'name': 'Wood', 'texture': tex('wood.png'), 'hardness': 2.0, 'drop': 'Wood', 'fallback': color.brown},
    {'name': 'Water', 'texture': tex('water.png') or tex('stone.png'), 'hardness': 999, 'drop': None, 'fallback': color.rgba(90, 160, 255, 200)},
    {'name': 'Leaves', 'texture': tex('leaf.png', 'leaves.png', 'grass.png'), 'hardness': 0.5, 'drop': 'Leaves', 'fallback': color.green},
    {'name': 'CraftingTable', 'texture': tex('table.png', 'crafting_table.png', 'wood.png'), 'hardness': 1.5, 'drop': 'CraftingTable', 'fallback': color.orange},
    {'name': 'Dirt', 'texture': tex('dirt.png', 'grass.png'), 'hardness': 1.0, 'drop': 'Dirt', 'fallback': color.rgb(120, 80, 40)},
    {'name': 'Planks', 'texture': tex('planks.png', 'wood.png'), 'hardness': 1.2, 'drop': 'Planks', 'fallback': color.rgb(200, 150, 90)},
]

# =========================================================
# PERLIN NOISE
# =========================================================
SEED = 2026
random.seed(SEED)
_perm = list(range(256))
random.shuffle(_perm)
_perm += _perm

def _fade(t): return t*t*t*(t*(t*6 - 15) + 10)
def _lerp(a, b, t): return a + t*(b - a)

def _grad(h, x, y):
    h &= 3
    u = x if h < 2 else y
    v = y if h < 2 else x
    return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)

def perlin(x, y):
    xi = int(math.floor(x)) & 255
    yi = int(math.floor(y)) & 255
    xf = x - math.floor(x)
    yf = y - math.floor(y)
    u = _fade(xf)
    v = _fade(yf)
    aa = _perm[_perm[xi] + yi]
    ab = _perm[_perm[xi] + yi + 1]
    ba = _perm[_perm[xi + 1] + yi]
    bb = _perm[_perm[xi + 1] + yi + 1]
    x1 = _lerp(_grad(aa, xf, yf), _grad(ba, xf - 1, yf), u)
    x2 = _lerp(_grad(ab, xf, yf - 1), _grad(bb, xf - 1, yf - 1), u)
    return _lerp(x1, x2, v)

def terrain_height(wx, wz):
    n1 = perlin(wx * 0.045, wz * 0.045) * 4.0
    n2 = perlin(wx * 0.11, wz * 0.11) * 1.5
    n3 = perlin(wx * 0.27, wz * 0.27) * 0.5
    return max(2, int(round(6 + n1 + n2 + n3)))

def cave_noise(wx, wy, wz):
    return perlin(wx * 0.18 + wy * 0.07, wz * 0.18 - wy * 0.05)

def tree_here(wx, wz):
    return perlin(wx * 0.41 + 50, wz * 0.41 - 50) > 0.48

# =========================================================
# CHUNK / WORLD
# =========================================================
CHUNK_SIZE = 8
WORLD_CHUNKS = 16
WORLD_MIN = -WORLD_CHUNKS * CHUNK_SIZE // 2
WORLD_MAX = WORLD_CHUNKS * CHUNK_SIZE // 2
SEA_LEVEL = 2
MAX_LOADED_CHUNKS = 4

active_chunks = {}
chunk_edits = {}
blocks = {}

def world_to_chunk(wx, wz):
    return (wx // CHUNK_SIZE, wz // CHUNK_SIZE)

def in_world(wx, wz):
    return WORLD_MIN <= wx < WORLD_MAX and WORLD_MIN <= wz < WORLD_MAX

def grid_pos(pos):
    return (round(pos.x), round(pos.y), round(pos.z))

def spawn_block(gpos, block_index, record_edit=True):
    if gpos in blocks:
        return None

    info = BLOCK_TYPES[block_index]
    texture = info['texture']
    col = color.white if texture else info['fallback']

    if block_index == 3:
        col = color.rgba(90, 160, 255, 200)

    b = Button(
        color=col,
        model='cube',
        position=gpos,
        texture=texture,
        parent=scene,
        origin_y=0.5,
    )

    b.block_index = block_index
    b.grid_pos = gpos
    blocks[gpos] = b

    if record_edit:
        cx, cz = world_to_chunk(gpos[0], gpos[2])
        chunk_edits.setdefault((cx, cz), {})[gpos] = block_index

    cx, cz = world_to_chunk(gpos[0], gpos[2])
    active_chunks.setdefault((cx, cz), {})[gpos] = b
    return b

def generate_chunk(cx, cz):
    half = WORLD_CHUNKS // 2

    if cx < -half or cz < -half or cx >= half or cz >= half:
        return

    chunk_key = (cx, cz)

    if chunk_key in active_chunks:
        return

    active_chunks[chunk_key] = {}
    edits = chunk_edits.get(chunk_key, {})

    for lx in range(CHUNK_SIZE):
        for lz in range(CHUNK_SIZE):
            wx = cx * CHUNK_SIZE + lx
            wz = cz * CHUNK_SIZE + lz
            h = terrain_height(wx, wz)

            for wy in range(0, h + 1):
                gpos = (wx, wy, wz)

                if gpos in edits:
                    continue

                if wy < h - 2 and cave_noise(wx, wy, wz) > 0.42:
                    continue

                if wy == h:
                    idx = 0
                elif wy >= h - 2:
                    idx = 6
                else:
                    idx = 1

                spawn_block(gpos, idx, record_edit=False)

            if h < SEA_LEVEL:
                for wy in range(h + 1, SEA_LEVEL + 1):
                    gpos = (wx, wy, wz)

                    if gpos not in blocks and gpos not in edits:
                        spawn_block(gpos, 3, record_edit=False)

            if h >= SEA_LEVEL + 1 and tree_here(wx, wz):
                trunk_h = 4

                for ty in range(1, trunk_h + 1):
                    gpos = (wx, h + ty, wz)

                    if gpos not in blocks and gpos not in edits:
                        spawn_block(gpos, 2, record_edit=False)

                top = h + trunk_h

                for dx in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        for dy in (0, 1):
                            if dx == 0 and dz == 0 and dy == 0:
                                continue

                            gpos = (wx + dx, top + dy, wz + dz)

                            if gpos not in blocks and gpos not in edits:
                                spawn_block(gpos, 4, record_edit=False)

    for gpos, block_idx in edits.items():
        if block_idx is None:
            continue

        if gpos not in blocks:
            spawn_block(gpos, block_idx, record_edit=False)

def unload_chunk(cx, cz):
    chunk = active_chunks.pop((cx, cz), None)

    if not chunk:
        return

    for gpos, b in list(chunk.items()):
        blocks.pop(gpos, None)
        destroy(b)

def update_chunks():
    pcx, pcz = world_to_chunk(int(player.x), int(player.z))
    half = WORLD_CHUNKS // 2
    candidates = []

    for dx in range(-2, 3):
        for dz in range(-2, 3):
            cx, cz = pcx + dx, pcz + dz

            if cx < -half or cz < -half or cx >= half or cz >= half:
                continue

            center_x = cx * CHUNK_SIZE + CHUNK_SIZE / 2
            center_z = cz * CHUNK_SIZE + CHUNK_SIZE / 2
            dist = (center_x - player.x) ** 2 + (center_z - player.z) ** 2
            candidates.append((dist, cx, cz))

    candidates.sort(key=lambda c: c[0])
    desired = {(cx, cz) for _, cx, cz in candidates[:MAX_LOADED_CHUNKS]}

    for key in list(active_chunks.keys()):
        if key not in desired:
            unload_chunk(*key)

    for key in desired:
        if key not in active_chunks:
            generate_chunk(*key)

spawn_h = terrain_height(0, 0)
player.position = Vec3(0, spawn_h + 2.5, 0)
update_chunks()

# =========================================================
# WORLD BARRIERS
# =========================================================
BARRIER_HEIGHT = 100
BARRIER_THICKNESS = 4
BARRIER_FLOOR_Y = -10

world_barriers = []

def create_world_barriers():
    world_barriers.clear()

    center = (WORLD_MIN + WORLD_MAX) / 2
    world_width = WORLD_MAX - WORLD_MIN

    # Four invisible walls around the world.
    walls = [
        (
            (WORLD_MIN - BARRIER_THICKNESS / 2, BARRIER_HEIGHT / 2, center),
            (BARRIER_THICKNESS, BARRIER_HEIGHT, world_width + BARRIER_THICKNESS * 2)
        ),
        (
            (WORLD_MAX + BARRIER_THICKNESS / 2, BARRIER_HEIGHT / 2, center),
            (BARRIER_THICKNESS, BARRIER_HEIGHT, world_width + BARRIER_THICKNESS * 2)
        ),
        (
            (center, BARRIER_HEIGHT / 2, WORLD_MIN - BARRIER_THICKNESS / 2),
            (world_width, BARRIER_HEIGHT, BARRIER_THICKNESS)
        ),
        (
            (center, BARRIER_HEIGHT / 2, WORLD_MAX + BARRIER_THICKNESS / 2),
            (world_width, BARRIER_HEIGHT, BARRIER_THICKNESS)
        ),
    ]

    for position, scale in walls:
        barrier = Entity(
            model='cube',
            position=position,
            scale=scale,
            collider='box',
            visible=False,
            parent=scene
        )
        world_barriers.append(barrier)

    # Invisible floor underneath the entire world.
    floor = Entity(
        model='cube',
        position=(center, BARRIER_FLOOR_Y, center),
        scale=(world_width + 20, 2, world_width + 20),
        collider='box',
        visible=False,
        parent=scene
    )
    world_barriers.append(floor)

create_world_barriers()

# =========================================================
# ITEM DEFS & INVENTORY
# =========================================================
ITEM_DEFS = {
    'Grass': {'type': 'block', 'block_idx': 0, 'color': color.green, 'icon': tex('grass.png')},
    'Stone': {'type': 'block', 'block_idx': 1, 'color': color.gray, 'icon': tex('stone.png')},
    'Wood': {'type': 'block', 'block_idx': 2, 'color': color.brown, 'icon': tex('wood.png')},
    'CraftingTable': {'type': 'block', 'block_idx': 5, 'color': color.orange, 'icon': tex('table.png', 'crafting_table.png')},
    'Dirt': {'type': 'block', 'block_idx': 6, 'color': color.rgb(120, 80, 40), 'icon': tex('dirt.png')},
    'Leaves': {'type': 'block', 'block_idx': 4, 'color': color.green, 'icon': tex('leaf.png', 'leaves.png')},
    'Planks': {'type': 'block', 'block_idx': 7, 'color': color.rgb(200, 150, 90), 'icon': tex('planks.png', 'wood.png')},
    'Stick': {'type': 'item', 'color': color.rgb(150, 110, 60), 'icon': tex('stick.png')},
    'Axe': {'type': 'tool', 'tool': 'axe', 'color': color.rgb(180, 140, 90), 'icon': tex('axe.png')},
    'Pickaxe': {'type': 'tool', 'tool': 'pickaxe', 'color': color.rgb(160, 160, 170), 'icon': tex('pickexe.png', 'pickaxe.png')},
    'Sword': {'type': 'tool', 'tool': 'sword', 'color': color.rgb(220, 220, 240), 'icon': tex('sword.png')},
}

INV_ROWS = 3
INV_COLS = 7
INV_SLOTS = INV_ROWS * INV_COLS
inv_slots = [None] * INV_SLOTS

hotbar = [None] * 5
hotbar_counts = {}
selected_slot = 0
inventory_open = False

def total_count(name):
    c = hotbar_counts.get(name, 0)

    for s in inv_slots:
        if s and s['name'] == name:
            c += s['count']

    return c

def add_item(name, count=1):
    if name not in ITEM_DEFS:
        return

    if name in hotbar:
        hotbar_counts[name] = hotbar_counts.get(name, 0) + count
        refresh_hotbar_icons()
        refresh_inventory_ui()
        return

    for s in inv_slots:
        if s and s['name'] == name:
            s['count'] += count
            refresh_inventory_ui()
            refresh_hotbar_icons()
            return

    for i in range(5):
        if hotbar[i] is None:
            hotbar[i] = name
            hotbar_counts[name] = count
            refresh_hotbar_icons()
            refresh_inventory_ui()
            return

    for s_idx in range(INV_SLOTS):
        if inv_slots[s_idx] is None:
            inv_slots[s_idx] = {'name': name, 'count': count}
            refresh_inventory_ui()
            refresh_hotbar_icons()
            return

    inv_title.text = "Inventory Full!"

def remove_item(name, count=1):
    if name in hotbar and hotbar_counts.get(name, 0) > 0:
        take = min(count, hotbar_counts[name])
        hotbar_counts[name] -= take
        count -= take

        if hotbar_counts[name] <= 0:
            del hotbar_counts[name]

            for i in range(5):
                if hotbar[i] == name:
                    hotbar[i] = None

    if count > 0:
        for s in inv_slots:
            if count <= 0:
                break

            if s and s['name'] == name:
                take = min(count, s['count'])
                s['count'] -= take
                count -= take

                if s['count'] <= 0:
                    s['name'] = None

        for i in range(INV_SLOTS):
            if inv_slots[i] and inv_slots[i]['name'] is None:
                inv_slots[i] = None

    refresh_hotbar_icons()
    refresh_inventory_ui()
    return count == 0

def has_item(name, count=1):
    return total_count(name) >= count

# =========================================================
# DROPPED ITEMS
# =========================================================
dropped_items = []
PICKUP_DISTANCE_XZ = 1.35
DROP_DELAY = 0.5

def spawn_drop(name, pos):
    if name not in ITEM_DEFS:
        return

    info = ITEM_DEFS[name]
    icon_path = info.get('icon')
    base_y = pos.y + 0.35

    if icon_path:
        e = Entity(
            model='cube', texture=icon_path, color=color.white,
            position=Vec3(pos.x, base_y, pos.z), scale=0.28,
            parent=scene, unlit=True
        )
    else:
        e = Entity(
            model='cube', color=info.get('color', color.white),
            position=Vec3(pos.x, base_y, pos.z), scale=0.28,
            parent=scene, unlit=True
        )

    dropped_items.append({
        'entity': e,
        'name': name,
        'base_y': base_y,
        'phase': random.uniform(0, math.tau),
        'spawn_time': time.time(),
    })

def drop_selected_item():
    item = hotbar[selected_slot]

    if item is None or hotbar_counts.get(item, 0) <= 0:
        return

    if remove_item(item, 1):
        drop_pos = Vec3(
            player.x + player.forward.x * 1.5,
            player.y - 1.2,
            player.z + player.forward.z * 1.5
        )

        spawn_drop(item, drop_pos)

        if hotbar_counts.get(item, 0) == 0:
            hotbar[selected_slot] = None

        refresh_hotbar_icons()

# =========================================================
# HOTBAR UI
# =========================================================
hotbar_slots = []
slot_size = 0.11
spacing = 0.012
total_width = 5 * slot_size + 4 * spacing
start_x = -total_width / 2 + slot_size / 2

for i in range(5):
    x = start_x + i * (slot_size + spacing)

    frame = Entity(
        parent=camera.ui, model='quad',
        scale=(slot_size + 0.014, slot_size + 0.014),
        position=(x, -0.42), color=color.black, z=0.02,
    )

    bg = Entity(
        parent=camera.ui, model='quad',
        scale=(slot_size, slot_size),
        position=(x, -0.42), color=color.gray, z=0.01,
    )

    icon = Entity(
        parent=camera.ui, model='quad',
        scale=(slot_size * 0.9, slot_size * 0.9),
        position=(x, -0.42), color=color.clear, texture=None, z=0.0,
    )

    count_text = Text(
        parent=camera.ui, text='',
        position=(x + slot_size/2 - 0.008, -0.46),
        scale=0.75, color=color.white, origin=(0.5, -0.5), z=-0.01,
    )

    hotbar_slots.append({
        'frame': frame,
        'bg': bg,
        'icon': icon,
        'count': count_text
    })

def refresh_hotbar_icons():
    for i, s in enumerate(hotbar_slots):
        item = hotbar[i]

        if item is None:
            s['icon'].texture = None
            s['icon'].color = color.clear
            s['bg'].color = color.gray
            s['count'].text = ''
        else:
            info = ITEM_DEFS[item]
            icon_path = info.get('icon')

            if icon_path:
                s['icon'].texture = icon_path
                s['icon'].color = color.white
                s['bg'].color = color.rgb(40, 40, 40)
            else:
                s['icon'].texture = None
                s['icon'].color = color.clear
                s['bg'].color = info.get('color', color.white)

            s['count'].text = str(hotbar_counts.get(item, 0))

        factor = 1.12 if i == selected_slot else 1.0
        s['bg'].scale = (slot_size * factor,) * 2
        s['icon'].scale = (slot_size * 0.9 * factor,) * 2

# NEW: HOTBAR SLOT SWITCHING
def switch_hotbar_slot(direction):
    global selected_slot

    selected_slot = (selected_slot + direction) % len(hotbar)
    refresh_hotbar_icons()

def select_hotbar_slot(slot):
    global selected_slot

    selected_slot = slot % len(hotbar)
    refresh_hotbar_icons()

# =========================================================
# HEARTS
# =========================================================
MAX_HEARTS = 10
HEART_SIZE = 0.035
HEART_SPACING = 0.008
hearts = []
heart_container = Entity(parent=camera.ui, position=(-0.78, 0.45))
heart_tex = tex('heart.png')

for i in range(MAX_HEARTS):
    h = Entity(
        parent=heart_container, model='quad',
        color=color.red, texture=heart_tex,
        scale=(HEART_SIZE, HEART_SIZE),
        position=(i * (HEART_SIZE + HEART_SPACING), 0),
    )
    hearts.append(h)

hp = 20
heal_cooldown = 0.0

def update_hearts():
    for i, heart in enumerate(hearts):
        needed_full = (i + 1) * 2

        if hp >= needed_full:
            heart.color = color.white if heart_tex else color.red
            heart.scale = (HEART_SIZE, HEART_SIZE)
        elif hp == needed_full - 1:
            heart.color = color.rgb(160, 0, 0)
            heart.scale = (HEART_SIZE * 0.6, HEART_SIZE)
        else:
            heart.color = color.rgb(50, 50, 50)
            heart.scale = (HEART_SIZE, HEART_SIZE)

update_hearts()

# =========================================================
# CRAFTING GRID + INVENTORY UI
# =========================================================
inv_panel = Entity(parent=camera.ui, enabled=False)
Entity(parent=inv_panel, model='quad', color=color.black90, scale=(0.94, 0.72), z=0.1)

inv_title = Text(
    parent=inv_panel, text='INVENTORY (E to close)',
    position=(0, 0.33), origin=(0, 0), scale=1.1, color=color.white
)

craft_grid = []
craft_result = None
grid_slot_size = 0.068
grid_spacing = 0.006

inv_grid_left = -0.42
inv_grid_start_x = inv_grid_left + grid_slot_size / 2
inv_grid_start_y = -0.02

inv_slot_ui = []

for r in range(INV_ROWS):
    for c in range(INV_COLS):
        idx = r * INV_COLS + c
        x = inv_grid_start_x + c * (grid_slot_size + grid_spacing)
        y = inv_grid_start_y - r * (grid_slot_size + grid_spacing)

        Entity(
            parent=inv_panel, model='quad',
            scale=(grid_slot_size + 0.006, grid_slot_size + 0.006),
            position=(x, y), color=color.black, z=0.09
        )

        bg = Button(
            parent=inv_panel, model='quad',
            scale=(grid_slot_size, grid_slot_size),
            position=(x, y), color=color.dark_gray, z=0.08,
            on_click=lambda idx=idx: on_inv_slot_click(idx)
        )

        icon = Entity(
            parent=inv_panel, model='quad',
            scale=(grid_slot_size * 0.85, grid_slot_size * 0.85),
            position=(x, y), color=color.clear, texture=None, z=0.07
        )

        cnt = Text(
            parent=inv_panel, text='',
            position=(x + grid_slot_size/2 - 0.004, y - grid_slot_size/2 + 0.004),
            scale=0.55, color=color.white, origin=(0.5, -0.5), z=0.06
        )

        inv_slot_ui.append({'bg': bg, 'icon': icon, 'count': cnt})

craft_ui_container = None
craft_slots_ui = []
result_slot_ui = None

def rebuild_craft_ui(grid_dim):
    global craft_ui_container, craft_grid, craft_slots_ui, result_slot_ui

    if craft_ui_container is not None:
        destroy(craft_ui_container)

    craft_ui_container = Entity(parent=inv_panel)
    craft_grid = [None] * (grid_dim * grid_dim)
    craft_slots_ui = []

    start_x = -0.36 + grid_slot_size / 2
    start_y = 0.22

    for r in range(grid_dim):
        for c in range(grid_dim):
            idx = r * grid_dim + c
            x = start_x + c * (grid_slot_size + grid_spacing)
            y = start_y - r * (grid_slot_size + grid_spacing)

            Entity(
                parent=craft_ui_container, model='quad',
                scale=(grid_slot_size + 0.006, grid_slot_size + 0.006),
                position=(x, y), color=color.black, z=0.09
            )

            bg = Button(
                parent=craft_ui_container, model='quad',
                scale=(grid_slot_size, grid_slot_size),
                position=(x, y), color=color.rgb(70, 70, 80), z=0.08,
                on_click=lambda idx=idx: on_craft_slot_click(idx)
            )

            icon = Entity(
                parent=craft_ui_container, model='quad',
                scale=(grid_slot_size * 0.85, grid_slot_size * 0.85),
                position=(x, y), color=color.clear, texture=None, z=0.07
            )

            cnt = Text(
                parent=craft_ui_container, text='',
                position=(x + grid_slot_size/2 - 0.004, y - grid_slot_size/2 + 0.004),
                scale=0.55, color=color.white, origin=(0.5, -0.5), z=0.06
            )

            craft_slots_ui.append({'bg': bg, 'icon': icon, 'count': cnt})

    out_x = start_x + grid_dim * (grid_slot_size + grid_spacing) + 0.06
    out_y = start_y - (grid_dim - 1) * (grid_slot_size + grid_spacing) / 2

    Entity(
        parent=craft_ui_container, model='quad',
        scale=(grid_slot_size * 1.2 + 0.006, grid_slot_size * 1.2 + 0.006),
        position=(out_x, out_y), color=color.black, z=0.09
    )

    out_bg = Button(
        parent=craft_ui_container, model='quad',
        scale=(grid_slot_size * 1.2, grid_slot_size * 1.2),
        position=(out_x, out_y), color=color.rgb(90, 80, 50), z=0.08,
        on_click=on_result_slot_click
    )

    out_icon = Entity(
        parent=craft_ui_container, model='quad',
        scale=(grid_slot_size * 1.05, grid_slot_size * 1.05),
        position=(out_x, out_y), color=color.clear, texture=None, z=0.07
    )

    out_cnt = Text(
        parent=craft_ui_container, text='',
        position=(out_x + grid_slot_size*0.55, out_y - grid_slot_size*0.55),
        scale=0.6, color=color.white, origin=(0.5, -0.5), z=0.06
    )

    result_slot_ui = {'bg': out_bg, 'icon': out_icon, 'count': out_cnt}
    refresh_craft_ui()

def check_recipe():
    dim = int(math.sqrt(len(craft_grid)))
    g = craft_grid

    def at(r, c):
        if 0 <= r < dim and 0 <= c < dim:
            return g[r * dim + c]
        return None

    non_empty = [
        (r, c, at(r, c))
        for r in range(dim)
        for c in range(dim)
        if at(r, c) is not None
    ]

    if not non_empty:
        return None

    if len(non_empty) == 1 and non_empty[0][2] == 'Wood':
        return ('Planks', 4)

    if len(non_empty) == 2 and all(item == 'Planks' for _, _, item in non_empty):
        coords = sorted((r, c) for r, c, _ in non_empty)

        if coords[0][1] == coords[1][1] and coords[1][0] - coords[0][0] == 1:
            return ('Stick', 4)

    if len(non_empty) == 4 and all(item == 'Planks' for _, _, item in non_empty):
        coords = sorted((r, c) for r, c, _ in non_empty)
        rows = {r for r, c in coords}
        cols = {c for r, c in coords}

        if len(rows) == 2 and len(cols) == 2:
            return ('CraftingTable', 1)

    if dim == 3:
        if (
            at(0,0) == 'Planks' and at(0,1) == 'Planks' and at(0,2) == 'Planks'
            and at(1,1) == 'Stick' and at(2,1) == 'Stick'
            and len(non_empty) == 5
        ):
            return ('Pickaxe', 1)

        if (
            at(0,0) == 'Planks' and at(0,1) == 'Planks' and at(1,0) == 'Planks'
            and at(1,1) == 'Stick' and at(2,1) == 'Stick'
            and len(non_empty) == 5
        ):
            return ('Axe', 1)

        if (
            at(0,1) == 'Planks' and at(1,1) == 'Planks'
            and at(2,1) == 'Stick' and len(non_empty) == 3
        ):
            return ('Sword', 1)

    return None

def refresh_craft_ui():
    global craft_result

    for i, s in enumerate(craft_slots_ui):
        item = craft_grid[i]

        if item is None:
            s['icon'].texture = None
            s['icon'].color = color.clear
            s['bg'].color = color.rgb(70, 70, 80)
            s['count'].text = ''
        else:
            info = ITEM_DEFS[item]
            icon_path = info.get('icon')

            if icon_path:
                s['icon'].texture = icon_path
                s['icon'].color = color.white
                s['bg'].color = color.rgb(40, 40, 40)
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
        result_slot_ui['bg'].color = color.rgb(90, 80, 50)
        result_slot_ui['count'].text = ''
    else:
        res_name, res_count = res
        info = ITEM_DEFS[res_name]
        icon_path = info.get('icon')

        if icon_path:
            result_slot_ui['icon'].texture = icon_path
            result_slot_ui['icon'].color = color.white
            result_slot_ui['bg'].color = color.rgb(40, 40, 40)
        else:
            result_slot_ui['icon'].texture = None
            result_slot_ui['icon'].color = color.clear
            result_slot_ui['bg'].color = info.get('color', color.white)

        result_slot_ui['count'].text = str(res_count)

def on_craft_slot_click(idx):
    if craft_grid[idx] is not None:
        add_item(craft_grid[idx], 1)
        craft_grid[idx] = None
        refresh_craft_ui()
        return

    item = hotbar[selected_slot]

    if item is None or hotbar_counts.get(item, 0) <= 0:
        return

    if remove_item(item, 1):
        craft_grid[idx] = item

        if hotbar_counts.get(item, 0) == 0:
            hotbar[selected_slot] = None

        refresh_hotbar_icons()
        refresh_craft_ui()

def on_result_slot_click():
    global craft_result

    if craft_result is None:
        return

    res_name, res_count = craft_result

    for i in range(len(craft_grid)):
        if craft_grid[i] is not None:
            craft_grid[i] = None

    add_item(res_name, res_count)
    refresh_craft_ui()
    refresh_hotbar_icons()

def on_inv_slot_click(idx):
    global selected_slot

    slot_data = inv_slots[idx]

    if slot_data is None or slot_data['name'] is None:
        return

    item_name = slot_data['name']
    old_hot = hotbar[selected_slot]
    old_hot_count = hotbar_counts.get(old_hot, 0) if old_hot else 0

    hotbar[selected_slot] = item_name
    hotbar_counts[item_name] = slot_data['count']
    inv_slots[idx] = None

    if old_hot and old_hot_count > 0:
        if old_hot == item_name:
            hotbar_counts[item_name] = old_hot_count + slot_data['count']
        else:
            inv_slots[idx] = {'name': old_hot, 'count': old_hot_count}

    refresh_inventory_ui()
    refresh_hotbar_icons()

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
                s['bg'].color = color.rgb(40, 40, 40)
            else:
                s['icon'].texture = None
                s['icon'].color = color.clear
                s['bg'].color = info.get('color', color.white)

            s['count'].text = str(data['count'])

rebuild_craft_ui(2)
refresh_hotbar_icons()
refresh_inventory_ui()

# =========================================================
# SELECTION OUTLINE
# =========================================================
outline = Entity(
    model='wireframe_cube', color=color.yellow, scale=1.01,
    parent=scene, origin_y=0.5, enabled=False, unlit=True
)

# =========================================================
# IN-GAME VERSION TEXT
# =========================================================
ingame_version = Text(
    parent=camera.ui, text='PythonCraft INF101a',
    position=(-0.78, 0.49), origin=(-0.5, 0.5), scale=0.8,
    color=color.white, enabled=False, z=-0.05
)

heart_container.enabled = False

for s in hotbar_slots:
    s['frame'].enabled = False
    s['bg'].enabled = False
    s['icon'].enabled = False
    s['count'].enabled = False

# =========================================================
# MAIN MENU
# =========================================================
menu_ui = Entity(parent=camera.ui)

menu_bg = Entity(
    parent=menu_ui,
    model='quad',
    texture=tex('dirt.png'),
    color=color.rgb(120, 120, 120),
    scale=(2.2, 1.3),
    position=(0, 0),
    z=0.0,
    unlit=True,
)

t_ver = Text(
    parent=menu_ui, text='PyCraft INF101a',
    position=(-0.78, 0.45), origin=(-0.5, 0.5), scale=0.8,
    color=color.white, z=-0.1
)

t_title = Text(
    parent=menu_ui, text='PYTHONCRAFT',
    position=(0, 0.22), origin=(0, 0), scale=2.8,
    color=color.rgb(230, 230, 230), z=-0.1
)

t_splash = Text(
    parent=menu_ui, text='Alpha!',
    position=(0.32, 0.16), origin=(0, 0), scale=1.1,
    color=color.yellow, z=-0.15
)
t_splash.rotation_z = -18

btn1_border = Entity(
    parent=menu_ui, model='quad', color=color.black,
    scale=(0.514, 0.086), position=(0, 0.02), z=-0.2, unlit=True
)
btn1_face = Entity(
    parent=menu_ui, model='quad', color=color.white,
    scale=(0.50, 0.075), position=(0, 0.02), z=-0.21, unlit=True
)
btn1_text = Text(
    parent=menu_ui, text='Start Game', position=(0, 0.02),
    origin=(0, 0), scale=1.3, color=color.black, z=-0.3
)

btn2_border = Entity(
    parent=menu_ui, model='quad', color=color.black,
    scale=(0.514, 0.086), position=(0, -0.08), z=-0.2, unlit=True
)
btn2_face = Entity(
    parent=menu_ui, model='quad', color=color.white,
    scale=(0.50, 0.075), position=(0, -0.08), z=-0.21, unlit=True
)
btn2_text = Text(
    parent=menu_ui, text='Quit Game', position=(0, -0.08),
    origin=(0, 0), scale=1.3, color=color.black, z=-0.3
)

t_copy = Text(
    parent=menu_ui,
    text="Copyright SpideyBash4116. Please don't sue.",
    position=(0, -0.42), origin=(0, 0), scale=0.75,
    color=color.rgb(180, 180, 180), z=-0.1
)

def main_menu_button_hovered(y_pos):
    mp = mouse.position
    return abs(mp[0]) < 0.26 and abs(mp[1] - y_pos) < 0.04

def start_game():
    global inventory_open, pause_open

    menu_ui.enabled = False
    pause_open = False
    pause_menu_ui.enabled = False
    Sky()
    inventory_open = False
    inv_panel.enabled = False
    player.enabled = True
    mouse.locked = True
    mouse.visible = False
    player.cursor.visible = False
    ingame_version.enabled = True
    heart_container.enabled = True

    for s in hotbar_slots:
        s['frame'].enabled = True
        s['bg'].enabled = True
        s['icon'].enabled = True
        s['count'].enabled = True

# =========================================================
# PAUSE MENU
# =========================================================
pause_open = False
pause_menu_ui = Entity(parent=camera.ui, enabled=False)

pause_bg = Entity(
    parent=pause_menu_ui,
    model='quad',
    color=color.rgba(0, 0, 0, 160),
    scale=(2.2, 1.3),
    position=(0, 0),
    z=0.0,
    unlit=True,
)

t_paused = Text(
    parent=pause_menu_ui, text='Game menu',
    position=(0, 0.22), origin=(0, 0), scale=2.0,
    color=color.white, z=-0.1
)

pbtn_res_border = Entity(
    parent=pause_menu_ui, model='quad', color=color.black,
    scale=(0.514, 0.086), position=(0, 0.02), z=-0.2, unlit=True
)
pbtn_res_face = Entity(
    parent=pause_menu_ui, model='quad', color=color.white,
    scale=(0.50, 0.075), position=(0, 0.02), z=-0.21, unlit=True
)
pbtn_res_text = Text(
    parent=pause_menu_ui, text='Resume Game', position=(0, 0.02),
    origin=(0, 0), scale=1.3, color=color.black, z=-0.3
)

pbtn_quit_border = Entity(
    parent=pause_menu_ui, model='quad', color=color.black,
    scale=(0.514, 0.086), position=(0, -0.08), z=-0.2, unlit=True
)
pbtn_quit_face = Entity(
    parent=pause_menu_ui, model='quad', color=color.white,
    scale=(0.50, 0.075), position=(0, -0.08), z=-0.21, unlit=True
)
pbtn_quit_text = Text(
    parent=pause_menu_ui, text='Quit to Menu', position=(0, -0.08),
    origin=(0, 0), scale=1.3, color=color.black, z=-0.3
)

def pause_button_hovered(y_pos):
    mp = mouse.position
    return abs(mp[0]) < 0.26 and abs(mp[1] - y_pos) < 0.04

def toggle_pause():
    global pause_open

    if menu_ui.enabled:
        return

    if inventory_open:
        toggle_inventory(via_table=False)

    pause_open = not pause_open
    pause_menu_ui.enabled = pause_open

    if pause_open:
        player.enabled = False
        player.cursor.visible = True
        mouse.locked = False
        mouse.visible = True
        ingame_version.enabled = False
        heart_container.enabled = False

        for s in hotbar_slots:
            s['frame'].enabled = False
            s['bg'].enabled = False
            s['icon'].enabled = False
            s['count'].enabled = False
    else:
        player.enabled = True
        player.cursor.visible = False
        mouse.locked = True
        mouse.visible = False
        ingame_version.enabled = True
        heart_container.enabled = True

        for s in hotbar_slots:
            s['frame'].enabled = True
            s['bg'].enabled = True
            s['icon'].enabled = True
            s['count'].enabled = True

def quit_to_menu():
    global pause_open

    pause_open = False
    pause_menu_ui.enabled = False
    player.enabled = False
    mouse.locked = False
    mouse.visible = True
    player.cursor.visible = True
    ingame_version.enabled = False
    heart_container.enabled = False

    for s in hotbar_slots:
        s['frame'].enabled = False
        s['bg'].enabled = False
        s['icon'].enabled = False
        s['count'].enabled = False

    menu_ui.enabled = True

# =========================================================
# INVENTORY OPEN/CLOSE
# =========================================================
def toggle_inventory(via_table=False):
    global inventory_open, crafting_table_nearby, craft_grid

    if menu_ui.enabled:
        return

    inventory_open = not inventory_open
    inv_panel.enabled = inventory_open

    if inventory_open:
        player.enabled = False
        player.cursor.visible = True
        mouse.locked = False
        mouse.visible = True
        crafting_table_nearby = via_table

        for item in list(craft_grid):
            if item is not None:
                add_item(item, 1)

        rebuild_craft_ui(3 if via_table else 2)
        refresh_inventory_ui()
        inv_title.text = "CRAFTING TABLE (3x3)" if via_table else "INVENTORY (2x2 Craft)"
    else:
        for item in list(craft_grid):
            if item is not None:
                add_item(item, 1)

        craft_grid = [None] * len(craft_grid)
        crafting_table_nearby = False
        player.enabled = True
        player.cursor.visible = False
        mouse.locked = True
        mouse.visible = False

# =========================================================
# MINING CLICK TRACKER
# =========================================================
click_progress = {}

def required_clicks(block_idx, tool):
    info = BLOCK_TYPES[block_idx]
    name = info['name']

    if name == 'Water':
        return None

    if name == 'Stone':
        if tool == 'pickaxe':
            return 2
        return None

    if name == 'Wood':
        return 1 if tool == 'axe' else 3

    return 1

def current_tool():
    item = hotbar[selected_slot]

    if item and ITEM_DEFS.get(item, {}).get('type') == 'tool':
        return ITEM_DEFS[item].get('tool')

    return None

# =========================================================
# INPUT
# =========================================================
def input(key):
    global selected_slot, hp, heal_cooldown

    if menu_ui.enabled:
        if key == 'left mouse down':
            if main_menu_button_hovered(0.02):
                start_game()
            elif main_menu_button_hovered(-0.08):
                application.quit()
        return

    if key in ('escape', 'esc'):
        if inventory_open:
            toggle_inventory(via_table=False)
        elif not menu_ui.enabled:
            toggle_pause()
        return

    if pause_menu_ui.enabled:
        if key == 'left mouse down':
            if pause_button_hovered(0.02):
                toggle_pause()
            elif pause_button_hovered(-0.08):
                quit_to_menu()
        return

    if key == 'e':
        toggle_inventory(via_table=False)
        return

    # HOTBAR SWITCHING — works in inventory AND in-game.
    if key in ('1', '2', '3', '4', '5'):
        select_hotbar_slot(int(key) - 1)
        return

    if key == 'scroll up':
        switch_hotbar_slot(-1)
        return

    if key == 'scroll down':
        switch_hotbar_slot(1)
        return

    # Stop other gameplay actions while inventory is open.
    if inventory_open:
        return

    if key == 'q':
        drop_selected_item()
        return

    if key == 'h' and heal_cooldown <= 0:
        hp = min(20, hp + 2)
        heal_cooldown = 1.0
        update_hearts()
        return

    target = None

    for b in blocks.values():
        if b.hovered:
            target = b
            break

    if target is None:
        return

    if key == 'left mouse down':
        block_idx = target.block_index
        info = BLOCK_TYPES[block_idx]
        tool = current_tool()

        req = required_clicks(block_idx, tool)

        if req is None:
            return

        gpos = target.grid_pos
        click_progress[gpos] = click_progress.get(gpos, 0) + 1

        if click_progress[gpos] < req:
            target.scale = Vec3(0.92, 0.92, 0.92)
            invoke(setattr, target, 'scale', Vec3(1, 1, 1), delay=0.08)
            return

        click_progress.pop(gpos, None)
        del blocks[gpos]

        cx, cz = world_to_chunk(gpos[0], gpos[2])
        active_chunks.get((cx, cz), {}).pop(gpos, None)
        chunk_edits.setdefault((cx, cz), {})[gpos] = None

        drop_name = info.get('drop')

        if drop_name:
            spawn_drop(drop_name, target.position)

        destroy(target)
        outline.enabled = False

    elif key == 'right mouse down':
        if target.block_index == 5:
            toggle_inventory(via_table=True)
            return

        item = hotbar[selected_slot]

        if item is None:
            return

        idef = ITEM_DEFS.get(item, {})

        if idef.get('type') == 'block' and hotbar_counts.get(item, 0) > 0:
            new_pos = target.position + mouse.normal
            new_gpos = grid_pos(new_pos)

            if in_world(new_gpos[0], new_gpos[2]) and new_gpos[1] >= 0:
                if spawn_block(new_gpos, idef['block_idx']):
                    remove_item(item, 1)

                    if hotbar_counts.get(item, 0) <= 0:
                        hotbar[selected_slot] = None

                    refresh_hotbar_icons()

# =========================================================
# UPDATE
# =========================================================
last_y = player.y
fall_speed = 0.0
regen_timer = 0.0

def update():
    global hp, last_y, fall_speed, regen_timer, heal_cooldown

    if menu_ui.enabled:
        btn1_face.color = (
            color.rgb(210, 210, 210)
            if main_menu_button_hovered(0.02)
            else color.white
        )

        btn2_face.color = (
            color.rgb(210, 210, 210)
            if main_menu_button_hovered(-0.08)
            else color.white
        )
        return

    if pause_menu_ui.enabled:
        pbtn_res_face.color = (
            color.rgb(210, 210, 210)
            if pause_button_hovered(0.02)
            else color.white
        )

        pbtn_quit_face.color = (
            color.rgb(210, 210, 210)
            if pause_button_hovered(-0.08)
            else color.white
        )
        return

    update_chunks()

    for d in list(dropped_items):
        e = d['entity']

        if not e or e.parent is None:
            dropped_items.remove(d)
            continue

        t = time.time() * 2.5 + d['phase']
        e.y = d['base_y'] + math.sin(t) * 0.08
        e.rotation_y += 90 * time.dt

        if time.time() - d['spawn_time'] < DROP_DELAY:
            continue

        dx = player.x - e.x
        dz = player.z - e.z

        if math.sqrt(dx * dx + dz * dz) < PICKUP_DISTANCE_XZ:
            add_item(d['name'], 1)
            destroy(e)
            dropped_items.remove(d)

    margin = 1.0

    if player.x < WORLD_MIN + margin:
        player.x = WORLD_MIN + margin
    if player.x > WORLD_MAX - margin:
        player.x = WORLD_MAX - margin
    if player.z < WORLD_MIN + margin:
        player.z = WORLD_MIN + margin
    if player.z > WORLD_MAX - margin:
        player.z = WORLD_MAX - margin

    vy = player.y - last_y

    if vy < 0:
        fall_speed = min(fall_speed + (-vy), 30)
    else:
        if fall_speed > 6:
            dmg = int(fall_speed - 6)
            hp = max(0, hp - dmg)
            update_hearts()

        fall_speed = 0

    last_y = player.y

    regen_timer += time.dt

    if regen_timer >= 3.0 and hp < 20:
        hp = min(20, hp + 1)
        update_hearts()
        regen_timer = 0

    if heal_cooldown > 0:
        heal_cooldown -= time.dt

    target = None

    for b in blocks.values():
        if b.hovered:
            target = b
            break

    if target is not None:
        outline.enabled = True
        outline.position = target.position
    else:
        outline.enabled = False

app.run()