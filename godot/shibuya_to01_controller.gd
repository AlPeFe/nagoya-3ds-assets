extends Node3D
## Tokyo 2005 — Real 4-Intersection Closed-Loop Shibuya City Controller (Toei Bus 都01)
## 4 Real 90-degree turns around Shibuya:
##   (0,-86) Shibuya Scramble -> (106,-86) Miyamasuzaka/Meiji-dori -> (106,0) Route 246 -> (0,0) Shibuya West!
##   - [P] Toggle AUTO-LOOP (smoothly turns all 4 intersections & stops at all 4 bus stops) vs MANUAL FREE-DRIVE (WASD + Q/E + Space)
##   - Spawns 46 animated Shibuya pedestrians (24 crossing Shibuya Scramble!) + 11 live looping 2005 Tokyo vehicles!
##   - [C] 5 cameras (Shibuya Scramble Crowd / Cabina 3D Bus / 3ª Persona TBG2 / Meiji-dori / Route 246 Shuto Expwy)
##   - [G] Godmode  |  [1-3] Día / Ocaso Ruta 96 / Noche Neón  |  [V] Audio  |  [R] 400x240 3DS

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

const SCENES_VEH := {
	"bus":   preload("res://assets/bus_toei_u23/toei_bus_blue_ribbon_2005.glb"),
	"taxi":  preload("res://assets/vehicles_jp_3ds/veh_jp_taxi_crown_3ds.glb"),
	"crown": preload("res://assets/vehicles_jp_3ds/veh_jp_crown_sedan_3ds.glb"),
	"lapin": preload("res://assets/vehicles_jp_3ds/veh_jp_lapin_3ds.glb"),
}
const SCENES_CHAR := [
	preload("res://assets/npc_nagoya_adult_psx3ds/npc_nagoya_adult_psx3ds.glb"),
	preload("res://assets/npc_nagoya_woman_psx3ds/npc_nagoya_woman_psx3ds.glb"),
	preload("res://assets/npc_jp_student_psx3ds/npc_jp_student_psx3ds.glb"),
	preload("res://assets/npc_jp_shopper_psx3ds/npc_jp_shopper_psx3ds.glb"),
	preload("res://assets/npc_jp_elder_psx3ds/npc_jp_elder_psx3ds.glb"),
]

const SKIP_VCOL := [
	"TK_", "SB_", "PS2_Asphalt", "PS2_Sidewalk", "PS2_Paint", "Manhole", "Shoji",
	"KissaGlass", "Win2F", "OfficeGlass", "SkyOfficeGlass", "Konbini", "DoorLobby",
	"Sign", "Plaq", "Vend", "Tenji", "PoleWarn", "Lantern", "RedBeacon",
	"PaintWhite", "WireBlack", "Asphalt", "Sidewalk"
]

var target := Vector3(-10.0, 6.5, -94.0)
var distance := 34.0
var yaw := 0.82
var pitch := 0.25
var _dragging := false
var _cam_preset := 0
var _time_mode := 0
var _res_mode := 0
var _ambient_t := 0.0
var _hud_t := 0.0

var _godmode := false
var _god_pos := Vector3(16.0, 9.5, -68.0)
var _god_yaw := 0.65
var _god_pitch := -0.18
var _god_speed := 18.0
var _mouse_captured := false

# Smooth rounded 4-turn closed bus loop (Left-hand traffic clockwise around Shibuya!)
var _bus_path: Array[Vector2] = []
var _bus_cum_len: Array[float] = []
var _bus_total_len := 1.0
var _inner_ccw_path: Array[Vector2] = []
var _inner_ccw_len: Array[float] = []
var _inner_ccw_total := 1.0

var _stop_s: Array[Dictionary] = []  # {"name": str, "s": float}

