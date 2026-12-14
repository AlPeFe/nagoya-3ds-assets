extends Node3D
## Interactive "Sakae-machi Main Street" (Pokemon 3DS Japanese City Main Avenue) controller.
##
## Controls:
##   Left-drag   : Orbit camera
##   WASD/Arrows : Explore along the 60m main avenue
##   Scroll      : Zoom in / out
##   1 / 2 / 3   : Daylight (AgX balanced) / Sunset (Lumiose) / Night
##   C           : Cycle camera (3/4 Avenue -> Street Walk -> Follow Bus)
##   B           : Toggle Nagoya City Bus driving & stopping at the bus stop
##   R           : Cycle resolution (1080p -> 720p HD -> 400x240 3DS)
##   F11         : Toggle fullscreen

@export var target: Vector3 = Vector3(1.5, 2.5, -2.0)
@export var distance: float = 28.0
@export var yaw: float = -0.68
@export var pitch: float = 0.44
@export var pan_speed: float = 10.5

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunTown")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var lamp_group: Node3D = get_node("../StreetLamps")
@onready var scene_root: Node3D = get_node("../MainStreetScene")
@onready var status_label: Label = get_node("../HUD/Margin/Panel/StatusLabel")

var _dragging := false
var _res_mode := 0      # 0 = 1080p, 1 = 720p HD, 2 = 400x240 3DS
var _time_mode := 0     # 0 = Day, 1 = Sunset, 2 = Night
var _cam_preset := 0    # 0 = 3/4 Avenue, 1 = Street Walk, 2 = Follow Bus
var _bus_drive := true
var _bus_node: Node3D = null
var _bus_speed := 0.0
var _bus_wait := 3.0
var _bus_stopped_this_pass := false
var _bus_bob_t := 0.0
var _emissive_mats: Array[StandardMaterial3D] = []
var _lamps: Array[OmniLight3D] = []

const BUS_STOP_X := 1.2
const BUS_MAX_SPEED := 5.2
const BUS_START_X := 25.5
const BUS_END_X := -26.5

func _ready() -> void:
	for child in lamp_group.get_children():
		if child is OmniLight3D:
			_lamps.append(child)
	_collect_scene_refs(scene_root)
	_start_character_idles()
	_apply_resolution_mode(0)
	_apply_camera_preset(0)
	_apply_lighting(0)

func _start_character_idles() -> void:
	for cname in ["WaitingAdult", "WaitingKid", "BusGuideNPC"]:
		var ch := get_node_or_null("../" + cname)
		if ch != null:
			var ap := ch.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if ap != null:
				var anims := ap.get_animation_list()
				if anims.size() > 0:
					var anim := ap.get_animation(anims[0])
					if anim != null:
						anim.loop_mode = Animation.LOOP_LINEAR
					ap.play(anims[0])

func _collect_scene_refs(node: Node) -> void:
	if node is Node3D and node.name.begins_with("NagoyaBus") and not node.name.ends_with("AO"):
		if _bus_node == null:
			_bus_node = node as Node3D
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					if smat.emission_enabled and not _emissive_mats.has(smat):
						_emissive_mats.append(smat)
	for child in node.get_children():
		_collect_scene_refs(child)

func _set_scene_emission(win_e: float, shop_e: float, lantern_e: float, chochin_e: float, bus_e: float) -> void:
	for mat in _emissive_mats:
		var n := mat.resource_name
		if n == "Town_Lantern_Glow":
			mat.emission_energy_multiplier = lantern_e
		elif n == "Town_Chochin_Glow":
			mat.emission_energy_multiplier = chochin_e
		elif n == "Town_Shops_Glow":
			mat.emission_energy_multiplier = shop_e
		elif n.begins_with("NagoyaBus"):
			mat.emission_energy_multiplier = bus_e
		elif n.begins_with("Town_Signal"):
			mat.emission_energy_multiplier = 1.4
		else:
			mat.emission_energy_multiplier = win_e

func _process(delta: float) -> void:
	_update_bus(delta)
	_handle_keyboard_pan(delta)
	if _cam_preset == 2 and _bus_node != null:
		var bp := _bus_node.global_position
		target = target.lerp(Vector3(bp.x, 2.0, bp.z), clamp(delta * 5.0, 0.0, 1.0))
		_update_camera()

