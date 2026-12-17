extends Node3D
## Tokyo 2005 — Real Shibuya Bus Route Controller (Toei Bus 都01: 渋谷駅前 → 宮益坂 → 渋谷二丁目)
## Inspired directly by PS2 Tokyo Bus Guide 2 & Dreamcast tbg-decomp:
##   - Continuous ~260m Shibuya corridor with smooth +3.0m Miyamasuzaka uphill climb & pitch!
##   - [P] Toggle AUTO-TOUR vs MANUAL BUS DRIVE (W/S throttle/brake, A/D steer, Q/E blinkers, Space doors)
##   - Authentic bottom Tokyo Bus Guide 2 HUD (NEXT stop m + progress bar, km/h + gear + blinkers, TIME/NOW + 40 limit)
##   - [C] Cycle 5 cameras (Shibuya Scramble / Cabina 3D Bus / Chase 3ª Persona / Miyamasuzaka / Hachiko)
##   - [G] Godmode Free-Fly  |  [1-3] Día Shibuya / Ocaso Ruta 96 / Noche Neón Shibuya  |  [V] Audio  |  [R] 400x240 3DS

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunShibuya")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var city_node: Node3D = get_node("../ShibuyaCity")
@onready var toei_bus: Node3D = get_node("../ToeiBus_To01")
@onready var traffic_root: Node3D = get_node("../ShibuyaTraffic")
@onready var citizens_root: Node3D = get_node("../ShibuyaCitizens")
@onready var hud_layer: CanvasLayer = get_node("../HUD")
@onready var top_label: Label = get_node("../HUD/TopMargin/TopPanel/TopLabel")

var _sky_day: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_day_sunflowers_2k.hdr")
var _sky_dusk: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_dusk_kloppenheim06_2k.hdr")
var _sky_night: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_night_kloppenheim07_2k.hdr")
const BusEngineAudioScript := preload("res://godot/bus_engine_audio.gd")

# Stops along the real Shibuya Route 都01 (Blender X = Godot X!)
const STOPS := [
	{"name": "渋谷駅前 (Shibuya Sta.)", "x": -26.0},
	{"name": "宮益坂 (Miyamasuzaka)",   "x":  78.0},
	{"name": "渋谷二丁目 (Shibuya 2)",  "x": 168.0},
]

const SKIP_VCOL := [
	"TK_", "SB_", "Manhole", "Shoji", "KissaGlass", "Win2F", "OfficeGlass",
	"SkyOfficeGlass", "Konbini", "DoorLobby", "Sign", "Plaq", "Vend", "Tenji",
	"PoleWarn", "Lantern", "RedBeacon", "PaintWhite", "WireBlack", "Asphalt", "Sidewalk"
]

var target := Vector3(-12.0, 6.0, -10.0)
var distance := 32.0
var yaw := 0.72
var pitch := 0.24
var _dragging := false
var _cam_preset := 0
var _time_mode := 0
var _res_mode := 0
var _ambient_t := 0.0
var _hud_t := 0.0

var _godmode := false
var _god_pos := Vector3(16.0, 8.0, 14.0)
var _god_yaw := 0.72
var _god_pitch := -0.18
var _god_speed := 18.0
var _mouse_captured := false

# Bus physics & driving state (Left-hand traffic: Eastbound curb lane Godot Z = -4.8!)
var _manual_drive := false
var _traffic_running := true
var _bus_x := -48.0
var _bus_z := -4.8
var _bus_yaw := PI
var _bus_speed := 7.2
var _bus_wait := 0.0
var _doors_open := false
var _next_stop_idx := 0
var _bus_depart_sfx_fired := false
var _blinker := 0  # 0=off, -1=left, +1=right
var _bus_wheels: Array[Node3D] = []
var _bus_spin := 0.0
var _bus_audio: Node3D = null
var _audio_muted := false
var _sim_clock_sec := 17 * 3600 + 10 * 60 + 20.0

