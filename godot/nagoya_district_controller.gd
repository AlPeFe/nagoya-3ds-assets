extends Node3D
## Interactive Nagoya Closed-Loop Urban District Controller (Tokyo Bus Guide / 東京バス案内 x Nintendo 3DS)
## Living City Simulation:
##   - Outer Loop (355.3 m CCW): Bus NS-355 #1 (stopping at 4 Nagoya bus stops) + Crown Taxi + Suzuki Lapin + Crown Sedan
##     with safe headway spacing so vehicles never clip into a stopped bus!
##   - Inner Counter-Loop (316.0 m CW): 2nd Nagoya City Bus + oncoming Crown Taxi, Suzuki Lapin & Crown Sedan!
##   - Living Citizens: 3 bus-stop waiting NPCs + 6 patrolling walking Japanese citizens (Student, Shopper, Elder)
##     playing seamless skeletal Walk_Loop animations across sidewalks, the flush side lane & the Fumikiri!
##
## Controls:
##   [G] : Toggle GODMODE 6-DOF Free-Fly Camera (Drag / [M] 360 mouse look, WASD+Q/E fly, Shift/Ctrl/Wheel speed, [T] Bus)
##   [C] : Cycle 8 cameras (Avenida 4 Carriles, Cabina Bus Loop, Circuito Aéreo, Puente Peatonal,
##         Callejón Sin Acera, Konbini y Templo, Fumikiri Sur, Seguir Bus)
##   [1-3] : 3 REAL CC0 Photographed 2K HDR Skies (Día Natural / Ocaso Japonés / Noche Urbana)
##   [B] : Pause / Resume live traffic & buses
##   [V] : Mute / Unmute Nagoya Bus diesel engine & pneumatic audio
##   [H] : Show / Hide HUD overlay
##   [R] : Cycle 1080p / 720p HD / 400x240 Nintendo 3DS native resolution
##   [F11] : Toggle Fullscreen

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunNagoya")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var district_scene: Node3D = get_node("../DistrictScene")
@onready var street_spills: Node3D = get_node("../StreetSpills")
@onready var live_traffic: Node3D = get_node_or_null("../LiveTraffic")
@onready var living_citizens: Node3D = get_node_or_null("../LivingCitizens")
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

# GODMODE Free-Fly Camera state
var _godmode := false
var _god_pos := Vector3(-13.8, 4.5, -5.1)
var _god_yaw := -1.57
var _god_pitch := -0.10
var _god_speed := 16.0
var _mouse_captured := false

var _noren_nodes: Array[Node3D] = []
var _noren_base_x: Array[float] = []
var _spills: Array[OmniLight3D] = []

# --- OUTER LOOP (355.3 m CCW: Sakae N -> West Temple -> South Osu Fumikiri -> East Office) ---
const LOOP_R := 6.5
const ARC_LEN := PI * 0.5 * LOOP_R
const LEG_N_LEN := 107.0
const LEG_W_LEN := 50.25
const LEG_S_LEN := 107.0
const LEG_E_LEN := 50.25
const LOOP_TOTAL := LEG_N_LEN + ARC_LEN + LEG_W_LEN + ARC_LEN + LEG_S_LEN + ARC_LEN + LEG_E_LEN + ARC_LEN

# --- INNER COUNTER-LOOP (316.3 m CW Oncoming Lanes: Sakae S East -> East S -> South W -> West N) ---
const IN_R := 4.2
const IN_ARC := PI * 0.5 * IN_R
const IN_X_LEN := 103.2              # X: -51.6 <-> +51.6 at Y_b = -3.85 / -53.8
const IN_Y_LEN := 41.55              # Y_b: -8.05 <-> -49.6 at X = +55.8 / -55.8
const IN_TOTAL := IN_X_LEN + IN_ARC + IN_Y_LEN + IN_ARC + IN_X_LEN + IN_ARC + IN_Y_LEN + IN_ARC

