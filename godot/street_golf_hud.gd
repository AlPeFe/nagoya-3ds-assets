extends CanvasLayer
## PS2 Street Golfer Authentic HUD (Polygon Magic 2002 x Shibuya 2005)
## - Top-Left: Hole badge + Live 2D Shibuya Course Minimap (40 city blocks, avenues, obstacles, traffic, ball, aim & pin!)
## - Top-Right: 1P Score (relative to Par), Shot count, Carom Bonus Points & Hole Name
## - Bottom-Left: Surface Lie, REST Yardage, Live Flight DISTANCE & Club Bag selector
## - Bottom-Center: 3-Click Power & Impact Sweet-Spot Gauge (with TURBO Overdrive zone!)
## - Bottom-Right: Interactive Spin Impact Ball, Rotating Wind Compass (m/s) & TURBO Charge badge
## - Center: Juicy PS2 Arcade Callouts (WALL CAROM!, BUMPER!, TURBO!, BIRDIE!) + End-of-Hole / Final Scorecard

class MiniMapCanvas extends Control:
	var buildings: Array = []          # Array of [x0, z0, x1, z1] in Godot coords
	var obstacles: Array = []          # Array of {"kind": String, "pos": Vector3, "rot_y": float, "size": Vector2}
	var ball_pos := Vector3.ZERO
	var tee_pos := Vector3.ZERO
	var pin_pos := Vector3.ZERO
	var aim_yaw := 0.0
	var club_range := 80.0
	var traffic_pts: Array = []        # Array of Vector3
	var pulse_t := 0.0

	func _process(delta: float) -> void:
		pulse_t += delta
		queue_redraw()

	func _world_to_map(wx: float, wz: float) -> Vector2:
		# Map covers Shibuya playable grid: X in [-62, +148], Z in [-126, +26]
		var u := (wx + 62.0) / 210.0
		var v := (wz + 126.0) / 152.0
		return Vector2(clampf(u, 0.02, 0.98) * size.x, clampf(v, 0.02, 0.98) * size.y)

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(r, Color(0.03, 0.09, 0.06, 0.88), true)

		# Subtle PS2 emerald radar grid
		for gx in range(1, 6):
			var x := size.x * float(gx) / 6.0
			draw_line(Vector2(x, 0), Vector2(x, size.y), Color(0.12, 0.34, 0.20, 0.32), 1.0)
		for gy in range(1, 5):
			var y := size.y * float(gy) / 5.0
			draw_line(Vector2(0, y), Vector2(size.x, y), Color(0.12, 0.34, 0.20, 0.32), 1.0)

		# Draw 4 main Shibuya avenues (asphalt corridors!)
		var ave_col := Color(0.16, 0.26, 0.22, 0.92)
		# North ave Z=-86, South ave Z=0, West ave X=0, East ave X=106
		var p_n0 := _world_to_map(-60.0, -93.0)
		var p_n1 := _world_to_map(146.0, -79.0)
		draw_rect(Rect2(p_n0, p_n1 - p_n0), ave_col, true)
		var p_s0 := _world_to_map(-60.0, -7.0)
		var p_s1 := _world_to_map(146.0, 7.0)
		draw_rect(Rect2(p_s0, p_s1 - p_s0), ave_col, true)
		var p_w0 := _world_to_map(-7.0, -124.0)
		var p_w1 := _world_to_map(7.0, 24.0)
		draw_rect(Rect2(p_w0, p_w1 - p_w0), ave_col, true)
		var p_e0 := _world_to_map(99.0, -124.0)
		var p_e1 := _world_to_map(113.0, 24.0)
		draw_rect(Rect2(p_e0, p_e1 - p_e0), ave_col, true)
		# Hachiko Plaza cutout
		var ph0 := _world_to_map(11.0, -75.0)
		var ph1 := _world_to_map(36.0, -54.0)
		draw_rect(Rect2(ph0, ph1 - ph0), Color(0.18, 0.34, 0.24, 0.85), true)
		# JR Yamanote Viaduct line at X=42.5
		var j0 := _world_to_map(42.5, -122.0)
		var j1 := _world_to_map(42.5, 22.0)
		draw_line(j0, j1, Color(0.55, 0.78, 0.32, 0.55), 3.0)

		# Draw all 40 city building parcels
		for b in buildings:
			var b0 := _world_to_map(float(b[0]), float(b[1]))
			var b1 := _world_to_map(float(b[2]), float(b[3]))
			var br := Rect2(b0, b1 - b0).abs()
			draw_rect(br, Color(0.08, 0.16, 0.13, 0.94), true)
			draw_rect(br, Color(0.22, 0.48, 0.34, 0.45), false, 1.0)

		# Draw course obstacles (bumpers, turbo, ramps, bunkers, carom boards)
		for ob in obstacles:
			var k: String = String(ob["kind"])
			var op: Vector3 = ob["pos"]
			var mp := _world_to_map(op.x, op.z)
			if k == "bumper":
				draw_circle(mp, 3.0, Color(1.0, 0.45, 0.12))
			elif k == "turbo":
				draw_circle(mp, 3.5, Color(0.25, 0.98, 0.72))
			elif k == "ramp":
				draw_rect(Rect2(mp - Vector2(3, 3), Vector2(6, 6)), Color(0.98, 0.82, 0.18), true)
			elif k == "sand":
				draw_rect(Rect2(mp - Vector2(3.5, 2.5), Vector2(7, 5)), Color(0.84, 0.72, 0.45), true)
			elif k == "board":
				var ry := float(ob["rot_y"])
				var d := Vector2(cos(ry), -sin(ry)) * 5.0
				draw_line(mp - d, mp + d, Color(0.32, 0.74, 1.0), 2.5)

		# Moving traffic dots
		for tp in traffic_pts:
			var v3: Vector3 = tp
			draw_circle(_world_to_map(v3.x, v3.z), 2.2, Color(0.96, 0.78, 0.25, 0.82))

		# Aim guide line from ball
		var bp := _world_to_map(ball_pos.x, ball_pos.z)
		var pp := _world_to_map(pin_pos.x, pin_pos.z)
		var aim_end_w := Vector2(ball_pos.x + sin(aim_yaw) * minf(club_range, 95.0), ball_pos.z + cos(aim_yaw) * minf(club_range, 95.0))
		var ae := _world_to_map(aim_end_w.x, aim_end_w.y)
		draw_line(bp, ae, Color(1.0, 0.35, 0.62, 0.85), 2.0)

		# Pulsing Emerald Green Pad & Pin Flag
		var pulse := 0.5 + 0.5 * sin(pulse_t * 5.0)
		draw_circle(pp, 5.5 + pulse * 2.5, Color(0.22, 0.96, 0.46, 0.42))
		draw_circle(pp, 4.2, Color(0.24, 0.96, 0.44, 0.95))
		draw_line(pp, pp + Vector2(0, -10), Color.WHITE, 1.6)
		draw_colored_polygon(PackedVector2Array([pp + Vector2(0, -10), pp + Vector2(7, -7), pp + Vector2(0, -4)]), Color(0.96, 0.22, 0.18))

		# Ball / 1P Marker
		draw_circle(bp, 4.5, Color(1.0, 0.95, 0.28))
		draw_circle(bp, 2.5, Color.WHITE)

		# Metallic emerald frame border
		draw_rect(r.grow(-1.0), Color(0.24, 0.86, 0.44, 0.92), false, 2.0)