var _vehicles: Array[Dictionary] = []
var _walkers: Array[Dictionary] = []

# Bottom Tokyo Bus Guide 2 HUD labels
var _tbg_panel: PanelContainer = null
var _lbl_next: Label = null
var _bar_next: ProgressBar = null
var _lbl_speed: Label = null
var _lbl_blink_l: Label = null
var _lbl_blink_r: Label = null
var _lbl_clock: Label = null
var _lbl_door: Label = null

static func hill_y(x: float) -> float:
	if x <= 36.0:
		return 0.0
	if x >= 146.0:
		return 3.0
	var t := (x - 36.0) / 110.0
	return 3.0 * (3.0 * t * t - 2.0 * t * t * t)

static func hill_slope(x: float) -> float:
	if x <= 36.0 or x >= 146.0:
		return 0.0
	var t := (x - 36.0) / 110.0
	return (3.0 / 110.0) * (6.0 * t - 6.0 * t * t)

func _ready() -> void:
	_configure_city_materials(city_node)
	_apply_actor_materials(toei_bus)
	_apply_actor_materials(traffic_root)
	_apply_actor_materials(citizens_root)
	_bus_wheels = _collect_wheels(toei_bus)
	_setup_audio()
	_setup_traffic()
	_setup_citizens()
	_build_tbg2_hud()
	_apply_bus_transform()
	_apply_camera_preset(0)
	_apply_lighting(0)

