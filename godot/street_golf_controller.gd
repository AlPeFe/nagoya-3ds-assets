extends Node3D
## SHIBUYA STREET GOLFER (PS2 Street Golfer x Dreamcast Shenmue x Tokyo 2005)
## Full playable 4-hole Urban Mini-Golf Obstacle Course across our 4-intersection Shibuya 2005 city!
## Features:
##  - 4 curated Shibuya mini-golf holes w/ angled carom boards, pinball bumpers, launch ramps,
##    TURBO boost strips, roadwork sand bunkers, JR Yamanote viaduct clearance & live Toei Bus traffic!
##  - Rigged 3d-character Shibuya Street Golfer Hero w/ 5 Blender-baked skeletal golf animations
##    (Golf_Address, Golf_Backswing, Golf_Swing, Golf_Putt, Golf_Celebrate)
##  - Cheering Japanese gallery spectators behind sponsor barricades right around the golfer!
##  - Zero-tunneling 8-substep swept ball physics w/ real wind drift, Magnus spin curve & carom combos!
##  - Authentic PS2 Street Golfer HUD (2D minimap, 3-click swing gauge, wind compass, spin ball & scorecard!)

@onready var cam: Camera3D = $Camera3D
@onready var sun: DirectionalLight3D = get_node("../SunShibuya")
@onready var world_env: WorldEnvironment = get_node("../WorldEnvironment")
@onready var city_node: Node3D = get_node("../ShibuyaCity")
@onready var course_root: Node3D = get_node("../CourseProps")
@onready var golfer_root: Node3D = get_node("../GolferHero")
@onready var ball_node: Node3D = get_node("../GolfBall")
@onready var traffic_root: Node3D = get_node("../ShibuyaTraffic")
@onready var crowd_root: Node3D = get_node("../SpectatorCrowd")
@onready var audio_mgr: Node = get_node("../GolfAudio")
@onready var hud: CanvasLayer = get_node("../HUD")

var _sky_day: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_day_sunflowers_2k.hdr")
var _sky_dusk: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_dusk_kloppenheim06_2k.hdr")
var _sky_night: Texture2D = preload("res://assets/scene_sakae_pilot/textures/sky_nagoya_night_kloppenheim07_2k.hdr")

const SCN_GREEN   := preload("res://assets/street_golf/golf_green_pad.glb")
const SCN_TEE     := preload("res://assets/street_golf/golf_tee_mat.glb")
const SCN_BOARD   := preload("res://assets/street_golf/golf_sponsor_board.glb")
const SCN_RAMP    := preload("res://assets/street_golf/golf_ramp.glb")
const SCN_BUMPER  := preload("res://assets/street_golf/golf_bumper_cone.glb")
const SCN_TURBO   := preload("res://assets/street_golf/golf_turbo_pad.glb")
const SCN_SAND    := preload("res://assets/street_golf/golf_sand_bunker.glb")
const SCN_CHEVRON := preload("res://assets/street_golf/golf_aim_chevron.glb")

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
	"TK_", "SB_", "PS2_Asphalt", "PS2_Sidewalk", "PS2_Paint", "Golf_", "Manhole", "Shoji",
	"KissaGlass", "Win2F", "OfficeGlass", "SkyOfficeGlass", "Konbini", "DoorLobby",
	"Sign", "Plaq", "Vend", "Tenji", "PoleWarn", "Lantern", "RedBeacon",
	"PaintWhite", "WireBlack", "Asphalt", "Sidewalk"
]

# Club Bag (Arcade Shibuya tuning: Yards approx, launch speed m/s, loft deg)
const CLUBS := [
	{"code": "1W", "name": "DRIVER",    "yards": 165, "speed": 43.0, "loft": 15.0, "sfx": "driver"},
	{"code": "3W", "name": "LOW WOOD",  "yards": 135, "speed": 37.5, "loft": 11.5, "sfx": "driver"},
	{"code": "5I", "name": "PUNCH IRON","yards": 105, "speed": 32.0, "loft": 14.0, "sfx": "iron"},
	{"code": "7I", "name": "MID IRON",  "yards":  80, "speed": 26.5, "loft": 27.0, "sfx": "iron"},
	{"code": "PW", "name": "LOB WEDGE", "yards":  52, "speed": 21.5, "loft": 44.0, "sfx": "iron"},
	{"code": "PT", "name": "PUTTER",    "yards":  24, "speed": 14.5, "loft":  0.0, "sfx": "putt"},
]

# Exact 40 Shibuya 2005 Building Lots in Godot Coords: [x0, z0, x1, z1, h] (z_g = -y_b!)
const CITY_BUILDINGS := [
	[-29.5, -117.5, -11.5,  -97.5, 26.5], [-55.0, -117.5, -39.0,  -97.5, 31.0],
	[-29.5, -139.0, -11.5, -119.5, 28.0], [-55.0, -139.0, -38.5, -119.5, 22.0],
	[-76.0, -120.0, -57.0,  -97.5, 32.0], [-30.0,  -74.5, -11.5,  -56.5, 24.0],
	[-28.0,  -54.5, -11.5,  -36.0, 15.5], [-30.0,  -34.0, -11.5,  -11.5, 29.0],
	[-54.0,  -74.5, -32.0,  -56.5, 21.0], [-54.0,  -34.0, -32.0,  -11.5, 25.0],
	[-54.0,  -54.5, -32.0,  -36.0, 19.0], [ 11.5,  -53.0,  37.0,  -33.0, 27.5],
	[ 11.5,  -31.0,  37.0,  -11.5, 22.0], [ 56.5,  -74.5,  74.5,  -55.5, 14.5],
	[ 76.5,  -74.5,  94.5,  -55.5, 25.0], [ 76.5,  -53.5,  94.5,  -33.5, 31.0],
	[ 56.5,  -53.5,  74.5,  -33.5, 16.5], [ 76.5,  -31.5,  94.5,  -11.5, 28.0],
	[ 56.5,  -31.5,  74.5,  -11.5, 19.0], [ 11.5, -117.5,  36.5,  -97.5, 26.0],
	[ 11.5, -138.0,  36.5, -119.5, 32.0], [ 51.5, -116.5,  66.5,  -97.5, 15.0],
	[ 68.5, -116.5,  81.0,  -97.5, 13.5], [ 82.5, -117.5,  94.5,  -97.5, 27.0],
	[ 51.5, -138.0,  74.0, -119.0, 34.0], [ 76.0, -138.0,  94.5, -119.0, 29.0],
	[117.5,  -74.5, 138.0,  -55.5, 29.0], [117.5,  -53.5, 136.0,  -33.5, 17.5],
	[117.5,  -31.5, 138.0,  -11.5, 24.0], [140.0,  -74.5, 160.0,  -44.0, 35.0],
	[140.0,  -41.5, 160.0,  -11.5, 28.0], [117.5, -118.5, 139.0,  -97.5, 31.0],
	[141.0, -118.5, 162.0,  -97.5, 23.0], [-52.0,   11.5, -32.0,   34.0, 24.0],
	[-30.0,   11.5, -11.5,   34.0, 27.0], [ 11.5,   11.5,  36.5,   34.0, 22.0],
	[ 51.5,   11.5,  73.0,   34.0, 16.0], [ 75.0,   11.5,  94.5,   34.0, 30.0],
	[117.5,   11.5, 139.0,   34.0, 26.0], [141.0,   11.5, 162.0,   34.0, 32.0],
]

# Elevated Structures [x0, y0, z0, x1, y1, z1, label]
const OVERHEAD_BOXES := [
	[ 37.2,  5.75, -130.0,  47.8, 10.6,  45.0, "VIADUCTO JR!"],
	[ 37.6,  0.00,  -66.0,  47.4,  6.2, -62.0, "PILAR JR!"],
	[ 37.6,  0.00,  -24.0,  47.4,  6.2, -20.0, "PILAR JR!"],
	[-75.0, 10.80,   -7.4, 165.0, 13.8,   7.4, "AUTOPISTA SHUTO!"],
]

# Sidewalk Elevated Islands [x0, z0, x1, z1, height]
const SIDEWALK_ZONES := [
	[-78.0, -144.0,  -7.2, -93.0, 0.18], [  7.2, -144.0,  98.8, -93.0, 0.18],
	[113.2, -144.0, 166.0, -93.0, 0.18], [-78.0,  -78.8,  -7.2,  -7.2, 0.18],
	[  7.2,  -78.8,  46.5,  -7.2, 0.18], [ 55.5,  -78.8,  98.8,  -7.2, 0.18],
	[113.2,  -78.8, 166.0,  -7.2, 0.18], [-78.0,    7.2,  -7.2,  38.0, 0.18],
	[  7.2,    7.2,  98.8,  38.0, 0.18], [113.2,    7.2, 166.0,  38.0, 0.18],
]

const BALL_RADIUS := 0.085
const GRAVITY := 15.8

# Game State Machine
enum GState { AIMING, POWER_CLIMB, IMPACT_RETURN, SWING_RELEASE, BALL_FLIGHT, HOLE_OUT, MATCH_OVER }
var state: int = GState.AIMING

var _holes: Array[Dictionary] = []
var hole_idx := 0
var hole_strokes: Array[int] = [0, 0, 0, 0]
var current_shots := 0
var carom_score := 0
var turbo_charges := 3
var turbo_armed := false

var club_idx := 0
var aim_yaw := PI                  # 0 = +Z South, PI = -Z North, PI/2 = +X East, -PI/2 = -X West
var spin := Vector2.ZERO           # x = side curve, y = back(-1)/top(+1)
var wind_vec := Vector2(1.4, -0.8) # World XZ wind m/s

var ball_pos := Vector3.ZERO
var ball_vel := Vector3.ZERO
var last_safe_pos := Vector3.ZERO
var shot_start_pos := Vector3.ZERO
var shot_caroms := 0
var _flight_t := 0.0
var _still_t := 0.0
var _swing_release_t := 0.0
var _pending_power := 0.8
var _pending_acc := 0.0
var _turbo_cooldown := 0.0
var _bumper_cooldown := 0.0
var _bus_cooldown := 0.0
var _bounce_sfx_cd := 0.0

