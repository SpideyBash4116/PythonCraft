from ursina import*
from ursina.prefabs.first_person_controller import FirstPersonController

app = Ursina()
player = FirstPersonController()
Sky()

boxes=[]

for i in range(20):
	for j in range(20):
		box = Button(color=color.white, model='cube', position=(j, 0, i), texture='grass.png', parent=scene, origin_y=0.6)
		boxes.append(box)

def input(key):
	for box in boxes:
		if box.hovered:
			if key == '1':
				new = Button(color=color.white, model='cube', position= box.position+mouse.normal, texture='grass.png', parent=scene, origin_y=0.6)
			if key == '2':
				new = Button(color=color.white, model='cube', position= box.position+mouse.normal, texture='stone.png', parent=scene, origin_y=0.6)
			if key == '3':
				new = Button(color=color.white, model='cube', position= box.position+mouse.normal, texture='wood.png', parent=scene, origin_y=0.6)
			if key == 'left mouse down':
				boxes.remove(box)
				destroy(box)


app.run()