func _configure_city_materials(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					var mname := smat.resource_name
					smat.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
					var use_vc := true
					for s in SKIP_VCOL:
						if mname.contains(s):
							use_vc = false
							break
					if use_vc:
						smat.vertex_color_use_as_albedo = true
					if mname.contains("ZelkovaLeaf"):
						smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
						smat.alpha_scissor_threshold = 0.42
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
					elif mname.contains("ShelterGlass"):
						smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
						smat.albedo_color.a = 0.34
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
					elif mname.contains("ShopGlass"):
						smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
						smat.albedo_color.a = 0.26
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
					elif mname.contains("Awning") or mname.contains("ShelterGreen") or mname.contains("Noren"):
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for c in node.get_children():
		_configure_city_materials(c)

func _apply_actor_materials(node: Node) -> void:
	if node == null:
		return
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					smat.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
					if smat.resource_name.contains("TintedGlass"):
						smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
						smat.albedo_color.a = 0.42
					if smat.resource_name.begins_with("PSX3DS_") and not smat.resource_name.contains("Brass") and not smat.resource_name.contains("Badge"):
						smat.metallic = 0.0
	for c in node.get_children():
		_apply_actor_materials(c)

func _collect_wheels(root: Node) -> Array[Node3D]:
	var res: Array[Node3D] = []
	if root == null:
		return res
	for child in root.get_children():
		if child is Node3D and (child.name.begins_with("Wheel_FL") or child.name.begins_with("Wheel_FR") or child.name.begins_with("Wheel_RL") or child.name.begins_with("Wheel_RR")):
			res.append(child as Node3D)
		else:
			res.append_array(_collect_wheels(child))
	return res

func _spin_wheels(wheels: Array[Node3D], spin_rad: float) -> void:
	for w in wheels:
		w.rotation_order = EULER_ORDER_YXZ
		w.rotation = Vector3(0.0, 0.0, spin_rad)

func _setup_audio() -> void:
	var listener := AudioListener3D.new()
	listener.name = "CameraAudioListener"
	cam.add_child(listener)
	listener.make_current()
	if toei_bus != null:
		_bus_audio = BusEngineAudioScript.new()
		_bus_audio.name = "ToeiBusEngineAudio"
		toei_bus.add_child(_bus_audio)
		_bus_audio.setup(0.0, 1.0)

func _setup_traffic() -> void:
	# [name, x, z, dir(-1=West, +1=East), speed, wheel_r]
	var cfgs := [
		["Veh_Taxi_W1",   24.0,  4.4, -1.0, 10.2, 0.33],
		["Veh_Crown_W2", 112.0,  4.4, -1.0,  9.6, 0.33],
		["Veh_Lapin_W3", 176.0,  2.0, -1.0,  8.8, 0.29],
		["Veh_Taxi_E1",   46.0, -1.8,  1.0, 11.4, 0.33],
		["Veh_Lapin_E2", 132.0, -1.8,  1.0, 10.5, 0.29],
	]
	for c in cfgs:
		var nd := traffic_root.get_node_or_null(c[0]) as Node3D
		if nd != null:
			_vehicles.append({
				"node": nd, "x": float(c[1]), "z": float(c[2]), "dir": float(c[3]),
				"speed": float(c[4]), "radius": float(c[5]), "wheels": _collect_wheels(nd), "spin": 0.0
			})

func _play_first_anim(ch: Node, speed_scale: float = 1.0, phase: float = 0.0) -> void:
	var ap := ch.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if ap != null:
		var anims := ap.get_animation_list()
		if anims.size() > 0:
			var anim := ap.get_animation(anims[0])
			if anim != null:
				anim.loop_mode = Animation.LOOP_LINEAR
				ap.play(anims[0], -1.0, speed_scale)
				ap.seek(fposmod(phase, maxf(0.1, anim.length)), true)

func _setup_citizens() -> void:
	for cname in ["Wait_Stop1", "Wait_Stop2_A", "Wait_Stop2_B", "Wait_Stop3"]:
		var ch := citizens_root.get_node_or_null(cname)
		if ch != null:
			_play_first_anim(ch, 1.0, 0.0)
	var patrols := [
		["Walk_Scramble_1", Vector3(-9.0, 0.02,  9.0), Vector3( 9.0, 0.02, -9.0), 0.20, 1.42, 1.08],
		["Walk_Scramble_2", Vector3( 9.0, 0.02, -8.5), Vector3(-9.0, 0.02,  8.5), 0.35, 1.32, 1.02],
		["Walk_Miyamasu_N", Vector3(44.0, 0.18, -8.6), Vector3(135.0, 0.18, -8.6), 0.18, 1.38, 1.04],
		["Walk_Miyamasu_S", Vector3(50.0, 0.18,  8.6), Vector3(145.0, 0.18,  8.6), 0.65, 1.26, 0.96],
	]
	for idx in range(patrols.size()):
		var d: Array = patrols[idx]
		var nd := citizens_root.get_node_or_null(d[0]) as Node3D
		if nd != null:
			_play_first_anim(nd, float(d[5]), float(idx) * 0.31)
			_walkers.append({"node": nd, "p0": d[1], "p1": d[2], "t": float(d[3]), "dir": 1.0, "speed": float(d[4]), "dist": maxf(0.1, (d[1] as Vector3).distance_to(d[2] as Vector3))})

func _build_tbg2_hud() -> void:
	# Authentic PS2 Tokyo Bus Guide 2 Bottom Dashboard Bar!
	var bm := MarginContainer.new()
	bm.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bm.offset_top = -82
	bm.add_theme_constant_override("margin_left", 18)
	bm.add_theme_constant_override("margin_right", 18)
	bm.add_theme_constant_override("margin_bottom", 10)
	hud_layer.add_child(bm)

	_tbg_panel = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.08, 0.10, 0.13, 0.84)
	sb.border_color = Color(0.90, 0.52, 0.12, 0.95)
	sb.border_width_top = 3
	sb.corner_radius_top_left = 8
	sb.corner_radius_top_right = 8
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	_tbg_panel.add_theme_stylebox_override("panel", sb)
	bm.add_child(_tbg_panel)

	var hbox := HBoxContainer.new()
	hbox.add_theme_constant_override("separation", 20)
	_tbg_panel.add_child(hbox)

	# 1. Stop request + NEXT distance progress bar
	var v_left := VBoxContainer.new()
	v_left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hbox.add_child(v_left)
	_lbl_next = Label.new()
	_lbl_next.text = "NEXT  ---.--m  ·  渋谷駅前"
	_lbl_next.add_theme_color_override("font_color", Color(0.98, 0.95, 0.86))
	v_left.add_child(_lbl_next)
	_bar_next = ProgressBar.new()
	_bar_next.min_value = 0.0
	_bar_next.max_value = 100.0
	_bar_next.show_percentage = false
	_bar_next.custom_minimum_size = Vector2(210, 14)
	v_left.add_child(_bar_next)

	# 2. Blinker L + Speedometer/Gear + Blinker R
	var h_mid := HBoxContainer.new()
	h_mid.add_theme_constant_override("separation", 12)
	hbox.add_child(h_mid)
	_lbl_blink_l = Label.new()
	_lbl_blink_l.text = "◀"
	_lbl_blink_l.add_theme_font_size_override("font_size", 22)
	h_mid.add_child(_lbl_blink_l)
	_lbl_speed = Label.new()
	_lbl_speed.text = "  0 km/h | N "
	_lbl_speed.add_theme_font_size_override("font_size", 20)
	_lbl_speed.add_theme_color_override("font_color", Color(0.56, 0.98, 0.64))
	h_mid.add_child(_lbl_speed)
	_lbl_blink_r = Label.new()
	_lbl_blink_r.text = "▶"
	_lbl_blink_r.add_theme_font_size_override("font_size", 22)
	h_mid.add_child(_lbl_blink_r)

	# 3. Doors / Drive Mode + TIME / NOW + 40 km/h limit
	var v_right := VBoxContainer.new()
	v_right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hbox.add_child(v_right)
	_lbl_clock = Label.new()
	_lbl_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_lbl_clock.add_theme_color_override("font_color", Color(0.98, 0.82, 0.34))
	v_right.add_child(_lbl_clock)
	_lbl_door = Label.new()
	_lbl_door.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_lbl_door.add_theme_color_override("font_color", Color(0.76, 0.88, 0.98))
	v_right.add_child(_lbl_door)