var _manual_drive := false
var _traffic_running := true
var _bus_s := 32.0
var _bus_pos := Vector2(-4.8, -46.0)
var _bus_heading := -PI * 0.5  # World XZ heading in radians (0=+X, -PI/2=-Z North)
var _bus_speed := 7.2
var _bus_wait := 0.0
var _doors_open := false
var _next_stop_idx := 0
var _bus_depart_sfx_fired := false
var _blinker := 0
var _bus_wheels: Array[Node3D] = []
var _bus_spin := 0.0
var _bus_audio: Node3D = null
var _audio_muted := false
var _sim_clock_sec := 17 * 3600 + 10 * 60 + 20.0

var _vehicles: Array[Dictionary] = []
var _walkers: Array[Dictionary] = []

var _lbl_next: Label = null
var _bar_next: ProgressBar = null
var _lbl_speed: Label = null
var _lbl_blink_l: Label = null
var _lbl_blink_r: Label = null
var _lbl_clock: Label = null
var _lbl_door: Label = null

func _build_rounded_loop(x_l: float, x_r: float, z_bot: float, z_top: float, r: float, cw: bool) -> Dictionary:
	# Builds a smooth closed rectangle with circular corner arcs of radius `r` in XZ plane!
	var pts: Array[Vector2] = []
	var segs := 8
	if cw:
		# Clockwise in Godot XZ (North=-Z, East=+X, South=+Z, West=-X):
		# NW corner (x_l+r, z_top+r) arc from PI -> 1.5*PI, etc.
		var corners := [
			[Vector2(x_l + r, z_top + r), PI,       1.5 * PI], # NW: heading North -> East
			[Vector2(x_r - r, z_top + r), 1.5 * PI, 2.0 * PI], # NE: heading East -> South
			[Vector2(x_r - r, z_bot - r), 0.0,      0.5 * PI], # SE: heading South -> West
			[Vector2(x_l + r, z_bot - r), 0.5 * PI, PI],       # SW: heading West -> North
		]
		for c in corners:
			var cen: Vector2 = c[0]
			var a0: float = float(c[1])
			var a1: float = float(c[2])
			for k in range(segs + 1):
				var a := lerpf(a0, a1, float(k) / float(segs))
				pts.append(Vector2(cen.x + cos(a) * r, cen.y + sin(a) * r))
	else:
		# Counter-clockwise oncoming inner loop!
		var corners := [
			[Vector2(x_l + r, z_bot - r), PI,       0.5 * PI], # SW: South -> East
			[Vector2(x_r - r, z_bot - r), 0.5 * PI, 0.0],      # SE: East -> North
			[Vector2(x_r - r, z_top + r), 2.0 * PI, 1.5 * PI], # NE: North -> West
			[Vector2(x_l + r, z_top + r), 1.5 * PI, PI],       # NW: West -> South
		]
		for c in corners:
			var cen: Vector2 = c[0]
			var a0: float = float(c[1])
			var a1: float = float(c[2])
			for k in range(segs + 1):
				var a := lerpf(a0, a1, float(k) / float(segs))
				pts.append(Vector2(cen.x + cos(a) * r, cen.y + sin(a) * r))
	pts.append(pts[0])
	var cum: Array[float] = [0.0]
	var tot := 0.0
	for i in range(1, pts.size()):
		tot += pts[i - 1].distance_to(pts[i])
		cum.append(tot)
	return {"pts": pts, "cum": cum, "total": maxf(1.0, tot)}

func _sample_loop(pts: Array[Vector2], cum: Array[float], total: float, s: float) -> Dictionary:
	var ws := fposmod(s, total)
	for i in range(1, cum.size()):
		if ws <= cum[i] or i == cum.size() - 1:
			var seg := maxf(0.0001, cum[i] - cum[i - 1])
			var t := clampf((ws - cum[i - 1]) / seg, 0.0, 1.0)
			var p := pts[i - 1].lerp(pts[i], t)
			var d := (pts[i] - pts[i - 1]).normalized()
			return {"pos": p, "heading": atan2(d.y, d.x)}
	return {"pos": pts[0], "heading": 0.0}