class WindSpinWidget extends Control:
	var wind_vec := Vector2(1.2, 0.5)   # World XZ m/s
	var cam_yaw := 0.0
	var spin := Vector2.ZERO            # x: side (-1..1), y: back(-1)/top(+1)
	var turbo_charges := 3
	var turbo_armed := false

	func _process(_delta: float) -> void:
		queue_redraw()

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(r, Color(0.04, 0.11, 0.07, 0.88), true)
		draw_rect(r.grow(-1.0), Color(0.24, 0.86, 0.44, 0.92), false, 2.0)

		# Left half: Interactive Spin Impact Ball (PS2 Street Golfer style!)
		var bc := Vector2(size.x * 0.28, size.y * 0.46)
		var br := 30.0
		draw_circle(bc, br + 2.0, Color(0.14, 0.34, 0.22))
		draw_circle(bc, br, Color(0.92, 0.94, 0.92))
		# Dimple shading rings
		draw_arc(bc, br * 0.72, 0, TAU, 24, Color(0.76, 0.80, 0.78, 0.65), 1.2)
		draw_line(bc + Vector2(-br + 4, 0), bc + Vector2(br - 4, 0), Color(0.45, 0.52, 0.48, 0.55), 1.0)
		draw_line(bc + Vector2(0, -br + 4), bc + Vector2(0, br - 4), Color(0.45, 0.52, 0.48, 0.55), 1.0)
		# Movable glowing orange impact dot
		var dot := bc + Vector2(spin.x * (br * 0.62), -spin.y * (br * 0.62))
		draw_circle(dot, 6.5, Color(1.0, 0.36, 0.08))
		draw_circle(dot, 3.0, Color(1.0, 0.88, 0.35))

		# Right half: Rotating Wind Compass relative to player aim/camera!
		var wc := Vector2(size.x * 0.74, size.y * 0.46)
		var wr := 28.0
		draw_circle(wc, wr, Color(0.06, 0.18, 0.12))
		draw_arc(wc, wr, 0, TAU, 24, Color(0.26, 0.88, 0.48, 0.85), 1.8)
		var wspd := wind_vec.length()
		var w_ang := atan2(wind_vec.x, wind_vec.y) - cam_yaw
		var dir := Vector2(sin(w_ang), -cos(w_ang))
		var perp := Vector2(-dir.y, dir.x)
		var col_w := Color(0.25, 0.92, 0.96) if wspd < 2.2 else (Color(0.98, 0.82, 0.18) if wspd < 4.2 else Color(1.0, 0.34, 0.24))
		var tip := wc + dir * (wr * 0.82)
		var tail := wc - dir * (wr * 0.62)
		draw_line(tail, tip, col_w, 3.5)
		draw_colored_polygon(PackedVector2Array([tip, tip - dir * 10.0 + perp * 6.5, tip - dir * 10.0 - perp * 6.5]), col_w)


