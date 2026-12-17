extends Node3D
## Tokyo 2005 — Route 上23 · 浅草一丁目 (Asakusa Shitamachi First Block Controller)
## Authentic Tokyo Bus Annai 2 (PS2, 2005) x Nintendo 3DS playable slice:
##   - Left-hand traffic: Hero 2005 Toei Bus Hino Blue Ribbon drives East (+X) in North lane (Z = -2.25),
##     pulling smoothly into Active Stop 上23 浅草一丁目 with deep inline-6 diesel audio, gear shifts,
##     air brakes (PSHHH!) & door chime!
##   - Oncoming 2005 Crown Comfort Taxi, Suzuki Lapin & Crown Sedan in South lane (Z = +2.15) w/ spinning wheels!
##   - 7 Living 3d-character NPCs (3 waiting at Toei Stop + 4 patrolling sidewalks & Yokocho alley)!
##
## Controls:
##   [C] : Cycle 5 cameras (Paseo Asakusa / Cabina Bus 上23 / Vista 3/4 / Fachadas y Parada / Seguir Bus)
##   [G] : Toggle GODMODE Free-Fly (WASD+Q/E, Drag/[M] 360 look, [T] Bus)
##   [1-3] : Día Tokio / Ocaso / Noche Urbana
##   [V] : Mute / Unmute Toei Bus diesel & pneumatic audio
##   [B] : Pause / Resume live traffic
##   [R] : 1080p / 720p / 400x240 3DS native
##   [H] : Show / Hide HUD

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunTokyo")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var block_scene: Node3D = get_node("../AsakusaBlock")
@onready var toei_bus: Node3D = get_node("../ToeiBus_U23")
@onready var traffic_root: Node3D = get_node("../TokyoTraffic")
@onready var citizens_root: Node3D = get_node("../TokyoCitizens")
@onready var hud_layer: CanvasLayer = get_node("../HUD")
@onready var status_label: Label = get_node("../HUD/Margin/Panel/StatusLabel")

var _sky_day: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_day_sunflowers_2k.hdr")
var _sky_dusk: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_dusk_kloppenheim06_2k.hdr")
var _sky_night: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_night_kloppenheim07_2k.hdr")
const BusEngineAudioScript := preload("res://godot/bus_engine_audio.gd")

var target := Vector3(1.5, 2.8, -5.8)
var distance := 21.5
var yaw := -1.18
var pitch := 0.06
var _dragging := false
var _cam_preset := 0
var _time_mode := 0
var _res_mode := 0
var _ambient_t := 0.0
var _hud_t := 0.0

var _godmode := false
var _god_pos := Vector3(-18.5, 2.4, -2.5)
var _god_yaw := -1.52
var _god_pitch := -0.04
var _god_speed := 12.0
var _mouse_captured := false

# Toei Bus 上23 Eastbound LEFT-lane motion (X: -46 -> +46 m, stopping at X = -3.8 m!)
var _traffic_running := true
var _bus_x := -34.0
var _bus_speed := 6.8
var _bus_wait := 0.0
var _bus_stopped_this_pass := false
var _bus_depart_sfx_fired := false
var _bus_wheels: Array[Node3D] = []
var _bus_spin := 0.0
var _bus_audio: Node3D = null
var _audio_muted := false

const BUS_Z := -2.25       # Godot Z = -Y_blender -> North (LEFT!) lane for Eastbound (+X)
const BUS_STOP_X := -3.6   # Aligns Toei Bus front door directly with Toei Totem at X=+1.85!
const BUS_CRUISE := 8.4

var _oncoming: Array[Dictionary] = []
var _walkers: Array[Dictionary] = []

const SKIP_VCOL := [
	"TK_Toei", "TK_Yaoya", "TK_Produce", "TK_Tenant", "TK_Barber", "TK_ACGrille",
	"TK_Pillar", "TK_Cube", "TK_Soba", "TK_Rooftop", "TK_Konbini", "TK_Vend",
	"TK_Plaq", "TK_Active", "TK_B1", "TK_Yaji", "TK_ShelterGlass", "TK_ShopGlass",
	"TK_ShopFluor", "TK_Noren", "TK_Neon", "TK_Gutter", "Manhole",
	"Shoji", "KissaGlass", "Win2F", "OfficeGlass", "SkyOfficeGlass", "Konbini",
	"DoorLobby", "Sign", "Plaq", "Vend", "Tenji", "PoleWarn", "Lantern",
	"RedBeacon", "PaintWhite", "WireBlack", "Asphalt", "Sidewalk"
]

