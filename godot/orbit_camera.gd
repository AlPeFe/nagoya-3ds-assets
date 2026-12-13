extends Node3D
## Interactive 3DS-style camera & lighting controller for the Nagoya street scene.
## Controls:
##   Left-drag  : Orbit camera
##   Scroll     : Zoom in / out
##   1 / 2 / 3  : Late Afternoon / Dusk / Night lighting
##   R          : Toggle native Nintendo 3DS resolution (400x240) vs 2x (800x480)

@export var target: Vector3 = Vector3(0.2, 2.2, -1.8)
@export var distance: float = 17.5
@export var yaw: float = -0.62
@export var pitch: float = 0.20

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunNagoya")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var lamp_l: OmniLight3D = get_node("../StreetLampL")
@onready var lamp_r: OmniLight3D = get_node("../StreetLampR")
@onready var lamp_cafe: OmniLight3D = get_node("../CafeLight")
@onready var status_label: Label = get_node("../HUD/Margin/StatusLabel")

var _dragging := false
var _native_3ds := false
var _time_mode := 0  # 0 = Afternoon, 1 = Dusk, 2 = Night

func _ready() -> void:
	_update_camera()
	_apply_lighting(0)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clamp(distance * 0.90, 6.0, 32.0)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clamp(distance * 1.10, 6.0, 32.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		yaw -= event.relative.x * 0.007
		pitch = clamp(pitch + event.relative.y * 0.007, 0.04, 1.15)
		_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_1:
				_apply_lighting(0)
			KEY_2:
				_apply_lighting(1)
			KEY_3:
				_apply_lighting(2)
			KEY_R:
				_toggle_3ds_resolution()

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

	if mode == 0:  # Serious Late Afternoon
		sun.light_energy = 1.65
		sun.light_color = Color(1.0, 0.84, 0.68)
		sun.rotation_degrees = Vector3(-32.0, -35.0, 0.0)
		sky_mat.sky_top_color = Color(0.22, 0.34, 0.56)
		sky_mat.sky_horizon_color = Color(0.80, 0.56, 0.40)
		sky_mat.ground_bottom_color = Color(0.20, 0.21, 0.24)
		sky_mat.ground_horizon_color = Color(0.45, 0.42, 0.42)
		env.ambient_light_energy = 0.55
		env.fog_light_color = Color(0.72, 0.56, 0.46)
		lamp_l.light_energy = 0.6
		lamp_r.light_energy = 0.6
		lamp_cafe.light_energy = 0.8
	elif mode == 1:  # Atmospheric Dusk
		sun.light_energy = 0.45
		sun.light_color = Color(0.85, 0.52, 0.44)
		sun.rotation_degrees = Vector3(-16.0, -42.0, 0.0)
		sky_mat.sky_top_color = Color(0.06, 0.09, 0.19)
		sky_mat.sky_horizon_color = Color(0.36, 0.22, 0.28)
		sky_mat.ground_bottom_color = Color(0.06, 0.07, 0.10)
		sky_mat.ground_horizon_color = Color(0.18, 0.14, 0.19)
		env.ambient_light_energy = 0.35
		env.fog_light_color = Color(0.22, 0.17, 0.24)
		lamp_l.light_energy = 2.8
		lamp_r.light_energy = 2.8
		lamp_cafe.light_energy = 2.2
	else:  # Quiet Nagoya Night
		sun.light_energy = 0.18
		sun.light_color = Color(0.45, 0.58, 0.88)
		sun.rotation_degrees = Vector3(-48.0, -25.0, 0.0)
		sky_mat.sky_top_color = Color(0.02, 0.03, 0.07)
		sky_mat.sky_horizon_color = Color(0.06, 0.09, 0.16)
		sky_mat.ground_bottom_color = Color(0.02, 0.03, 0.05)
		sky_mat.ground_horizon_color = Color(0.05, 0.07, 0.12)
		env.ambient_light_energy = 0.22
		env.fog_light_color = Color(0.05, 0.07, 0.13)
		lamp_l.light_energy = 4.2
		lamp_r.light_energy = 4.2
		lamp_cafe.light_energy = 3.0
	_refresh_hud()

func _refresh_hud() -> void:
	if status_label == null:
		return
	var names := ["Tarde", "Anochecer", "Noche"]
	var res_txt := "400x240 (3DS)" if _native_3ds else "800x480 (2x)"
	status_label.text = "Nagoya 3DS  |  %s  |  %s  |  [1/2/3] Luz  [R] Res 3DS  [Arrastra] Orbitar" % [names[_time_mode], res_txt]