class SwingGaugeWidget extends Control:
	var active := false
	var phase := 0             # 0=idle, 1=power climbing, 2=impact returning, 3=locked
	var power_val := 0.0       # 0..1.12 (1.0..1.12 is TURBO overdrive!)
	var impact_val := 0.0      # -0.25..+1.0 (0.0 = PERFECT sweet spot!)
	var turbo_armed := false

	func _process(_delta: float) -> void:
		queue_redraw()

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(r, Color(0.03, 0.08, 0.06, 0.90), true)
		draw_rect(r.grow(-1.0), Color(0.28, 0.90, 0.48, 0.95) if not turbo_armed else Color(1.0, 0.78, 0.16, 0.98), false, 2.2)

		var pad_x := 14.0
		var pad_y := 10.0
		var bw := size.x - pad_x * 2.0
		var bh := size.y - pad_y * 2.0
		var bar := Rect2(Vector2(pad_x, pad_y), Vector2(bw, bh))
		draw_rect(bar, Color(0.08, 0.13, 0.11), true)

		# Map gauge X: [-0.22 .. 1.12] -> total span 1.34
		# x(v) = pad_x + ((v + 0.22) / 1.34) * bw
		var x_zero := pad_x + (0.22 / 1.34) * bw
		var x_100  := pad_x + (1.22 / 1.34) * bw

		# Sweet-spot Impact Zone around 0.0 (emerald perfect + yellow ok!)
		var x_ok_l := pad_x + (0.12 / 1.34) * bw
		var x_ok_r := pad_x + (0.32 / 1.34) * bw
		var x_pf_l := pad_x + (0.18 / 1.34) * bw
		var x_pf_r := pad_x + (0.26 / 1.34) * bw
		draw_rect(Rect2(Vector2(x_ok_l, pad_y), Vector2(x_ok_r - x_ok_l, bh)), Color(0.92, 0.74, 0.16, 0.42), true)
		draw_rect(Rect2(Vector2(x_pf_l, pad_y), Vector2(x_pf_r - x_pf_l, bh)), Color(0.20, 0.96, 0.48, 0.78), true)

		# TURBO Overdrive zone (>1.00)
		draw_rect(Rect2(Vector2(x_100, pad_y), Vector2(pad_x + bw - x_100, bh)), Color(0.96, 0.24, 0.18, 0.42), true)

		# Power fill bar from x_zero -> power_val
		if power_val > 0.005:
			var px := pad_x + ((power_val + 0.22) / 1.34) * bw
			var pcol := Color(0.24, 0.88, 0.46, 0.88) if power_val <= 1.0 else Color(1.0, 0.42, 0.12, 0.92)
			draw_rect(Rect2(Vector2(x_zero, pad_y + 3.0), Vector2(maxf(2.0, px - x_zero), bh - 6.0)), pcol, true)

		# Tick marks at 25%, 50%, 75%, 100%
		for frac_v in [0.25, 0.50, 0.75, 1.0]:
			var frac: float = float(frac_v)
			var tx: float = pad_x + ((frac + 0.22) / 1.34) * bw
			draw_line(Vector2(tx, pad_y), Vector2(tx, pad_y + bh), Color(1, 1, 1, 0.35), 1.4)
		# Center 0% Impact Line
		draw_line(Vector2(x_zero, pad_y - 3.0), Vector2(x_zero, pad_y + bh + 3.0), Color.WHITE, 2.5)

		# Moving cursor needle
		var cur_v := power_val if phase == 1 else (impact_val if phase >= 2 else 0.0)
		var cx := pad_x + ((clampf(cur_v, -0.22, 1.12) + 0.22) / 1.34) * bw
		draw_rect(Rect2(Vector2(cx - 3.0, pad_y - 4.0), Vector2(6.0, bh + 8.0)), Color(1.0, 0.96, 0.24), true)