# 3-click gauge
var gauge_power := 0.0
var gauge_impact := 0.0
var _gauge_dir := 1.0

# Active hole runtime obstacles
var _active_obstacles: Array[Dictionary] = []
var _active_green_pos := Vector3.ZERO
var _active_tee_pos := Vector3.ZERO
var _aim_chevrons: Array[Node3D] = []
var _trail_points: Array[Vector3] = []
var _trail_mesh_inst: MeshInstance3D = null
var _beacon_mesh: MeshInstance3D = null
var _flag_node: Node3D = null

# Golfer animation
var _golfer_anim: AnimationPlayer = null
var _golfer_anim_names: Dictionary = {}

# Camera & modes
var _scout_mode := false
var _scout_t := 0.0
var _godmode := false
var _god_pos := Vector3(0.0, 12.0, -24.0)
var _god_yaw := 0.0
var _god_pitch := -0.22
var _mouse_captured := false
var _time_mode := 0
var _res_mode := 0

# Traffic & Spectators
var _bus_path: Array[Vector2] = []
var _bus_cum: Array[float] = []
var _bus_total := 1.0
var _vehicles: Array[Dictionary] = []
var _spectators: Array[Dictionary] = []
var _crowd_cheer_t := 0.0
var _ambient_t := 0.0


func _define_holes() -> void:
	# 4 curated Urban Mini-Golf Obstacle Courses across our 4-intersection Shibuya 2005 city!
	# Every board/ramp/bumper/turbo/sand/spectator sits cleanly inside roadways & Hachiko Plaza!
	_holes = [
		{
			"num": 1, "name": "SHIBUYA SCRAMBLE CAROM", "par": 4,
			"tee": Vector3(-2.4, 0.08, -26.0),
			"pin": Vector3(22.5, 0.28, -65.0),
			"init_yaw": PI, # Facing North straight into Shibuya Scramble!
			"wind": Vector2(1.6, 0.7),
			"obstacles": [
				# Crowd barricade rails lining Koen-dori Tee Box!
				{"kind": "board", "pos": Vector3(-7.4, 0.18, -32.0), "rot_y": PI * 0.5, "w": 4.4, "h": 1.25},
				{"kind": "board", "pos": Vector3(-7.4, 0.18, -26.5), "rot_y": PI * 0.5, "w": 4.4, "h": 1.25},
				{"kind": "board", "pos": Vector3( 7.4, 0.18, -32.0), "rot_y": PI * 0.5, "w": 4.4, "h": 1.25},
				{"kind": "board", "pos": Vector3( 7.4, 0.18, -26.5), "rot_y": PI * 0.5, "w": 4.4, "h": 1.25},
				# Mini-golf street obstacles along Koen-dori & Scramble!
				{"kind": "turbo",  "pos": Vector3(-2.4, 0.01, -46.0), "rot_y": PI, "w": 3.2, "l": 4.9, "boost": 14.0},
				{"kind": "bumper", "pos": Vector3(-4.2, 0.01, -60.0), "rot_y": 0.0, "r": 0.65},
				{"kind": "bumper", "pos": Vector3( 2.8, 0.01, -68.0), "rot_y": 0.0, "r": 0.65},
				{"kind": "sand",   "pos": Vector3( 3.2, 0.01, -50.0), "rot_y": 0.0, "w": 4.8, "l": 3.6},
				{"kind": "ramp",   "pos": Vector3(-0.6, 0.01, -76.0), "rot_y": PI * 0.72, "w": 3.8, "l": 5.2, "h": 1.22},
				# 45-degree Street Golfer Carom Bank Wall at North Scramble edge to ricochet right into Hachiko!
				{"kind": "board",  "pos": Vector3( 6.8, 0.01, -92.0), "rot_y": -0.78, "w": 4.4, "h": 1.25},
				{"kind": "board",  "pos": Vector3(10.0, 0.01, -88.8), "rot_y": -0.78, "w": 4.4, "h": 1.25},
				# Bumper guarding Hachiko green entrance!
				{"kind": "bumper", "pos": Vector3(14.5, 0.18, -68.0), "rot_y": 0.0, "r": 0.65},
			],
		},
		{
			"num": 2, "name": "YAMANOTE VIADUCT TUNNEL", "par": 4,
			"tee": Vector3(10.0, 0.08, -86.0),
			"pin": Vector3(105.0, 0.08, -54.0),
			"init_yaw": PI * 0.5, # Facing East straight UNDER JR Yamanote Viaduct!
			"wind": Vector2(-0.8, 2.2),
			"obstacles": [
				# Tee gallery sponsor rails along Scramble East
				{"kind": "board", "pos": Vector3(10.0, 0.18, -93.2), "rot_y": 0.0, "w": 4.4, "h": 1.25},
				{"kind": "board", "pos": Vector3(15.2, 0.18, -93.2), "rot_y": 0.0, "w": 4.4, "h": 1.25},
				{"kind": "board", "pos": Vector3(10.0, 0.18, -78.8), "rot_y": 0.0, "w": 4.4, "h": 1.25},
				# Under JR Yamanote Viaduct (X=42.5) pinball gauntlet + TURBO strip!
				{"kind": "bumper", "pos": Vector3(31.0, 0.01, -88.2), "rot_y": 0.0, "r": 0.65},
				{"kind": "bumper", "pos": Vector3(31.0, 0.01, -83.4), "rot_y": 0.0, "r": 0.65},
				{"kind": "turbo",  "pos": Vector3(44.0, 0.01, -86.0), "rot_y": PI * 0.5, "w": 3.2, "l": 4.9, "boost": 15.0},
				{"kind": "sand",   "pos": Vector3(64.0, 0.01, -89.0), "rot_y": 0.0, "w": 4.8, "l": 3.6},
				{"kind": "ramp",   "pos": Vector3(76.0, 0.01, -84.2), "rot_y": PI * 0.5, "w": 3.8, "l": 5.2, "h": 1.22},
				# Dual 45-degree Corner Carom Bank Walls at Miyamasuzaka x Meiji-dori -> deflect South onto Meiji-dori!
				{"kind": "board",  "pos": Vector3(111.5, 0.01, -89.5), "rot_y": -0.78, "w": 4.4, "h": 1.25},
				{"kind": "board",  "pos": Vector3(114.6, 0.01, -86.4), "rot_y": -0.78, "w": 4.4, "h": 1.25},
				{"kind": "bumper", "pos": Vector3(105.0, 0.01, -68.0), "rot_y": 0.0, "r": 0.65},
			],
		},
		{
			"num": 3, "name": "MEIJI-DORI PINBALL RUN", "par": 3,
			"tee": Vector3(106.0, 0.08, -64.0),
			"pin": Vector3(105.0, 0.08,  -3.5),
			"init_yaw": 0.0, # Facing South (+Z) straight down Meiji-dori canyon!
			"wind": Vector2(2.6, -1.1),
			"obstacles": [
				# Tee gallery sponsor barricades
				{"kind": "board", "pos": Vector3(99.0,  0.18, -64.0), "rot_y": PI * 0.5, "w": 4.4, "h": 1.25},
				{"kind": "board", "pos": Vector3(113.0, 0.18, -64.0), "rot_y": PI * 0.5, "w": 4.4, "h": 1.25},
				# Classic mini-golf pinball bumper slalom + launch ramp over sand bunker!
				{"kind": "bumper", "pos": Vector3(103.5, 0.01, -49.0), "rot_y": 0.0, "r": 0.65},
				{"kind": "bumper", "pos": Vector3(108.5, 0.01, -43.0), "rot_y": 0.0, "r": 0.65},
				{"kind": "bumper", "pos": Vector3(103.5, 0.01, -37.0), "rot_y": 0.0, "r": 0.65},
				{"kind": "turbo",  "pos": Vector3(108.8, 0.01, -52.0), "rot_y": 0.0, "w": 3.2, "l": 4.9, "boost": 13.0},
				{"kind": "ramp",   "pos": Vector3(105.5, 0.01, -28.0), "rot_y": 0.0, "w": 3.8, "l": 5.2, "h": 1.22},
				{"kind": "sand",   "pos": Vector3(105.5, 0.01, -20.0), "rot_y": 0.0, "w": 4.8, "l": 3.6},
				# Angled backstop carom wall behind the green!
				{"kind": "board",  "pos": Vector3(105.0, 0.01,   5.2), "rot_y": 0.0, "w": 4.4, "h": 1.25},
			],
		},
		{
			"num": 4, "name": "SHUTO EXPRESSWAY FINALE", "par": 5,
			"tee": Vector3(96.0, 0.08, 1.8),
			"pin": Vector3( 3.0, 0.08, -2.5),
			"init_yaw": -PI * 0.5, # Facing West (-X) straight along Route 246 under Shuto Expwy 3!
			"wind": Vector2(-1.4, -2.5),
			"obstacles": [
				# Tee gallery sponsor rails along Route 246
				{"kind": "board", "pos": Vector3(95.0, 0.18,  7.4), "rot_y": 0.0, "w": 4.4, "h": 1.25},
				{"kind": "board", "pos": Vector3(95.0, 0.18, -7.4), "rot_y": 0.0, "w": 4.4, "h": 1.25},
				# Dual TURBO boost pads + Route 246 bumper gauntlet + ramp jump!
				{"kind": "turbo",  "pos": Vector3(76.0, 0.01,  1.8), "rot_y": -PI * 0.5, "w": 3.2, "l": 4.9, "boost": 15.0},
				{"kind": "bumper", "pos": Vector3(62.0, 0.01,  3.5), "rot_y": 0.0, "r": 0.65},
				{"kind": "bumper", "pos": Vector3(62.0, 0.01, -2.5), "rot_y": 0.0, "r": 0.65},
				{"kind": "ramp",   "pos": Vector3(48.0, 0.01,  0.5), "rot_y": -PI * 0.5, "w": 3.8, "l": 5.2, "h": 1.22},
				{"kind": "sand",   "pos": Vector3(36.0, 0.01,  1.2), "rot_y": 0.0, "w": 4.8, "l": 3.6},
				{"kind": "turbo",  "pos": Vector3(24.0, 0.01, -2.5), "rot_y": -PI * 0.5, "w": 3.2, "l": 4.9, "boost": 13.0},
				# Angled funnel carom walls guiding toward the finale green at Shibuya West!
				{"kind": "board",  "pos": Vector3(-5.8, 0.01, -5.0), "rot_y":  0.55, "w": 4.4, "h": 1.25},
				{"kind": "board",  "pos": Vector3(-5.8, 0.01,  2.2), "rot_y": -0.55, "w": 4.4, "h": 1.25},
			],
		},
	]


