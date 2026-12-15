extends Node3D
## Interactive Nagoya Dense Urban District Controller (Tokyo Bus Guide / Shenmue x Nintendo 3DS)
## Controls:
##   Mouse Drag / WASD / Wheel : Orbit, pan & zoom freely across the dense district
##   [C] : Cycle 7 cameras (Avenida 4 Carriles, Cabina Bus Tokyo Bus Annai, 3/4 Distrito, Puente Peatonal, Callejón Sin Acera, Konbini y Templo, Seguir Bus)
##   [1-3] : 3 REAL CC0 Photographed 2K HDR Skies (Día Natural / Ocaso Japonés / Noche Urbana)
##   [B] : Toggle Nagoya City Bus NS-355 route animation (passes under Hodokyo Overpass & stops at Sakae Bus Stop)
##   [R] : Cycle 1080p / 720p HD / 400x240 Nintendo 3DS native resolution
##   [F11] : Toggle Fullscreen

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunNagoya")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var district_scene: Node3D = get_node("../DistrictScene")
@onready var street_spills: Node3D = get_node("../StreetSpills")
@onready var status_label: Label = get_node("../HUD/Margin/Panel/StatusLabel")

var _sky_tex_day: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_day_sunflowers_2k.hdr")
var _sky_tex_dusk: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_dusk_kloppenheim06_2k.hdr")
var _sky_tex_night: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_night_kloppenheim07_2k.hdr")

var target := Vector3(12.0, 2.8, -5.0)
var distance := 24.5
var yaw := -1.56
var pitch := 0.04
var _dragging := false
var _cam_preset := 0
var _time_mode := 0
var _res_mode := 0
var _ambient_t := 0.0

var _noren_nodes: Array[Node3D] = []
var _noren_base_x: Array[float] = []
var _spills: Array[OmniLight3D] = []

# Animated Nagoya City Bus NS-355 driving Westbound along North outer lane (Z = -5.25), passing UNDER Overpass (X = +16.5)!
var _bus_node: Node3D = null
var _bus_running := true
var _bus_x := 1.2
var _bus_stop_wait := 3.6
var _bus_stopped_once := true
const BUS_START_X := 70.0
const BUS_END_X := -66.0
const BUS_STOP_X := 1.2
const BUS_LANE_Z := -5.25
const BUS_CRUISE_SPEED := 7.6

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
			_bus_x = _bus_node.position.x
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					var mname := smat.resource_name
					# UNIFIED ART DIRECTION: Same DIFFUSE_BURLEY shading curve across Environment, Bus & 3 NPCs!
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

