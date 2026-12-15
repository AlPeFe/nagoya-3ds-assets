extends Node3D
## Interactive Nagoya Closed-Loop Urban District Controller (Tokyo Bus Guide / 東京バス案内 x Nintendo 3DS)
## Bus NS-355 drives a continuous 355.3 m rounded-corner city loop with 4 authentic Nagoya bus stops:
##   1. 栄・広小路 (Sakae Bus Stop — under Pedestrian Overpass, beside our 3 PSX/3DS NPCs)
##   2. 大須神社西 (Temple & Koban West Avenue)
##   3. 大須公園南 (South Osu Boulevard — before the Meitetsu Railway Fumikiri Crossing!)
##   4. 栄東オフィス前 (Sakae East Office Connector)
##
## Controls:
##   [G] : Toggle GODMODE Free-Fly Camera (full 360 deg yaw/pitch + 6-DOF flight anywhere in the city!)
##         - Drag Left/Right Mouse (or [M] for Mouse-Lock FPS look, [ESC] to unlock) : Rotate camera freely
##         - WASD / Arrows : Fly forward / back / strafe along look direction
##         - E / Space (Up) & Q (Down) : Ascend / Descend vertically
##         - Shift (Fast x2.6) / Ctrl (Slow precision x0.35) / Mouse Wheel : Adjust fly speed
##         - [T] : Teleport camera right beside Bus NS-355
##   [C] : Cycle 8 preset cameras (Avenida 4 Carriles, Cabina Bus Loop, Circuito Aéreo, Puente Peatonal,
##         Callejón Sin Acera, Konbini y Templo, Fumikiri Sur, Seguir Bus)
##   [1-3] : 3 REAL CC0 Photographed 2K HDR Skies (Día Natural / Ocaso Japonés / Noche Urbana)
##   [B] : Pause / Resume Bus NS-355 loop driving
##   [H] : Show / Hide HUD overlay (for clean screenshots)
##   [R] : Cycle 1080p / 720p HD / 400x240 Nintendo 3DS native resolution
##   [F11] : Toggle Fullscreen

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunNagoya")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var district_scene: Node3D = get_node("../DistrictScene")
@onready var street_spills: Node3D = get_node("../StreetSpills")
@onready var hud_layer: CanvasLayer = get_node("../HUD")
@onready var status_label: Label = get_node("../HUD/Margin/Panel/StatusLabel")

var _sky_tex_day: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_day_sunflowers_2k.hdr")
var _sky_tex_dusk: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_dusk_kloppenheim06_2k.hdr")
var _sky_tex_night: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_night_kloppenheim07_2k.hdr")

# Orbit camera state
var target := Vector3(11.0, 2.9, -5.0)
var distance := 24.8
var yaw := -1.56
var pitch := 0.04
var _dragging := false
var _cam_preset := 0
var _time_mode := 0
var _res_mode := 0
var _ambient_t := 0.0

# GODMODE Free-Fly Camera state (6-DOF flight + 360 deg yaw/pitch!)
var _godmode := false
var _god_pos := Vector3(-13.8, 4.5, -5.1)
var _god_yaw := -1.57
var _god_pitch := -0.10
var _god_speed := 16.0
var _mouse_captured := false

var _noren_nodes: Array[Node3D] = []
var _noren_base_x: Array[float] = []
var _spills: Array[OmniLight3D] = []

# --- EXACT CLOSED 355.3 m ROUNDED-CORNER BUS LOOP PARAMETRIZATION (Blender XY -> Godot X, -Y) ---
const LOOP_R := 6.5
const ARC_LEN := PI * 0.5 * LOOP_R   # 10.2102 m per 90-deg corner
const LEG_N_LEN := 107.0             # X: +53.5 -> -53.5 at Y_b = +5.25
const LEG_W_LEN := 50.25             # Y_b: -1.25 -> -51.5 at X = -60.0
const LEG_S_LEN := 107.0             # X: -53.5 -> +53.5 at Y_b = -58.0
const LEG_E_LEN := 50.25             # Y_b: -51.5 -> -1.25 at X = +60.0
const LOOP_TOTAL := LEG_N_LEN + ARC_LEN + LEG_W_LEN + ARC_LEN + LEG_S_LEN + ARC_LEN + LEG_E_LEN + ARC_LEN