func _find_closest_s(pts: Array[Vector2], cum: Array[float], target_pt: Vector2) -> float:
	var best_d := 1e9
	var best_s := 0.0
	for i in range(pts.size()):
		var d := pts[i].distance_to(target_pt)
		if d < best_d:
			best_d = d
			best_s = cum[i]
	return best_s

func _ready() -> void:
	_configure_city_materials(city_node)
	_apply_actor_materials(toei_bus)
	_bus_wheels = _collect_wheels(toei_bus)

	# Outer clockwise Left-Hand-Traffic Bus Loop: West X=-4.8, East X=110.8, North Z=-90.8, South Z=+4.8!
	var bdata := _build_rounded_loop(-4.8, 110.8, 4.8, -90.8, 8.0, true)
	_bus_path = bdata["pts"]
	_bus_cum_len = bdata["cum"]
	_bus_total_len = float(bdata["total"])

	# Inner counter-clockwise oncoming traffic loop!
	var idata := _build_rounded_loop(4.4, 101.6, -4.4, -81.6, 7.0, false)
	_inner_ccw_path = idata["pts"]
	_inner_ccw_len = idata["cum"]
	_inner_ccw_total = float(idata["total"])

	# Register all 4 real Toei Bus Stops along the closed loop!
	_stop_s = [
		{"name": "渋谷駅前 (Shibuya Sta.)",  "s": _find_closest_s(_bus_path, _bus_cum_len, Vector2(-4.8, -58.0))},
		{"name": "宮益坂 (Miyamasuzaka)",    "s": _find_closest_s(_bus_path, _bus_cum_len, Vector2(68.0, -90.8))},
		{"name": "渋谷警察署前 (Meiji-dori)", "s": _find_closest_s(_bus_path, _bus_cum_len, Vector2(110.8, -44.0))},
		{"name": "渋谷駅西口 (Route 246)",   "s": _find_closest_s(_bus_path, _bus_cum_len, Vector2(26.0, 4.8))},
	]
	_stop_s.sort_custom(func(a, b): return float(a["s"]) < float(b["s"]))
	_bus_s = fposmod(float(_stop_s[0]["s"]) - 28.0, _bus_total_len)

	_setup_audio()
	_spawn_live_traffic()
	_spawn_shibuya_crowd()
	_build_tbg2_hud()
	_sync_bus_from_s()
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