func _process(delta: float) -> void:
	_ambient_t += delta
	for i in range(_noren_nodes.size()):
		var phase := float(i) * 1.9
		var freq := 0.95 + float(i % 3) * 0.25
		_noren_nodes[i].rotation.x = _noren_base_x[i] + sin(_ambient_t * freq + phase) * 0.035

	# Smooth Nagoya City Bus NS-355 drive cycle (East -> UNDER Pedestrian Overpass -> Shingoki -> Sakae Bus Bay -> West)
	if _bus_node != null and _bus_running:
		if _bus_stop_wait > 0.0:
			_bus_stop_wait -= delta
		else:
			var dist_to_stop := _bus_x - BUS_STOP_X
			var spd := BUS_CRUISE_SPEED
			if not _bus_stopped_once and dist_to_stop > 0.0 and dist_to_stop < 15.0:
				spd = clampf(dist_to_stop * 0.62, 1.0, BUS_CRUISE_SPEED)
			elif _bus_stopped_once and absf(dist_to_stop) < 9.5:
				spd = clampf(1.3 + absf(dist_to_stop) * 0.72, 1.3, BUS_CRUISE_SPEED)
			_bus_x -= spd * delta
			if not _bus_stopped_once and _bus_x <= BUS_STOP_X:
				_bus_x = BUS_STOP_X
				_bus_stop_wait = 4.2
				_bus_stopped_once = true
			if _bus_x < BUS_END_X:
				_bus_x = BUS_START_X
				_bus_stopped_once = false
		_bus_node.position.x = _bus_x
		_bus_node.position.z = BUS_LANE_Z
		_bus_node.position.y = 0.02 + sin(_ambient_t * 11.0) * (0.004 if _bus_stop_wait <= 0.0 else 0.001)

	if _cam_preset == 1 and _bus_node != null:
		# TOKYO BUS GUIDE (東京バス案内) Driver-Eye Windshield View riding ahead of the moving bus!
		var eye_pos := Vector3(_bus_x - 4.75, 2.26 + sin(_ambient_t * 9.0) * 0.008, BUS_LANE_Z + 0.35)
		cam.global_position = eye_pos
		cam.look_at(Vector3(_bus_x - 36.0, 2.05, BUS_LANE_Z + 0.15), Vector3.UP)
	elif _cam_preset == 6 and _bus_node != null:
		target = Vector3(_bus_x, 2.0, BUS_LANE_Z)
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
		var mv := (right * mx + fwd * mz).normalized() * 14.0 * delta
		target.x = clampf(target.x + mv.x, -72.0, 72.0)
		target.z = clampf(target.z + mv.z, -46.0, 32.0)
		_update_camera()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clampf(distance * 0.90, 4.0, 72.0)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clampf(distance * 1.10, 4.0, 72.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging and _cam_preset != 1:
		yaw -= event.relative.x * 0.006
		pitch = clampf(pitch + event.relative.y * 0.006, 0.01, 1.22)
		_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_1: _apply_lighting(0)
			KEY_2: _apply_lighting(1)
			KEY_3: _apply_lighting(2)
			KEY_C: _apply_camera_preset((_cam_preset + 1) % 7)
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
		1: # Cabina Bus (Tokyo Bus Annai Driver-Eye View!)
			cam.fov = 46.0
		2: # Vista 3/4 Amplia del Distrito
			target = Vector3(3.0, 3.0, -5.0)
			distance = 52.0
			yaw = -0.68
			pitch = 0.42
			cam.fov = 38.0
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
		6: # Seguir Bus NS-355 bajo el Puente Peatonal
			target = Vector3(_bus_x, 2.0, BUS_LANE_Z)
			distance = 13.5
			yaw = -0.82
			pitch = 0.14
			cam.fov = 38.0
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
		# REAL Photographed Japanese Daytime Sky (Sunflowers PureSky 2K!)
		sky.panorama = _sky_tex_day
		sky.energy_multiplier = 1.25
		env.sky_rotation = Vector3(0.0, 0.44, 0.0)
		env.ambient_light_color = Color(0.56, 0.66, 0.78, 1)
		env.ambient_light_energy = 0.72
		env.fog_light_color = Color(0.75, 0.82, 0.89, 1)
		env.fog_density = 0.0024
		env.tonemap_exposure = 0.94
		sun.light_energy = 1.32
		sun.light_color = Color(1.0, 0.96, 0.90)
		sun.rotation_degrees = Vector3(-42.0, -30.0, 0.0)
		for s in _spills: s.light_energy = 0.45
	elif m == 1:
		# REAL Photographed Japanese Yuyake Dusk Sky (Kloppenheim 06 PureSky 2K!)
		sky.panorama = _sky_tex_dusk
		sky.energy_multiplier = 1.05
		env.sky_rotation = Vector3(0.0, 0.45, 0.0)
		env.ambient_light_color = Color(0.52, 0.46, 0.56, 1)
		env.ambient_light_energy = 0.52
		env.fog_light_color = Color(0.76, 0.60, 0.50, 1)
		env.fog_density = 0.0028
		env.tonemap_exposure = 0.92
		sun.light_energy = 1.05
		sun.light_color = Color(1.0, 0.66, 0.40)
		sun.rotation_degrees = Vector3(-14.0, -48.0, 0.0)
		for s in _spills: s.light_energy = 1.65
	else:
		# REAL Photographed Urban Night Sky (Kloppenheim 07 PureSky 2K!)
		sky.panorama = _sky_tex_night
		sky.energy_multiplier = 0.36
		env.sky_rotation = Vector3(0.0, 0.70, 0.0)
		env.ambient_light_color = Color(0.20, 0.28, 0.44, 1)
		env.ambient_light_energy = 0.24
		env.fog_light_color = Color(0.09, 0.13, 0.21, 1)
		env.fog_density = 0.0032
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
	var cnames := ["Avenida 4 Carriles", "Cabina Bus (Annai)", "3/4 Distrito", "Puente Peatonal", "Callejón Sin Acera", "Konbini y Templo", "Seguir Bus"]
	var rnames := ["1080p", "720p HD", "400x240 3DS"]
	var bstate := "ON" if _bus_running else "PAUSA"
	status_label.text = "名古屋バス案内  |  %s  |  Cám: %s  |  Bus: %s  |  %s  |  [1-3] Cielo  [C] Cám  [B] Bus  [R] Res  [F11]" % [tnames[_time_mode], cnames[_cam_preset], bstate, rnames[_res_mode]]