const STOP_S := [
	52.3,                                                                    # Stop 1: 栄・広小路 (Sakae!)
	LEG_N_LEN + ARC_LEN + 23.25,                                             # Stop 2: 大須神社西 (Temple!)
	LEG_N_LEN + ARC_LEN + LEG_W_LEN + ARC_LEN + 43.5,                        # Stop 3: 大須公園南 (before Fumikiri!)
	LEG_N_LEN + ARC_LEN + LEG_W_LEN + ARC_LEN + LEG_S_LEN + ARC_LEN + 27.5,  # Stop 4: 栄東オフィス前 (East Office!)
]
const STOP_NAMES := ["栄・広小路", "大須神社西", "大須公園南", "栄東オフィス前"]

var _bus_node: Node3D = null
var _bus_running := true
var _bus_s := 52.3
var _bus_wait := 3.6
var _next_stop_idx := 1
var _bus_pos := Vector3(1.2, 0.02, -5.25)
var _bus_yaw := 0.0
const BUS_CRUISE_SPEED := 8.2

const SKIP_VCOL_SUBSTRS := [
	"Shoji", "KissaGlass", "Win2F", "OfficeGlass", "KonbiniGlass",
	"KonbiniSign", "OverpassSign", "SignBus", "SignKissa", "SignBlue",
	"SigGreen", "SigAmber", "SigRed", "SigOff", "VendGlow", "MirrorGls",
	"Contact_AO", "Lantern", "RedBeacon", "PaintWhite", "WireBlack", "Water"
]

func _ready() -> void:
	for c in street_spills.get_children():
		if c is OmniLight3D:
			_spills.append(c)
	_configure_district_materials(district_scene)
	_start_npcs()
	_apply_bus_pose(_bus_s)
	_apply_camera_preset(0)
	_apply_lighting(0)

func _configure_district_materials(node: Node) -> void:
	if node is Node3D:
		var n3 := node as Node3D
		if n3.name.contains("Noren"):
			_noren_nodes.append(n3)
			_noren_base_x.append(n3.rotation.x)
		elif n3.name.begins_with("NagoyaBus") and not n3.name.contains("AO") and _bus_node == null:
			_bus_node = n3
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					var mname := smat.resource_name
					smat.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
					if mname.begins_with("Nagoya_"):
						var use_vc := true
						for skip in SKIP_VCOL_SUBSTRS:
							if mname.contains(skip):
								use_vc = false
								break
						if use_vc:
							smat.vertex_color_use_as_albedo = true
						if mname.contains("ZelkovaLeaf"):
							smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
							smat.alpha_scissor_threshold = 0.42
							smat.cull_mode = BaseMaterial3D.CULL_DISABLED
						elif mname.contains("Noren") or mname.contains("Awning"):
							smat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for child in node.get_children():
		_configure_district_materials(child)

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

func _loop_sample(s_in: float) -> Dictionary:
	var s := fposmod(s_in, LOOP_TOTAL)
	var xb := 0.0
	var yb := 0.0
	var ry := 0.0
	var turning := false

	var c1 := LEG_N_LEN
	var c2 := c1 + ARC_LEN
	var c3 := c2 + LEG_W_LEN
	var c4 := c3 + ARC_LEN
	var c5 := c4 + LEG_S_LEN
	var c6 := c5 + ARC_LEN
	var c7 := c6 + LEG_E_LEN

	if s < c1:
		xb = 53.5 - s
		yb = 5.25
		ry = 0.0
	elif s < c2:
		var u := (s - c1) / ARC_LEN
		var ang := u * PI * 0.5
		xb = -53.5 - LOOP_R * sin(ang)
		yb = -1.25 + LOOP_R * cos(ang)
		ry = ang
		turning = true
	elif s < c3:
		xb = -60.0
		yb = -1.25 - (s - c2)
		ry = PI * 0.5
	elif s < c4:
		var u := (s - c3) / ARC_LEN
		var ang := u * PI * 0.5
		xb = -53.5 - LOOP_R * cos(ang)
		yb = -51.5 - LOOP_R * sin(ang)
		ry = PI * 0.5 + ang
		turning = true
	elif s < c5:
		xb = -53.5 + (s - c4)
		yb = -58.0
		ry = PI
	elif s < c6:
		var u := (s - c5) / ARC_LEN
		var ang := u * PI * 0.5
		xb = 53.5 + LOOP_R * sin(ang)
		yb = -51.5 - LOOP_R * cos(ang)
		ry = PI + ang
		turning = true
	elif s < c7:
		xb = 60.0
		yb = -51.5 + (s - c6)
		ry = PI * 1.5
	else:
		var u := (s - c7) / ARC_LEN
		var ang := u * PI * 0.5
		xb = 53.5 + LOOP_R * cos(ang)
		yb = -1.25 + LOOP_R * sin(ang)
		ry = PI * 1.5 + ang
		turning = true

	return {"pos": Vector3(xb, 0.02, -yb), "yaw": ry, "turning": turning}