func _spawn_live_traffic() -> void:
	# 11 Live 2005 Tokyo Vehicles driving around BOTH clockwise & counter-clockwise Shibuya loops!
	var cfgs := [
		["bus",   true,  0.48,  8.6, 0.48],
		["taxi",  true,  0.22, 10.5, 0.33],
		["crown", true,  0.72, 10.2, 0.33],
		["lapin", true,  0.88,  9.2, 0.29],
		["taxi",  false, 0.08, 10.4, 0.33],
		["crown", false, 0.25,  9.8, 0.33],
		["lapin", false, 0.42,  9.0, 0.29],
		["taxi",  false, 0.58, 10.6, 0.33],
		["crown", false, 0.74,  9.6, 0.33],
		["lapin", false, 0.90,  8.8, 0.29],
	]
	for idx in range(cfgs.size()):
		var c: Array = cfgs[idx]
		var ps: PackedScene = SCENES_VEH[c[0]]
		var nd := ps.instantiate() as Node3D
		nd.name = "LiveVeh_%d_%s" % [idx, c[0]]
		traffic_root.add_child(nd)
		_apply_actor_materials(nd)
		var is_cw: bool = bool(c[1])
		var tot := _bus_total_len if is_cw else _inner_ccw_total
		_vehicles.append({
			"node": nd, "cw": is_cw, "s": float(c[2]) * tot, "speed": float(c[3]),
			"radius": float(c[4]), "wheels": _collect_wheels(nd), "spin": 0.0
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

func _spawn_shibuya_crowd() -> void:
	# 46 Animated Shibuya Citizens: 24 crossing Shibuya Scramble + 8 Hachiko Plaza + 14 Avenues & Stops!
	var rng := RandomNumberGenerator.new()
	rng.seed = 2005
	var idx := 0
	# 1. 12 Pedestrians streaming across the diagonal Shibuya Scramble (0, -86)!
	for k in range(12):
		var lat := rng.randf_range(-2.2, 2.2)
		var p0 := Vector3(-8.5 + lat, 0.02, -94.5 + lat)
		var p1 := Vector3( 8.5 + lat, 0.02, -77.5 + lat)
		if k % 2 == 1:
			var tmp := p0; p0 = p1; p1 = tmp
		_add_walker(idx, p0, p1, rng.randf(), rng.randf_range(1.18, 1.55))
		idx += 1
	# 2. 12 Pedestrians crossing the 4 orthogonal Shibuya Scramble zebras!
	var ortho := [
		[Vector3(-10.5, 0.02, -80.5), Vector3(-10.5, 0.02, -91.5)],
		[Vector3( 10.5, 0.02, -91.5), Vector3( 10.5, 0.02, -80.5)],
		[Vector3( -6.0, 0.02, -96.5), Vector3(  6.0, 0.02, -96.5)],
		[Vector3(  6.0, 0.02, -75.5), Vector3( -6.0, 0.02, -75.5)],
	]
	for g in ortho:
		for m in range(3):
			var off := Vector3(rng.randf_range(-1.1, 1.1), 0.0, rng.randf_range(-1.1, 1.1))
			_add_walker(idx, g[0] + off, g[1] + off, float(m) / 3.0 + rng.randf_range(0.0, 0.2), rng.randf_range(1.15, 1.50))
			idx += 1
	# 3. 14 Pedestrians strolling Koen-dori, Miyamasuzaka, Meiji-dori & Route 246!
	var avenues := [
		[Vector3(-9.0, 0.18, -16.0), Vector3(-9.0, 0.18, -72.0)],
		[Vector3( 9.0, 0.18, -50.0), Vector3( 9.0, 0.18, -16.0)],
		[Vector3(56.0, 0.18, -94.5), Vector3(92.0, 0.18, -94.5)],
		[Vector3(92.0, 0.18, -77.5), Vector3(56.0, 0.18, -77.5)],
		[Vector3(114.5, 0.18, -70.0), Vector3(114.5, 0.18, -16.0)],
		[Vector3(97.5, 0.18, -16.0), Vector3(97.5, 0.18, -70.0)],
		[Vector3(88.0, 0.18,  8.8), Vector3(16.0, 0.18,  8.8)],
	]
	for av in avenues:
		for m in range(2):
			_add_walker(idx, av[0], av[1], float(m) * 0.5 + 0.15, rng.randf_range(1.1, 1.42))
			idx += 1
	# 4. 8 Stationary/Idle Citizens at Hachiko Plaza & waiting at the 4 Toei Bus Stops!
	var idles := [
		Vector3(17.5, 0.28, -67.2), Vector3(19.2, 0.28, -68.5), Vector3(24.5, 0.28, -69.5), Vector3(16.8, 0.28, -69.8),
		Vector3(-8.4, 0.18, -56.5), Vector3(69.5, 0.18, -94.5), Vector3(114.5, 0.18, -42.5), Vector3(24.5, 0.18, 8.4),
	]
	for p in idles:
		var ch := SCENES_CHAR[idx % SCENES_CHAR.size()].instantiate() as Node3D
		ch.name = "IdlePed_%02d" % idx
		ch.position = p
		ch.rotation.y = rng.randf_range(0.0, TAU)
		citizens_root.add_child(ch)
		_apply_actor_materials(ch)
		_play_first_anim(ch, 0.75, float(idx) * 0.2)
		idx += 1

func _add_walker(idx: int, p0: Vector3, p1: Vector3, t0: float, spd: float) -> void:
	var ch := SCENES_CHAR[idx % SCENES_CHAR.size()].instantiate() as Node3D
	ch.name = "WalkPed_%02d" % idx
	citizens_root.add_child(ch)
	_apply_actor_materials(ch)
	_play_first_anim(ch, spd * 0.82, float(idx) * 0.19)
	ch.position = p0.lerp(p1, t0)
	var dv := (p1 - p0).normalized()
	ch.rotation.y = atan2(dv.x, dv.z)
	_walkers.append({"node": ch, "p0": p0, "p1": p1, "t": t0, "dir": 1.0, "speed": spd, "dist": maxf(0.5, p0.distance_to(p1))})

func _build_tbg2_hud() -> void:
	var bm := MarginContainer.new()
	bm.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bm.offset_top = -82
	bm.add_theme_constant_override("margin_left", 18)
	bm.add_theme_constant_override("margin_right", 18)
	bm.add_theme_constant_override("margin_bottom", 10)
	hud_layer.add_child(bm)

	var panel := PanelContainer.new()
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
	panel.add_theme_stylebox_override("panel", sb)
	bm.add_child(panel)

	var hbox := HBoxContainer.new()
	hbox.add_theme_constant_override("separation", 20)
	panel.add_child(hbox)

	var v_left := VBoxContainer.new()
	v_left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hbox.add_child(v_left)
	_lbl_next = Label.new()
	_lbl_next.add_theme_color_override("font_color", Color(0.98, 0.95, 0.86))
	v_left.add_child(_lbl_next)
	_bar_next = ProgressBar.new()
	_bar_next.min_value = 0.0
	_bar_next.max_value = 100.0
	_bar_next.show_percentage = false
	_bar_next.custom_minimum_size = Vector2(210, 14)
	v_left.add_child(_bar_next)

	var h_mid := HBoxContainer.new()
	h_mid.add_theme_constant_override("separation", 12)
	hbox.add_child(h_mid)
	_lbl_blink_l = Label.new(); _lbl_blink_l.text = "◀"; _lbl_blink_l.add_theme_font_size_override("font_size", 22); h_mid.add_child(_lbl_blink_l)
	_lbl_speed = Label.new(); _lbl_speed.add_theme_font_size_override("font_size", 20); _lbl_speed.add_theme_color_override("font_color", Color(0.56, 0.98, 0.64)); h_mid.add_child(_lbl_speed)
	_lbl_blink_r = Label.new(); _lbl_blink_r.text = "▶"; _lbl_blink_r.add_theme_font_size_override("font_size", 22); h_mid.add_child(_lbl_blink_r)

	var v_right := VBoxContainer.new()
	v_right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hbox.add_child(v_right)
	_lbl_clock = Label.new(); _lbl_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; _lbl_clock.add_theme_color_override("font_color", Color(0.98, 0.82, 0.34)); v_right.add_child(_lbl_clock)
	_lbl_door = Label.new(); _lbl_door.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT; _lbl_door.add_theme_color_override("font_color", Color(0.76, 0.88, 0.98)); v_right.add_child(_lbl_door)

func _heading_to_model_yaw(heading_xz: float) -> float:
	# Bus/Vehicle GLB local -X = forward!
	# In Godot Y-rotation: local -X maps to (-cos(ry), 0, +sin(ry)) -> matches (cos(h), sin(h)) when ry = PI - h!
	return PI - heading_xz

func _sync_bus_from_s() -> void:
	var smp := _sample_loop(_bus_path, _bus_cum_len, _bus_total_len, _bus_s)
	_bus_pos = smp["pos"]
	_bus_heading = float(smp["heading"])
	_apply_bus_transform()

func _apply_bus_transform() -> void:
	if toei_bus != null:
		var bob := sin(_ambient_t * 10.0) * (0.004 if absf(_bus_speed) > 0.3 else 0.001)
		toei_bus.position = Vector3(_bus_pos.x, 0.02 + bob, _bus_pos.y)
		toei_bus.rotation = Vector3(0.0, _heading_to_model_yaw(_bus_heading), 0.0)

func _process(delta: float) -> void:
	_ambient_t += delta
	_sim_clock_sec += delta
	var inst_spd := 0.0

	if _manual_drive:
		# Real 2D steerable bus driving around ALL 4 Shibuya intersections!
		var thr := (1.0 if Input.is_key_pressed(KEY_W) else 0.0)
		var brk := (1.0 if Input.is_key_pressed(KEY_S) else 0.0)
		var str_in := (1.0 if Input.is_key_pressed(KEY_D) else 0.0) - (1.0 if Input.is_key_pressed(KEY_A) else 0.0)
		if _doors_open:
			_bus_speed = lerpf(_bus_speed, 0.0, minf(1.0, delta * 8.0))
		else:
			if thr > 0.0: _bus_speed = minf(14.0, _bus_speed + 4.0 * delta)
			elif brk > 0.0: _bus_speed = maxf(-3.5, _bus_speed - 6.5 * delta)
			else: _bus_speed = lerpf(_bus_speed, 0.0, minf(1.0, delta * 0.6))
			if absf(_bus_speed) > 0.15 and str_in != 0.0:
				_bus_heading += str_in * clampf(absf(_bus_speed) * 0.14, 0.35, 1.05) * delta * signf(_bus_speed)
		var ds := _bus_speed * delta
		_bus_pos += Vector2(cos(_bus_heading), sin(_bus_heading)) * ds
		inst_spd = absf(_bus_speed)
		_bus_spin = fposmod(_bus_spin + ds / 0.48, TAU)
		_apply_bus_transform()
		_spin_wheels(_bus_wheels, _bus_spin)
	elif _traffic_running:
		var ds := 0.0
		if _bus_wait > 0.0:
			_bus_wait -= delta
			_doors_open = _bus_wait > 0.9
			_bus_speed = lerpf(_bus_speed, 0.0, minf(1.0, delta * 9.0))
			if not _bus_depart_sfx_fired and _bus_wait <= 1.25 and _bus_wait > 0.0:
				_bus_depart_sfx_fired = true
				_blinker = 1
				if _bus_audio != null: _bus_audio.trigger_departure_sequence()
		else:
			_doors_open = false
			_bus_depart_sfx_fired = false
			var tgt_s: float = float(_stop_s[_next_stop_idx]["s"])
			var dist := fposmod(tgt_s - _bus_s, _bus_total_len)
			var tgt_spd := 8.8
			if dist < 20.0:
				_blinker = -1
				tgt_spd = clampf(dist * 0.50, 0.8, 8.8)
			else:
				_blinker = 0
			if dist < 0.45:
				_bus_s = tgt_s
				_bus_speed = 0.0
				_bus_wait = 4.0
				_doors_open = true
				_next_stop_idx = (_next_stop_idx + 1) % _stop_s.size()
				if _bus_audio != null: _bus_audio.trigger_stop_arrival()
			else:
				_bus_speed = lerpf(_bus_speed, tgt_spd, minf(1.0, delta * 2.5))
				ds = _bus_speed * delta
				_bus_s = fposmod(_bus_s + ds, _bus_total_len)
		inst_spd = ds / maxf(0.0001, delta)
		_bus_spin = fposmod(_bus_spin + ds / 0.48, TAU)
		_sync_bus_from_s()
		_spin_wheels(_bus_wheels, _bus_spin)

	if _bus_audio != null:
		_bus_audio.update_powertrain(delta, inst_spd, false, _doors_open or _bus_wait > 0.0 or (not _traffic_running and not _manual_drive))

	if _traffic_running:
		for v in _vehicles:
			var is_cw: bool = bool(v["cw"])
			var pts := _bus_path if is_cw else _inner_ccw_path
			var cum := _bus_cum_len if is_cw else _inner_ccw_len
			var tot := _bus_total_len if is_cw else _inner_ccw_total
			var step := float(v["speed"]) * delta
			v["s"] = fposmod(float(v["s"]) + step, tot)
			var smp := _sample_loop(pts, cum, tot, float(v["s"]))
			var p2: Vector2 = smp["pos"]
			var nd: Node3D = v["node"]
			nd.position = Vector3(p2.x, 0.02, p2.y)
			nd.rotation = Vector3(0.0, _heading_to_model_yaw(float(smp["heading"])), 0.0)
			v["spin"] = fposmod(float(v["spin"]) + step / float(v["radius"]), TAU)
			_spin_wheels(v["wheels"], float(v["spin"]))

	for w in _walkers:
		var nt: float = w["t"] + (w["speed"] / w["dist"]) * delta * w["dir"]
		if nt >= 1.0: nt = 1.0; w["dir"] = -1.0
		elif nt <= 0.0: nt = 0.0; w["dir"] = 1.0
		w["t"] = nt
		var nd: Node3D = w["node"]
		nd.position = (w["p0"] as Vector3).lerp(w["p1"] as Vector3, nt)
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
		# Cabina 3D Bus 都01 rotating cleanly with ALL 4 turns!
		var fwd := Vector3(cos(_bus_heading), 0.0, sin(_bus_heading))
		var right := Vector3(-sin(_bus_heading), 0.0, cos(_bus_heading))
		cam.global_position = Vector3(_bus_pos.x, 2.22, _bus_pos.y) + fwd * 4.35 + right * 0.55
		cam.look_at(cam.global_position + fwd * 28.0 + Vector3(0.0, -0.3, 0.0), Vector3.UP)
	elif _cam_preset == 2:
		# Classic Tokyo Bus Guide 3rd-Person Chase Cam rotating cleanly around all 4 turns!
		var fwd := Vector3(cos(_bus_heading), 0.0, sin(_bus_heading))
		cam.global_position = Vector3(_bus_pos.x, 4.8, _bus_pos.y) - fwd * 13.5
		cam.look_at(Vector3(_bus_pos.x, 2.2, _bus_pos.y) + fwd * 6.0, Vector3.UP)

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
					_godmode = false; _apply_camera_preset(1)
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
					_manual_drive = false; _god_pos = cam.global_position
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
		0: target = Vector3(-12.0, 7.0, -96.0); distance = 36.0; yaw = 0.78; pitch = 0.24; cam.fov = 42.0
		1: cam.fov = 54.0
		2: cam.fov = 46.0
		3: target = Vector3(106.0, 6.0, -24.0); distance = 52.0; yaw = 0.04; pitch = 0.08; cam.fov = 40.0
		4: target = Vector3(42.0, 5.5, 0.0); distance = 46.0; yaw = 1.48; pitch = 0.06; cam.fov = 42.0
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
		sky.panorama = _sky_dusk; sky.energy_multiplier = 1.05
		env.ambient_light_color = Color(0.60, 0.44, 0.36, 1); env.ambient_light_energy = 0.56
		env.fog_light_color = Color(0.84, 0.52, 0.32, 1); env.tonemap_exposure = 0.95
		sun.light_energy = 1.15; sun.light_color = Color(1.0, 0.60, 0.32); sun.rotation_degrees = Vector3(-14.0, -48.0, 0.0)
	else:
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
	if top_label == null: return
	var cnames := ["Shibuya Scramble (Crowd)", "Cabina Bus 都01", "3ª Persona (TBG2)", "Meiji-dori", "Route 246 / Shuto 3"]
	var tnames := ["Día Shibuya", "Ocaso Ruta 96", "Noche Neón"]
	var rnames := ["1080p", "720p", "400x240 3DS"]
	var mode_str: String = "MANUAL [WASD+QE+Space]" if _manual_drive else ("GODMODE [WASD+QE]" if _godmode else "AUTO-CIRCUITO 4 CRUCES")
	top_label.text = "東京バス案内2 · 都01 Shibuya 4-Intersection Loop  |  %s  |  %s  |  Cám: %s  |  %s  |  [P] Conducir [C] Cám [1-3] Luz" % [mode_str, tnames[_time_mode], cnames[_cam_preset], rnames[_res_mode]]
	if _lbl_next != null:
		var st_name: String = str(_stop_s[_next_stop_idx]["name"])
		var dist: float = fposmod(float(_stop_s[_next_stop_idx]["s"]) - _bus_s, _bus_total_len)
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