func _apply_bus_transform() -> void:
	if toei_bus != null:
		var y := hill_y(_bus_x)
		var slope_rad := atan(hill_slope(_bus_x))
		var bob := sin(_ambient_t * 10.0) * (0.004 if absf(_bus_speed) > 0.3 else 0.001)
		toei_bus.position = Vector3(_bus_x, y + 0.02 + bob, _bus_z)
		# Local -X is front; yaw=PI heads East (+X); positive Z pitch lifts -X nose uphill!
		toei_bus.rotation_order = EULER_ORDER_YXZ
		toei_bus.rotation = Vector3(0.0, _bus_yaw, -slope_rad)

func _process(delta: float) -> void:
	_ambient_t += delta
	_sim_clock_sec += delta
	var inst_spd := 0.0

	if _manual_drive:
		# Manual Tokyo Bus Guide 2 driving!
		var thr := (1.0 if Input.is_key_pressed(KEY_W) else 0.0)
		var brk := (1.0 if Input.is_key_pressed(KEY_S) else 0.0)
		var str_in := (1.0 if Input.is_key_pressed(KEY_A) else 0.0) - (1.0 if Input.is_key_pressed(KEY_D) else 0.0)
		if _doors_open:
			_bus_speed = lerpf(_bus_speed, 0.0, minf(1.0, delta * 8.0))
		else:
			if thr > 0.0:
				_bus_speed = minf(14.5, _bus_speed + 3.8 * delta)
			elif brk > 0.0:
				_bus_speed = maxf(-3.0, _bus_speed - 6.2 * delta)
			else:
				_bus_speed = lerpf(_bus_speed, 0.0, minf(1.0, delta * 0.55))
			if absf(_bus_speed) > 0.15 and str_in != 0.0:
				_bus_z = clampf(_bus_z - str_in * 2.4 * delta * signf(_bus_speed), -5.6, -1.2)
		var ds := _bus_speed * delta
		_bus_x += ds
		if _bus_x > 202.0:
			_bus_x = -56.0
			_next_stop_idx = 0
		elif _bus_x < -60.0:
			_bus_x = -60.0
			_bus_speed = 0.0
		inst_spd = absf(_bus_speed)
		_bus_spin = fposmod(_bus_spin + ds / 0.48, TAU)
		_apply_bus_transform()
		_spin_wheels(_bus_wheels, _bus_spin)
	elif _traffic_running:
		# Auto-Tour stopping smoothly at all 3 real Shibuya Toei 都01 stops!
		var ds := 0.0
		if _bus_wait > 0.0:
			_bus_wait -= delta
			_doors_open = _bus_wait > 0.9
			_bus_speed = lerpf(_bus_speed, 0.0, minf(1.0, delta * 9.0))
			if not _bus_depart_sfx_fired and _bus_wait <= 1.25 and _bus_wait > 0.0:
				_bus_depart_sfx_fired = true
				_blinker = 1  # Right turn-signal pulling back into lane!
				if _bus_audio != null:
					_bus_audio.trigger_departure_sequence()
		else:
			_doors_open = false
			_bus_depart_sfx_fired = false
			var tgt_spd := 9.2
			if _next_stop_idx < STOPS.size():
				var st_x: float = float(STOPS[_next_stop_idx]["x"])
				var dist := st_x - _bus_x
				if dist < 24.0 and dist > 0.0:
					_blinker = -1  # Left signal pulling into bus stop!
					tgt_spd = clampf(dist * 0.48, 0.8, 9.2)
				else:
					_blinker = 0
				if dist <= 0.12:
					_bus_x = st_x
					_bus_speed = 0.0
					_bus_wait = 4.2
					_doors_open = true
					_next_stop_idx += 1
					if _bus_audio != null:
						_bus_audio.trigger_stop_arrival()
			if _bus_wait <= 0.0:
				_bus_speed = lerpf(_bus_speed, tgt_spd, minf(1.0, delta * 2.4))
				ds = _bus_speed * delta
				_bus_x += ds
				_bus_z = lerpf(_bus_z, -4.8, minf(1.0, delta * 2.0))
				if _bus_x > 198.0:
					_bus_x = -54.0
					_next_stop_idx = 0
					_bus_speed = 7.5
		inst_spd = ds / maxf(0.0001, delta)
		_bus_spin = fposmod(_bus_spin + ds / 0.48, TAU)
		_apply_bus_transform()
		_spin_wheels(_bus_wheels, _bus_spin)

	if _bus_audio != null:
		_bus_audio.update_powertrain(delta, inst_spd, false, _doors_open or _bus_wait > 0.0 or (not _traffic_running and not _manual_drive))

	# Live Shibuya traffic climbing & descending Miyamasuzaka smoothly!
	if _traffic_running:
		for v in _vehicles:
			var step := float(v["speed"]) * delta
			var dir: float = float(v["dir"])
			var nx: float = float(v["x"]) + dir * step
			if dir < 0.0 and nx < -58.0:
				nx = 200.0
			elif dir > 0.0 and nx > 200.0:
				nx = -58.0
			v["x"] = nx
			var nd: Node3D = v["node"]
			var sl := atan(hill_slope(nx))
			nd.position = Vector3(nx, hill_y(nx) + 0.02, float(v["z"]))
			nd.rotation_order = EULER_ORDER_YXZ
			nd.rotation = Vector3(0.0, PI if dir > 0.0 else 0.0, -sl if dir > 0.0 else sl)
			v["spin"] = fposmod(float(v["spin"]) + step / float(v["radius"]), TAU)
			_spin_wheels(v["wheels"], float(v["spin"]))

	# Walking Shibuya Scramble & Miyamasuzaka citizens!
	for w in _walkers:
		var nt: float = w["t"] + (w["speed"] / w["dist"]) * delta * w["dir"]
		if nt >= 1.0:
			nt = 1.0; w["dir"] = -1.0
		elif nt <= 0.0:
			nt = 0.0; w["dir"] = 1.0
		w["t"] = nt
		var nd: Node3D = w["node"]
		var pos := (w["p0"] as Vector3).lerp(w["p1"] as Vector3, nt)
		pos.y = hill_y(pos.x) + (0.02 if absf(pos.z) < 7.0 else 0.18)
		nd.position = pos
		var dv: Vector3 = ((w["p1"] as Vector3) - (w["p0"] as Vector3)) * w["dir"]
		nd.rotation.y = lerp_angle(nd.rotation.y, atan2(dv.x, dv.z), minf(1.0, delta * 7.0))

	if _godmode:
		var inp_f := (1.0 if Input.is_key_pressed(KEY_W) else 0.0) - (1.0 if Input.is_key_pressed(KEY_S) else 0.0)
		var inp_r := (1.0 if Input.is_key_pressed(KEY_D) else 0.0) - (1.0 if Input.is_key_pressed(KEY_A) else 0.0)
		var inp_u := (1.0 if Input.is_key_pressed(KEY_E) else 0.0) - (1.0 if Input.is_key_pressed(KEY_Q) else 0.0)
		if inp_f != 0.0 or inp_r != 0.0 or inp_u != 0.0:
			var spd := _god_speed * (2.6 if Input.is_key_pressed(KEY_SHIFT) else 1.0)
			var mv := (-cam.global_basis.z * inp_f + cam.global_basis.x * inp_r + Vector3.UP * inp_u)
			if mv.length() > 0.001:
				_god_pos += mv.normalized() * spd * delta
				_god_pos.y = clampf(_god_pos.y, 0.5, 110.0)
				_apply_god_camera()
	elif _cam_preset == 1:
		# Cabina 3D Bus 都01 (sitting inside driver seat behind steering wheel!)
		var by := hill_y(_bus_x)
		var sl := hill_slope(_bus_x)
		cam.global_position = Vector3(_bus_x + 4.35, by + 2.18 + sin(_ambient_t * 9.0) * 0.006, _bus_z + 0.58)
		cam.look_at(Vector3(_bus_x + 32.0, by + 2.15 + sl * 28.0, _bus_z - 0.15), Vector3.UP)
	elif _cam_preset == 2:
		# Classic Tokyo Bus Guide 3rd-Person Chase Cam!
		var by := hill_y(_bus_x)
		cam.global_position = Vector3(_bus_x - 12.5, by + 4.6, _bus_z + 1.8)
		cam.look_at(Vector3(_bus_x + 8.0, by + 2.2, _bus_z), Vector3.UP)

	_hud_t += delta
	if _hud_t >= 0.12:
		_hud_t = 0.0
		_refresh_hud()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT or event.button_index == MOUSE_BUTTON_RIGHT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clampf(distance * 0.90, 4.0, 95.0)
			if not _godmode and _cam_preset != 1 and _cam_preset != 2: _update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clampf(distance * 1.10, 4.0, 95.0)
			if not _godmode and _cam_preset != 1 and _cam_preset != 2: _update_camera()
	elif event is InputEventMouseMotion:
		if _godmode and (_dragging or _mouse_captured):
			_god_yaw -= event.relative.x * 0.0045
			_god_pitch = clampf(_god_pitch - event.relative.y * 0.0045, -1.48, 1.48)
			_apply_god_camera()
		elif not _godmode and _dragging and _cam_preset != 1 and _cam_preset != 2:
			yaw -= event.relative.x * 0.006
			pitch = clampf(pitch + event.relative.y * 0.006, 0.02, 1.25)
			_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_C:
				_godmode = false; _mouse_captured = false; Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
				_apply_camera_preset((_cam_preset + 1) % 5)
			KEY_P:
				_manual_drive = not _manual_drive
				if _manual_drive:
					_godmode = false
					_apply_camera_preset(1)
				_refresh_hud()
			KEY_Q:
				if _manual_drive: _blinker = 0 if _blinker == -1 else -1
			KEY_E:
				if _manual_drive: _blinker = 0 if _blinker == 1 else 1
			KEY_SPACE:
				if _manual_drive and absf(_bus_speed) < 0.8:
					_doors_open = not _doors_open
					if _bus_audio != null:
						if _doors_open: _bus_audio.trigger_stop_arrival()
						else: _bus_audio.trigger_departure_sequence()
			KEY_G:
				_godmode = not _godmode
				if _godmode:
					_manual_drive = false
					_god_pos = cam.global_position
					var e := cam.global_basis.get_euler()
					_god_yaw = e.y; _god_pitch = clampf(e.x, -1.48, 1.48)
					cam.fov = 50.0; _apply_god_camera()
					if _bus_audio != null: _bus_audio.set_cabin_mode(false)
				else:
					_mouse_captured = false; Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
					_apply_camera_preset(_cam_preset)
				_refresh_hud()
			KEY_M:
				if _godmode:
					_mouse_captured = not _mouse_captured
					Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if _mouse_captured else Input.MOUSE_MODE_VISIBLE
			KEY_ESCAPE:
				if _mouse_captured:
					_mouse_captured = false; Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_1: _apply_lighting(0)
			KEY_2: _apply_lighting(1)
			KEY_3: _apply_lighting(2)
			KEY_B: _traffic_running = not _traffic_running; _refresh_hud()
			KEY_V:
				_audio_muted = not _audio_muted
				if _bus_audio != null: _bus_audio.set_muted(_audio_muted)
				_refresh_hud()
			KEY_R: _apply_res((_res_mode + 1) % 3)
			KEY_H:
				if hud_layer != null: hud_layer.visible = not hud_layer.visible

