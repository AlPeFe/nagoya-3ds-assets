extends Node3D
## Dreamcast / Shenmue Daylight Style Prototype Controller
## Controls:
##   Mouse Drag + Wheel : Orbit & Zoom around the Bus Stop + Showa House Diorama
##   [C] : Cycle 3 Cameras (Plano Shenmue Calle / Vista 3/4 Diorama / Primer Plano Parada)
##   [R] : Toggle 1080p HD <-> 640x480 Dreamcast 4:3 Native Resolution
##   [1-2] : Toggle Día Luminoso (Yokosuka) / Tarde Cálida (Ocaso suave)
##   [H] : Show / Hide HUD

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunDaylight")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var diorama: Node3D = get_node("../DreamcastDiorama")
@onready var hud_layer: CanvasLayer = get_node("../HUD")
@onready var status_label: Label = get_node("../HUD/Margin/Panel/StatusLabel")

var _sky_day: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_day_sunflowers_2k.hdr")
var _sky_dusk: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_dusk_kloppenheim06_2k.hdr")

var target := Vector3(0.4, 2.35, -2.4)
var distance := 9.2
var yaw := -0.78
var pitch := 0.08
var _dragging := false
var _preset := 0
var _time_mode := 0
var _dc_res := false

const SKIP_VCOL := [
	"Asphalt", "Sidewalk", "Window2F", "Shopfront1F", "ShopFascia",
	"BusStopDisc", "BusTimetable", "VendingFront", "AddressPlate",
	"TenjiYellow", "RoadPaintWht", "WarnYellow", "WireBlack"
]

func _ready() -> void:
	_setup_dreamcast_materials(diorama)
	_apply_preset(0)
	_apply_lighting(0)

func _setup_dreamcast_materials(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh:
			for i in range(mi.mesh.get_surface_count()):
				var mat := mi.get_active_material(i)
				if mat is StandardMaterial3D:
					var smat := mat as StandardMaterial3D
					var mname := smat.resource_name
					# Authentic Dreamcast PowerVR2 matte Gouraud diffuse look (NO wet plastic specular!)
					smat.diffuse_mode = BaseMaterial3D.DIFFUSE_LAMBERT
					smat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED if not (mname.contains("Glass") or mname.contains("Shopfront") or mname.contains("Canopy") or mname.contains("Tin")) else BaseMaterial3D.SPECULAR_SCHLICK_GGX
					var use_vc := true
					for s in SKIP_VCOL:
						if mname.contains(s):
							use_vc = false
							break
					if use_vc:
						smat.vertex_color_use_as_albedo = true
					if mname.contains("GardenLeaf"):
						smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
						smat.alpha_scissor_threshold = 0.42
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
					elif mname.contains("ShelterGlass"):
						smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
					elif mname.contains("Awning") or mname.contains("Canopy"):
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for c in node.get_children():
		_setup_dreamcast_materials(c)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT or event.button_index == MOUSE_BUTTON_RIGHT:
			_dragging = event.pressed
		elif event.button_index == MOUSE_BUTTON_WHEEL_UP and event.pressed:
			distance = clampf(distance * 0.90, 2.5, 28.0)
			_update_camera()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN and event.pressed:
			distance = clampf(distance * 1.10, 2.5, 28.0)
			_update_camera()
	elif event is InputEventMouseMotion and _dragging:
		yaw -= event.relative.x * 0.006
		pitch = clampf(pitch + event.relative.y * 0.006, -0.05, 1.25)
		_update_camera()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_C: _apply_preset((_preset + 1) % 3)
			KEY_R: _toggle_dc_res()
			KEY_1: _apply_lighting(0)
			KEY_2: _apply_lighting(1)
			KEY_H:
				if hud_layer != null:
					hud_layer.visible = not hud_layer.visible

func _apply_preset(p: int) -> void:
	_preset = p
	match p:
		0:
			# Plano Shenmue (Calle a altura de ojos, parada + tienda 桜ヶ丘商店)
			target = Vector3(0.4, 2.25, -2.2); distance = 9.8; yaw = -0.78; pitch = 0.06; cam.fov = 38.0
		1:
			# Vista 3/4 Diorama completo (casa + extensión de chapa + muro de bloques + parada)
			target = Vector3(-0.3, 2.45, -2.6); distance = 14.2; yaw = 0.72; pitch = 0.34; cam.fov = 38.0
		2:
			# Primer plano parada de bus (桜ヶ丘) y escaparate de la tienda
			target = Vector3(-0.6, 1.75, -1.2); distance = 5.8; yaw = -0.52; pitch = 0.05; cam.fov = 36.0
	_update_camera()
	_refresh_hud()

func _update_camera() -> void:
	var off := Vector3(sin(yaw) * cos(pitch) * distance, sin(pitch) * distance, cos(yaw) * cos(pitch) * distance)
	cam.global_position = target + off
	cam.look_at(target, Vector3.UP)

func _toggle_dc_res() -> void:
	_dc_res = not _dc_res
	var win := get_window()
	if _dc_res:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
		win.content_scale_size = Vector2i(640, 480)
	else:
		win.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
		win.content_scale_size = Vector2i(1920, 1080)
	_refresh_hud()

func _apply_lighting(m: int) -> void:
	_time_mode = m
	var env: Environment = world_env.environment
	var sky: PanoramaSkyMaterial = env.sky.sky_material
	if m == 0:
		# Bright airy Yokosuka daylight (Shenmue look, NOT dark!)
		sky.panorama = _sky_day; sky.energy_multiplier = 1.38
		env.ambient_light_color = Color(0.68, 0.78, 0.90, 1); env.ambient_light_energy = 0.92
		env.tonemap_exposure = 1.06
		sun.light_energy = 1.55; sun.light_color = Color(1.0, 0.96, 0.89); sun.rotation_degrees = Vector3(-44.0, -36.0, 0.0)
	else:
		# Warm nostalgic late-afternoon Yokosuka sun
		sky.panorama = _sky_dusk; sky.energy_multiplier = 1.15
		env.ambient_light_color = Color(0.64, 0.58, 0.68, 1); env.ambient_light_energy = 0.74
		env.tonemap_exposure = 1.02
		sun.light_energy = 1.35; sun.light_color = Color(1.0, 0.76, 0.50); sun.rotation_degrees = Vector3(-20.0, -48.0, 0.0)
	_refresh_hud()

func _refresh_hud() -> void:
	if status_label == null: return
	var cnames := ["Plano Shenmue (Calle)", "Vista 3/4 Diorama", "Primer Plano Parada"]
	var tnames := ["Día Luminoso", "Tarde Cálida"]
	var rname := "640x480 Dreamcast 4:3" if _dc_res else "1080p HD"
	status_label.text = "TEST ESTILO DREAMCAST (桜ヶ丘 バス停)  |  %s  |  %s  |  %s  |  [C] Cám  [R] 640x480 DC  [1-2] Luz  [H] HUD" % [cnames[_preset], tnames[_time_mode], rname]
