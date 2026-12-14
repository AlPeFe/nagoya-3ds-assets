extends Node3D
## Interactive Pokemon 3DS-style Japanese Street camera & lighting controller.
## Plays comfortably at native 1080p while preserving clean 3DS art style (no harsh post-filters).
##
## Controls:
##   Left-drag   : Orbit camera
##   WASD/Arrows : Pan along the street
##   Scroll      : Zoom in / out
##   1 / 2 / 3   : Daylight (balanced) / Sunset (Lumiose) / Night
##   C           : Switch camera preset (Overworld 3/4 <-> Street Level)
##   R           : Cycle resolution (1080p Native -> 720p 3DS HD -> 400x240 3DS Retro)
##   F11         : Toggle fullscreen

@export var target: Vector3 = Vector3(0.3, 2.7, -4.9)
@export var distance: float = 21.5
@export var yaw: float = -0.62
@export var pitch: float = 0.42
@export var pan_speed: float = 7.5

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../Sun3DS")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var lamp_l: OmniLight3D = get_node("../LampLeft")
@onready var lamp_m: OmniLight3D = get_node("../LampMid")
@onready var lamp_r: OmniLight3D = get_node("../LampRight")
@onready var shop_glow: OmniLight3D = get_node("../ShopGlow")
@onready var scene_root: Node3D = get_node("../PokemonJPScene")
@onready var status_label: Label = get_node("../HUD/Margin/Panel/StatusLabel")

var _dragging := false
var _res_mode := 0     # 0 = 1080p Native, 1 = 720p 3DS HD, 2 = 400x240 3DS Retro
var _time_mode := 0    # 0 = Day, 1 = Sunset, 2 = Night
var _cam_preset := 0   # 0 = Overworld 3/4, 1 = Street Level
var _emissive_mats: Array[StandardMaterial3D] = []

func _ready() -> void:
	_collect_emissive_materials(scene_root)
	_apply_resolution_mode(0)
	_apply_camera_preset(0)
	_apply_lighting(0)

func _collect_emissive_materials(node: Node) -> void:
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
		_collect_emissive_materials(child)

func _set_scene_emission(win_e: float, lantern_e: float, vend_e: float, bus_e: float) -> void:
	for mat in _emissive_mats:
		if mat.resource_name == "PKM_Lantern_Glow":
			mat.emission_energy_multiplier = lantern_e
		elif mat.resource_name == "PKM_Vending_Glow":
			mat.emission_energy_multiplier = vend_e
		elif mat.resource_name.begins_with("NagoyaBus"):
			mat.emission_energy_multiplier = bus_e
		else:
			mat.emission_energy_multiplier = win_e