func _apply_god_camera() -> void:
	cam.global_position = _god_pos
	cam.global_basis = Basis(Vector3.UP, _god_yaw) * Basis(Vector3.RIGHT, _god_pitch)

func _apply_camera_preset(p: int) -> void:
	_cam_preset = p
	match p:
		0: target = Vector3(-14.0, 6.2, -12.0); distance = 36.0; yaw = 0.85; pitch = 0.24; cam.fov = 40.0
		1: cam.fov = 52.0
		2: cam.fov = 46.0
		3: target = Vector3(115.0, 6.5, -5.5); distance = 58.0; yaw = -1.42; pitch = 0.08; cam.fov = 38.0
		4: target = Vector3(4.0, 3.0, 14.0); distance = 22.0; yaw = -0.62; pitch = 0.14; cam.fov = 40.0
	if p != 1 and p != 2:
		_update_camera()
	if _bus_audio != null:
		_bus_audio.set_cabin_mode(p == 1 and not _godmode)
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
		sky.panorama = _sky_day; sky.energy_multiplier = 1.25
		env.ambient_light_color = Color(0.58, 0.68, 0.80, 1); env.ambient_light_energy = 0.72
		env.fog_light_color = Color(0.76, 0.83, 0.90, 1); env.tonemap_exposure = 0.96
		sun.light_energy = 1.38; sun.light_color = Color(1.0, 0.96, 0.90); sun.rotation_degrees = Vector3(-44.0, -34.0, 0.0)
	elif m == 1:
		# Iconic PS2 Tokyo Bus Guide 2 Route 96 Sunset!
		sky.panorama = _sky_dusk; sky.energy_multiplier = 1.05
		env.ambient_light_color = Color(0.60, 0.44, 0.36, 1); env.ambient_light_energy = 0.56
		env.fog_light_color = Color(0.84, 0.52, 0.32, 1); env.tonemap_exposure = 0.95
		sun.light_energy = 1.15; sun.light_color = Color(1.0, 0.60, 0.32); sun.rotation_degrees = Vector3(-14.0, -48.0, 0.0)
	else:
		# Iconic Neon Shibuya Night!
		sky.panorama = _sky_night; sky.energy_multiplier = 0.34
		env.ambient_light_color = Color(0.18, 0.24, 0.42, 1); env.ambient_light_energy = 0.28
		env.fog_light_color = Color(0.08, 0.11, 0.20, 1); env.tonemap_exposure = 1.08
		sun.light_energy = 0.16; sun.light_color = Color(0.45, 0.58, 0.92); sun.rotation_degrees = Vector3(-48.0, -24.0, 0.0)
	_refresh_hud()