func _update_bus(delta: float) -> void:
	if _bus_node == null or not _bus_drive:
		return
	var pos := _bus_node.position
	if _bus_wait > 0.0:
		_bus_wait -= delta
		_bus_speed = move_toward(_bus_speed, 0.0, 6.0 * delta)
	else:
		var dist_to_stop := pos.x - BUS_STOP_X
		if not _bus_stopped_this_pass and dist_to_stop > 0.0 and dist_to_stop < 7.0:
			var desired: float = clampf(dist_to_stop * 0.9, 0.4, BUS_MAX_SPEED)
			_bus_speed = move_toward(_bus_speed, desired, 4.5 * delta)
			if dist_to_stop < 0.25:
				_bus_wait = 4.2
				_bus_stopped_this_pass = true
				_bus_speed = 0.0
		else:
			_bus_speed = move_toward(_bus_speed, BUS_MAX_SPEED, 3.2 * delta)
	pos.x -= _bus_speed * delta
	if pos.x < BUS_END_X:
		pos.x = BUS_START_X
		_bus_stopped_this_pass = false
	_bus_bob_t += delta * (4.0 + _bus_speed * 2.2)
	pos.y = abs(sin(_bus_bob_t)) * (0.015 if _bus_speed > 0.2 else 0.004)
	_bus_node.position = pos