func _ready() -> void:
	_configure_materials(city_node)
	_configure_materials(golfer_root)
	_configure_materials(ball_node)
	_setup_golfer_animations()
	_define_holes()
	_build_traffic_loop()
	_spawn_live_traffic()
	_setup_aim_chevrons()
	_setup_ball_trail()
	_apply_lighting(0)

	# Pass city building footprints to 2D minimap!
	if hud and hud.minimap:
		hud.minimap.buildings = CITY_BUILDINGS

	_load_hole(0)


func _configure_materials(node: Node) -> void:
	if node == null:
		return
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
					if use_vc and not mname.begins_with("PSX3DS_"):
						smat.vertex_color_use_as_albedo = true
					if mname.begins_with("PSX3DS_") and not mname.contains("Brass") and not mname.contains("Badge"):
						smat.metallic = 0.0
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
					elif mname.contains("TintedGlass"):
						smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
						smat.albedo_color.a = 0.42
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
					elif mname.contains("Awning") or mname.contains("ShelterGreen") or mname.contains("Noren") or mname.contains("FlagPennant"):
						smat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for c in node.get_children():
		_configure_materials(c)


func _find_anim_player(node: Node) -> AnimationPlayer:
	if node is AnimationPlayer:
		return node as AnimationPlayer
	for c in node.get_children():
		var f := _find_anim_player(c)
		if f != null:
			return f
	return null


func _setup_golfer_animations() -> void:
	_golfer_anim = _find_anim_player(golfer_root)
	if _golfer_anim == null:
		return
	var lst := _golfer_anim.get_animation_list()
	for aname in lst:
		var s: String = String(aname)
		if s.contains("Address"):
			_golfer_anim_names["address"] = s
			var a := _golfer_anim.get_animation(aname)
			if a:
				a.loop_mode = Animation.LOOP_LINEAR
		elif s.contains("Backswing"):
			_golfer_anim_names["backswing"] = s
		elif s.contains("Swing"):
			_golfer_anim_names["swing"] = s
		elif s.contains("Putt"):
			_golfer_anim_names["putt"] = s
		elif s.contains("Celebrate"):
			_golfer_anim_names["celebrate"] = s
			var ac := _golfer_anim.get_animation(aname)
			if ac:
				ac.loop_mode = Animation.LOOP_LINEAR


func _play_golfer_anim(key: String, speed: float = 1.0) -> void:
	if _golfer_anim == null or not _golfer_anim_names.has(key):
		return
	var aname: String = String(_golfer_anim_names[key])
	_golfer_anim.play(aname, 0.12, speed)


func _scrub_golfer_backswing(frac: float) -> void:
	if _golfer_anim == null or not _golfer_anim_names.has("backswing"):
		return
	var aname: String = String(_golfer_anim_names["backswing"])
	if _golfer_anim.current_animation != aname:
		_golfer_anim.play(aname, 0.0, 0.0)
	var anim := _golfer_anim.get_animation(aname)
	if anim:
		_golfer_anim.seek(clampf(frac, 0.0, 1.0) * anim.length, true)


func _setup_aim_chevrons() -> void:
	for i in range(8):
		var ch := SCN_CHEVRON.instantiate() as Node3D
		_configure_materials(ch)
		ch.scale = Vector3.ONE * (0.95 - float(i) * 0.06)
		add_child(ch)
		_aim_chevrons.append(ch)


func _setup_ball_trail() -> void:
	_trail_mesh_inst = MeshInstance3D.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(0.55, 1.0, 0.42, 0.85)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_trail_mesh_inst.material_override = mat
	add_child(_trail_mesh_inst)


func _update_trail_mesh() -> void:
	if _trail_points.size() < 2:
		_trail_mesh_inst.mesh = null
		return
	var im := ImmediateMesh.new()
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	var n := _trail_points.size()
	for i in range(n):
		var p: Vector3 = _trail_points[i]
		var w := 0.065 * (float(i) / float(n))
		im.surface_add_vertex(p + Vector3(0, w, 0))
		im.surface_add_vertex(p - Vector3(0, w, 0))
	im.surface_end()
	_trail_mesh_inst.mesh = im


func _load_hole(idx: int) -> void:
	hole_idx = clampi(idx, 0, _holes.size() - 1)
	var h: Dictionary = _holes[hole_idx]
	current_shots = 0
	shot_caroms = 0
	turbo_armed = false
	state = GState.AIMING
	_scout_mode = false
	_trail_points.clear()
	_update_trail_mesh()

	# Clear old course props & spectator crowd
	for c in course_root.get_children():
		c.queue_free()
	for c in crowd_root.get_children():
		c.queue_free()
	_spectators.clear()
	_active_obstacles.clear()

	_active_tee_pos = h["tee"]
	_active_green_pos = h["pin"]
	aim_yaw = float(h["init_yaw"])
	wind_vec = h["wind"]
	spin = Vector2.ZERO
	club_idx = 0 if int(h["par"]) >= 4 else 2

	# 1. Place Tee Mat
	var tee_inst := SCN_TEE.instantiate() as Node3D
	tee_inst.position = Vector3(_active_tee_pos.x, _active_tee_pos.y - 0.07, _active_tee_pos.z)
	tee_inst.rotation.y = aim_yaw
	_configure_materials(tee_inst)
	course_root.add_child(tee_inst)

	# 2. Place Artificial Turf Green Pad + Flagstick + Holographic Sky Beacon!
	var grn_inst := SCN_GREEN.instantiate() as Node3D
	grn_inst.position = Vector3(_active_green_pos.x, _active_green_pos.y - 0.08, _active_green_pos.z)
	_configure_materials(grn_inst)
	course_root.add_child(grn_inst)
	_flag_node = grn_inst.find_child("FlagstickRoot", true, false) as Node3D

	# Subtle translucent emerald vertical target beam so you always spot the green down Shibuya!
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.22
	cyl.bottom_radius = 0.55
	cyl.height = 24.0
	var bmat := StandardMaterial3D.new()
	bmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	bmat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	bmat.albedo_color = Color(0.24, 0.98, 0.48, 0.16)
	bmat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_beacon_mesh = MeshInstance3D.new()
	_beacon_mesh.mesh = cyl
	_beacon_mesh.material_override = bmat
	_beacon_mesh.position = _active_green_pos + Vector3(0, 12.0, 0)
	course_root.add_child(_beacon_mesh)

	# 3. Spawn All Mini-Golf Course Obstacles for this Hole!
	var obs_list: Array = h["obstacles"]
	for ob in obs_list:
		var k: String = String(ob["kind"])
		var p: Vector3 = ob["pos"]
		var ry: float = float(ob.get("rot_y", 0.0))
		var inst: Node3D = null
		if k == "board":
			inst = SCN_BOARD.instantiate() as Node3D
		elif k == "ramp":
			inst = SCN_RAMP.instantiate() as Node3D
		elif k == "bumper":
			inst = SCN_BUMPER.instantiate() as Node3D
		elif k == "turbo":
			inst = SCN_TURBO.instantiate() as Node3D
		elif k == "sand":
			inst = SCN_SAND.instantiate() as Node3D
		if inst:
			inst.position = p
			inst.rotation.y = ry
			_configure_materials(inst)
			course_root.add_child(inst)
		var rec: Dictionary = ob.duplicate(true)
		rec["node"] = inst
		_active_obstacles.append(rec)

	# 4. Spawn Cheering Japanese Gallery Spectators RIGHT AROUND THE PLAYER + Scramble Crowd!
	_spawn_gallery_around_hole(_active_tee_pos, _active_green_pos, aim_yaw)

	# 5. Place Ball on Tee & Position Golfer beside Ball!
	ball_pos = _active_tee_pos + Vector3(0, BALL_RADIUS, 0)
	last_safe_pos = ball_pos
	ball_vel = Vector3.ZERO
	_sync_ball_and_golfer()
	_play_golfer_anim("address")

	if hud:
		hud.hide_modal()
		if hud.minimap:
			hud.minimap.obstacles = _active_obstacles
			hud.minimap.tee_pos = _active_tee_pos
			hud.minimap.pin_pos = _active_green_pos
		hud.show_callout("HOLE %02d  ·  %s\nPAR %d" % [int(h["num"]), String(h["name"]), int(h["par"])], Color(0.45, 1.0, 0.58), 2.5)
	_refresh_hud()