func _apply_res(r: int) -> void:
	_res_mode = r
	var win := get_window()
	if r == 0:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS; win.content_scale_size = Vector2i(1920, 1080)
	elif r == 1:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT; win.content_scale_size = Vector2i(1280, 720)
	else:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT; win.content_scale_size = Vector2i(400, 240)
	_refresh_hud()

func _refresh_hud() -> void:
	if top_label == null:
		return
	var cnames := ["Shibuya Scramble", "Cabina Bus 都01", "3ª Persona (TBG2)", "Miyamasuzaka", "Plaza Hachiko"]
	var tnames := ["Día Shibuya", "Ocaso Ruta 96", "Noche Neón"]
	var rnames := ["1080p", "720p", "400x240 3DS"]
	var mode_str: String = "MANUAL [WASD+QE+Space]" if _manual_drive else ("GODMODE [WASD+QE]" if _godmode else "AUTO-RUTA")
	top_label.text = "東京バス案内2 · 都01 渋谷駅前→宮益坂→渋谷二丁目  |  %s  |  %s  |  Cám: %s  |  %s  |  [P] Conducir  [C] Cám  [1-3] Luz  [G] Godmode" % [mode_str, tnames[_time_mode], cnames[_cam_preset], rnames[_res_mode]]

	if _lbl_next != null:
		var st_idx := clampi(_next_stop_idx, 0, STOPS.size() - 1)
		var st_name: String = str(STOPS[st_idx]["name"])
		var dist: float = maxf(0.0, float(STOPS[st_idx]["x"]) - _bus_x)
		_lbl_next.text = "NEXT  %6.1fm  ·  %s" % [dist, st_name]
		_bar_next.value = clampf((1.0 - dist / 100.0) * 100.0, 0.0, 100.0)
	if _lbl_speed != null:
		var kmh := int(round(absf(_bus_speed) * 3.6))
		var gear := "N" if kmh < 1 else ("1" if kmh < 14 else ("2" if kmh < 28 else ("3" if kmh < 42 else "4")))
		_lbl_speed.text = " %2d km/h  [G%s] " % [kmh, gear]
	if _lbl_blink_l != null and _lbl_blink_r != null:
		var blink_on := int(_ambient_t * 3.2) % 2 == 0
		_lbl_blink_l.modulate = Color(0.25, 1.0, 0.40) if (_blinker == -1 and blink_on) else Color(0.25, 0.30, 0.28)
		_lbl_blink_r.modulate = Color(0.25, 1.0, 0.40) if (_blinker ==  1 and blink_on) else Color(0.25, 0.30, 0.28)
	if _lbl_clock != null:
		var hh := int(_sim_clock_sec / 3600.0) % 24
		var mm := int(_sim_clock_sec / 60.0) % 60
		var ss := int(_sim_clock_sec) % 60
		_lbl_clock.text = "NOW %02d:%02d:%02d   |   LÍMITE [40]" % [hh, mm, ss]
	if _lbl_door != null:
		_lbl_door.text = "PUERTAS: ABIERTAS (Subiendo pasajeros)" if _doors_open else ("PUERTAS: CERRADAS  |  Audio[V]: %s" % ("MUTE" if _audio_muted else "ON"))
