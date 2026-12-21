from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController

app = Ursina()

window.title = "PythonCraft"
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = True

Sky()
player = FirstPersonController()

# --- Keep the mouse cursor visible and unlocked so pointing works ---
mouse.visible = True
player.cursor.visible = True
player.mouse_sensitivity = Vec2(40, 40)

# --- Block Definitions ---
BLOCK_TYPES = [
    {'name': 'Grass', 'texture': 'grass.png'},
    {'name': 'Stone', 'texture': 'stone.png'},
    {'name': 'Wood',  'texture': 'wood.png'},
    {'name': 'Brick', 'texture': 'brick.png'},
    {'name': 'Glass', 'texture': 'glass.png'},
]

blocks = {}

def grid_pos(pos):
    return (round(pos.x), round(pos.y), round(pos.z))

def spawn_block(pos, block_index):
    gpos = grid_pos(pos)
    if gpos in blocks:
        return None
    info = BLOCK_TYPES[block_index]
    b = Button(
        color=color.white,
        model='cube',
        position=gpos,
        texture=info['texture'],
        parent=scene,
        origin_y=0.5,
    )
    b.block_index = block_index
    blocks[gpos] = b
    return b

# --- Initial 20x20 Grass Platform ---
for x in range(20):
    for z in range(20):
        spawn_block(Vec3(x, 0, z), 0)

# --- Hotbar UI ---
hotbar_slots = []
slot_size = 0.09
spacing = 0.01
total_width = len(BLOCK_TYPES) * slot_size + (len(BLOCK_TYPES) - 1) * spacing
start_x = -total_width / 2 + slot_size / 2

for i, info in enumerate(BLOCK_TYPES):
    slot = Button(
        parent=camera.ui,
        model='quad',
        scale=(slot_size, slot_size),
        position=(start_x + i * (slot_size + spacing), -0.42),
        color=color.gray,
        texture=info['texture'],
    )
    hotbar_slots.append(slot)

selected_index = 0

def update_hotbar():
    for i, slot in enumerate(hotbar_slots):
        slot.color = color.white if i == selected_index else color.gray
        slot.scale = (slot_size * (1.15 if i == selected_index else 1.0),) * 2

update_hotbar()

# --- Selection Outline (wireframe cube that snaps to hovered block) ---
outline = Entity(
    model='wireframe_cube',
    color=color.black,
    scale=1.01,
    parent=scene,
    origin_y=0.5,
    enabled=False,
    unlit=True,  # keeps the outline pure black regardless of lighting
)

def input(key):
    global selected_index

    # Hotbar selection
    if key in ('1', '2', '3', '4', '5'):
        selected_index = int(key) - 1
        update_hotbar()
        return

    # Find the block currently under the mouse pointer
    target = None
    for b in blocks.values():
        if b.hovered:
            target = b
            break

    if target is None:
        return

    if key == 'left mouse down':
        gpos = grid_pos(target.position)
        if gpos in blocks:
            del blocks[gpos]
            destroy(target)
            outline.enabled = False

    elif key == 'right mouse down':
        new_pos = target.position + mouse.normal
        spawn_block(new_pos, selected_index)

def update():
    # Move the wireframe outline onto whichever block is hovered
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