func _handle_keyboard_pan(delta: float) -> void:
	if _cam_preset == 2:
		return
	var move_x := 0.0
	var move_z := 0.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		move_x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		move_x += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		move_z -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		move_z += 1.0
	if move_x != 0.0 or move_z != 0.0:
		var right := Vector3(cos(yaw), 0.0, -sin(yaw))
		var forward := Vector3(sin(yaw), 0.0, cos(yaw))
		var delta_move := (right * move_x + forward * move_z).normalized() * pan_speed * delta
		target.x = clamp(target.x + delta_move.x, -25.0, 24.0)
		target.z = clamp(target.z + delta_move.z, -12.0, 12.0)
		_update_camera()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clamp(distance * 0.90, 5.5, 48.0)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clamp(distance * 1.10, 5.5, 48.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		yaw -= event.relative.x * 0.0065
		pitch = clamp(pitch + event.relative.y * 0.0065, 0.03, 1.18)
		_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_1:
				_apply_lighting(0)
			KEY_2:
				_apply_lighting(1)
			KEY_3:
				_apply_lighting(2)
			KEY_C:
				_apply_camera_preset((_cam_preset + 1) % 3)
			KEY_B:
				_bus_drive = not _bus_drive
				_refresh_hud()
			KEY_R:
				_apply_resolution_mode((_res_mode + 1) % 3)
			KEY_F11:
				var win := get_window()
				if win.mode == Window.MODE_FULLSCREEN:
					win.mode = Window.MODE_WINDOWED
				else:
					win.mode = Window.MODE_FULLSCREEN

func _apply_camera_preset(preset: int) -> void:
	_cam_preset = preset
	if preset == 0:    # Sun & Moon 3/4 Elevated Main Avenue
		target = Vector3(2.5, 2.4, -3.2)
		distance = 31.0
		yaw = -0.68
		pitch = 0.43
		cam.fov = 38.0
	elif preset == 1:  # Lumiose Eye-Level Avenue Walk
		target = Vector3(4.5, 2.4, -3.5)
		distance = 17.5
		yaw = -1.28
		pitch = 0.06
		cam.fov = 44.0
	else:              # Follow Nagoya City Bus
		if _bus_node != null:
			target = Vector3(_bus_node.global_position.x, 2.0, _bus_node.global_position.z)
		distance = 14.5
		yaw = -0.58
		pitch = 0.28
		cam.fov = 40.0
	_update_camera()
	_refresh_hud()

func _update_camera() -> void:
	var offset := Vector3(
		sin(yaw) * cos(pitch) * distance,
		sin(pitch) * distance,
		cos(yaw) * cos(pitch) * distance
	)
	cam.global_position = target + offset
	cam.look_at(target, Vector3.UP)

func _apply_resolution_mode(mode: int) -> void:
	_res_mode = mode
	var win := get_window()
	if mode == 0:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
		win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
		win.content_scale_size = Vector2i(1920, 1080)
		status_label.add_theme_font_size_override("font_size", 18)
	elif mode == 1:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
		win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
		win.content_scale_size = Vector2i(1280, 720)
		status_label.add_theme_font_size_override("font_size", 14)
	else:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
		win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
		win.content_scale_size = Vector2i(400, 240)
		status_label.add_theme_font_size_override("font_size", 8)
	_refresh_hud()

func _apply_lighting(mode: int) -> void:
	_time_mode = mode
	var env: Environment = world_env.environment
	var sky_mat: ProceduralSkyMaterial = env.sky.sky_material
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED

	if mode == 0:  # Balanced Sun & Moon Daylight (zero blown-out whites!)
		env.tonemap_exposure = 0.78
		env.ambient_light_color = Color(0.52, 0.64, 0.82)
		env.ambient_light_energy = 0.30
		sun.light_energy = 0.82
		sun.light_color = Color(1.0, 0.94, 0.84)
		sun.shadow_opacity = 0.56
		sun.rotation_degrees = Vector3(-46.0, -34.0, 0.0)
		sky_mat.sky_top_color = Color(0.16, 0.46, 0.86)
		sky_mat.sky_horizon_color = Color(0.54, 0.76, 0.92)
		sky_mat.ground_bottom_color = Color(0.22, 0.28, 0.34)
		sky_mat.ground_horizon_color = Color(0.46, 0.60, 0.72)
		sky_mat.sky_energy_multiplier = 0.72
		env.fog_light_color = Color(0.58, 0.76, 0.90)
		env.fog_density = 0.0032
		for l in _lamps:
			l.light_energy = 0.0
		_set_scene_emission(0.06, 0.14, 0.05, 0.22, 0.55)
	elif mode == 1:  # Lumiose Coral-Amber Sunset
		env.tonemap_exposure = 0.90
		env.ambient_light_color = Color(0.46, 0.34, 0.44)
		env.ambient_light_energy = 0.34
		sun.light_energy = 0.74
		sun.light_color = Color(1.0, 0.56, 0.32)
		sun.shadow_opacity = 0.66
		sun.rotation_degrees = Vector3(-20.0, -48.0, 0.0)
		sky_mat.sky_top_color = Color(0.26, 0.20, 0.42)
		sky_mat.sky_horizon_color = Color(0.92, 0.50, 0.34)
		sky_mat.ground_bottom_color = Color(0.12, 0.10, 0.16)
		sky_mat.ground_horizon_color = Color(0.40, 0.25, 0.28)
		sky_mat.sky_energy_multiplier = 0.74
		env.fog_light_color = Color(0.66, 0.40, 0.34)
		env.fog_density = 0.0065
		for l in _lamps:
			l.light_energy = 1.65
		_set_scene_emission(1.15, 0.95, 1.60, 1.55, 1.35)
	else:  # Japanese Town Night
		env.tonemap_exposure = 0.96
		env.ambient_light_color = Color(0.14, 0.20, 0.34)
		env.ambient_light_energy = 0.32
		sun.light_energy = 0.18
		sun.light_color = Color(0.46, 0.60, 0.90)
		sun.shadow_opacity = 0.74
		sun.rotation_degrees = Vector3(-52.0, -25.0, 0.0)
		sky_mat.sky_top_color = Color(0.03, 0.05, 0.12)
		sky_mat.sky_horizon_color = Color(0.09, 0.13, 0.24)
		sky_mat.ground_bottom_color = Color(0.02, 0.03, 0.06)
		sky_mat.ground_horizon_color = Color(0.06, 0.08, 0.14)
		sky_mat.sky_energy_multiplier = 0.66
		env.fog_light_color = Color(0.07, 0.10, 0.18)
		env.fog_density = 0.0085
		for l in _lamps:
			l.light_energy = 2.65
		_set_scene_emission(1.55, 1.25, 2.10, 2.00, 1.80)
	_refresh_hud()

func _refresh_hud() -> void:
	if status_label == null:
		return
	var times := ["Día", "Atardecer", "Noche"]
	var cams := ["3/4 Avenida", "Paseo Calle", "Bus NS-355"]
	var res_names := ["1080p", "720p HD", "400x240 3DS"]
	var bus_txt := "ON" if _bus_drive else "PAUSA"
	status_label.text = "栄町大通り Sakae-machi  |  %s  |  Cám: %s  |  Bus: %s  |  %s  |  [1/2/3] Luz  [C] Cám  [B] Bus  [R] Res  [F11]" % [times[_time_mode], cams[_cam_preset], bus_txt, res_names[_res_mode]]
