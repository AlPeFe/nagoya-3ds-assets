extends Node3D
## Interactive Hero Block Pilot Controller (PBR + Vertex Color AO + Alpha-Cutout Foliage + 3 PSX/3DS NPCs)

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunPilot")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var pilot_scene: Node3D = get_node("../PilotScene")
@onready var shop_spills: Node3D = get_node("../ShopSpills")
@onready var status_label: Label = get_node("../HUD/Margin/Panel/StatusLabel")

var target := Vector3(1.8, 1.9, -4.6)
var distance := 14.4
var yaw := -1.36
var pitch := 0.02
var _dragging := false
var _cam_preset := 0
var _time_mode := 0
var _res_mode := 0
var _ambient_t := 0.0
var _noren_nodes: Array[Node3D] = []
var _noren_base_x: Array[float] = []
var _spills: Array[OmniLight3D] = []

func _ready() -> void:
	for c in shop_spills.get_children():
		if c is OmniLight3D:
			_spills.append(c)
	_configure_pilot_materials(pilot_scene)
	_start_npcs()
	_apply_camera_preset(0)
	_apply_lighting(0)

func _configure_pilot_materials(node: Node) -> void:
	if node is Node3D and node.name.contains("Noren"):
		_noren_nodes.append(node as Node3D)
		_noren_base_x.append((node as Node3D).rotation.x)
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					var n := smat.resource_name
					if n.begins_with("Pilot_"):
						# Enable baked glTF COLOR_0 Vertex-Color AO & weathering natively!
						if not n.contains("Shoji") and not n.contains("KissaGlass") and not n.contains("Sign") and not n.contains("Contact_AO"):
							smat.vertex_color_use_as_albedo = true
						if n.contains("ZelkovaLeaf"):
							# Crisp alpha-scissor leaf cards w/ real shadow casting & double-sided leaves!
							smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
							smat.alpha_scissor_threshold = 0.42
							smat.cull_mode = BaseMaterial3D.CULL_DISABLED
						elif n.contains("Noren") or n.contains("Awning"):
							smat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for child in node.get_children():
		_configure_pilot_materials(child)

func _start_npcs() -> void:
	for cname in ["WaitingAdult", "WaitingWoman", "BusGuideNPC"]:
		var ch := get_node_or_null("../" + cname)
		if ch != null:
			_preserve_psx_npc(ch)
			var ap := ch.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if ap != null:
				var anims := ap.get_animation_list()
				if anims.size() > 0:
					var anim := ap.get_animation(anims[0])
					if anim != null:
						anim.loop_mode = Animation.LOOP_LINEAR
					ap.play(anims[0])

func _preserve_psx_npc(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					if smat.resource_name.begins_with("PSX3DS_"):
						smat.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
						if not smat.resource_name.contains("Brass") and not smat.resource_name.contains("Badge"):
							smat.metallic = 0.0
	for child in node.get_children():
		_preserve_psx_npc(child)

func _process(delta: float) -> void:
	_ambient_t += delta
	for i in range(_noren_nodes.size()):
		var phase := float(i) * 1.9
		var freq := 0.95 + float(i % 3) * 0.25
		_noren_nodes[i].rotation.x = _noren_base_x[i] + sin(_ambient_t * freq + phase) * 0.035

	var mx := 0.0
	var mz := 0.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): mx -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): mx += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): mz -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): mz += 1.0
	if mx != 0.0 or mz != 0.0:
		var right := Vector3(cos(yaw), 0.0, -sin(yaw))
		var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
		var mv := (right * mx + fwd * mz).normalized() * 8.5 * delta
		target.x = clampf(target.x + mv.x, -18.0, 18.0)
		target.z = clampf(target.z + mv.z, -10.0, 10.0)
		_update_camera()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clampf(distance * 0.90, 4.0, 34.0)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clampf(distance * 1.10, 4.0, 34.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		yaw -= event.relative.x * 0.006
		pitch = clampf(pitch + event.relative.y * 0.006, 0.01, 1.15)
		_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_1: _apply_lighting(0)
			KEY_2: _apply_lighting(1)
			KEY_3: _apply_lighting(2)
			KEY_C: _apply_camera_preset((_cam_preset + 1) % 3)
			KEY_R: _apply_res((_res_mode + 1) % 3)
			KEY_F11:
				var win := get_window()
				win.mode = Window.MODE_WINDOWED if win.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN

func _apply_camera_preset(p: int) -> void:
	_cam_preset = p
	if p == 0:
		target = Vector3(1.8, 1.9, -4.6)
		distance = 14.2
		yaw = -1.36
		pitch = 0.01
		cam.fov = 36.0
	elif p == 1:
		target = Vector3(0.4, 2.4, -4.4)
		distance = 22.0
		yaw = -0.74
		pitch = 0.36
		cam.fov = 36.0
	else:
		target = Vector3(-2.6, 1.8, -5.0)
		distance = 7.4
		yaw = -0.82
		pitch = 0.08
		cam.fov = 38.0
	_update_camera()
	_refresh_hud()

func _update_camera() -> void:
	var off := Vector3(sin(yaw) * cos(pitch) * distance, sin(pitch) * distance, cos(yaw) * cos(pitch) * distance)
	cam.global_position = target + off
	cam.look_at(target, Vector3.UP)

func _apply_lighting(m: int) -> void:
	_time_mode = m
	var env: Environment = world_env.environment
	var sky: PanoramaSkyMaterial = env.sky.sky_material
	if m == 0:
		sky.energy_multiplier = 0.85
		env.ambient_light_energy = 0.52
		sun.light_energy = 1.25
		sun.light_color = Color(1.0, 0.93, 0.84)
		sun.rotation_degrees = Vector3(-28.0, -38.0, 0.0)
		for s in _spills: s.light_energy = 0.55
	elif m == 1:
		sky.energy_multiplier = 0.55
		env.ambient_light_energy = 0.36
		sun.light_energy = 0.95
		sun.light_color = Color(1.0, 0.58, 0.32)
		sun.rotation_degrees = Vector3(-12.0, -50.0, 0.0)
		for s in _spills: s.light_energy = 1.65
	else:
		sky.energy_multiplier = 0.14
		env.ambient_light_energy = 0.20
		sun.light_energy = 0.18
		sun.light_color = Color(0.45, 0.58, 0.88)
		sun.rotation_degrees = Vector3(-48.0, -24.0, 0.0)
		for s in _spills: s.light_energy = 2.60
	_refresh_hud()

func _apply_res(r: int) -> void:
	_res_mode = r
	var win := get_window()
	if r == 0:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
		win.content_scale_size = Vector2i(1920, 1080)
	elif r == 1:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
		win.content_scale_size = Vector2i(1280, 720)
	else:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
		win.content_scale_size = Vector2i(400, 240)
	_refresh_hud()

func _refresh_hud() -> void:
	if status_label == null: return
	var tnames := ["Tarde Nublada", "Ocaso", "Noche"]
	var cnames := ["Paseo Calle", "3/4 Piloto", "Detalle Fachada"]
	var rnames := ["1080p", "720p HD", "400x240 3DS"]
	status_label.text = "栄町パイロット  |  %s  |  Cám: %s  |  %s  |  [1-3] Luz  [C] Cám  [R] Res  [F11]" % [tnames[_time_mode], cnames[_cam_preset], rnames[_res_mode]]