func _apply_bus_pose(s_val: float) -> void:
	var st := _loop_sample(s_val)
	_bus_pos = st["pos"]
	_bus_yaw = st["yaw"]
	if _bus_node != null:
		var bob := sin(_ambient_t * 11.0) * (0.004 if _bus_wait <= 0.0 else 0.001)
		_bus_node.position = Vector3(_bus_pos.x, 0.02 + bob, _bus_pos.z)
		_bus_node.rotation = Vector3(0.0, _bus_yaw, 0.0)

func _toggle_godmode(enable: bool) -> void:
	_godmode = enable
	if _godmode:
		# Seamlessly inherit current camera position & orientation (zero jump!)
		_god_pos = cam.global_position
		var eul := cam.global_basis.get_euler()
		_god_yaw = eul.y
		_god_pitch = clampf(eul.x, -1.48, 1.48)
		cam.fov = 52.0
		_apply_god_camera()
	else:
		_set_mouse_capture(false)
		_apply_camera_preset(_cam_preset)
	_refresh_hud()

func _set_mouse_capture(cap: bool) -> void:
	_mouse_captured = cap
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if cap else Input.MOUSE_MODE_VISIBLE
	_refresh_hud()

func _apply_god_camera() -> void:
	cam.global_position = _god_pos
	var b := Basis(Vector3.UP, _god_yaw) * Basis(Vector3.RIGHT, _god_pitch)
	cam.global_basis = b