const STOP_S := [
	52.3,                                                                    # Stop 1: 栄・広小路
	LEG_N_LEN + ARC_LEN + 23.25,                                             # Stop 2: 大須神社西
	LEG_N_LEN + ARC_LEN + LEG_W_LEN + ARC_LEN + 43.5,                        # Stop 3: 大須公園南
	LEG_N_LEN + ARC_LEN + LEG_W_LEN + ARC_LEN + LEG_S_LEN + ARC_LEN + 27.5,  # Stop 4: 栄東オフィス前
]
const STOP_NAMES := ["1 栄・広小路", "2 太閤通", "3 大宮町", "4 桜通東"]

var _bus_node: Node3D = null
var _bus_wheels: Array[Node3D] = []
var _bus_wheel_spin := 0.0
var _bus_steer := 0.0
var _bus_running := true
var _bus_s := 52.3
var _bus_wait := 3.6
var _bus_speed := 0.0
var _bus_depart_sfx_fired := false
var _next_stop_idx := 1
var _bus_pos := Vector3(1.2, 0.02, -5.25)
var _bus_yaw := 0.0
const BUS_CRUISE_SPEED := 8.2

const BusEngineAudioScript := preload("res://godot/bus_engine_audio.gd")
var _bus_audio: Node3D = null
var _bus2_audio: Node3D = null
var _audio_muted := false
var _hud_telemetry_t := 0.0

# Circulating traffic arrays: [{node, s, base_speed, outer}]
var _outer_cars: Array[Dictionary] = []
var _inner_cars: Array[Dictionary] = []

# Patrolling walking pedestrians: [{node, p0, p1, t, dir, speed, pause}]
var _walkers: Array[Dictionary] = []

const SKIP_VCOL_SUBSTRS := [
	"Shoji", "KissaGlass", "Win2F", "OfficeGlass", "SkyOfficeGlass", "KonbiniGlass", "KonbiniShop", "DoorLobby",
	"KonbiniSign", "OverpassSign", "Sign", "Plaq", "ShopManju", "Blade",
	"BusStopLB", "CoinPark", "TenjiTile", "Manhole", "Asagao", "SafetyStripe", "PoleWarnStripe",
	"Izak", "Zak", "Nobori", "BikeLaneBlue", "Chochin",
	"SigGreen", "SigAmber", "SigRed", "SigOff", "VendGlow", "VendFront", "MirrorGls",
	"Contact_AO", "Lantern", "RedBeacon", "PaintWhite", "PaintOrange", "RedBusStrip",
	"LobbyDepth", "LobbyWarm", "WireBlack", "Water"
]

func _ready() -> void:
	for c in street_spills.get_children():
		if c is OmniLight3D:
			_spills.append(c)
	_configure_district_materials(district_scene)
	_setup_live_traffic()
	_setup_citizens()
	_setup_bus_audio()
	_apply_bus_pose(_bus_s)
	_apply_camera_preset(0)
	_apply_lighting(0)

func _setup_bus_audio() -> void:
	# Explicit AudioListener3D on Camera3D for reliable 3D spatialization & Doppler across all presets + Godmode
	var listener := AudioListener3D.new()
	listener.name = "CameraAudioListener"
	cam.add_child(listener)
	listener.make_current()

	if _bus_node != null:
		_bus_audio = BusEngineAudioScript.new()
		_bus_audio.name = "BusEngineAudio"
		_bus_node.add_child(_bus_audio)
		_bus_audio.setup(0.0, 1.0)

	for car in _inner_cars:
		var nd: Node3D = car["node"]
		if nd != null and nd.name.begins_with("Bus2"):
			_bus2_audio = BusEngineAudioScript.new()
			_bus2_audio.name = "Bus2EngineAudio"
			nd.add_child(_bus2_audio)
			_bus2_audio.setup(-3.5, 0.955)
			break

