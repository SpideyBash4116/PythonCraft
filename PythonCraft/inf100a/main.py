from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import math, random, time, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def tex(filename):
    path = os.path.join(BASE_DIR, filename)
    if os.path.exists(path):
        print("ICON FOUND:", path)
        return filename
    print("ICON MISSING:", path)
    return None

icon_path = os.path.expanduser('~/Desktop/Programs/Python Projects/PythonCraft').replace('\\', '/')

app = Ursina(icon=icon_path)

window.title = "PythonCraft - Survival"
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = True

Sky()
player = FirstPersonController()
player.speed = 8
player.jump_height = 1.9

mouse.visible = True
player.cursor.visible = True
player.mouse_sensitivity = Vec2(40, 40)

# =========================================================
# BLOCK TYPES
# =========================================================
BLOCK_TYPES = [
    {'name': 'Grass',         'texture': 'grass.png', 'hardness': 1.0, 'drop': 'Grass'},
    {'name': 'Stone',         'texture': 'stone.png', 'hardness': 2.5, 'drop': 'Stone'},
    {'name': 'Wood',          'texture': 'wood.png',  'hardness': 2.0, 'drop': 'Wood'},
    {'name': 'Water',         'texture': 'water.png', 'hardness': 999, 'drop': None},
    {'name': 'Leaves',        'texture': 'leaf.png', 'hardness': 0.5, 'drop': 'Leaves'},
    {'name': 'CraftingTable', 'texture': 'table.png',  'hardness': 1.5, 'drop': 'CraftingTable'},
    {'name': 'Dirt',          'texture': 'dirt.png', 'hardness': 1.0, 'drop': 'Dirt'},
    {'name': 'Planks',        'texture': 'planks.png',  'hardness': 1.2, 'drop': 'Planks'},  # <-- NEW (index 7)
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
    u = _fade(xf); v = _fade(yf)
    aa = _perm[_perm[xi] + yi]
    ab = _perm[_perm[xi] + yi + 1]
    ba = _perm[_perm[xi + 1] + yi]
    bb = _perm[_perm[xi + 1] + yi + 1]
    x1 = _lerp(_grad(aa, xf, yf), _grad(ba, xf - 1, yf), u)
    x2 = _lerp(_grad(ab, xf, yf - 1), _grad(bb, xf - 1, yf - 1), u)
    return _lerp(x1, x2, v)

def terrain_height(wx, wz):
    n1 = perlin(wx * 0.055, wz * 0.055) * 4.0
    n2 = perlin(wx * 0.13,  wz * 0.13)  * 1.5
    n3 = perlin(wx * 0.29,  wz * 0.29)  * 0.5
    return max(2, int(round(5 + n1 + n2 + n3)))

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
WORLD_MAX =  WORLD_CHUNKS * CHUNK_SIZE // 2
SEA_LEVEL = 3
MAX_LOADED_CHUNKS = 4

active_chunks = {}
chunk_edits   = {}
blocks        = {}

def world_to_chunk(wx, wz): return (wx // CHUNK_SIZE, wz // CHUNK_SIZE)
def in_world(wx, wz): return WORLD_MIN <= wx < WORLD_MAX and WORLD_MIN <= wz < WORLD_MAX
def grid_pos(pos): return (round(pos.x), round(pos.y), round(pos.z))

def spawn_block(gpos, block_index, record_edit=True):
    if gpos in blocks:
        return None
    info = BLOCK_TYPES[block_index]
    color_tint = color.rgba(90, 160, 255, 200) if block_index == 3 else color.white
    b = Button(
        color=color_tint,
        model='cube',
        position=gpos,
        texture=info['texture'],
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
# INVENTORY & ITEMS
# =========================================================
ITEM_DEFS = {
    'Grass':         {'type': 'block', 'block_idx': 0, 'color': color.green,  'icon': tex('grass.png') or tex('grass_icon.png')},
    'Stone':         {'type': 'block', 'block_idx': 1, 'color': color.gray,   'icon': tex('stone.png') or tex('stone_icon.png')},
    'Wood':          {'type': 'block', 'block_idx': 2, 'color': color.brown,  'icon': tex('wood.png') or tex('wood_icon.png')},
    'CraftingTable': {'type': 'block', 'block_idx': 5, 'color': color.orange, 'icon': tex('table.png') or tex('table_icon.png')},
    'Dirt':          {'type': 'block', 'block_idx': 6, 'color': color.rgb(120, 80, 40), 'icon': tex('dirt.png') or tex('dirt_icon.png')},
    'Leaves':        {'type': 'block', 'block_idx': 4, 'color': color.green,  'icon': tex('leaf.png') or tex('leaf_icon.png')},
    'Planks':        {'type': 'block', 'block_idx': 7, 'color': color.rgb(200, 150, 90), 'icon': tex('planks.png') or tex('planks_icon.png')},
    'Stick':         {'type': 'item',  'color': color.rgb(150, 110, 60), 'icon': tex('stick.png') or tex('stick_icon.png')},
    'Axe':           {'type': 'tool',  'tool': 'axe',     'color': color.rgb(180, 140, 90), 'icon': tex('axe.png') or tex('axe_icon.png')},
    'Pickaxe':       {'type': 'tool',  'tool': 'pickaxe', 'color': color.rgb(160, 160, 170),'icon': tex('pickaxe.png') or tex('pickaxe_icon.png')},
    'Sword':         {'type': 'tool',  'tool': 'sword',   'color': color.rgb(220, 220, 240),'icon': tex('sword.png') or tex('sword_icon.png')},
}

inventory = {}
hotbar = [None] * 5
selected_slot = 0
inventory_open = False

def add_item(name, count=1):
    if name not in ITEM_DEFS:
        return
    inventory[name] = inventory.get(name, 0) + count
    auto_assign_hotbar()
    refresh_hotbar_icons()
    refresh_inventory_ui()

def remove_item(name, count=1):
    if inventory.get(name, 0) < count:
        return False
    inventory[name] -= count
    if inventory[name] <= 0:
        del inventory[name]
        for i in range(5):
            if hotbar[i] == name:
                hotbar[i] = None
    refresh_hotbar_icons()
    refresh_inventory_ui()
    return True

def has_item(name, count=1):
    return inventory.get(name, 0) >= count

def auto_assign_hotbar():
    for name, count in inventory.items():
        if count > 0 and name not in hotbar:
            for i in range(5):
                if hotbar[i] is None:
                    hotbar[i] = name
                    break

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

    # 1. Border/background frame (behind everything)
    frame = Entity(
        parent=camera.ui,
        model='quad',
        scale=(slot_size + 0.014, slot_size + 0.014),
        position=(x, -0.42),
        color=color.black,
        z=0.02,
    )

    # 2. Slot background (gray when empty)
    bg = Entity(
        parent=camera.ui,
        model='quad',
        scale=(slot_size, slot_size),
        position=(x, -0.42),
        color=color.dark_gray,
        z=0.01,
    )

    # 3. Icon entity — always in front (z=0), white color so texture isn't tinted
    icon = Entity(
        parent=camera.ui,
        model='quad',
        scale=(slot_size * 0.9, slot_size * 0.9),
        position=(x, -0.42),
        color=color.white,
        texture=None,
        z=0.0,
    )

    # 4. Stack count text in bottom-right
    count_text = Text(
        parent=camera.ui,
        text='',
        position=(x + slot_size/2 - 0.008, -0.46),
        scale=0.75,
        color=color.white,
        origin=(0.5, -0.5),
        z=-0.01,
    )

    hotbar_slots.append({'bg': bg, 'icon': icon, 'count': count_text})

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
            s['count'].text = str(inventory.get(item, 0))

        # selected slot highlight
        factor = 1.12 if i == selected_slot else 1.0
        s['bg'].scale = (slot_size * factor,) * 2
        s['icon'].scale = (slot_size * 0.9 * factor,) * 2

refresh_hotbar_icons()

# =========================================================
# HEARTS
# =========================================================
MAX_HEARTS = 10
HEART_SIZE = 0.035
HEART_SPACING = 0.008
hearts = []
heart_container = Entity(parent=camera.ui, position=(-0.78, 0.45))

for i in range(MAX_HEARTS):
    h = Entity(parent=heart_container, model='quad', color=color.red,
               scale=(HEART_SIZE, HEART_SIZE),
               position=(i * (HEART_SIZE + HEART_SPACING), 0))
    hearts.append(h)

hp = 20
heal_cooldown = 0.0

def update_hearts():
    for i, heart in enumerate(hearts):
        needed_full = (i + 1) * 2
        if hp >= needed_full:
            heart.color = color.red
            heart.scale = (HEART_SIZE, HEART_SIZE)
        elif hp == needed_full - 1:
            heart.color = color.rgb(160, 0, 0)
            heart.scale = (HEART_SIZE * 0.6, HEART_SIZE)
        else:
            heart.color = color.rgb(50, 50, 50)
            heart.scale = (HEART_SIZE, HEART_SIZE)

update_hearts()

# =========================================================
# INVENTORY / CRAFTING UI
# =========================================================
inv_panel = Entity(parent=camera.ui, enabled=False)
Entity(parent=inv_panel, model='quad', color=color.black90, scale=(0.75, 0.65), z=0.1)
inv_title = Text(parent=inv_panel, text='INVENTORY (E to close)', position=(0, 0.29), origin=(0, 0), scale=1.1, color=color.white)
inv_list_text = Text(parent=inv_panel, text='', position=(-0.33, 0.22), origin=(-0.5, 0.5), scale=0.85, color=color.white)
craft_title = Text(parent=inv_panel, text='CRAFTING', position=(0.12, 0.22), origin=(0, 0.5), scale=1.0, color=color.yellow)

RECIPES = [
    ('Planks',        4, {'Wood': 1}, False),
    ('Stick',         4, {'Planks': 2}, False),
    ('CraftingTable', 1, {'Planks': 4}, False),
    ('Axe',           1, {'Planks': 3, 'Stick': 2}, True),
    ('Pickaxe',       1, {'Planks': 3, 'Stick': 2}, True),
    ('Sword',         1, {'Planks': 2, 'Stick': 1}, True),
]

crafting_table_nearby = False

def refresh_inventory_ui():
    if not inventory:
        inv_list_text.text = "(empty)"
    else:
        lines = [f"{k}: {v}" for k, v in sorted(inventory.items())]
        inv_list_text.text = "\n".join(lines)

def craft(result, count, ingredients, needs_table):
    if needs_table and not crafting_table_nearby:
        inv_title.text = "Need to look at a Crafting Table!"
        return
    for ing_name, ing_count in ingredients.items():
        if not has_item(ing_name, ing_count):
            inv_title.text = f"Missing {ing_name}"
            return
    for ing_name, ing_count in ingredients.items():
        remove_item(ing_name, ing_count)
    add_item(result, count)
    inv_title.text = f"Crafted {result} x{count}"
    refresh_inventory_ui()

for idx, (res, cnt, ing, needs_table) in enumerate(RECIPES):
    y = 0.14 - idx * 0.075
    ing_str = ", ".join(f"{v} {k}" for k, v in ing.items())
    Button(
        parent=inv_panel,
        model='quad',
        scale=(0.36, 0.06),
        position=(0.13, y),
        color=color.dark_gray,
        text=f"{res} x{cnt}  <-  {ing_str}" + (" [Table]" if needs_table else ""),
        text_size=0.75,
        on_click=lambda r=res, c=cnt, i=ing, t=needs_table: craft(r, c, i, t)
    )

refresh_inventory_ui()

# =========================================================
# SELECTION OUTLINE
# =========================================================
outline = Entity(model='wireframe_cube', color=color.yellow, scale=1.01,
                 parent=scene, origin_y=0.5, enabled=False, unlit=True)

# =========================================================
# INVENTORY OPEN/CLOSE (FREEZES CAMERA)
# =========================================================
def toggle_inventory():
    global inventory_open
    inventory_open = not inventory_open
    inv_panel.enabled = inventory_open

    if inventory_open:
        # Freeze player movement and camera rotation
        player.enabled = False
        player.cursor.visible = True
        mouse.locked = False
        mouse.visible = True
        refresh_inventory_ui()
        inv_title.text = "CRAFTING TABLE" if crafting_table_nearby else "INVENTORY (E to close)"
    else:
        # Resume player movement and re-lock cursor for FPS look
        player.enabled = True
        player.cursor.visible = True
        mouse.locked = True
        mouse.visible = False

# =========================================================
# INPUT
# =========================================================
def input(key):
    global selected_slot, hp, heal_cooldown

    if key == 'e':
        toggle_inventory()
        return

    # Block world interactions while inventory is open
    if inventory_open:
        return

    if key in ('1', '2', '3', '4', '5'):
        selected_slot = int(key) - 1
        refresh_hotbar_icons()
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
        gpos = target.grid_pos
        if gpos in blocks:
            block_idx = target.block_index
            info = BLOCK_TYPES[block_idx]

            del blocks[gpos]
            cx, cz = world_to_chunk(gpos[0], gpos[2])
            active_chunks.get((cx, cz), {}).pop(gpos, None)
            chunk_edits.setdefault((cx, cz), {})[gpos] = None
            destroy(target)
            outline.enabled = False

            drop_name = info.get('drop')
            if drop_name:
                add_item(drop_name, 1)

    elif key == 'right mouse down':
        item = hotbar[selected_slot]
        if item is None:
            return
        idef = ITEM_DEFS.get(item, {})
        if idef.get('type') == 'block' and inventory.get(item, 0) > 0:
            new_pos = target.position + mouse.normal
            new_gpos = grid_pos(new_pos)
            if in_world(new_gpos[0], new_gpos[2]) and new_gpos[1] >= 0:
                if spawn_block(new_gpos, idef['block_idx']):
                    remove_item(item, 1)

# =========================================================
# UPDATE
# =========================================================
last_y = player.y
fall_speed = 0.0
regen_timer = 0.0

def update():
    global hp, last_y, fall_speed, regen_timer, heal_cooldown, crafting_table_nearby

    update_chunks()

    margin = 1.0
    if player.x < WORLD_MIN + margin: player.x = WORLD_MIN + margin
    if player.x > WORLD_MAX - margin: player.x = WORLD_MAX - margin
    if player.z < WORLD_MIN + margin: player.z = WORLD_MIN + margin
    if player.z > WORLD_MAX - margin: player.z = WORLD_MAX - margin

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

    crafting_table_nearby = (target is not None and target.block_index == 5)

app.run()