func _spawn_gallery_around_hole(tee_p: Vector3, pin_p: Vector3, init_yaw: float) -> void:
	# Place 18 cheering Shibuya citizens flanking the Tee Box behind sponsor barricades + around the Green!
	var fwd := Vector3(sin(init_yaw), 0.0, cos(init_yaw)).normalized()
	var right := Vector3(fwd.z, 0.0, -fwd.x) # Perpendicular to shot line!
	var rng := RandomNumberGenerator.new()
	rng.seed = 2005 + hole_idx * 37

	var spots: Array[Dictionary] = []
	# 12 spectators flanking LEFT & RIGHT sidewalks right beside the golfer tee!
	for side_v in [-1.0, 1.0]:
		var side: float = float(side_v)
		for i in range(6):
			var along: float = -5.0 + float(i) * 3.1 + rng.randf_range(-0.4, 0.4)
			var lateral: float = side * (8.4 + rng.randf_range(0.0, 1.1))
			var sp: Vector3 = tee_p + fwd * along + right * lateral
			var sy := _sample_ground_y(sp.x, sp.z)
			if not _is_inside_building(sp.x, sp.z, 0.6):
				spots.append({"pos": Vector3(sp.x, sy, sp.z), "look": tee_p + fwd * 4.0})

	# 6 spectators cheering around the Green Pad!
	for k in range(6):
		var a := float(k) * (TAU / 6.0) + 0.35
		var sp := pin_p + Vector3(cos(a) * 6.8, 0.0, sin(a) * 6.8)
		var sy := _sample_ground_y(sp.x, sp.z)
		if not _is_inside_building(sp.x, sp.z, 0.6):
			spots.append({"pos": Vector3(sp.x, sy, sp.z), "look": pin_p})

	# 8 extra ambient Scramble / Hachiko spectators so Shibuya always feels packed!
	var scramble_pts := [
		Vector3(-9.0, 0.18, -77.0), Vector3(9.0, 0.18, -77.0),
		Vector3(-9.0, 0.18, -95.0), Vector3(9.0, 0.18, -95.0),
		Vector3(14.0, 0.18, -73.0), Vector3(28.0, 0.28, -71.0),
		Vector3(17.0, 0.28, -56.0), Vector3(29.0, 0.28, -58.0),
	]
	for sp in scramble_pts:
		spots.append({"pos": sp, "look": Vector3(0.0, 0.0, -86.0)})

	for i in range(spots.size()):
		var scn: PackedScene = SCENES_CHAR[i % SCENES_CHAR.size()]
		var inst := scn.instantiate() as Node3D
		var p: Vector3 = spots[i]["pos"]
		var lk: Vector3 = spots[i]["look"]
		inst.position = p
		var to_t := Vector2(lk.x - p.x, lk.z - p.z)
		inst.rotation.y = atan2(to_t.x, to_t.y) + rng.randf_range(-0.22, 0.22)
		_configure_materials(inst)
		crowd_root.add_child(inst)
		var ap := _find_anim_player(inst)
		if ap:
			ap.stop() # Stand & watch attentively rather than walking in place!
		_spectators.append({
			"node": inst,
			"base_y": p.y,
			"phase": rng.randf_range(0.0, TAU),
			"base_rot_y": inst.rotation.y,
		})


func _build_traffic_loop() -> void:
	# Smooth closed 4-intersection Shibuya clockwise traffic loop!
	var pts: Array[Vector2] = []
	var x_l := -4.8
	var x_r := 110.8
	var z_bot := 4.8
	var z_top := -90.8
	var r := 8.0
	var corners := [
		[Vector2(x_l + r, z_top + r), PI,       1.5 * PI],
		[Vector2(x_r - r, z_top + r), 1.5 * PI, 2.0 * PI],
		[Vector2(x_r - r, z_bot - r), 0.0,      0.5 * PI],
		[Vector2(x_l + r, z_bot - r), 0.5 * PI, PI],
	]
	for c in corners:
		var cen: Vector2 = c[0]
		var a0 := float(c[1])
		var a1 := float(c[2])
		for k in range(9):
			var a := lerpf(a0, a1, float(k) / 8.0)
			pts.append(Vector2(cen.x + cos(a) * r, cen.y + sin(a) * r))
	pts.append(pts[0])
	_bus_path = pts
	_bus_cum = [0.0]
	var tot := 0.0
	for i in range(1, pts.size()):
		tot += pts[i - 1].distance_to(pts[i])
		_bus_cum.append(tot)
	_bus_total = maxf(1.0, tot)


func _sample_traffic_loop(s: float) -> Dictionary:
	var ws := fposmod(s, _bus_total)
	for i in range(1, _bus_cum.size()):
		if ws <= _bus_cum[i] or i == _bus_cum.size() - 1:
			var seg := maxf(0.0001, _bus_cum[i] - _bus_cum[i - 1])
			var t := clampf((ws - _bus_cum[i - 1]) / seg, 0.0, 1.0)
			var p := _bus_path[i - 1].lerp(_bus_path[i], t)
			var d := (_bus_path[i] - _bus_path[i - 1]).normalized()
			return {"pos": p, "heading": atan2(d.y, d.x)}
	return {"pos": _bus_path[0], "heading": 0.0}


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


func _spawn_live_traffic() -> void:
	# 1 Iconic Toei Non-Step Bus + 6 Tokyo Taxis / Sedans cruising Shibuya as live moving hazards!
	var specs := [
		{"kind": "bus",   "s":  38.0, "spd": 6.4, "rad": 2.4, "h": 3.0},
		{"kind": "taxi",  "s": 108.0, "spd": 8.2, "rad": 1.6, "h": 1.6},
		{"kind": "crown", "s": 170.0, "spd": 7.8, "rad": 1.6, "h": 1.6},
		{"kind": "bus",   "s": 225.0, "spd": 6.2, "rad": 2.4, "h": 3.0},
		{"kind": "lapin", "s": 288.0, "spd": 7.4, "rad": 1.5, "h": 1.6},
		{"kind": "taxi",  "s": 345.0, "spd": 8.4, "rad": 1.6, "h": 1.6},
	]
	for sp in specs:
		var scn: PackedScene = SCENES_VEH[String(sp["kind"])]
		var inst := scn.instantiate() as Node3D
		_configure_materials(inst)
		traffic_root.add_child(inst)
		var wheels := _collect_wheels(inst)
		_vehicles.append({
			"node": inst, "kind": String(sp["kind"]),
			"s": float(sp["s"]), "spd": float(sp["spd"]),
			"rad": float(sp["rad"]), "h": float(sp["h"]),
			"wheels": wheels, "spin": 0.0, "pos": Vector3.ZERO,
		})


func _is_inside_building(wx: float, wz: float, margin: float = 0.0) -> bool:
	for b in CITY_BUILDINGS:
		if wx >= float(b[0]) - margin and wx <= float(b[2]) + margin and wz >= float(b[1]) - margin and wz <= float(b[3]) + margin:
			return true
	return false


func _sample_ground_y(wx: float, wz: float) -> float:
	# 1. Check Active Green Pad first (smooth circular turf pad!)
	var d_grn := Vector2(wx - _active_green_pos.x, wz - _active_green_pos.z).length()
	if d_grn <= 5.45:
		return _active_green_pos.y
	# 2. Hachiko Plaza raised terrace
	if wx >= 11.5 and wx <= 36.0 and wz >= -74.5 and wz <= -54.5:
		return 0.28
	# 3. Sidewalk islands
	for sw in SIDEWALK_ZONES:
		if wx >= float(sw[0]) and wx <= float(sw[2]) and wz >= float(sw[1]) and wz <= float(sw[3]):
			return float(sw[4])
	# 4. Main Shibuya asphalt roadways
	return 0.0


func _sample_surface_type(wx: float, wz: float) -> String:
	var d_grn := Vector2(wx - _active_green_pos.x, wz - _active_green_pos.z).length()
	if d_grn <= 5.45:
		return "GREEN"
	for ob in _active_obstacles:
		if String(ob["kind"]) == "sand":
			var op: Vector3 = ob["pos"]
			var ry := float(ob.get("rot_y", 0.0))
			var loc := _world_to_local_xz(Vector2(wx - op.x, wz - op.z), ry)
			if absf(loc.x) <= float(ob["w"]) * 0.5 and absf(loc.y) <= float(ob["l"]) * 0.5:
				return "SAND"
	if _sample_ground_y(wx, wz) >= 0.16:
		return "SIDEWALK"
	return "ASPHALT"


func _world_to_local_xz(delta_xz: Vector2, rot_y: float) -> Vector2:
	# Convert world XZ offset into node local XZ (matches Godot Node3D rotation.y!)
	var c := cos(rot_y)
	var s := sin(rot_y)
	return Vector2(delta_xz.x * c - delta_xz.y * s, delta_xz.x * s + delta_xz.y * c)


func _local_to_world_xz(local_xz: Vector2, rot_y: float) -> Vector2:
	var c := cos(rot_y)
	var s := sin(rot_y)
	return Vector2(local_xz.x * c + local_xz.y * s, -local_xz.x * s + local_xz.y * c)


func _sync_ball_and_golfer() -> void:
	ball_node.position = ball_pos
	# Position Golfer cleanly beside the ball perpendicular to aim_yaw!
	# Golfer's sculpted rig faces -Y in Blender (+Z in Godot), club swings toward +X in Blender (+X in Godot)!
	# So when golfer is rotated by `aim_yaw - PI/2`, the golfer stands to the LEFT of the target line facing the ball & swinging toward `aim_yaw`!
	var fwd := Vector3(sin(aim_yaw), 0.0, cos(aim_yaw))
	var left_side := Vector3(-fwd.z, 0.0, fwd.x)
	var gpos := ball_pos + left_side * 0.62 - fwd * 0.04
	gpos.y = _sample_ground_y(gpos.x, gpos.z)
	golfer_root.position = gpos
	golfer_root.rotation.y = aim_yaw - PI * 0.5
	golfer_root.visible = (state != GState.BALL_FLIGHT) or (ball_pos.distance_to(gpos) < 35.0)


