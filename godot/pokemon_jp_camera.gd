extends Node3D
## Interactive Pokemon 3DS-style Japanese Street camera & lighting controller.
## Controls:
##   Left-drag  : Orbit camera
##   Scroll     : Zoom in / out
##   1 / 2 / 3  : Daylight (Sun & Moon) / Sunset (Lumiose) / Night
##   C          : Switch camera preset (Overworld 3/4 <-> Street Level)
##   R          : Toggle native Nintendo 3DS resolution (400x240) vs 2x (800x480)

@export var target: Vector3 = Vector3(0.3, 2.7, -4.9)
@export var distance: float = 21.5
@export var yaw: float = -0.62
@export var pitch: float = 0.42

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../Sun3DS")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var lamp_l: OmniLight3D = get_node("../LampLeft")
@onready var lamp_m: OmniLight3D = get_node("../LampMid")
@onready var lamp_r: OmniLight3D = get_node("../LampRight")
@onready var shop_glow: OmniLight3D = get_node("../ShopGlow")
@onready var status_label: Label = get_node("../HUD/Margin/StatusLabel")

var _dragging := false
var _native_3ds := false
var _time_mode := 0   # 0 = Day (Sun & Moon), 1 = Sunset (Lumiose), 2 = Night
var _cam_preset := 0  # 0 = Overworld 3/4, 1 = Street Level

func _ready() -> void:
	_apply_camera_preset(0)
	_apply_lighting(0)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clamp(distance * 0.90, 6.5, 36.0)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clamp(distance * 1.10, 6.5, 36.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		yaw -= event.relative.x * 0.007
		pitch = clamp(pitch + event.relative.y * 0.007, 0.03, 1.15)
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
				_toggle_3ds_resolution()

func _apply_camera_preset(preset: int) -> void:
	_cam_preset = preset
	if preset == 0:  # Sun & Moon 3/4 Overworld
		target = Vector3(0.3, 2.7, -4.9)
		distance = 22.0
		yaw = -0.64
		pitch = 0.42
		cam.fov = 38.0
	else:            # X & Y Lumiose Street-Level
		target = Vector3(1.2, 2.6, -5.4)
		distance = 14.2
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

func _toggle_3ds_resolution() -> void:
	_native_3ds = not _native_3ds
	if _native_3ds:
		get_window().content_scale_size = Vector2i(400, 240)
	else:
		get_window().content_scale_size = Vector2i(800, 480)
	_refresh_hud()

func _apply_lighting(mode: int) -> void:
	_time_mode = mode
	var env: Environment = world_env.environment
	var sky_mat: ProceduralSkyMaterial = env.sky.sky_material

	if mode == 0:  # Sun & Moon Daylight
		sun.light_energy = 1.65
		sun.light_color = Color(1.0, 0.96, 0.88)
		sun.rotation_degrees = Vector3(-48.0, -36.0, 0.0)
		sky_mat.sky_top_color = Color(0.16, 0.48, 0.92)
		sky_mat.sky_horizon_color = Color(0.62, 0.84, 0.98)
		sky_mat.ground_bottom_color = Color(0.24, 0.30, 0.36)
		sky_mat.ground_horizon_color = Color(0.56, 0.70, 0.82)
		env.ambient_light_energy = 0.65
		env.fog_light_color = Color(0.66, 0.82, 0.96)
		env.fog_density = 0.006
		lamp_l.light_energy = 0.35
		lamp_m.light_energy = 0.35
		lamp_r.light_energy = 0.35
		shop_glow.light_energy = 0.45
	elif mode == 1:  # Lumiose Coral-Amber Sunset
		sun.light_energy = 0.95
		sun.light_color = Color(1.0, 0.58, 0.34)
		sun.rotation_degrees = Vector3(-20.0, -50.0, 0.0)
		sky_mat.sky_top_color = Color(0.26, 0.20, 0.42)
		sky_mat.sky_horizon_color = Color(0.95, 0.52, 0.36)
		sky_mat.ground_bottom_color = Color(0.12, 0.10, 0.16)
		sky_mat.ground_horizon_color = Color(0.42, 0.26, 0.28)
		env.ambient_light_energy = 0.42
		env.fog_light_color = Color(0.68, 0.40, 0.34)
		env.fog_density = 0.010
		lamp_l.light_energy = 2.6
		lamp_m.light_energy = 2.8
		lamp_r.light_energy = 2.6
		shop_glow.light_energy = 2.2
	else:  # Quiet Japanese Town Night
		sun.light_energy = 0.22
		sun.light_color = Color(0.46, 0.60, 0.90)
		sun.rotation_degrees = Vector3(-52.0, -25.0, 0.0)
		sky_mat.sky_top_color = Color(0.03, 0.05, 0.12)
		sky_mat.sky_horizon_color = Color(0.09, 0.13, 0.24)
		sky_mat.ground_bottom_color = Color(0.02, 0.03, 0.06)
		sky_mat.ground_horizon_color = Color(0.06, 0.08, 0.14)
		env.ambient_light_energy = 0.24
		env.fog_light_color = Color(0.07, 0.10, 0.18)
		env.fog_density = 0.012
		lamp_l.light_energy = 4.2
		lamp_m.light_energy = 4.5
		lamp_r.light_energy = 4.2
		shop_glow.light_energy = 3.2
	_refresh_hud()

func _refresh_hud() -> void:
	if status_label == null:
		return
	var times := ["Día (Sol/Luna)", "Atardecer (Luminalia)", "Noche"]
	var cams := ["3/4 Mapa", "Calle"]
	var res_txt := "400x240 (3DS)" if _native_3ds else "800x480 (2x)"
	status_label.text = "Nagoya 3DS  |  %s  |  Cám: %s  |  %s  |  [1/2/3] Luz  [C] Cám  [R] 3DS" % [times[_time_mode], cams[_cam_preset], res_txt]