func _process(delta: float) -> void:
	_ambient_t += delta
	for i in range(_noren_nodes.size()):
		var phase := float(i) * 1.9
		var freq := 0.95 + float(i % 3) * 0.25
		_noren_nodes[i].rotation.x = _noren_base_x[i] + sin(_ambient_t * freq + phase) * 0.035

	# Continuous 355m Closed-Loop Nagoya City Bus Driving Cycle!
	if _bus_node != null and _bus_running:
		if _bus_wait > 0.0:
			_bus_wait -= delta
		else:
			var target_s: float = STOP_S[_next_stop_idx]
			var dist_ahead := fposmod(target_s - _bus_s, LOOP_TOTAL)
			var cur_st := _loop_sample(_bus_s)
			var max_spd := 4.8 if cur_st["turning"] else BUS_CRUISE_SPEED
			var spd := max_spd
			if dist_ahead < 14.0:
				spd = clampf(dist_ahead * 0.60, 1.0, max_spd)
			var prev_s: float = STOP_S[(_next_stop_idx + STOP_S.size() - 1) % STOP_S.size()]
			var dist_since := fposmod(_bus_s - prev_s, LOOP_TOTAL)
			if dist_since < 9.0:
				spd = minf(spd, clampf(1.3 + dist_since * 0.72, 1.3, max_spd))

			var step := spd * delta
			if step >= dist_ahead:
				_bus_s = target_s
				_bus_wait = 3.8
				_next_stop_idx = (_next_stop_idx + 1) % STOP_S.size()
				_refresh_hud()
			else:
				_bus_s = fposmod(_bus_s + step, LOOP_TOTAL)
		_apply_bus_pose(_bus_s)

	# --- GODMODE 6-DOF FREE-FLY CAMERA ---
	if _godmode:
		var inp_f := 0.0
		var inp_r := 0.0
		var inp_u := 0.0
		if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): inp_f += 1.0
		if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): inp_f -= 1.0
		if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): inp_r += 1.0
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): inp_r -= 1.0
		if Input.is_key_pressed(KEY_E) or Input.is_key_pressed(KEY_SPACE): inp_u += 1.0
		if Input.is_key_pressed(KEY_Q): inp_u -= 1.0

		if inp_f != 0.0 or inp_r != 0.0 or inp_u != 0.0:
			var spd := _god_speed
			if Input.is_key_pressed(KEY_SHIFT):
				spd *= 2.6
			elif Input.is_key_pressed(KEY_CTRL):
				spd *= 0.35
			var fwd := -cam.global_basis.z
			var right := cam.global_basis.x
			var move_vec := (fwd * inp_f + right * inp_r + Vector3.UP * inp_u)
			if move_vec.length() > 0.001:
				_god_pos += move_vec.normalized() * spd * delta
				_god_pos.y = clampf(_god_pos.y, 0.45, 160.0)
				_apply_god_camera()
		return

	# --- PRESET CAMERAS ---
	if _cam_preset == 1 and _bus_node != null:
		var fwd := Vector3(-cos(_bus_yaw), 0.0, sin(_bus_yaw))
		var right := Vector3(sin(_bus_yaw), 0.0, cos(_bus_yaw))
		var eye_pos := _bus_pos + fwd * 4.85 + right * 0.35 + Vector3(0.0, 2.26 + sin(_ambient_t * 9.0) * 0.008, 0.0)
		var look_st := _loop_sample(_bus_s + 26.0)
		var look_pt: Vector3 = look_st["pos"] + Vector3(0.0, 2.05, 0.0)
		cam.global_position = eye_pos
		cam.look_at(look_pt, Vector3.UP)
	elif _cam_preset == 7 and _bus_node != null:
		target = _bus_pos + Vector3(0.0, 2.0, 0.0)
		_update_camera()

	var mx := 0.0
	var mz := 0.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT): mx -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT): mx += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP): mz -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN): mz += 1.0
	if (mx != 0.0 or mz != 0.0) and _cam_preset != 1:
		var right := Vector3(cos(yaw), 0.0, -sin(yaw))
		var fwd := Vector3(sin(yaw), 0.0, cos(yaw))
		var mv := (right * mx + fwd * mz).normalized() * 16.0 * delta
		target.x = clampf(target.x + mv.x, -82.0, 82.0)
		target.z = clampf(target.z + mv.z, -48.0, 82.0)
		_update_camera()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT or event.button_index == MOUSE_BUTTON_RIGHT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			if _godmode:
				_god_speed = clampf(_god_speed * 1.18, 3.0, 80.0)
				_refresh_hud()
			else:
				distance = clampf(distance * 0.90, 4.0, 130.0)
				_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			if _godmode:
				_god_speed = clampf(_god_speed / 1.18, 3.0, 80.0)
				_refresh_hud()
			else:
				distance = clampf(distance * 1.10, 4.0, 130.0)
				_update_camera()
	elif event is InputEventMouseMotion:
		if _godmode and (_dragging or _mouse_captured):
			_god_yaw -= event.relative.x * 0.0045
			_god_pitch = clampf(_god_pitch - event.relative.y * 0.0045, -1.48, 1.48)
			_apply_god_camera()
		elif not _godmode and _dragging and _cam_preset != 1:
			yaw -= event.relative.x * 0.006
			pitch = clampf(pitch + event.relative.y * 0.006, 0.01, 1.32)
			_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_G: _toggle_godmode(not _godmode)
			KEY_M:
				if not _godmode:
					_toggle_godmode(true)
				_set_mouse_capture(not _mouse_captured)
			KEY_ESCAPE:
				if _mouse_captured:
					_set_mouse_capture(false)
			KEY_T:
				if _godmode and _bus_node != null:
					var fwd := Vector3(-cos(_bus_yaw), 0.0, sin(_bus_yaw))
					_god_pos = _bus_pos - fwd * 12.0 + Vector3(0.0, 4.2, 0.0)
					cam.global_position = _god_pos
					cam.look_at(_bus_pos + Vector3(0.0, 2.0, 0.0), Vector3.UP)
					var eul := cam.global_basis.get_euler()
					_god_yaw = eul.y
					_god_pitch = clampf(eul.x, -1.48, 1.48)
					_apply_god_camera()
			KEY_H:
				if hud_layer != null:
					hud_layer.visible = not hud_layer.visible
			KEY_1: _apply_lighting(0)
			KEY_2: _apply_lighting(1)
			KEY_3: _apply_lighting(2)
			KEY_C:
				if _godmode:
					_set_mouse_capture(false)
					_godmode = false
				_apply_camera_preset((_cam_preset + 1) % 8)
			KEY_B:
				_bus_running = not _bus_running
				_refresh_hud()
			KEY_R: _apply_res((_res_mode + 1) % 3)
			KEY_F11:
				var win := get_window()
				win.mode = Window.MODE_WINDOWED if win.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN

func _apply_camera_preset(p: int) -> void:
	_cam_preset = p
	match p:
		0: # Avenida 4 Carriles + Shingoki + Guardrails + 3 NPCs + Bus + Overpass
			target = Vector3(11.0, 2.9, -5.0)
			distance = 24.8
			yaw = -1.56
			pitch = 0.04
			cam.fov = 40.0
		1: # Cabina Bus (Tokyo Bus Annai Driver-Eye Full 355m Loop!)
			cam.fov = 48.0
		2: # Circuito Completo Aéreo (355m Closed Loop!)
			target = Vector3(0.0, 2.0, 26.0)
			distance = 112.0
			yaw = -0.78
			pitch = 0.56
			cam.fov = 40.0
		3: # Puente Peatonal (Hodokyo) sobre la Avenida
			target = Vector3(17.5, 3.6, -1.0)
			distance = 19.0
			yaw = -1.05
			pitch = 0.14
			cam.fov = 40.0
		4: # Callejon Residencial Sin Acera (路側帯) + Muros de Bloques
			target = Vector3(11.8, 2.2, -31.0)
			distance = 18.5
			yaw = 0.03
			pitch = 0.03
			cam.fov = 40.0
		5: # Konbini Parking + Mansion + Parque + Templo
			target = Vector3(-34.0, 2.4, -1.5)
			distance = 34.0
			yaw = 1.50
			pitch = 0.42
			cam.fov = 44.0
		6: # Cruce Fumikiri Sur (Bulevar Osu + Paso a Nivel Ferroviario!)
			target = Vector3(22.0, 2.5, 56.5)
			distance = 24.0
			yaw = -1.50
			pitch = 0.06
			cam.fov = 42.0
		7: # Seguir Bus NS-355 por todo el circuito
			target = _bus_pos + Vector3(0.0, 2.0, 0.0)
			distance = 14.5
			yaw = -0.82
			pitch = 0.16
			cam.fov = 40.0
	if p != 1:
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
		sky.panorama = _sky_tex_day
		sky.energy_multiplier = 1.25
		env.sky_rotation = Vector3(0.0, 0.44, 0.0)
		env.ambient_light_color = Color(0.56, 0.66, 0.78, 1)
		env.ambient_light_energy = 0.72
		env.fog_light_color = Color(0.75, 0.82, 0.89, 1)
		env.fog_density = 0.0022
		env.tonemap_exposure = 0.94
		sun.light_energy = 1.32
		sun.light_color = Color(1.0, 0.96, 0.90)
		sun.rotation_degrees = Vector3(-42.0, -30.0, 0.0)
		for s in _spills: s.light_energy = 0.45
	elif m == 1:
		sky.panorama = _sky_tex_dusk
		sky.energy_multiplier = 1.05
		env.sky_rotation = Vector3(0.0, 0.45, 0.0)
		env.ambient_light_color = Color(0.52, 0.46, 0.56, 1)
		env.ambient_light_energy = 0.52
		env.fog_light_color = Color(0.76, 0.60, 0.50, 1)
		env.fog_density = 0.0026
		env.tonemap_exposure = 0.92
		sun.light_energy = 1.05
		sun.light_color = Color(1.0, 0.66, 0.40)
		sun.rotation_degrees = Vector3(-14.0, -48.0, 0.0)
		for s in _spills: s.light_energy = 1.65
	else:
		sky.panorama = _sky_tex_night
		sky.energy_multiplier = 0.36
		env.sky_rotation = Vector3(0.0, 0.70, 0.0)
		env.ambient_light_color = Color(0.20, 0.28, 0.44, 1)
		env.ambient_light_energy = 0.24
		env.fog_light_color = Color(0.09, 0.13, 0.21, 1)
		env.fog_density = 0.0030
		env.tonemap_exposure = 1.04
		sun.light_energy = 0.18
		sun.light_color = Color(0.48, 0.62, 0.92)
		sun.rotation_degrees = Vector3(-48.0, -24.0, 0.0)
		for s in _spills: s.light_energy = 3.20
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
	var tnames := ["Día Natural", "Ocaso Japonés", "Noche Urbana"]
	var rnames := ["1080p", "720p HD", "400x240 3DS"]
	if _godmode:
		var mlock := "Ratón BLOQUEADO [ESC]" if _mouse_captured else "Arrastrar / [M] Ratón Libre"
		status_label.text = "GODMODE (%0.0fm/s)  |  %s  |  WASD+Q/E Volar  Shift/Ctrl Vel  Rueda  [T] Ir al Bus  [H] HUD  [G] Salir" % [_god_speed, mlock]
		return
	var cnames := ["Avenida 4 Carriles", "Cabina Bus (Loop)", "Circuito Aéreo", "Puente Peatonal", "Callejón Sin Acera", "Konbini y Templo", "Fumikiri Sur", "Seguir Bus"]
	var bstate := "ON" if _bus_running else "PAUSA"
	var next_stop: String = STOP_NAMES[_next_stop_idx]
	status_label.text = "名古屋バス案内  |  Próx: %s  |  %s  |  Cám: %s  |  Bus: %s  |  %s  |  [G] Godmode  [C] Cám  [1-3] Cielo  [H] HUD" % [next_stop, tnames[_time_mode], cnames[_cam_preset], bstate, rnames[_res_mode]]