func _update_aim_preview() -> void:
	var show_chev := (state == GState.AIMING or state == GState.POWER_CLIMB or state == GState.IMPACT_RETURN) and not _godmode
	for i in range(_aim_chevrons.size()):
		_aim_chevrons[i].visible = show_chev
	if not show_chev:
		return
	var cl: Dictionary = CLUBS[club_idx]
	var spd: float = float(cl["speed"]) * (1.16 if turbo_armed else 1.0) * (gauge_power if state == GState.POWER_CLIMB and gauge_power > 0.2 else 0.85)
	var loft_rad := deg_to_rad(float(cl["loft"]))
	var fwd := Vector3(sin(aim_yaw), 0.0, cos(aim_yaw))
	var vel := fwd * (spd * cos(loft_rad)) + Vector3(0.0, spd * sin(loft_rad), 0.0)
	var p := ball_pos
	var dt := 0.14 if float(cl["loft"]) > 5.0 else 0.07
	for i in range(_aim_chevrons.size()):
		for _s in range(2):
			var side_dir := Vector3(fwd.z, 0.0, -fwd.x)
			vel.x += (wind_vec.x * 0.55 + side_dir.x * spin.x * 4.5) * (dt * 0.5)
			vel.z += (wind_vec.y * 0.55 + side_dir.z * spin.x * 4.5) * (dt * 0.5)
			vel.y -= GRAVITY * (dt * 0.5)
			p += vel * (dt * 0.5)
			var gy := _sample_ground_y(p.x, p.z) + BALL_RADIUS
			if p.y < gy:
				p.y = gy
				vel.y = absf(vel.y) * 0.55
		var bob := sin(_ambient_t * 5.0 - float(i) * 0.65) * 0.12
		_aim_chevrons[i].position = p + Vector3(0.0, 0.45 + bob, 0.0)
		_aim_chevrons[i].rotation.y = aim_yaw + _ambient_t * 1.4


func _launch_ball() -> void:
	var cl: Dictionary = CLUBS[club_idx]
	var lie := _sample_surface_type(ball_pos.x, ball_pos.z)
	var lie_mult := 0.72 if lie == "SAND" else 1.0
	var turbo_mult := 1.18 if turbo_armed else 1.0
	if turbo_armed:
		turbo_charges = maxi(0, turbo_charges - 1)
		turbo_armed = false
		audio_mgr.play_sfx("turbo", -3.0)

	# Accuracy error -> slight hook/slice deviation + power bonus on PERFECT!
	var acc_err := _pending_acc
	var perf := absf(acc_err) <= 0.045
	var pwr := clampf(_pending_power, 0.12, 1.12)
	var spd := float(cl["speed"]) * pwr * lie_mult * turbo_mult * (1.04 if perf else 0.96)
	var yaw_shot := aim_yaw + acc_err * 0.24
	var loft_rad := deg_to_rad(float(cl["loft"]) + (-spin.y * 2.5 if float(cl["loft"]) > 5.0 else 0.0))

	var fwd := Vector3(sin(yaw_shot), 0.0, cos(yaw_shot))
	ball_vel = fwd * (spd * cos(loft_rad)) + Vector3(0.0, spd * sin(loft_rad), 0.0)

	last_safe_pos = ball_pos
	shot_start_pos = ball_pos
	current_shots += 1
	shot_caroms = 0
	_flight_t = 0.0
	_still_t = 0.0
	_trail_points.clear()
	_trail_points.append(ball_pos)
	state = GState.BALL_FLIGHT

	audio_mgr.play_sfx(String(cl["sfx"]), -2.0, 1.05 if perf else 0.96)
	if perf:
		hud.show_callout("PERFECT IMPACT!", Color(0.32, 1.0, 0.56), 1.3)
		_crowd_cheer_t = 1.6
	elif absf(acc_err) <= 0.10:
		hud.show_callout("NICE SHOT!", Color(1.0, 0.92, 0.28), 1.1)
	else:
		hud.show_callout("HOOK!" if acc_err > 0.0 else "SLICE!", Color(1.0, 0.48, 0.24), 1.1)


