extends Node3D
## Interactive "Sakae-machi Main Street" controller with grounded, cinematic Japanese urban lighting.
##
## Controls:
##   Left-drag   : Orbit camera
##   WASD/Arrows : Explore along the main avenue
##   Scroll      : Zoom in / out
##   1 / 2 / 3 / 4 : Late Afternoon (serious) / Overcast Tokyo / Golden Dusk / Urban Night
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
@onready var shop_group: Node3D = get_node("../ShopSpills")
@onready var scene_root: Node3D = get_node("../MainStreetScene")
@onready var status_label: Label = get_node("../HUD/Margin/Panel/StatusLabel")

var _dragging := false
var _res_mode := 0      # 0 = 1080p, 1 = 720p HD, 2 = 400x240 3DS
var _time_mode := 0     # 0 = Late Afternoon, 1 = Overcast, 2 = Golden Dusk, 3 = Urban Night
var _cam_preset := 0    # 0 = 3/4 Avenue, 1 = Street Walk, 2 = Follow Bus
var _bus_drive := true
var _bus_node: Node3D = null
var _bus_s := 1.2
var _bus_speed := 0.0
var _bus_wait := 3.0
var _bus_stopped_this_pass := false
var _bus_bob_t := 0.0
var _ambient_t := 0.0
var _emissive_mats: Array[StandardMaterial3D] = []
var _fumi_mat_a: StandardMaterial3D = null
var _fumi_mat_b: StandardMaterial3D = null
var _noren_nodes: Array[Node3D] = []
var _noren_base_x: Array[float] = []
var _arch_mat: StandardMaterial3D = null
var _lamps: Array[OmniLight3D] = []
var _shop_spills: Array[OmniLight3D] = []
var _bus_headlights: Array[SpotLight3D] = []

const BUS_STOP_S := 1.2
const BUS_MAX_SPEED := 5.8
const BUS_START_S := 86.0
const BUS_END_S := -78.0
const BUS_LANE_D := 1.65
const CURVE_START_S := 28.8
const CURVE_RADIUS := 135.0

func _ready() -> void:
	for child in lamp_group.get_children():
		if child is OmniLight3D:
			_lamps.append(child)
	for child in shop_group.get_children():
		if child is OmniLight3D:
			_shop_spills.append(child)
	_collect_scene_refs(scene_root)
	_attach_bus_headlights()
	_start_character_idles()
	_apply_resolution_mode(0)
	_apply_camera_preset(0)
	_apply_lighting(0)

func _attach_bus_headlights() -> void:
	if _bus_node == null:
		return
	for dz in [-0.72, 0.72]:
		var spot := SpotLight3D.new()
		spot.name = "BusHeadlight"
		spot.light_color = Color(1.0, 0.94, 0.80)
		spot.light_energy = 0.0
		spot.spot_range = 16.0
		spot.spot_angle = 34.0
		spot.spot_attenuation = 1.35
		spot.spot_angle_attenuation = 1.6
		# Bus faces -X in Godot; place headlights at front bumper (-4.95, 0.85, dz) aiming along -X & slightly down
		spot.position = Vector3(-4.95, 0.85, dz)
		spot.rotation_degrees = Vector3(-9.0, 90.0, 0.0)
		_bus_node.add_child(spot)
		_bus_headlights.append(spot)

func _start_character_idles() -> void:
	for cname in ["WaitingAdult", "WaitingWoman", "BusGuideNPC"]:
		var ch := get_node_or_null("../" + cname)
		if ch != null:
			_apply_character_cel_shading(ch)
			var ap := ch.find_child("AnimationPlayer", true, false) as AnimationPlayer
			if ap != null:
				var anims := ap.get_animation_list()
				if anims.size() > 0:
					var anim := ap.get_animation(anims[0])
					if anim != null:
						anim.loop_mode = Animation.LOOP_LINEAR
					ap.play(anims[0])