func _ready() -> void:
	_configure_block_materials(block_scene)
	_apply_burley_recursive(toei_bus)
	_apply_burley_recursive(traffic_root)
	_apply_burley_recursive(citizens_root)
	_bus_wheels = _collect_wheels(toei_bus)
	_setup_audio()
	_setup_traffic()
	_setup_citizens()
	_apply_bus_transform()
	_apply_camera_preset(0)
	_apply_lighting(0)

func _configure_block_materials(node: Node) -> void:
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
					elif mname.contains("Awning") or mname.contains("ShelterGreen"):
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for c in node.get_children():
		_configure_block_materials(c)

func _apply_burley_recursive(node: Node) -> void:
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
		_apply_burley_recursive(c)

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
	# Oncoming Westbound (-X) vehicles in South left-hand lane (Godot Z = +2.15)
	var cfgs := [
		["TK_Taxi_West",   28.0, 9.2, 0.33],
		["TK_Lapin_West",  -6.0, 8.4, 0.29],
		["TK_Crown_West", -34.0, 9.6, 0.33],
	]
	for c in cfgs:
		var nd := traffic_root.get_node_or_null(c[0]) as Node3D
		if nd != null:
			nd.position = Vector3(float(c[1]), 0.02, 2.15)
			nd.rotation = Vector3(0.0, 0.0, 0.0) # -X forward!
			_oncoming.append({
				"node": nd, "x": float(c[1]), "speed": float(c[2]),
				"radius": float(c[3]), "wheels": _collect_wheels(nd), "spin": 0.0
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
	for cname in ["Wait_Adult", "Wait_Woman", "Wait_Guide"]:
		var ch := citizens_root.get_node_or_null(cname)
		if ch != null:
			_play_first_anim(ch, 1.0, 0.0)
	var patrols := [
		["Walk_Student_N", Vector3(-24.0, 0.18, -5.6), Vector3(-5.0, 0.18, -5.6), 0.35, 1.40, 1.08],
		["Walk_Shopper_YK", Vector3(6.2, 0.02, -6.5),  Vector3(6.2, 0.02, -16.5), 0.45, 1.22, 0.98],
		["Walk_Elder_NE",  Vector3(9.2, 0.18, -5.4),   Vector3(24.5, 0.18, -5.4), 0.25, 1.02, 0.86],
		["Walk_Shopper_S", Vector3(-20.0, 0.18, 5.4),  Vector3(18.0, 0.18, 5.4),  0.55, 1.28, 1.02],
	]
	for idx in range(patrols.size()):
		var d: Array = patrols[idx]
		var nd := citizens_root.get_node_or_null(d[0]) as Node3D
		if nd != null:
			_play_first_anim(nd, float(d[5]), float(idx) * 0.27)
			var p0: Vector3 = d[1]
			var p1: Vector3 = d[2]
			var t0: float = float(d[3])
			nd.position = p0.lerp(p1, t0)
			var dv := (p1 - p0).normalized()
			nd.rotation = Vector3(0.0, atan2(dv.x, dv.z), 0.0)
			_walkers.append({"node": nd, "p0": p0, "p1": p1, "t": t0, "dir": 1.0, "speed": float(d[4]), "dist": maxf(0.1, p0.distance_to(p1))})

func _apply_bus_transform() -> void:
	if toei_bus != null:
		var bob := sin(_ambient_t * 10.5) * (0.004 if _bus_wait <= 0.0 else 0.001)
		toei_bus.position = Vector3(_bus_x, 0.02 + bob, BUS_Z)
		toei_bus.rotation = Vector3(0.0, PI, 0.0)  # Heading East (+X), LEFT doors open toward North sidewalk (-Z)!

func _process(delta: float) -> void:
	_ambient_t += delta
	var inst_spd := 0.0
	if _traffic_running:
		# 1. Hero Toei Bus 上23 approaching & stopping cleanly at 浅草一丁目!
		var ds := 0.0
		if _bus_wait > 0.0:
			_bus_wait -= delta
			_bus_speed = lerpf(_bus_speed, 0.0, minf(1.0, delta * 9.0))
			if not _bus_depart_sfx_fired and _bus_wait <= 1.25 and _bus_wait > 0.0:
				_bus_depart_sfx_fired = true
				if _bus_audio != null:
					_bus_audio.trigger_departure_sequence()
		else:
			_bus_depart_sfx_fired = false
			var tgt_spd := BUS_CRUISE
			if not _bus_stopped_this_pass:
				var dist_to_stop := BUS_STOP_X - _bus_x
				if dist_to_stop < 16.0 and dist_to_stop > 0.0:
					tgt_spd = clampf(dist_to_stop * 0.55, 0.75, BUS_CRUISE)
				if dist_to_stop <= 0.05:
					_bus_x = BUS_STOP_X
					_bus_speed = 0.0
					_bus_wait = 4.5
					_bus_stopped_this_pass = true
					if _bus_audio != null:
						_bus_audio.trigger_stop_arrival()
			else:
				var dist_since := _bus_x - BUS_STOP_X
				if dist_since < 12.0:
					tgt_spd = clampf(0.8 + dist_since * 0.68, 0.8, BUS_CRUISE)
			if _bus_wait <= 0.0:
				var rate := 2.2 if tgt_spd > _bus_speed else 3.2
				_bus_speed = lerpf(_bus_speed, tgt_spd, minf(1.0, delta * rate))
				ds = _bus_speed * delta
				_bus_x += ds
				if _bus_x > 46.0:
					_bus_x = -46.0
					_bus_stopped_this_pass = false
					_bus_speed = BUS_CRUISE * 0.85
		inst_spd = ds / maxf(0.0001, delta)
		_bus_spin = fposmod(_bus_spin + ds / 0.48, TAU)
		_apply_bus_transform()
		_spin_wheels(_bus_wheels, _bus_spin)

		# 2. Oncoming Westbound 2005 Tokyo traffic in South lane
		for car in _oncoming:
			var step := float(car["speed"]) * delta
			car["x"] = float(car["x"]) - step
			if float(car["x"]) < -48.0:
				car["x"] = 48.0
			var nd: Node3D = car["node"]
			nd.position.x = float(car["x"])
			car["spin"] = fposmod(float(car["spin"]) + step / float(car["radius"]), TAU)
			_spin_wheels(car["wheels"], float(car["spin"]))

	if _bus_audio != null:
		_bus_audio.update_powertrain(delta, inst_spd if _traffic_running else 0.0, false, (not _traffic_running) or (_bus_wait > 0.0))

	# 3. Walking Tokyo citizens
	for w in _walkers:
		var nt: float = w["t"] + (w["speed"] / w["dist"]) * delta * w["dir"]
		if nt >= 1.0:
			nt = 1.0; w["dir"] = -1.0
		elif nt <= 0.0:
			nt = 0.0; w["dir"] = 1.0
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
			var spd := _god_speed * (2.4 if Input.is_key_pressed(KEY_SHIFT) else 1.0)
			var mv := (-cam.global_basis.z * inp_f + cam.global_basis.x * inp_r + Vector3.UP * inp_u)
			if mv.length() > 0.001:
				_god_pos += mv.normalized() * spd * delta
				_god_pos.y = clampf(_god_pos.y, 0.45, 90.0)
				_apply_god_camera()
		return

	if _cam_preset == 1:
		# Cabina Bus Toei 上23 (Right-hand driver seat looking East into Asakusa 1-chome!)
		cam.global_position = Vector3(_bus_x + 4.85, 2.25 + sin(_ambient_t * 9.0) * 0.006, BUS_Z + 0.55)
		cam.look_at(Vector3(_bus_x + 28.0, 2.05, BUS_Z - 0.35), Vector3.UP)
	elif _cam_preset == 4:
		target = Vector3(_bus_x, 2.0, BUS_Z)
		_update_camera()

	if _cam_preset == 1 or _cam_preset == 4:
		_hud_t += delta
		if _hud_t >= 0.15:
			_hud_t = 0.0
			_refresh_hud()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT or event.button_index == MOUSE_BUTTON_RIGHT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clampf(distance * 0.90, 3.0, 70.0)
			if not _godmode and _cam_preset != 1: _update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clampf(distance * 1.10, 3.0, 70.0)
			if not _godmode and _cam_preset != 1: _update_camera()
	elif event is InputEventMouseMotion:
		if _godmode and (_dragging or _mouse_captured):
			_god_yaw -= event.relative.x * 0.0045
			_god_pitch = clampf(_god_pitch - event.relative.y * 0.0045, -1.48, 1.48)
			_apply_god_camera()
		elif not _godmode and _dragging and _cam_preset != 1:
			yaw -= event.relative.x * 0.006
			pitch = clampf(pitch + event.relative.y * 0.006, 0.01, 1.25)
			_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_C:
				_godmode = false; _mouse_captured = false; Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
				_apply_camera_preset((_cam_preset + 1) % 5)
			KEY_G:
				_godmode = not _godmode
				if _godmode:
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
		0: target = Vector3(2.5, 2.8, -6.2); distance = 22.8; yaw = -1.24; pitch = 0.04; cam.fov = 38.0
		1: cam.fov = 48.0
		2: target = Vector3(2.0, 3.8, -6.5); distance = 32.0; yaw = -0.78; pitch = 0.34; cam.fov = 38.0
		3: target = Vector3(-13.8, 3.0, -7.6); distance = 8.4; yaw = -0.14; pitch = 0.12; cam.fov = 38.0
		4: target = Vector3(_bus_x, 2.0, BUS_Z); distance = 13.5; yaw = -0.82; pitch = 0.16; cam.fov = 40.0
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
		sky.panorama = _sky_day; sky.energy_multiplier = 1.25
		env.ambient_light_color = Color(0.58, 0.68, 0.80, 1); env.ambient_light_energy = 0.74
		env.fog_light_color = Color(0.76, 0.83, 0.90, 1); env.tonemap_exposure = 0.96
		sun.light_energy = 1.38; sun.light_color = Color(1.0, 0.96, 0.90); sun.rotation_degrees = Vector3(-44.0, -34.0, 0.0)
	elif m == 1:
		sky.panorama = _sky_dusk; sky.energy_multiplier = 1.05
		env.ambient_light_color = Color(0.52, 0.46, 0.56, 1); env.ambient_light_energy = 0.54
		env.fog_light_color = Color(0.76, 0.60, 0.50, 1); env.tonemap_exposure = 0.94
		sun.light_energy = 1.08; sun.light_color = Color(1.0, 0.66, 0.40); sun.rotation_degrees = Vector3(-16.0, -48.0, 0.0)
	else:
		sky.panorama = _sky_night; sky.energy_multiplier = 0.36
		env.ambient_light_color = Color(0.20, 0.28, 0.44, 1); env.ambient_light_energy = 0.26
		env.fog_light_color = Color(0.09, 0.13, 0.21, 1); env.tonemap_exposure = 1.04
		sun.light_energy = 0.18; sun.light_color = Color(0.48, 0.62, 0.92); sun.rotation_degrees = Vector3(-48.0, -24.0, 0.0)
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
	if status_label == null: return
	var cnames := ["Paseo Asakusa", "Cabina Bus 上23", "Vista 3/4 Manzana", "Fachadas y Parada", "Seguir Bus"]
	var tnames := ["Día Tokio 2005", "Ocaso", "Noche Urbana"]
	var rnames := ["1080p", "720p", "400x240 3DS"]
	var tele: String = ""
	if (_cam_preset == 1 or _cam_preset == 4) and _bus_audio != null:
		tele = "  |  " + str(_bus_audio.get_telemetry_string())
	var astate: String = "MUTE" if _audio_muted else "ON"
	status_label.text = "東京バス案内2 (2005)  |  上23 浅草一丁目%s  |  %s  |  Cám: %s  |  Audio[V]: %s  |  %s  |  [C] Cám  [G] Godmode  [1-3] Luz" % [tele, tnames[_time_mode], cnames[_cam_preset], astate, rnames[_res_mode]]