func _step_ball_physics(delta: float) -> void:
	_flight_t += delta
	_turbo_cooldown = maxf(0.0, _turbo_cooldown - delta)
	_bumper_cooldown = maxf(0.0, _bumper_cooldown - delta)
	_bus_cooldown = maxf(0.0, _bus_cooldown - delta)
	_bounce_sfx_cd = maxf(0.0, _bounce_sfx_cd - delta)

	const SUBSTEPS := 8
	var sdt := delta / float(SUBSTEPS)

	for _sub in range(SUBSTEPS):
		var prev_pos := ball_pos
		var gy := _sample_ground_y(ball_pos.x, ball_pos.z)
		var airborne := (ball_pos.y > gy + BALL_RADIUS + 0.06)

		# 1. Gravity, Wind & Magnus Spin (stronger while airborne!)
		ball_vel.y -= GRAVITY * sdt
		if airborne:
			var h_spd := Vector2(ball_vel.x, ball_vel.z).length()
			if h_spd > 0.5:
				var fwd_xz := Vector2(ball_vel.x, ball_vel.z) / h_spd
				var right_xz := Vector2(fwd_xz.y, -fwd_xz.x)
				# Side spin curve + wind drift!
				var alt_factor := clampf(ball_pos.y / 6.0, 0.35, 1.45)
				ball_vel.x += (wind_vec.x * 0.72 * alt_factor + right_xz.x * spin.x * 4.8) * sdt
				ball_vel.z += (wind_vec.y * 0.72 * alt_factor + right_xz.y * spin.x * 4.8) * sdt
			# Light air drag
			ball_vel *= (1.0 - 0.14 * sdt)

		ball_pos += ball_vel * sdt

		# 2. Check Mini-Golf Launch Ramps (raises floor smoothly & launches ball airborne!)
		var on_ramp := false
		for ob in _active_obstacles:
			if String(ob["kind"]) == "ramp":
				var op: Vector3 = ob["pos"]
				var ry := float(ob.get("rot_y", 0.0))
				var loc := _world_to_local_xz(Vector2(ball_pos.x - op.x, ball_pos.z - op.z), ry)
				var hw := float(ob["w"]) * 0.5
				var hl := float(ob["l"]) * 0.5
				if absf(loc.x) <= hw and absf(loc.y) <= hl:
					# Local +Z in Godot corresponds to Blender -Y; ramp climbs from local +hl -> -hl or -hl -> +hl
					# In build_golf_ramp: Blender Y=-2.6 (low) -> Y=+2.6 (high) => Godot Z=+2.6 (low) -> Z=-2.6 (high)!
					var t_ramp := clampf((hl - loc.y) / (2.0 * hl), 0.0, 1.0)
					var r_y := op.y + 0.04 + t_ramp * (float(ob["h"]) - 0.04)
					if ball_pos.y <= r_y + BALL_RADIUS + 0.18 and prev_pos.y >= r_y - 0.45:
						on_ramp = true
						ball_pos.y = r_y + BALL_RADIUS
						var slope_ang := atan2(float(ob["h"]) - 0.04, 2.0 * hl)
						var h_spd := Vector2(ball_vel.x, ball_vel.z).length()
						var launch_vy := maxf(ball_vel.y, h_spd * sin(slope_ang) * 1.18)
						if t_ramp > 0.72 and h_spd > 4.0 and ball_vel.y < launch_vy:
							ball_vel.y = launch_vy
							if _bounce_sfx_cd <= 0.0:
								_bounce_sfx_cd = 0.35
								carom_score += 200
								audio_mgr.play_sfx("turbo", -6.0, 1.2)
								hud.show_callout("RAMP JUMP! +200", Color(1.0, 0.84, 0.20), 1.4)
						else:
							ball_vel.y = maxf(ball_vel.y, h_spd * tan(slope_ang) * 0.85)

		# 3. Ground / Turf / Sand Surface Bounce & Rolling Friction
		var new_gy := _sample_ground_y(ball_pos.x, ball_pos.z)
		if not on_ramp and ball_pos.y < new_gy + BALL_RADIUS:
			var surf := _sample_surface_type(ball_pos.x, ball_pos.z)
			ball_pos.y = new_gy + BALL_RADIUS
			if ball_vel.y < -1.1:
				var rest := 0.64
				if surf == "GREEN":
					rest = 0.28
					if _bounce_sfx_cd <= 0.0:
						audio_mgr.play_sfx("turf", -4.0)
						_bounce_sfx_cd = 0.12
				elif surf == "SAND":
					rest = 0.16
					ball_vel.x *= 0.45
					ball_vel.z *= 0.45
					if _bounce_sfx_cd <= 0.0:
						audio_mgr.play_sfx("sand", -3.0)
						hud.show_callout("SAND BUNKER!", Color(0.92, 0.78, 0.45), 1.2)
						_bounce_sfx_cd = 0.25
				else:
					rest = 0.62 if surf == "ASPHALT" else 0.52
					if _bounce_sfx_cd <= 0.0:
						audio_mgr.play_sfx("asphalt", clampf(-12.0 + absf(ball_vel.y) * 0.9, -14.0, -2.0), randf_range(0.92, 1.12))
						_bounce_sfx_cd = 0.09
				ball_vel.y = -ball_vel.y * rest
				# Apply backspin bite or topspin street rollout on bounce!
				var sp_mult := clampf(1.0 + spin.y * 0.22, 0.68, 1.24)
				ball_vel.x *= sp_mult
				ball_vel.z *= sp_mult
				spin.y *= 0.45
			else:
				ball_vel.y = 0.0
				var decel := 2.4
				if surf == "GREEN":
					decel = 3.2
				elif surf == "SAND":
					decel = 9.5
				elif surf == "SIDEWALK":
					decel = 3.0
				var h_v := Vector2(ball_vel.x, ball_vel.z)
				var sp := h_v.length()
				if sp > 0.001:
					var nsp := maxf(0.0, sp - decel * sdt)
					ball_vel.x = (h_v.x / sp) * nsp
					ball_vel.z = (h_v.y / sp) * nsp

		# 4. Collide with ALL 40 Shibuya Buildings (ZERO-TUNNELING CAROM WALLS!)
		for b in CITY_BUILDINGS:
			var x0 := float(b[0]) - BALL_RADIUS
			var z0 := float(b[1]) - BALL_RADIUS
			var x1 := float(b[2]) + BALL_RADIUS
			var z1 := float(b[3]) + BALL_RADIUS
			var bh := float(b[4])
			if ball_pos.y < bh and ball_pos.x > x0 and ball_pos.x < x1 and ball_pos.z > z0 and ball_pos.z < z1:
				var dx0 := absf(ball_pos.x - x0)
				var dx1 := absf(x1 - ball_pos.x)
				var dz0 := absf(ball_pos.z - z0)
				var dz1 := absf(z1 - ball_pos.z)
				var m := minf(minf(dx0, dx1), minf(dz0, dz1))
				if m == dx0:
					ball_pos.x = x0 - 0.02
					ball_vel.x = -absf(ball_vel.x) * 0.78
				elif m == dx1:
					ball_pos.x = x1 + 0.02
					ball_vel.x = absf(ball_vel.x) * 0.78
				elif m == dz0:
					ball_pos.z = z0 - 0.02
					ball_vel.z = -absf(ball_vel.z) * 0.78
				else:
					ball_pos.z = z1 + 0.02
					ball_vel.z = absf(ball_vel.z) * 0.78
				_register_carom("WALL CAROM! +200", 200, "carom", Color(0.42, 0.92, 1.0))

		# 5. Collide with Overhead JR Yamanote Steel Viaduct & Shuto Expressway!
		for ov in OVERHEAD_BOXES:
			var ox0 := float(ov[0]) - BALL_RADIUS
			var oy0 := float(ov[1]) - BALL_RADIUS
			var oz0 := float(ov[2]) - BALL_RADIUS
			var ox1 := float(ov[3]) + BALL_RADIUS
			var oy1 := float(ov[4]) + BALL_RADIUS
			var oz1 := float(ov[5]) + BALL_RADIUS
			if ball_pos.x > ox0 and ball_pos.x < ox1 and ball_pos.y > oy0 and ball_pos.y < oy1 and ball_pos.z > oz0 and ball_pos.z < oz1:
				if prev_pos.y <= oy0 + 0.25:
					ball_pos.y = oy0 - 0.03
					ball_vel.y = -absf(ball_vel.y) * 0.72
				elif prev_pos.y >= oy1 - 0.25:
					ball_pos.y = oy1 + 0.03
					ball_vel.y = absf(ball_vel.y) * 0.65
				else:
					if absf(ball_pos.x - ox0) < absf(ox1 - ball_pos.x):
						ball_pos.x = ox0 - 0.03
						ball_vel.x = -absf(ball_vel.x) * 0.75
					else:
						ball_pos.x = ox1 + 0.03
						ball_vel.x = absf(ball_vel.x) * 0.75
				_register_carom(String(ov[6]) + " +150", 150, "carom", Color(1.0, 0.68, 0.22))

		# 6. Collide with Hole Obstacles (Angled Sponsor Carom Boards, Pinball Bumpers, TURBO Pads!)
		for ob in _active_obstacles:
			var k: String = String(ob["kind"])
			var op: Vector3 = ob["pos"]
			var ry := float(ob.get("rot_y", 0.0))
			if k == "board":
				if ball_pos.y <= op.y + float(ob["h"]) + BALL_RADIUS:
					var loc := _world_to_local_xz(Vector2(ball_pos.x - op.x, ball_pos.z - op.z), ry)
					var hw := float(ob["w"]) * 0.5 + BALL_RADIUS
					var ht := 0.20 + BALL_RADIUS
					if absf(loc.x) <= hw and absf(loc.y) <= ht:
						var v_loc := _world_to_local_xz(Vector2(ball_vel.x, ball_vel.z), ry)
						if absf(loc.y) / ht >= absf(loc.x) / hw:
							loc.y = (ht + 0.02) * (1.0 if loc.y >= 0.0 else -1.0)
							v_loc.y = -v_loc.y * 0.86
						else:
							loc.x = (hw + 0.02) * (1.0 if loc.x >= 0.0 else -1.0)
							v_loc.x = -v_loc.x * 0.86
						var w_off := _local_to_world_xz(loc, ry)
						ball_pos.x = op.x + w_off.x
						ball_pos.z = op.z + w_off.y
						var w_vel := _local_to_world_xz(v_loc, ry)
						ball_vel.x = w_vel.x
						ball_vel.z = w_vel.y
						_register_carom("CAROM BANK SHOT! +250", 250, "carom", Color(0.32, 0.96, 1.0))
			elif k == "bumper":
				if ball_pos.y <= op.y + 0.72 + BALL_RADIUS:
					var dv := Vector2(ball_pos.x - op.x, ball_pos.z - op.z)
					var rad := float(ob["r"]) + BALL_RADIUS
					var d := dv.length()
					if d < rad and d > 0.001:
						var nrm := dv / d
						ball_pos.x = op.x + nrm.x * (rad + 0.03)
						ball_pos.z = op.z + nrm.y * (rad + 0.03)
						var h_v := Vector2(ball_vel.x, ball_vel.z)
						var refl := h_v.bounce(nrm) * 1.24
						if refl.length() < 11.5:
							refl = nrm * 11.5
						ball_vel.x = refl.x
						ball_vel.z = refl.y
						ball_vel.y = maxf(ball_vel.y, 2.2)
						if _bumper_cooldown <= 0.0:
							_bumper_cooldown = 0.16
							carom_score += 150
							shot_caroms += 1
							audio_mgr.play_sfx("bumper", -2.0, randf_range(0.95, 1.15))
							hud.show_callout("BUMPER BOING! +150", Color(1.0, 0.56, 0.16), 1.3)
			elif k == "turbo":
				if ball_pos.y <= op.y + 0.35 and _turbo_cooldown <= 0.0:
					var loc := _world_to_local_xz(Vector2(ball_pos.x - op.x, ball_pos.z - op.z), ry)
					if absf(loc.x) <= float(ob["w"]) * 0.5 and absf(loc.y) <= float(ob["l"]) * 0.5:
						_turbo_cooldown = 0.65
						var boost_dir := Vector2(sin(ry), cos(ry))
						var bpow := float(ob.get("boost", 14.0))
						ball_vel.x += boost_dir.x * bpow
						ball_vel.z += boost_dir.y * bpow
						ball_vel.y = maxf(ball_vel.y, 1.6)
						carom_score += 150
						audio_mgr.play_sfx("turbo", -3.0)
						hud.show_callout("TURBO BOOST! +150", Color(0.26, 1.0, 0.82), 1.4)

		# 7. Collide with Live Moving Shibuya Toei Buses & Taxis!
		if _bus_cooldown <= 0.0:
			for v in _vehicles:
				var vp: Vector3 = v["pos"]
				var vr := float(v["rad"]) + BALL_RADIUS
				if ball_pos.y < float(v["h"]) + BALL_RADIUS:
					var dv := Vector2(ball_pos.x - vp.x, ball_pos.z - vp.z)
					if dv.length() < vr and dv.length() > 0.01:
						_bus_cooldown = 0.45
						var nrm := dv.normalized()
						ball_pos.x = vp.x + nrm.x * (vr + 0.1)
						ball_pos.z = vp.z + nrm.y * (vr + 0.1)
						var h_v := Vector2(ball_vel.x, ball_vel.z).bounce(nrm) * 0.92
						ball_vel.x = h_v.x
						ball_vel.z = h_v.y
						ball_vel.y = maxf(ball_vel.y, 3.2)
						carom_score += 250
						shot_caroms += 1
						audio_mgr.play_sfx("bus_hit", -2.0)
						var lbl := "TOEI BUS HIT! HOOONK! +250" if String(v["kind"]) == "bus" else "TAXI CAROM! +200"
						hud.show_callout(lbl, Color(1.0, 0.86, 0.18), 1.6)
						_crowd_cheer_t = 1.8

		# 8. Check Cup Hole Capture!
		var d_cup := Vector2(ball_pos.x - _active_green_pos.x, ball_pos.z - _active_green_pos.z).length()
		var spd_now := ball_vel.length()
		if d_cup <= 0.42 and ball_pos.y <= _active_green_pos.y + 0.45 and spd_now <= 9.2:
			_on_hole_in_cup()
			return

		# 9. Out-Of-Bounds Safety Reset (far outside city block grid)
		if ball_pos.x < -75.0 or ball_pos.x > 164.0 or ball_pos.z < -142.0 or ball_pos.z > 36.0:
			ball_pos = last_safe_pos
			ball_vel = Vector3.ZERO
			current_shots += 1
			state = GState.AIMING
			_play_golfer_anim("address")
			hud.show_callout("OUT OF BOUNDS! (+1 PENALTY)", Color(1.0, 0.34, 0.28), 2.0)
			_sync_ball_and_golfer()
			return

	# Spin ball visually while rolling/flying
	ball_node.position = ball_pos
	ball_node.rotate_x(ball_vel.z * delta * 3.5)
	ball_node.rotate_z(-ball_vel.x * delta * 3.5)

	# Append trail ribbon point
	if _trail_points.is_empty() or _trail_points[_trail_points.size() - 1].distance_to(ball_pos) > 0.35:
		_trail_points.append(ball_pos)
		if _trail_points.size() > 70:
			_trail_points.remove_at(0)
		_update_trail_mesh()

	# Check if ball came to rest!
	var gy_now := _sample_ground_y(ball_pos.x, ball_pos.z)
	if ball_vel.length() < 0.28 and ball_pos.y <= gy_now + BALL_RADIUS + 0.08:
		_still_t += delta
		if _still_t >= 0.45 or _flight_t > 14.0:
			ball_vel = Vector3.ZERO
			ball_pos.y = gy_now + BALL_RADIUS
			state = GState.AIMING
			# Auto-face the pin & auto-select Putter when on the Green!
			var to_pin := Vector2(_active_green_pos.x - ball_pos.x, _active_green_pos.z - ball_pos.z)
			aim_yaw = atan2(to_pin.x, to_pin.y)
			if _sample_surface_type(ball_pos.x, ball_pos.z) == "GREEN":
				club_idx = 5 # Auto-equip Putter!
				hud.show_callout("NICE ON! (PUTTER EQUIPPED)", Color(0.32, 1.0, 0.56), 1.7)
				_crowd_cheer_t = 2.0
			elif to_pin.length() < 32.0:
				club_idx = 4
			elif to_pin.length() < 60.0:
				club_idx = 3
			_sync_ball_and_golfer()
			_play_golfer_anim("address")
	else:
		_still_t = 0.0