func _apply_character_cel_shading(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					if smat.resource_name.begins_with("PSX3DS_"):
						# Keep grounded semi-realistic PSX/Tokyo Bus Guide Lambert shading (preserve brass/badge metallic)!
						smat.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
						if not smat.resource_name.contains("Brass") and not smat.resource_name.contains("Badge"):
							smat.metallic = 0.0
					elif smat.resource_name.contains("InkOutline"):
						smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
						smat.cull_mode = BaseMaterial3D.CULL_BACK
						smat.no_depth_test = false
					else:
						smat.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
						smat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
						smat.roughness = 0.92
	for child in node.get_children():
		_apply_character_cel_shading(child)

func _collect_scene_refs(node: Node) -> void:
	if node is Node3D and node.name.begins_with("NagoyaBus") and not node.name.ends_with("AO"):
		if _bus_node == null:
			_bus_node = node as Node3D
	if node is Node3D and node.name.contains("Noren"):
		_noren_nodes.append(node as Node3D)
		_noren_base_x.append((node as Node3D).rotation.x)
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					if smat.resource_name == "Town_Arch_Atlas":
						_arch_mat = smat
					elif smat.resource_name == "Town_Fumikiri_A":
						_fumi_mat_a = smat
					elif smat.resource_name == "Town_Fumikiri_B":
						_fumi_mat_b = smat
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
		elif n.begins_with("Town_Signal") or n.begins_with("Town_Koban") or n.begins_with("Town_Fumikiri"):
			mat.emission_energy_multiplier = 1.8
		else:
			mat.emission_energy_multiplier = win_e

func _process(delta: float) -> void:
	_update_bus(delta)
	_update_ambient_motion(delta)
	_handle_keyboard_pan(delta)
	if _cam_preset == 4 and _bus_node != null:
		var bp := _bus_node.global_position
		target = target.lerp(Vector3(bp.x, 2.0, bp.z), clampf(delta * 5.0, 0.0, 1.0))
		_update_camera()

func _update_ambient_motion(delta: float) -> void:
	# Subtle desynchronized breeze on hanging shop noren curtains + alternating Fumikiri warning lamps!
	_ambient_t += delta
	for i in range(_noren_nodes.size()):
		var n := _noren_nodes[i]
		var phase := float(i) * 1.87
		var freq := 0.95 + float(i % 4) * 0.24
		n.rotation.x = _noren_base_x[i] + sin(_ambient_t * freq + phase) * 0.032
	if _fumi_mat_a != null and _fumi_mat_b != null:
		var blink_on := fmod(_ambient_t * 1.6, 1.0) < 0.5
		_fumi_mat_a.emission_energy_multiplier = 2.4 if blink_on else 0.15
		_fumi_mat_b.emission_energy_multiplier = 0.15 if blink_on else 2.4

func _road_pose_godot(s: float, d: float) -> Dictionary:
	# Exact mirror of street_3x_expansion.road_frame(s) mapped from Blender Z-up to Godot Y-up (Z_godot = -Y_blender)
	if s <= CURVE_START_S:
		return {"pos": Vector3(s, 0.0, -d), "yaw": 0.0}
	var theta := (s - CURVE_START_S) / CURVE_RADIUS
	var cx := CURVE_START_S + CURVE_RADIUS * sin(theta)
	var cy := CURVE_RADIUS * (1.0 - cos(theta))
	var nx := -sin(theta)
	var ny := cos(theta)
	return {"pos": Vector3(cx + d * nx, 0.0, -(cy + d * ny)), "yaw": theta}

func _update_bus(delta: float) -> void:
	if _bus_node == null or not _bus_drive:
		return
	if _bus_wait > 0.0:
		_bus_wait -= delta
		_bus_speed = move_toward(_bus_speed, 0.0, 6.0 * delta)
	else:
		var dist_to_stop := _bus_s - BUS_STOP_S
		if not _bus_stopped_this_pass and dist_to_stop > 0.0 and dist_to_stop < 8.5:
			var desired: float = clampf(dist_to_stop * 0.85, 0.4, BUS_MAX_SPEED)
			_bus_speed = move_toward(_bus_speed, desired, 4.5 * delta)
			if dist_to_stop < 0.25:
				_bus_wait = 4.2
				_bus_stopped_this_pass = true
				_bus_speed = 0.0
		else:
			_bus_speed = move_toward(_bus_speed, BUS_MAX_SPEED, 3.2 * delta)
	_bus_s -= _bus_speed * delta
	if _bus_s < BUS_END_S:
		_bus_s = BUS_START_S
		_bus_stopped_this_pass = false
	var pose := _road_pose_godot(_bus_s, BUS_LANE_D)
	var pos: Vector3 = pose["pos"]
	_bus_bob_t += delta * (4.0 + _bus_speed * 2.2)
	pos.y = abs(sin(_bus_bob_t)) * (0.015 if _bus_speed > 0.2 else 0.004)
	_bus_node.position = pos
	_bus_node.rotation.y = pose["yaw"]

func _handle_keyboard_pan(delta: float) -> void:
	if _cam_preset == 4:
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
		target.x = clampf(target.x + delta_move.x, -74.0, 88.0)
		target.z = clampf(target.z + delta_move.z, -28.0, 18.0)
		_update_camera()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clampf(distance * 0.90, 5.5, 48.0)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clampf(distance * 1.10, 5.5, 48.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		yaw -= event.relative.x * 0.0065
		pitch = clampf(pitch + event.relative.y * 0.0065, 0.03, 1.18)
		_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_1:
				_apply_lighting(0)
			KEY_2:
				_apply_lighting(1)
			KEY_3:
				_apply_lighting(2)
			KEY_4:
				_apply_lighting(3)
			KEY_C:
				_apply_camera_preset((_cam_preset + 1) % 5)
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
	if preset == 0:
		# Classic 3/4 Sakae Core Avenue Overworld
		target = Vector3(2.5, 2.4, -3.2)
		distance = 31.0
		yaw = -0.68
		pitch = 0.43
		cam.fov = 38.0
	elif preset == 1:
		# Shoulder-height walkable street composition ("Compose in motion")
		target = Vector3(2.2, 1.65, -4.35)
		distance = 14.5
		yaw = -1.41
		pitch = 0.01
		cam.fov = 36.0
	elif preset == 2:
		# Sweeping East Gentle Curve Boulevard -> Mansion, Keitora, Canal & Sakae Tower
		target = Vector3(58.0, 2.4, -6.2)
		distance = 32.0
		yaw = -1.10
		pitch = 0.24
		cam.fov = 38.0
	elif preset == 3:
		# West District Fumikiri Railway Crossing, Coin Laundry, Koban & Inari Shrine
		target = Vector3(-52.0, 2.2, -2.0)
		distance = 26.0
		yaw = -0.78
		pitch = 0.34
		cam.fov = 38.0
	else:
		# Follow Bus NS-355 smoothly across all 3 districts including the East curve!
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

func _set_lights(lamp_e: float, spill_e: float, headlight_e: float) -> void:
	for l in _lamps:
		l.light_energy = lamp_e
	for s in _shop_spills:
		s.light_energy = spill_e
	for h in _bus_headlights:
		h.light_energy = headlight_e

func _apply_lighting(mode: int) -> void:
	_time_mode = mode
	var env: Environment = world_env.environment
	var sky_mat: ProceduralSkyMaterial = env.sky.sky_material
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.adjustment_enabled = true

	if mode == 0:  # Serious Late Afternoon (Neutral sunlit whites + cool sky-blue shadow fill, no yellow wash)
		env.tonemap_exposure = 0.82
		env.adjustment_brightness = 0.97
		env.adjustment_contrast = 1.10
		env.adjustment_saturation = 0.86
		env.ambient_light_color = Color(0.32, 0.46, 0.68)
		env.ambient_light_energy = 0.30
		sun.light_energy = 1.08
		sun.light_color = Color(1.0, 0.94, 0.86)
		sun.shadow_opacity = 0.72
		sun.rotation_degrees = Vector3(-25.0, -40.0, 0.0)
		sky_mat.sky_top_color = Color(0.18, 0.34, 0.56)
		sky_mat.sky_horizon_color = Color(0.70, 0.72, 0.74)
		sky_mat.ground_bottom_color = Color(0.14, 0.16, 0.22)
		sky_mat.ground_horizon_color = Color(0.42, 0.44, 0.48)
		sky_mat.sky_energy_multiplier = 0.70
		env.fog_light_color = Color(0.58, 0.62, 0.68)
		env.fog_density = 0.0062
		env.glow_intensity = 0.20
		_set_lights(0.25, 0.35, 0.30)
		_set_scene_emission(0.22, 0.32, 0.35, 0.45, 0.75)
		if _arch_mat:
			_arch_mat.roughness = 0.84
	elif mode == 1:  # Moody Overcast Tokyo (Cool diffuse daylight, serious grounded SMT/Shenmue vibe)
		env.tonemap_exposure = 0.82
		env.adjustment_brightness = 0.95
		env.adjustment_contrast = 1.08
		env.adjustment_saturation = 0.80
		env.ambient_light_color = Color(0.48, 0.54, 0.62)
		env.ambient_light_energy = 0.42
		sun.light_energy = 0.48
		sun.light_color = Color(0.86, 0.90, 0.96)
		sun.shadow_opacity = 0.42
		sun.rotation_degrees = Vector3(-52.0, -28.0, 0.0)
		sky_mat.sky_top_color = Color(0.32, 0.38, 0.46)
		sky_mat.sky_horizon_color = Color(0.58, 0.62, 0.66)
		sky_mat.ground_bottom_color = Color(0.16, 0.18, 0.22)
		sky_mat.ground_horizon_color = Color(0.42, 0.45, 0.48)
		sky_mat.sky_energy_multiplier = 0.62
		env.fog_light_color = Color(0.54, 0.58, 0.62)
		env.fog_density = 0.0095
		env.glow_intensity = 0.28
		_set_lights(0.85, 0.80, 1.40)
		_set_scene_emission(0.62, 0.65, 0.85, 0.95, 1.15)
		if _arch_mat:
			_arch_mat.roughness = 0.64
	elif mode == 2:  # Cinematic Golden-Dusk (Deep low sunset, long shadows, warm shop/lantern pools)
		env.tonemap_exposure = 0.88
		env.adjustment_brightness = 0.95
		env.adjustment_contrast = 1.12
		env.adjustment_saturation = 0.90
		env.ambient_light_color = Color(0.30, 0.26, 0.38)
		env.ambient_light_energy = 0.28
		sun.light_energy = 0.82
		sun.light_color = Color(1.0, 0.52, 0.28)
		sun.shadow_opacity = 0.78
		sun.rotation_degrees = Vector3(-12.0, -52.0, 0.0)
		sky_mat.sky_top_color = Color(0.14, 0.14, 0.28)
		sky_mat.sky_horizon_color = Color(0.76, 0.38, 0.26)
		sky_mat.ground_bottom_color = Color(0.08, 0.08, 0.12)
		sky_mat.ground_horizon_color = Color(0.30, 0.20, 0.22)
		sky_mat.sky_energy_multiplier = 0.64
		env.fog_light_color = Color(0.46, 0.30, 0.28)
		env.fog_density = 0.0088
		env.glow_intensity = 0.38
		_set_lights(1.85, 1.45, 3.20)
		_set_scene_emission(1.25, 1.05, 1.75, 1.75, 1.55)
		if _arch_mat:
			_arch_mat.roughness = 0.72
	else:  # Quiet Urban Night (Deep navy night, pools of warm streetlamp light & sweeping bus headlights)
		env.tonemap_exposure = 0.94
		env.adjustment_brightness = 0.96
		env.adjustment_contrast = 1.14
		env.adjustment_saturation = 0.88
		env.ambient_light_color = Color(0.10, 0.15, 0.26)
		env.ambient_light_energy = 0.24
		sun.light_energy = 0.16
		sun.light_color = Color(0.42, 0.56, 0.86)
		sun.shadow_opacity = 0.82
		sun.rotation_degrees = Vector3(-48.0, -24.0, 0.0)
		sky_mat.sky_top_color = Color(0.02, 0.03, 0.08)
		sky_mat.sky_horizon_color = Color(0.06, 0.09, 0.17)
		sky_mat.ground_bottom_color = Color(0.01, 0.02, 0.04)
		sky_mat.ground_horizon_color = Color(0.04, 0.06, 0.10)
		sky_mat.sky_energy_multiplier = 0.58
		env.fog_light_color = Color(0.05, 0.07, 0.14)
		env.fog_density = 0.0105
		env.glow_intensity = 0.48
		_set_lights(2.90, 2.15, 5.20)
		_set_scene_emission(1.65, 1.35, 2.25, 2.15, 1.95)
		if _arch_mat:
			_arch_mat.roughness = 0.56
	_refresh_hud()

func _refresh_hud() -> void:
	if status_label == null:
		return
	var times := ["Tarde Urbana", "Nublado", "Ocaso", "Noche"]
	var cams := ["3/4 Avenida", "Paseo Calle", "Curva Este", "Paso a Nivel", "Bus NS-355"]
	var res_names := ["1080p", "720p HD", "400x240 3DS"]
	var bus_txt := "ON" if _bus_drive else "PAUSA"
	status_label.text = "栄町大通り  |  %s  |  Cám: %s  |  Bus: %s  |  %s  |  [1-4] Luz  [C] Cám  [B] Bus  [R] Res  [F11]" % [times[_time_mode], cams[_cam_preset], bus_txt, res_names[_res_mode]]