func _configure_district_materials(node: Node) -> void:
	if node is Node3D:
		var n3 := node as Node3D
		if n3.name.contains("Noren"):
			_noren_nodes.append(n3)
			_noren_base_x.append(n3.rotation.x)
		elif n3.name.begins_with("NagoyaBus") and not n3.name.contains("AO") and _bus_node == null:
			_bus_node = n3
			_bus_wheels = _collect_wheels(n3)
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
						if mname.contains("ZelkovaLeaf") or mname.contains("Manhole"):
							smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
							smat.alpha_scissor_threshold = 0.42
							smat.cull_mode = BaseMaterial3D.CULL_DISABLED
						elif mname.contains("Noren") or mname.contains("Awning") or mname.contains("Asagao") or mname.contains("ShelterGreen") or mname.contains("CoinParkBlueRf") or mname.contains("Nobori"):
							smat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for child in node.get_children():
		_configure_district_materials(child)

func _apply_burley_recursive(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					smat.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
					if smat.resource_name.begins_with("PSX3DS_") and not smat.resource_name.contains("Brass") and not smat.resource_name.contains("Badge"):
						smat.metallic = 0.0
	for child in node.get_children():
		_apply_burley_recursive(child)

func _collect_wheels(root: Node) -> Array[Node3D]:
	var res: Array[Node3D] = []
	for child in root.get_children():
		if child is Node3D and (child.name.begins_with("Wheel_FL") or child.name.begins_with("Wheel_FR") or child.name.begins_with("Wheel_RL") or child.name.begins_with("Wheel_RR")):
			res.append(child as Node3D)
		else:
			res.append_array(_collect_wheels(child))
	return res

func _spin_wheels(wheels: Array[Node3D], spin_rad: float, steer_rad: float) -> void:
	for w in wheels:
		var is_front := w.name.begins_with("Wheel_F")
		w.rotation_order = EULER_ORDER_YXZ
		w.rotation = Vector3(0.0, steer_rad if is_front else 0.0, spin_rad)

func _setup_live_traffic() -> void:
	if live_traffic == null:
		return
	_apply_burley_recursive(live_traffic)
	# Outer CCW traffic sharing lanes smoothly with Bus #1 (safe headway prevents ever clipping Bus #1!)
	var outer_cfg := [
		["Traffic_Taxi_Outer",  125.0, 9.4, 0.33],
		["Traffic_Lapin_Outer", 215.0, 8.8, 0.29],
		["Traffic_Crown_Outer", 308.0, 9.6, 0.33],
	]
	for item in outer_cfg:
		var nd := live_traffic.get_node_or_null(item[0]) as Node3D
		if nd != null:
			_outer_cars.append({
				"node": nd, "s": float(item[1]), "speed": float(item[2]),
				"radius": float(item[3]), "wheels": _collect_wheels(nd),
				"spin": 0.0, "steer": 0.0,
			})
			var st := _loop_sample(float(item[1]))
			nd.position = st["pos"]
			nd.rotation = Vector3(0.0, st["yaw"], 0.0)

	# Inner CW oncoming traffic (2nd Nagoya Bus + Crown Taxi + Suzuki Lapin + Crown Sedan!)
	var inner_cfg := [
		["Bus2_Counter",         28.0, 7.6, 0.492],
		["Traffic_Taxi_Inner",  102.0, 9.2, 0.33],
		["Traffic_Lapin_Inner", 184.0, 8.6, 0.29],
		["Traffic_Crown_Inner", 258.0, 9.4, 0.33],
	]
	for item in inner_cfg:
		var nd := live_traffic.get_node_or_null(item[0]) as Node3D
		if nd != null:
			_inner_cars.append({
				"node": nd, "s": float(item[1]), "speed": float(item[2]),
				"radius": float(item[3]), "wheels": _collect_wheels(nd),
				"spin": 0.0, "steer": 0.0,
			})
			var st := _inner_sample(float(item[1]))
			nd.position = st["pos"]
			nd.rotation = Vector3(0.0, st["yaw"], 0.0)

func _play_first_anim(ch: Node, speed_scale: float = 1.0, phase_offset: float = 0.0) -> void:
	var ap := ch.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if ap != null:
		var anims := ap.get_animation_list()
		if anims.size() > 0:
			var anim := ap.get_animation(anims[0])
			if anim != null:
				anim.loop_mode = Animation.LOOP_LINEAR
				ap.play(anims[0], -1.0, speed_scale)
				ap.seek(fposmod(phase_offset, maxf(0.1, anim.length)), true)

func _setup_citizens() -> void:
	# 1. Existing 3 Bus-Stop Waiting NPCs
	for cname in ["WaitingAdult", "WaitingWoman", "BusGuideNPC"]:
		var ch := get_node_or_null("../" + cname)
		if ch != null:
			_apply_burley_recursive(ch)
			_play_first_anim(ch, 1.0, 0.0)

	# 2. 6 Patrolling Walking Japanese Citizens (Student, Shopper, Elder) with Walk_Loop!
	if living_citizens == null:
		return
	var patrol_defs := [
		# [node_name, start_pos(Godot), end_pos(Godot), start_t, walk_speed(m/s), anim_speed]
		["Walk_Student_North",          Vector3(-23.0, 0.18,  -9.2), Vector3(  7.5, 0.18,  -9.2), 0.35, 1.45, 1.12],
		["Walk_Shopper_NorthEast",      Vector3( 26.8, 0.18, -10.5), Vector3( 49.0, 0.18, -10.5), 0.45, 1.28, 1.02],
		["Walk_Shopper_SideLane",       Vector3( 10.4, 0.02, -13.0), Vector3( 10.4, 0.02, -42.0), 0.25, 1.25, 1.00],
		["Walk_Elder_Park",             Vector3(-44.0, 0.18,   9.4), Vector3( -9.5, 0.18,   9.4), 0.55, 1.05, 0.88],
		["Walk_Student_SouthFumikiri",  Vector3(-34.0, 0.18,  50.6), Vector3( 42.0, 0.18,  50.6), 0.52, 1.42, 1.10],
		["Walk_Elder_WestAve",          Vector3(-63.8, 0.18,  12.5), Vector3(-63.8, 0.18,  45.5), 0.40, 1.04, 0.86],
	]
	for idx in range(patrol_defs.size()):
		var d: Array = patrol_defs[idx]
		var nd := living_citizens.get_node_or_null(d[0]) as Node3D
		if nd != null:
			_apply_burley_recursive(nd)
			_play_first_anim(nd, float(d[5]), float(idx) * 0.23)
			var p0: Vector3 = d[1]
			var p1: Vector3 = d[2]
			var t0: float = float(d[3])
			nd.position = p0.lerp(p1, t0)
			var dv := (p1 - p0).normalized()
			nd.rotation = Vector3(0.0, atan2(dv.x, dv.z), 0.0)
			_walkers.append({
				"node": nd, "p0": p0, "p1": p1, "t": t0, "dir": 1.0,
				"speed": float(d[4]), "dist": maxf(0.1, p0.distance_to(p1))
			})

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
		xb = 53.5 - s; yb = 5.25; ry = 0.0
	elif s < c2:
		var ang := ((s - c1) / ARC_LEN) * PI * 0.5
		xb = -53.5 - LOOP_R * sin(ang); yb = -1.25 + LOOP_R * cos(ang); ry = ang; turning = true
	elif s < c3:
		xb = -60.0; yb = -1.25 - (s - c2); ry = PI * 0.5
	elif s < c4:
		var ang := ((s - c3) / ARC_LEN) * PI * 0.5
		xb = -53.5 - LOOP_R * cos(ang); yb = -51.5 - LOOP_R * sin(ang); ry = PI * 0.5 + ang; turning = true
	elif s < c5:
		xb = -53.5 + (s - c4); yb = -58.0; ry = PI
	elif s < c6:
		var ang := ((s - c5) / ARC_LEN) * PI * 0.5
		xb = 53.5 + LOOP_R * sin(ang); yb = -51.5 - LOOP_R * cos(ang); ry = PI + ang; turning = true
	elif s < c7:
		xb = 60.0; yb = -51.5 + (s - c6); ry = PI * 1.5
	else:
		var ang := ((s - c7) / ARC_LEN) * PI * 0.5
		xb = 53.5 + LOOP_R * cos(ang); yb = -1.25 + LOOP_R * sin(ang); ry = PI * 1.5 + ang; turning = true

	return {"pos": Vector3(xb, 0.02, -yb), "yaw": ry, "turning": turning}

func _inner_sample(s_in: float) -> Dictionary:
	## Inner Counter-Loop (CW oncoming traffic: Sakae S East -> East S -> South W -> West N).
	var s := fposmod(s_in, IN_TOTAL)
	var xb := 0.0
	var yb := 0.0
	var ry := 0.0
	var turning := false

	var c1 := IN_X_LEN
	var c2 := c1 + IN_ARC
	var c3 := c2 + IN_Y_LEN
	var c4 := c3 + IN_ARC
	var c5 := c4 + IN_X_LEN
	var c6 := c5 + IN_ARC
	var c7 := c6 + IN_Y_LEN

	if s < c1:
		# North-Southbound carriageway going East (+X)
		xb = -51.6 + s; yb = -3.85; ry = PI
	elif s < c2:
		# NE Inner Corner: East (+X) -> South (-Y), center (+51.6, -8.05)
		var ang := ((s - c1) / IN_ARC) * PI * 0.5
		xb = 51.6 + IN_R * sin(ang); yb = -8.05 + IN_R * cos(ang); ry = PI - ang; turning = true
	elif s < c3:
		# East Ave going South (-Y)
		xb = 55.8; yb = -8.05 - (s - c2); ry = PI * 0.5
	elif s < c4:
		# SE Inner Corner: South (-Y) -> West (-X), center (+51.6, -49.6)
		var ang := ((s - c3) / IN_ARC) * PI * 0.5
		xb = 51.6 + IN_R * cos(ang); yb = -49.6 - IN_R * sin(ang); ry = PI * 0.5 - ang; turning = true
	elif s < c5:
		# South Osu Boulevard going West (-X) across Fumikiri!
		xb = 51.6 - (s - c4); yb = -53.8; ry = 0.0
	elif s < c6:
		# SW Inner Corner: West (-X) -> North (+Y), center (-51.6, -49.6)
		var ang := ((s - c5) / IN_ARC) * PI * 0.5
		xb = -51.6 - IN_R * sin(ang); yb = -49.6 - IN_R * cos(ang); ry = -ang; turning = true
	elif s < c7:
		# West Temple Ave going North (+Y)
		xb = -55.8; yb = -49.6 + (s - c6); ry = -PI * 0.5
	else:
		# NW Inner Corner: North (+Y) -> East (+X), center (-51.6, -8.05)
		var ang := ((s - c7) / IN_ARC) * PI * 0.5
		xb = -51.6 - IN_R * cos(ang); yb = -8.05 + IN_R * sin(ang); ry = -PI * 0.5 - ang; turning = true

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
		_god_pos = cam.global_position
		var eul := cam.global_basis.get_euler()
		_god_yaw = eul.y
		_god_pitch = clampf(eul.x, -1.48, 1.48)
		cam.fov = 52.0
		_apply_god_camera()
		if _bus_audio != null:
			_bus_audio.set_cabin_mode(false)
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

	# 1. LIVE TRAFFIC: Bus #1 + 3 Outer Sculpted Cars + 2nd Bus + 3 Oncoming Inner Sculpted Cars!
	var bus1_inst_spd := 0.0
	var bus1_turning := false
	var bus2_inst_spd := 0.0
	var bus2_turning := false

	if _bus_running:
		if _bus_node != null:
			var bus_step := 0.0
			if _bus_wait > 0.0:
				_bus_wait -= delta
				_bus_speed = lerpf(_bus_speed, 0.0, minf(1.0, delta * 9.0))
				if not _bus_depart_sfx_fired and _bus_wait <= 1.25 and _bus_wait > 0.0:
					_bus_depart_sfx_fired = true
					if _bus_audio != null:
						_bus_audio.trigger_departure_sequence()
			else:
				_bus_depart_sfx_fired = false
				var target_s: float = STOP_S[_next_stop_idx]
				var dist_ahead := fposmod(target_s - _bus_s, LOOP_TOTAL)
				var cur_st := _loop_sample(_bus_s)
				bus1_turning = cur_st["turning"]
				var max_spd := 4.8 if bus1_turning else BUS_CRUISE_SPEED
				var tgt_spd := max_spd
				if dist_ahead < 16.0:
					tgt_spd = clampf(dist_ahead * 0.54, 0.75, max_spd)
				var prev_s: float = STOP_S[(_next_stop_idx + STOP_S.size() - 1) % STOP_S.size()]
				var dist_since := fposmod(_bus_s - prev_s, LOOP_TOTAL)
				if dist_since < 12.0:
					tgt_spd = minf(tgt_spd, clampf(0.8 + dist_since * 0.68, 0.8, max_spd))
				var accel_rate := 2.2 if tgt_spd > _bus_speed else 3.2
				_bus_speed = lerpf(_bus_speed, tgt_spd, minf(1.0, delta * accel_rate))
				var step := _bus_speed * delta
				if step >= dist_ahead:
					bus_step = dist_ahead
					_bus_s = target_s
					_bus_speed = 0.0
					_bus_wait = 3.8
					_bus_depart_sfx_fired = false
					_next_stop_idx = (_next_stop_idx + 1) % STOP_S.size()
					if _bus_audio != null:
						_bus_audio.trigger_stop_arrival()
					_refresh_hud()
				else:
					bus_step = step
					_bus_s = fposmod(_bus_s + step, LOOP_TOTAL)
			bus1_inst_spd = bus_step / maxf(0.0001, delta)
			_apply_bus_pose(_bus_s)
			_bus_wheel_spin = fposmod(_bus_wheel_spin + bus_step / 0.492, TAU)
			_bus_steer = lerpf(_bus_steer, 0.28 if bus1_turning else 0.0, minf(1.0, delta * 6.0))
			_spin_wheels(_bus_wheels, _bus_wheel_spin, _bus_steer)

		# Outer loop cars yield cleanly behind Bus #1 and behind each other (zero clipping!)
		for i in range(_outer_cars.size()):
			var car: Dictionary = _outer_cars[i]
			var s_c: float = car["s"]
			var st := _loop_sample(s_c)
			var spd: float = minf(car["speed"], 5.2 if st["turning"] else car["speed"])
			# Check nearest leader ahead (Bus #1 + other outer cars)
			var min_gap := fposmod(_bus_s - s_c, LOOP_TOTAL)
			for j in range(_outer_cars.size()):
				if j != i:
					min_gap = minf(min_gap, fposmod(_outer_cars[j]["s"] - s_c, LOOP_TOTAL))
			if min_gap < 11.5:
				spd = 0.0
			elif min_gap < 22.0:
				spd *= clampf((min_gap - 11.5) / 10.5, 0.15, 1.0)
			var ds := spd * delta
			s_c = fposmod(s_c + ds, LOOP_TOTAL)
			car["s"] = s_c
			var nst := _loop_sample(s_c)
			var nd: Node3D = car["node"]
			nd.position = nst["pos"]
			nd.rotation = Vector3(0.0, nst["yaw"], 0.0)
			car["spin"] = fposmod(float(car["spin"]) + ds / float(car["radius"]), TAU)
			car["steer"] = lerpf(float(car["steer"]), 0.26 if nst["turning"] else 0.0, minf(1.0, delta * 6.0))
			_spin_wheels(car["wheels"], float(car["spin"]), float(car["steer"]))

		# Inner oncoming loop (Bus #2 + Crown Taxi + Lapin + Crown Sedan)
		for i in range(_inner_cars.size()):
			var car: Dictionary = _inner_cars[i]
			var s_c: float = car["s"]
			var st := _inner_sample(s_c)
			var spd: float = minf(car["speed"], 4.8 if st["turning"] else car["speed"])
			var min_gap := 999.0
			for j in range(_inner_cars.size()):
				if j != i:
					min_gap = minf(min_gap, fposmod(_inner_cars[j]["s"] - s_c, IN_TOTAL))
			if min_gap < 13.0:
				spd = 0.0
			elif min_gap < 22.0:
				spd *= clampf((min_gap - 13.0) / 9.0, 0.2, 1.0)
			var ds := spd * delta
			s_c = fposmod(s_c + ds, IN_TOTAL)
			car["s"] = s_c
			var nst := _inner_sample(s_c)
			var nd: Node3D = car["node"]
			nd.position = nst["pos"]
			nd.rotation = Vector3(0.0, nst["yaw"], 0.0)
			car["spin"] = fposmod(float(car["spin"]) + ds / float(car["radius"]), TAU)
			car["steer"] = lerpf(float(car["steer"]), -0.26 if nst["turning"] else 0.0, minf(1.0, delta * 6.0))
			_spin_wheels(car["wheels"], float(car["spin"]), float(car["steer"]))
			if nd.name.begins_with("Bus2"):
				bus2_inst_spd = spd
				bus2_turning = nst["turning"]

	# 1b. UPDATE REAL-TIME DIESEL ENGINE & PNEUMATIC AUDIO FOR BOTH NAGOYA BUSES
	if _bus_audio != null:
		_bus_audio.update_powertrain(delta, bus1_inst_spd if _bus_running else 0.0, bus1_turning, (not _bus_running) or (_bus_wait > 0.0))
	if _bus2_audio != null:
		_bus2_audio.update_powertrain(delta, bus2_inst_spd if _bus_running else 0.0, bus2_turning, not _bus_running)

	if (_cam_preset == 1 or _cam_preset == 7) and not _godmode:
		_hud_telemetry_t += delta
		if _hud_telemetry_t >= 0.15:
			_hud_telemetry_t = 0.0
			_refresh_hud()

	# 2. LIVING WALKING CITIZENS patrolling sidewalks, side lane & Fumikiri!
	for w in _walkers:
		var dt_t: float = (w["speed"] / w["dist"]) * delta * w["dir"]
		var nt: float = w["t"] + dt_t
		if nt >= 1.0:
			nt = 1.0
			w["dir"] = -1.0
		elif nt <= 0.0:
			nt = 0.0
			w["dir"] = 1.0
		w["t"] = nt
		var p0: Vector3 = w["p0"]
		var p1: Vector3 = w["p1"]
		var nd: Node3D = w["node"]
		nd.position = p0.lerp(p1, nt)
		var dv: Vector3 = ((p1 - p0) * w["dir"]).normalized()
		var tgt_yaw := atan2(dv.x, dv.z)
		nd.rotation.y = lerp_angle(nd.rotation.y, tgt_yaw, minf(1.0, delta * 7.5))

	# 3. GODMODE 6-DOF FREE-FLY CAMERA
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

	# 4. PRESET CAMERAS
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
		target.x = clampf(target.x + mv.x, -86.0, 86.0)
		target.z = clampf(target.z + mv.z, -48.0, 86.0)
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
				distance = clampf(distance * 0.90, 4.0, 140.0)
				_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			if _godmode:
				_god_speed = clampf(_god_speed / 1.18, 3.0, 80.0)
				_refresh_hud()
			else:
				distance = clampf(distance * 1.10, 4.0, 140.0)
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
			KEY_V:
				_audio_muted = not _audio_muted
				if _bus_audio != null: _bus_audio.set_muted(_audio_muted)
				if _bus2_audio != null: _bus2_audio.set_muted(_audio_muted)
				_refresh_hud()
			KEY_R: _apply_res((_res_mode + 1) % 3)
			KEY_F11:
				var win := get_window()
				win.mode = Window.MODE_WINDOWED if win.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN

func _apply_camera_preset(p: int) -> void:
	_cam_preset = p
	match p:
		0:
			target = Vector3(11.0, 2.9, -5.0); distance = 24.8; yaw = -1.56; pitch = 0.04; cam.fov = 40.0
		1:
			cam.fov = 48.0
		2:
			target = Vector3(0.0, 2.0, 26.0); distance = 112.0; yaw = -0.78; pitch = 0.56; cam.fov = 40.0
		3:
			target = Vector3(17.5, 3.6, -1.0); distance = 19.0; yaw = -1.05; pitch = 0.14; cam.fov = 40.0
		4:
			target = Vector3(11.8, 2.2, -31.0); distance = 18.5; yaw = 0.03; pitch = 0.03; cam.fov = 40.0
		5:
			target = Vector3(-34.0, 2.4, -1.5); distance = 34.0; yaw = 1.50; pitch = 0.42; cam.fov = 44.0
		6:
			target = Vector3(22.0, 2.5, 56.5); distance = 24.0; yaw = -1.50; pitch = 0.06; cam.fov = 42.0
		7:
			target = _bus_pos + Vector3(0.0, 2.0, 0.0); distance = 14.5; yaw = -0.82; pitch = 0.16; cam.fov = 40.0
	if p != 1:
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
		sky.panorama = _sky_tex_day; sky.energy_multiplier = 1.25; env.sky_rotation = Vector3(0.0, 0.44, 0.0)
		env.ambient_light_color = Color(0.56, 0.66, 0.78, 1); env.ambient_light_energy = 0.72
		env.fog_light_color = Color(0.75, 0.82, 0.89, 1); env.fog_density = 0.0022; env.tonemap_exposure = 0.94
		sun.light_energy = 1.32; sun.light_color = Color(1.0, 0.96, 0.90); sun.rotation_degrees = Vector3(-42.0, -30.0, 0.0)
		for s in _spills: s.light_energy = 0.45
	elif m == 1:
		sky.panorama = _sky_tex_dusk; sky.energy_multiplier = 1.05; env.sky_rotation = Vector3(0.0, 0.45, 0.0)
		env.ambient_light_color = Color(0.52, 0.46, 0.56, 1); env.ambient_light_energy = 0.52
		env.fog_light_color = Color(0.76, 0.60, 0.50, 1); env.fog_density = 0.0026; env.tonemap_exposure = 0.92
		sun.light_energy = 1.05; sun.light_color = Color(1.0, 0.66, 0.40); sun.rotation_degrees = Vector3(-14.0, -48.0, 0.0)
		for s in _spills: s.light_energy = 1.65
	else:
		sky.panorama = _sky_tex_night; sky.energy_multiplier = 0.36; env.sky_rotation = Vector3(0.0, 0.70, 0.0)
		env.ambient_light_color = Color(0.20, 0.28, 0.44, 1); env.ambient_light_energy = 0.24
		env.fog_light_color = Color(0.09, 0.13, 0.21, 1); env.fog_density = 0.0030; env.tonemap_exposure = 1.04
		sun.light_energy = 0.18; sun.light_color = Color(0.48, 0.62, 0.92); sun.rotation_degrees = Vector3(-48.0, -24.0, 0.0)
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
	var astate := "MUTE" if _audio_muted else "ON"
	var next_stop: String = STOP_NAMES[_next_stop_idx]
	var tele := ""
	if (_cam_preset == 1 or _cam_preset == 7) and _bus_audio != null:
		tele = "  |  %s" % _bus_audio.get_telemetry_string()
	status_label.text = "名古屋バス案内  |  Próx: %s%s  |  %s  |  Cám: %s  |  Tráfico: %s  |  Audio[V]: %s  |  [G] Godmode  [C] Cám  [1-3] Cielo" % [next_stop, tele, tnames[_time_mode], cnames[_cam_preset], bstate, astate]