func _register_carom(msg: String, pts: int, sfx: String, col: Color) -> void:
	if _bounce_sfx_cd <= 0.0:
		_bounce_sfx_cd = 0.14
		carom_score += pts
		shot_caroms += 1
		audio_mgr.play_sfx(sfx, -3.0, clampf(0.95 + float(shot_caroms) * 0.08, 0.9, 1.4))
		var combo_txt := msg if shot_caroms <= 1 else ("%s  (x%d COMBO!)" % [msg, shot_caroms])
		hud.show_callout(combo_txt, col, 1.4)
		_crowd_cheer_t = 1.4


func _on_hole_in_cup() -> void:
	ball_pos = Vector3(_active_green_pos.x, _active_green_pos.y - 0.04, _active_green_pos.z)
	ball_vel = Vector3.ZERO
	ball_node.position = ball_pos
	hole_strokes[hole_idx] = current_shots
	_crowd_cheer_t = 4.5
	_play_golfer_anim("celebrate")
	audio_mgr.play_sfx("cup_in", -1.5)

	var h: Dictionary = _holes[hole_idx]
	var par := int(h["par"])
	var diff := current_shots - par
	var grade := "PAR!"
	if current_shots == 1:
		grade = "HOLE IN ONE!!"
	elif diff <= -2:
		grade = "EAGLE!!"
	elif diff == -1:
		grade = "BIRDIE!"
	elif diff == 0:
		grade = "PAR!"
	elif diff == 1:
		grade = "BOGEY"
	else:
		grade = "+%d OVER PAR" % diff

	if hole_idx < _holes.size() - 1:
		state = GState.HOLE_OUT
		hud.show_modal(
			grade,
			"HOLE %02d · %s\nGolpes: %d (Par %d)   ·   Carom Bonus: %d pts\n\nPulsa [ENTER] para el Hoyo %02d" % [
				int(h["num"]), String(h["name"]), current_shots, par, carom_score, hole_idx + 2
			]
		)
	else:
		state = GState.MATCH_OVER
		var tot_s := 0
		var tot_p := 0
		var lines := ""
		for i in range(_holes.size()):
			var hi: Dictionary = _holes[i]
			tot_s += hole_strokes[i]
			tot_p += int(hi["par"])
			lines += "H%02d %-23s : %d (Par %d)\n" % [int(hi["num"]), String(hi["name"]), hole_strokes[i], int(hi["par"])]
		var rel := tot_s - tot_p
		var rel_s := "E" if rel == 0 else (("+%d" % rel) if rel > 0 else ("%d" % rel))
		hud.show_modal(
			"SHIBUYA TOUR COMPLETE!",
			"%s\nTOTAL: %d (%s)   ·   CAROM BONUS: %d pts\n\nPulsa [ENTER] para jugar de nuevo" % [lines, tot_s, rel_s, carom_score]
		)


func _process(delta: float) -> void:
	_ambient_t += delta
	_update_traffic(delta)
	_update_spectators(delta)

	if _flag_node:
		_flag_node.rotation.y = atan2(wind_vec.x, wind_vec.y) + sin(_ambient_t * 6.5) * 0.14

	if _godmode:
		_process_godmode(delta)
		_refresh_hud()
		return

	# Handle Aiming & Spin Input
	if state == GState.AIMING:
		var turn := 0.0
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
			turn += 1.0
		if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
			turn -= 1.0
		var fine := 0.35 if Input.is_key_pressed(KEY_SHIFT) else 1.0
		if absf(turn) > 0.01:
			aim_yaw += turn * 1.15 * fine * delta
			_sync_ball_and_golfer()

		# Interactive Spin Control (I/K = Top/Backspin, J/L = Draw/Fade)
		var sp_dx := (1.0 if Input.is_key_pressed(KEY_L) else 0.0) - (1.0 if Input.is_key_pressed(KEY_J) else 0.0)
		var sp_dy := (1.0 if Input.is_key_pressed(KEY_I) else 0.0) - (1.0 if Input.is_key_pressed(KEY_K) else 0.0)
		if sp_dx != 0.0 or sp_dy != 0.0:
			spin = (spin + Vector2(sp_dx, sp_dy) * 1.6 * delta).limit_length(1.0)

	elif state == GState.POWER_CLIMB:
		var speed_g := 1.18 if not turbo_armed else 1.38
		gauge_power += _gauge_dir * speed_g * delta
		if gauge_power >= 1.12:
			gauge_power = 1.12
			_gauge_dir = -1.0
		elif gauge_power <= 0.05 and _gauge_dir < 0.0:
			gauge_power = 0.05
			_gauge_dir = 1.0
		_scrub_golfer_backswing(clampf(gauge_power / 1.05, 0.0, 1.0))

	elif state == GState.IMPACT_RETURN:
		gauge_impact -= 1.55 * delta
		if gauge_impact <= -0.22:
			# Auto-trigger slightly late if player missed 3rd click
			_pending_acc = -0.22
			_begin_swing_release()

	elif state == GState.SWING_RELEASE:
		_swing_release_t -= delta
		if _swing_release_t <= 0.0:
			_launch_ball()

	elif state == GState.BALL_FLIGHT:
		_step_ball_physics(delta)

	_update_aim_preview()
	_update_camera(delta)
	_refresh_hud()


func _begin_swing_release() -> void:
	state = GState.SWING_RELEASE
	var is_putt := (club_idx == 5)
	_play_golfer_anim("putt" if is_putt else "swing", 1.35)
	_swing_release_t = 0.16 if not is_putt else 0.22


func _update_traffic(delta: float) -> void:
	var pts: Array = []
	for v in _vehicles:
		var prev_pos: Vector3 = v["pos"]
		var spd: float = float(v["spd"])
		# Give the golfer breathing room on the active tee while aiming (never park inside the tee box!)
		if state != GState.BALL_FLIGHT and prev_pos.distance_to(ball_pos) < 11.5:
			spd *= 1.85
		v["s"] = fposmod(float(v["s"]) + spd * delta, _bus_total)
		var samp := _sample_traffic_loop(float(v["s"]))
		var p2: Vector2 = samp["pos"]
		var hdg := float(samp["heading"])
		var n: Node3D = v["node"]
		n.position = Vector3(p2.x, 0.02, p2.y)
		n.rotation.y = PI * 0.5 - hdg
		v["pos"] = n.position
		v["spin"] = float(v["spin"]) + spd * delta * 2.1
		for w in v["wheels"]:
			var wn: Node3D = w
			wn.rotation.x = float(v["spin"])
		pts.append(n.position)
	if hud and hud.minimap:
		hud.minimap.traffic_pts = pts


func _update_spectators(delta: float) -> void:
	var cheering := _crowd_cheer_t > 0.0
	if cheering:
		_crowd_cheer_t = maxf(0.0, _crowd_cheer_t - delta)
	for sp in _spectators:
		var n: Node3D = sp["node"]
		var ph := float(sp["phase"])
		var by := float(sp["base_y"])
		if cheering:
			# Joyful crowd jump & sway!
			var hop := absf(sin(_ambient_t * 9.5 + ph)) * 0.24
			n.position.y = by + hop
			n.rotation.z = sin(_ambient_t * 10.0 + ph) * 0.07
		else:
			# Attentive idle gallery bobbing & watching ball!
			n.position.y = by + sin(_ambient_t * 2.4 + ph) * 0.015
			n.rotation.z = 0.0
			if state == GState.BALL_FLIGHT:
				var tb := Vector2(ball_pos.x - n.position.x, ball_pos.z - n.position.z)
				if tb.length() > 1.0:
					n.rotation.y = lerp_angle(n.rotation.y, atan2(tb.x, tb.y), delta * 4.0)


func _update_camera(delta: float) -> void:
	if _scout_mode:
		_scout_t = minf(1.0, _scout_t + delta * 0.55)
		var mid := ball_pos.lerp(_active_green_pos, 0.55)
		var desired := mid + Vector3(-sin(aim_yaw) * 28.0, 26.0, -cos(aim_yaw) * 28.0)
		cam.global_position = cam.global_position.lerp(desired, clampf(delta * 3.8, 0.0, 1.0))
		cam.look_at(_active_green_pos + Vector3(0.0, 1.2, 0.0), Vector3.UP)
		return

	if state == GState.BALL_FLIGHT:
		var h_v := Vector2(ball_vel.x, ball_vel.z)
		var dir := Vector3(sin(aim_yaw), 0.0, cos(aim_yaw))
		if h_v.length() > 2.2:
			dir = Vector3(h_v.x, 0.0, h_v.y).normalized()
		var desired := ball_pos - dir * 8.5 + Vector3(0.0, 4.4 + clampf(ball_pos.y * 0.35, 0.0, 5.0), 0.0)
		cam.global_position = cam.global_position.lerp(desired, clampf(delta * 5.0, 0.0, 1.0))
		cam.look_at(ball_pos + dir * 4.5 + Vector3(0.0, 0.6, 0.0), Vector3.UP)
	elif state == GState.HOLE_OUT or state == GState.MATCH_OVER:
		var ang := _ambient_t * 0.55
		var desired := _active_green_pos + Vector3(cos(ang) * 7.5, 3.6, sin(ang) * 7.5)
		cam.global_position = cam.global_position.lerp(desired, clampf(delta * 3.0, 0.0, 1.0))
		cam.look_at(_active_green_pos + Vector3(0.0, 1.0, 0.0), Vector3.UP)
	else:
		# Classic PS2 Street Golfer 3rd-person camera framing FULL Golfer (head-to-shoes) + Ball + Gallery + Aim Chevrons + Shibuya!
		var fwd := Vector3(sin(aim_yaw), 0.0, cos(aim_yaw))
		var left_side := Vector3(-fwd.z, 0.0, fwd.x)
		var desired := ball_pos - fwd * 5.2 + left_side * 0.55 + Vector3(0.0, 2.05, 0.0)
		cam.global_position = cam.global_position.lerp(desired, clampf(delta * 7.5, 0.0, 1.0))
		cam.look_at(ball_pos + fwd * 13.0 + Vector3(0.0, 1.30, 0.0), Vector3.UP)