var minimap: MiniMapCanvas = null
var wind_spin: WindSpinWidget = null
var swing_gauge: SwingGaugeWidget = null

var lbl_hole: Label = null
var lbl_score: Label = null
var lbl_rest: Label = null
var lbl_dist: Label = null
var lbl_club: Label = null
var lbl_wind_txt: Label = null
var lbl_turbo: Label = null
var lbl_prompt: Label = null
var lbl_callout: Label = null
var lbl_controls: Label = null

var modal_panel: PanelContainer = null
var modal_title: Label = null
var modal_body: Label = null

var _callout_t := 0.0

func _make_ps2_style(border_col := Color(0.24, 0.86, 0.44, 0.92), bg_col := Color(0.03, 0.09, 0.06, 0.86)) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg_col
	sb.border_color = border_col
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(5)
	sb.content_margin_left = 10
	sb.content_margin_right = 10
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6
	return sb

func _ready() -> void:
	# 1. TOP-LEFT: HOLE HEADER + 2D COURSE MINIMAP
	var tl_box := VBoxContainer.new()
	tl_box.position = Vector2(14, 12)
	tl_box.add_theme_constant_override("separation", 6)
	add_child(tl_box)

	var p_hole := PanelContainer.new()
	p_hole.add_theme_stylebox_override("panel", _make_ps2_style())
	tl_box.add_child(p_hole)
	lbl_hole = Label.new()
	lbl_hole.text = "HOLE 01  ·  PAR 4  ·  115 YD"
	lbl_hole.add_theme_font_size_override("font_size", 17)
	lbl_hole.add_theme_color_override("font_color", Color(0.95, 1.0, 0.90))
	p_hole.add_child(lbl_hole)

	minimap = MiniMapCanvas.new()
	minimap.custom_minimum_size = Vector2(218, 168)
	tl_box.add_child(minimap)

	# 2. TOP-RIGHT: 1P SCOREBOARD & CAROM BONUS
	var tr_panel := PanelContainer.new()
	tr_panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	tr_panel.offset_left = -310
	tr_panel.offset_top = 12
	tr_panel.offset_right = -14
	tr_panel.offset_bottom = 86
	tr_panel.add_theme_stylebox_override("panel", _make_ps2_style())
	add_child(tr_panel)
	lbl_score = Label.new()
	lbl_score.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	lbl_score.add_theme_font_size_override("font_size", 16)
	lbl_score.add_theme_color_override("font_color", Color(0.96, 0.98, 0.88))
	lbl_score.text = "1P   TOTAL E   |   0 SHOT\nSHIBUYA SCRAMBLE CAROM\nCAROM PTS: 0"
	tr_panel.add_child(lbl_score)

	# 3. BOTTOM-LEFT: REST YARDAGE, LIE & CLUB SELECTOR
	var bl_panel := PanelContainer.new()
	bl_panel.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	bl_panel.offset_left = 14
	bl_panel.offset_top = -126
	bl_panel.offset_right = 278
	bl_panel.offset_bottom = -38
	bl_panel.add_theme_stylebox_override("panel", _make_ps2_style())
	add_child(bl_panel)
	var bl_v := VBoxContainer.new()
	bl_panel.add_child(bl_v)
	lbl_rest = Label.new()
	lbl_rest.add_theme_font_size_override("font_size", 16)
	lbl_rest.add_theme_color_override("font_color", Color(0.55, 1.0, 0.65))
	lbl_rest.text = "REST 115.0 YD  ·  ASPHALT"
	bl_v.add_child(lbl_rest)
	lbl_club = Label.new()
	lbl_club.add_theme_font_size_override("font_size", 18)
	lbl_club.add_theme_color_override("font_color", Color(1.0, 0.94, 0.45))
	lbl_club.text = "[Q/E] 1W DRIVER  (175 YD)"
	bl_v.add_child(lbl_club)

	# 4. BOTTOM-CENTER: 3-CLICK SWING GAUGE + LIVE DISTANCE READOUT
	var bc_box := VBoxContainer.new()
	bc_box.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	bc_box.offset_left = -225
	bc_box.offset_right = 225
	bc_box.offset_top = -122
	bc_box.offset_bottom = -38
	bc_box.add_theme_constant_override("separation", 4)
	add_child(bc_box)

	lbl_dist = Label.new()
	lbl_dist.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_dist.add_theme_font_size_override("font_size", 19)
	lbl_dist.add_theme_color_override("font_color", Color(1.0, 0.96, 0.85))
	lbl_dist.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.95))
	lbl_dist.add_theme_constant_override("outline_size", 4)
	lbl_dist.text = ""
	bc_box.add_child(lbl_dist)

	swing_gauge = SwingGaugeWidget.new()
	swing_gauge.custom_minimum_size = Vector2(450, 36)
	bc_box.add_child(swing_gauge)

	lbl_prompt = Label.new()
	lbl_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_prompt.add_theme_font_size_override("font_size", 13)
	lbl_prompt.add_theme_color_override("font_color", Color(0.86, 0.96, 0.88))
	lbl_prompt.text = "[SPACE] INICIAR SWING   |   [A/D] APUNTAR   |   [T] TURBO"
	bc_box.add_child(lbl_prompt)

	# 5. BOTTOM-RIGHT: SPIN BALL + WIND COMPASS + TURBO BADGE
	var br_box := VBoxContainer.new()
	br_box.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	br_box.offset_left = -212
	br_box.offset_right = -14
	br_box.offset_top = -168
	br_box.offset_bottom = -38
	br_box.add_theme_constant_override("separation", 4)
	add_child(br_box)

	lbl_turbo = Label.new()
	lbl_turbo.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	lbl_turbo.add_theme_font_size_override("font_size", 14)
	lbl_turbo.add_theme_color_override("font_color", Color(1.0, 0.86, 0.22))
	lbl_turbo.text = "TURBO x3  [T]"
	br_box.add_child(lbl_turbo)

	wind_spin = WindSpinWidget.new()
	wind_spin.custom_minimum_size = Vector2(198, 86)
	br_box.add_child(wind_spin)

	lbl_wind_txt = Label.new()
	lbl_wind_txt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_wind_txt.add_theme_font_size_override("font_size", 13)
	lbl_wind_txt.add_theme_color_override("font_color", Color(0.76, 0.98, 0.92))
	lbl_wind_txt.text = "SPIN [IJKL]   |   WIND 1.8 m/s"
	br_box.add_child(lbl_wind_txt)

	# 6. BOTTOM CONTROLS STRIP
	lbl_controls = Label.new()
	lbl_controls.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	lbl_controls.offset_top = -26
	lbl_controls.offset_bottom = -4
	lbl_controls.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_controls.add_theme_font_size_override("font_size", 12)
	lbl_controls.add_theme_color_override("font_color", Color(0.84, 0.90, 0.86, 0.92))
	lbl_controls.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	lbl_controls.add_theme_constant_override("outline_size", 3)
	lbl_controls.text = "[A/D] Apuntar · [Q/E] Palo · [Space] 3-Click Swing · [I/J/K/L] Spin · [T] Turbo · [Tab] Vista Hoyo · [G] Godmode · [F1-F3] Luz · [R] 3DS · [M] Mulligan"
	add_child(lbl_controls)

	# 7. CENTER ARCADE CALLOUT POPUP
	lbl_callout = Label.new()
	lbl_callout.set_anchors_preset(Control.PRESET_CENTER_TOP)
	lbl_callout.offset_left = -320
	lbl_callout.offset_right = 320
	lbl_callout.offset_top = 86
	lbl_callout.offset_bottom = 152
	lbl_callout.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_callout.add_theme_font_size_override("font_size", 34)
	lbl_callout.add_theme_color_override("font_color", Color(1.0, 0.92, 0.24))
	lbl_callout.add_theme_color_override("font_outline_color", Color(0.05, 0.08, 0.06, 0.96))
	lbl_callout.add_theme_constant_override("outline_size", 7)
	lbl_callout.text = ""
	add_child(lbl_callout)

	# 8. END-OF-HOLE / FINAL SCORECARD MODAL
	modal_panel = PanelContainer.new()
	modal_panel.set_anchors_preset(Control.PRESET_CENTER)
	modal_panel.offset_left = -250
	modal_panel.offset_right = 250
	modal_panel.offset_top = -140
	modal_panel.offset_bottom = 140
	modal_panel.add_theme_stylebox_override("panel", _make_ps2_style(Color(1.0, 0.84, 0.22), Color(0.04, 0.10, 0.07, 0.94)))
	modal_panel.visible = false
	add_child(modal_panel)

	var mv := VBoxContainer.new()
	mv.add_theme_constant_override("separation", 12)
	modal_panel.add_child(mv)
	modal_title = Label.new()
	modal_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	modal_title.add_theme_font_size_override("font_size", 32)
	modal_title.add_theme_color_override("font_color", Color(1.0, 0.90, 0.26))
	mv.add_child(modal_title)
	modal_body = Label.new()
	modal_body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	modal_body.add_theme_font_size_override("font_size", 17)
	modal_body.add_theme_color_override("font_color", Color(0.94, 0.98, 0.92))
	mv.add_child(modal_body)

func _process(delta: float) -> void:
	if _callout_t > 0.0:
		_callout_t -= delta
		lbl_callout.modulate.a = clampf(_callout_t * 2.0, 0.0, 1.0)
		if _callout_t <= 0.0:
			lbl_callout.text = ""

func show_callout(text: String, col: Color = Color(1.0, 0.92, 0.24), dur: float = 1.9) -> void:
	lbl_callout.text = text
	lbl_callout.add_theme_color_override("font_color", col)
	lbl_callout.modulate.a = 1.0
	_callout_t = dur

func show_modal(title: String, body: String) -> void:
	modal_title.text = title
	modal_body.text = body
	modal_panel.visible = true

func hide_modal() -> void:
	modal_panel.visible = false