func _process(delta: float) -> void:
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
		target.x = clamp(target.x + delta_move.x, -12.0, 12.0)
		target.z = clamp(target.z + delta_move.z, -10.5, 4.0)
		_update_camera()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clamp(distance * 0.90, 6.0, 36.0)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clamp(distance * 1.10, 6.0, 36.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		yaw -= event.relative.x * 0.0065
		pitch = clamp(pitch + event.relative.y * 0.0065, 0.03, 1.15)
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
				_apply_camera_preset(1 - _cam_preset)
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
	if preset == 0:  # Sun & Moon 3/4 Overworld
		target = Vector3(0.3, 2.7, -4.9)
		distance = 22.0
		yaw = -0.64
		pitch = 0.42
		cam.fov = 38.0
	else:            # X & Y Lumiose Street-Level
		target = Vector3(1.2, 2.55, -5.4)
		distance = 14.0
		yaw = -0.78
		pitch = 0.08
		cam.fov = 42.0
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
	if mode == 0:    # Comfortable crisp 1080p native (clean 3DS art style, no harsh filter)
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
		win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
		win.content_scale_size = Vector2i(1920, 1080)
		status_label.add_theme_font_size_override("font_size", 18)
	elif mode == 1:  # Softer 720p 3DS HD
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
		win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
		win.content_scale_size = Vector2i(1280, 720)
		status_label.add_theme_font_size_override("font_size", 14)
	else:            # Original 3DS 400x240 retro preview
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
		win.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
		win.content_scale_size = Vector2i(400, 240)
		status_label.add_theme_font_size_override("font_size", 9)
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
		sun.rotation_degrees = Vector3(-46.0, -36.0, 0.0)
		sky_mat.sky_top_color = Color(0.16, 0.46, 0.86)
		sky_mat.sky_horizon_color = Color(0.54, 0.76, 0.92)
		sky_mat.ground_bottom_color = Color(0.22, 0.28, 0.34)
		sky_mat.ground_horizon_color = Color(0.46, 0.60, 0.72)
		sky_mat.sky_energy_multiplier = 0.72
		env.fog_light_color = Color(0.58, 0.75, 0.90)
		env.fog_density = 0.004
		lamp_l.light_energy = 0.0
		lamp_m.light_energy = 0.0
		lamp_r.light_energy = 0.0
		shop_glow.light_energy = 0.0
		_set_scene_emission(0.06, 0.05, 0.14, 0.55)
	elif mode == 1:  # Lumiose Coral-Amber Sunset
		env.tonemap_exposure = 0.90
		env.ambient_light_color = Color(0.46, 0.34, 0.44)
		env.ambient_light_energy = 0.34
		sun.light_energy = 0.74
		sun.light_color = Color(1.0, 0.56, 0.32)
		sun.shadow_opacity = 0.68
		sun.rotation_degrees = Vector3(-20.0, -50.0, 0.0)
		sky_mat.sky_top_color = Color(0.26, 0.20, 0.42)
		sky_mat.sky_horizon_color = Color(0.92, 0.50, 0.34)
		sky_mat.ground_bottom_color = Color(0.12, 0.10, 0.16)
		sky_mat.ground_horizon_color = Color(0.40, 0.25, 0.28)
		sky_mat.sky_energy_multiplier = 0.74
		env.fog_light_color = Color(0.66, 0.40, 0.34)
		env.fog_density = 0.0085
		lamp_l.light_energy = 1.65
		lamp_m.light_energy = 1.85
		lamp_r.light_energy = 1.65
		shop_glow.light_energy = 1.35
		_set_scene_emission(1.15, 1.60, 0.65, 1.35)
	else:  # Quiet Japanese Town Night
		env.tonemap_exposure = 0.96
		env.ambient_light_color = Color(0.14, 0.20, 0.34)
		env.ambient_light_energy = 0.32
		sun.light_energy = 0.18
		sun.light_color = Color(0.46, 0.60, 0.90)
		sun.shadow_opacity = 0.75
		sun.rotation_degrees = Vector3(-52.0, -25.0, 0.0)
		sky_mat.sky_top_color = Color(0.03, 0.05, 0.12)
		sky_mat.sky_horizon_color = Color(0.09, 0.13, 0.24)
		sky_mat.ground_bottom_color = Color(0.02, 0.03, 0.06)
		sky_mat.ground_horizon_color = Color(0.06, 0.08, 0.14)
		sky_mat.sky_energy_multiplier = 0.66
		env.fog_light_color = Color(0.07, 0.10, 0.18)
		env.fog_density = 0.011
		lamp_l.light_energy = 2.6
		lamp_m.light_energy = 2.9
		lamp_r.light_energy = 2.6
		shop_glow.light_energy = 2.1
		_set_scene_emission(1.55, 2.10, 0.90, 1.80)
	_refresh_hud()

func _refresh_hud() -> void:
	if status_label == null:
		return
	var times := ["Día", "Atardecer", "Noche"]
	var cams := ["3/4 Mapa", "Calle"]
	var res_names := ["1080p", "720p HD", "400x240 3DS"]
	status_label.text = "Nagoya 3DS  |  %s  |  Cám: %s  |  %s  |  [1/2/3] Luz  [C] Cám  [R] Res  [F11] Pantalla  [WASD/Ratón]" % [times[_time_mode], cams[_cam_preset], res_names[_res_mode]]