func _refresh_hud() -> void:
	if hud == null:
		return
	var h: Dictionary = _holes[hole_idx]
	var par := int(h["par"])
	var dist_pin_yd := Vector2(ball_pos.x - _active_green_pos.x, ball_pos.z - _active_green_pos.z).length() * 1.0936
	var total_yd := Vector2(_active_tee_pos.x - _active_green_pos.x, _active_tee_pos.z - _active_green_pos.z).length() * 1.0936
	var cl: Dictionary = CLUBS[club_idx]

	hud.lbl_hole.text = "HOLE %02d  ·  PAR %d  ·  %d YD" % [int(h["num"]), par, int(round(total_yd))]

	var rel_tot := 0
	for i in range(hole_idx):
		rel_tot += hole_strokes[i] - int(_holes[i]["par"])
	var rel_str := "E" if rel_tot == 0 else (("+%d" % rel_tot) if rel_tot > 0 else ("%d" % rel_tot))
	hud.lbl_score.text = "1P   TOTAL %s   |   %d SHOT\n%s\nCAROM PTS: %d" % [rel_str, current_shots, String(h["name"]), carom_score]

	var lie := _sample_surface_type(ball_pos.x, ball_pos.z)
	hud.lbl_rest.text = "REST %.1f YD  ·  %s" % [dist_pin_yd, lie]
	hud.lbl_club.text = "[Q/E] %s %s (%dY)" % [String(cl["code"]), String(cl["name"]), int(cl["yards"])]

	if state == GState.BALL_FLIGHT:
		var flown_yd := Vector2(ball_pos.x - shot_start_pos.x, ball_pos.z - shot_start_pos.z).length() * 1.0936
		hud.lbl_dist.text = "DISTANCE  %.1f YARD" % flown_yd
	else:
		hud.lbl_dist.text = ""

	# Swing Gauge
	hud.swing_gauge.phase = 1 if state == GState.POWER_CLIMB else (2 if state == GState.IMPACT_RETURN else (3 if state == GState.SWING_RELEASE else 0))
	hud.swing_gauge.power_val = gauge_power if state != GState.AIMING else 0.0
	hud.swing_gauge.impact_val = gauge_impact
	hud.swing_gauge.turbo_armed = turbo_armed

	if state == GState.AIMING:
		hud.lbl_prompt.text = "[SPACE] INICIAR SWING   |   [A/D] APUNTAR   |   [T] TURBO"
	elif state == GState.POWER_CLIMB:
		hud.lbl_prompt.text = "[SPACE] FIJAR POTENCIA!!"
	elif state == GState.IMPACT_RETURN:
		hud.lbl_prompt.text = "[SPACE] ¡CLAVA EL IMPACTO EN LA ZONA VERDE!"
	elif state == GState.BALL_FLIGHT:
		hud.lbl_prompt.text = "EN VUELO... (CAROMS: %d)" % shot_caroms

	# Wind & Spin Widget
	hud.wind_spin.wind_vec = wind_vec
	hud.wind_spin.cam_yaw = aim_yaw
	hud.wind_spin.spin = spin
	hud.wind_spin.turbo_charges = turbo_charges
	hud.wind_spin.turbo_armed = turbo_armed
	hud.lbl_turbo.text = ("★ TURBO ACTIVADO! ★" if turbo_armed else ("TURBO x%d  [T]" % turbo_charges))
	hud.lbl_wind_txt.text = "SPIN [IJKL]  |  WIND %.1f m/s" % wind_vec.length()

	# Minimap
	hud.minimap.ball_pos = ball_pos
	hud.minimap.aim_yaw = aim_yaw
	hud.minimap.club_range = float(cl["yards"]) * 0.9144


func _unhandled_input(event: InputEvent) -> void:
	if _godmode and event is InputEventMouseMotion and _mouse_captured:
		var mm := event as InputEventMouseMotion
		_god_yaw -= mm.relative.x * 0.004
		_god_pitch = clampf(_god_pitch - mm.relative.y * 0.004, -1.45, 1.45)
		return

	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	var k := (event as InputEventKey).keycode

	# 3-CLICK SWING METER ([Space])
	if k == KEY_SPACE and not _godmode:
		if state == GState.AIMING:
			_scout_mode = false
			state = GState.POWER_CLIMB
			gauge_power = 0.05
			gauge_impact = 0.0
			_gauge_dir = 1.0
			audio_mgr.play_sfx("ui", -6.0, 1.0)
		elif state == GState.POWER_CLIMB:
			_pending_power = gauge_power
			gauge_impact = gauge_power
			state = GState.IMPACT_RETURN
			audio_mgr.play_sfx("ui", -6.0, 1.25)
		elif state == GState.IMPACT_RETURN:
			_pending_acc = gauge_impact
			_begin_swing_release()
		return

	# Advance hole or restart tour ([Enter])
	if k == KEY_ENTER or k == KEY_KP_ENTER:
		if state == GState.HOLE_OUT:
			_load_hole(hole_idx + 1)
			return
		elif state == GState.MATCH_OVER:
			hole_strokes = [0, 0, 0, 0]
			carom_score = 0
			turbo_charges = 3
			_load_hole(0)
			return

	# Club Switch ([Q/E])
	if k == KEY_Q and state == GState.AIMING:
		club_idx = (club_idx - 1 + CLUBS.size()) % CLUBS.size()
		audio_mgr.play_sfx("ui", -7.0, 0.95)
	elif k == KEY_E and state == GState.AIMING:
		club_idx = (club_idx + 1) % CLUBS.size()
		audio_mgr.play_sfx("ui", -7.0, 1.10)
	# Arm TURBO boost ([T])
	elif k == KEY_T and state == GState.AIMING:
		if turbo_charges > 0:
			turbo_armed = not turbo_armed
			audio_mgr.play_sfx("turbo" if turbo_armed else "ui", -5.0, 1.15)
	# Overhead Hole Scout Camera ([Tab])
	elif k == KEY_TAB and state == GState.AIMING:
		_scout_mode = not _scout_mode
		_scout_t = 0.0
	# Mulligan / Retry Hole ([M])
	elif k == KEY_M:
		_load_hole(hole_idx)
	# Direct Hole Select ([1-4])
	elif k == KEY_1:
		_load_hole(0)
	elif k == KEY_2:
		_load_hole(1)
	elif k == KEY_3:
		_load_hole(2)
	elif k == KEY_4:
		_load_hole(3)
	# Time of day ([F1-F3])
	elif k == KEY_F1:
		_apply_lighting(0)
	elif k == KEY_F2:
		_apply_lighting(1)
	elif k == KEY_F3:
		_apply_lighting(2)
	# Godmode Free-Fly ([G])
	elif k == KEY_G:
		_godmode = not _godmode
		if _godmode:
			_god_pos = cam.global_position
			var f := -cam.global_transform.basis.z
			_god_yaw = atan2(-f.x, -f.z)
			_god_pitch = asin(clampf(f.y, -0.98, 0.98))
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			_mouse_captured = true
			hud.show_callout("GODMODE FREE-FLY (WASD+MOUSE)", Color(0.55, 0.92, 1.0), 1.8)
		else:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			_mouse_captured = false
	elif k == KEY_ESCAPE and _mouse_captured:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_mouse_captured = false
	# Audio Mute ([V]) & 3DS Resolution Toggle ([R])
	elif k == KEY_V:
		audio_mgr.muted = not audio_mgr.muted
	elif k == KEY_R:
		_res_mode = (_res_mode + 1) % 3
		if _res_mode == 0:
			get_viewport().scaling_3d_scale = 1.0
		elif _res_mode == 1:
			get_viewport().scaling_3d_scale = 0.65
		else:
			get_viewport().scaling_3d_scale = 0.35


func _process_godmode(delta: float) -> void:
	var b := Basis(Vector3.UP, _god_yaw) * Basis(Vector3.RIGHT, _god_pitch)
	var mv := Vector3.ZERO
	if Input.is_key_pressed(KEY_W): mv -= b.z
	if Input.is_key_pressed(KEY_S): mv += b.z
	if Input.is_key_pressed(KEY_A): mv -= b.x
	if Input.is_key_pressed(KEY_D): mv += b.x
	if Input.is_key_pressed(KEY_E): mv += Vector3.UP
	if Input.is_key_pressed(KEY_Q): mv -= Vector3.UP
	var spd := 38.0 if Input.is_key_pressed(KEY_SHIFT) else 18.0
	if mv.length() > 0.01:
		_god_pos += mv.normalized() * spd * delta
	cam.global_transform = Transform3D(b, _god_pos)


func _apply_lighting(mode: int) -> void:
	_time_mode = mode
	var env := world_env.environment
	var sky_mat := env.sky.sky_material as PanoramaSkyMaterial
	if mode == 0:
		sky_mat.panorama = _sky_day
		sky_mat.energy_multiplier = 1.25
		sun.light_color = Color(1.0, 0.96, 0.90)
		sun.light_energy = 1.38
		env.ambient_light_color = Color(0.58, 0.68, 0.80)
		env.ambient_light_energy = 0.72
		env.fog_light_color = Color(0.76, 0.83, 0.90)
	elif mode == 1:
		sky_mat.panorama = _sky_dusk
		sky_mat.energy_multiplier = 1.05
		sun.light_color = Color(1.0, 0.68, 0.42)
		sun.light_energy = 1.28
		env.ambient_light_color = Color(0.52, 0.44, 0.56)
		env.ambient_light_energy = 0.60
		env.fog_light_color = Color(0.76, 0.56, 0.48)
	else:
		sky_mat.panorama = _sky_night
		sky_mat.energy_multiplier = 0.85
		sun.light_color = Color(0.56, 0.68, 0.95)
		sun.light_energy = 0.48
		env.ambient_light_color = Color(0.26, 0.32, 0.48)
		env.ambient_light_energy = 0.52
		env.fog_light_color = Color(0.14, 0.17, 0.24)
