extends Node3D
class_name BusEngineAudio
## Physically-modeled Inline-6 Diesel City Bus Spatial Audio Component (Nagoya NS-355)
## Syncs seamlessly with real bus speed, acceleration, 3-speed automatic gear shifts,
## engine braking, air brake release (PSHHH!), folding door hiss & Nagoya stop chime.

const STREAM_IDLE_PATH   := "res://assets/audio/bus_nagoya/bus_diesel_idle_loop.wav"
const STREAM_LOAD_PATH   := "res://assets/audio/bus_nagoya/bus_diesel_load_loop.wav"
const STREAM_TRANS_PATH  := "res://assets/audio/bus_nagoya/bus_turbo_trans_loop.wav"
const STREAM_TIRE_PATH   := "res://assets/audio/bus_nagoya/bus_tire_road_loop.wav"
const STREAM_BRAKE_PATH  := "res://assets/audio/bus_nagoya/bus_air_brake_stop.wav"
const STREAM_DOPEN_PATH  := "res://assets/audio/bus_nagoya/bus_door_air_open.wav"
const STREAM_DCLOSE_PATH := "res://assets/audio/bus_nagoya/bus_door_close_depart.wav"

var _p_idle: AudioStreamPlayer3D
var _p_load: AudioStreamPlayer3D
var _p_trans: AudioStreamPlayer3D
var _p_tire: AudioStreamPlayer3D
var _p_pneumatic: AudioStreamPlayer3D
var _p_door: AudioStreamPlayer3D

var _s_brake: AudioStream
var _s_door_open: AudioStream
var _s_door_close: AudioStream

# Powertrain state
var rpm: float = 520.0
var throttle: float = 0.0
var gear: int = 1
var speed_mps: float = 0.0
var _prev_speed: float = 0.0
var _smooth_accel: float = 0.0
var _shift_timer: float = 0.0
var _door_open_delay: float = -1.0

# Tuning
var master_gain_db: float = 0.0
var pitch_variant: float = 1.0
var muted: bool = false
var _in_cabin: bool = false

func _make_loop_wav(path: String) -> AudioStream:
	var res := load(path)
	if res is AudioStreamWAV:
		var wav := (res as AudioStreamWAV).duplicate() as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		# Exact sample count in PCM16 mono = bytes / 2
		var total_samples := wav.data.size() / 2
		if total_samples > 0:
			wav.loop_end = total_samples
		return wav
	return res

func _create_3d_player(pname: String, local_pos: Vector3, stream: AudioStream, unit_sz: float, max_dist: float, doppler: bool = true) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.name = pname
	p.position = local_pos
	p.stream = stream
	p.unit_size = unit_sz
	p.max_distance = max_dist
	p.max_db = 3.0
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	p.attenuation_filter_cutoff_hz = 6200.0
	p.attenuation_filter_db = -14.0
	p.doppler_tracking = AudioStreamPlayer3D.DOPPLER_TRACKING_IDLE_STEP if doppler else AudioStreamPlayer3D.DOPPLER_TRACKING_DISABLED
	add_child(p)
	return p

func setup(gain_db: float = 0.0, pitch_var: float = 1.0) -> void:
	master_gain_db = gain_db
	pitch_variant = pitch_var

	var engine_pos := Vector3(4.1, 0.95, 0.0)   # Rear inline-6 engine bay (+X is rear on NS-355)
	var axle_pos   := Vector3(2.2, 0.45, 0.0)   # Rear axle / radial tires
	var door_pos   := Vector3(-2.6, 1.15, 0.0)  # Front folding door & pneumatic air valves

	_p_idle  = _create_3d_player("BusEngineIdle",  engine_pos, _make_loop_wav(STREAM_IDLE_PATH),  10.5, 78.0)
	_p_load  = _create_3d_player("BusEngineLoad",  engine_pos, _make_loop_wav(STREAM_LOAD_PATH),  11.5, 84.0)
	_p_trans = _create_3d_player("BusTransTurbo",  axle_pos,   _make_loop_wav(STREAM_TRANS_PATH),  9.0, 62.0)
	_p_tire  = _create_3d_player("BusTireRoad",    axle_pos,   _make_loop_wav(STREAM_TIRE_PATH),   9.0, 58.0)

	_s_brake      = load(STREAM_BRAKE_PATH)
	_s_door_open  = load(STREAM_DOPEN_PATH)
	_s_door_close = load(STREAM_DCLOSE_PATH)

	_p_pneumatic = _create_3d_player("BusAirBrakes", door_pos, _s_brake,      10.0, 68.0, false)
	_p_door      = _create_3d_player("BusDoorChime", door_pos, _s_door_open,   9.5, 52.0, false)

	# Start continuous loops cleanly at idle levels
	_p_idle.volume_db = -8.0 + master_gain_db
	_p_load.volume_db = -60.0
	_p_trans.volume_db = -60.0
	_p_tire.volume_db = -60.0

	_p_idle.play()
	_p_load.play()
	_p_trans.play()
	_p_tire.play()

func set_cabin_mode(in_cabin: bool) -> void:
	if _in_cabin == in_cabin:
		return
	_in_cabin = in_cabin
	var cutoff := 2400.0 if in_cabin else 6200.0
	for p in [_p_idle, _p_load, _p_trans, _p_tire]:
		if p != null:
			p.attenuation_filter_cutoff_hz = cutoff

func set_muted(is_muted: bool) -> void:
	muted = is_muted
	if muted:
		for p in [_p_idle, _p_load, _p_trans, _p_tire, _p_pneumatic, _p_door]:
			if p != null:
				p.volume_db = -80.0

func trigger_stop_arrival() -> void:
	if muted or _p_pneumatic == null:
		return
	_p_pneumatic.stream = _s_brake
	_p_pneumatic.pitch_scale = randf_range(0.97, 1.04) * pitch_variant
	_p_pneumatic.volume_db = -3.0 + master_gain_db
	_p_pneumatic.play()
	# Open pneumatic doors & play soft Nagoya stop chime ~0.48s after halt
	_door_open_delay = 0.48

func trigger_departure_sequence() -> void:
	if muted or _p_door == null:
		return
	_p_door.stream = _s_door_close
	_p_door.pitch_scale = pitch_variant
	_p_door.volume_db = -4.5 + master_gain_db
	_p_door.play()

func update_powertrain(delta: float, inst_speed_mps: float, is_turning: bool = false, is_waiting: bool = false) -> void:
	if _p_idle == null or delta <= 0.0001:
		return

	# Delayed pneumatic door-open trigger after full stop
	if _door_open_delay > 0.0:
		_door_open_delay -= delta
		if _door_open_delay <= 0.0:
			_door_open_delay = -1.0
			if not muted and _p_door != null:
				_p_door.stream = _s_door_open
				_p_door.pitch_scale = pitch_variant
				_p_door.volume_db = -4.0 + master_gain_db
				_p_door.play()

	speed_mps = maxf(0.0, inst_speed_mps)
	var raw_accel := (speed_mps - _prev_speed) / delta
	_prev_speed = speed_mps
	_smooth_accel = lerpf(_smooth_accel, clampf(raw_accel, -4.5, 4.0), minf(1.0, delta * 5.5))

	if _shift_timer > 0.0:
		_shift_timer -= delta

	# 3-speed Japanese city bus automatic transmission with realistic hysteresis
	if is_waiting or speed_mps < 0.15:
		gear = 1
	else:
		if gear == 1 and speed_mps > 3.1:
			gear = 2
			_shift_timer = 0.28
		elif gear == 2 and speed_mps > 5.8:
			gear = 3
			_shift_timer = 0.28
		elif gear == 3 and speed_mps < 4.5:
			gear = 2
		elif gear == 2 and speed_mps < 2.0:
			gear = 1

	var ratio := 215.0 if gear == 1 else (128.0 if gear == 2 else 84.0)
	var base_rpm := 520.0 + speed_mps * ratio
	# Torque converter slip when pulling away from a stop
	var tc_slip := 155.0 * maxf(0.0, _smooth_accel) * (1.0 - minf(1.0, speed_mps / 4.2))
	var turn_drag := 45.0 if (is_turning and speed_mps > 1.0) else 0.0
	var tgt_rpm := clampf(base_rpm + tc_slip + turn_drag, 515.0, 1380.0)
	if is_waiting:
		tgt_rpm = 520.0

	var tgt_thr := 0.0
	if not is_waiting and speed_mps > 0.05:
		if _smooth_accel < -0.45:
			tgt_thr = 0.09  # Engine braking deceleration
		else:
			tgt_thr = clampf(0.20 + 0.56 * maxf(0.0, _smooth_accel) + 0.032 * speed_mps, 0.0, 1.0)
		if _shift_timer > 0.0:
			tgt_thr *= 0.22  # Brief torque dip during gear upshift

	var rpm_rate := 4.4 if tgt_rpm > rpm else 5.8
	rpm = lerpf(rpm, tgt_rpm, minf(1.0, delta * rpm_rate))
	throttle = lerpf(throttle, tgt_thr, minf(1.0, delta * 6.5))

	if muted:
		return

	var cabin_trim := -3.5 if _in_cabin else 0.0
	var base_db := master_gain_db + cabin_trim

	# Deep restrained heavy-diesel pitch scaling (never shrill or high-pitched!)
	_p_idle.pitch_scale  = clampf((rpm / 520.0) * pitch_variant, 0.88, 1.55)
	_p_load.pitch_scale  = clampf((rpm / 960.0) * pitch_variant, 0.68, 1.38)
	_p_trans.pitch_scale = clampf((0.55 + speed_mps * 0.085) * pitch_variant, 0.52, 1.32)
	_p_tire.pitch_scale  = clampf(0.65 + speed_mps * 0.055, 0.65, 1.22)

	# Smooth crossfade from deep 520 RPM heavy idle -> throaty low-revving diesel load bark
	var load_blend := clampf((rpm - 575.0) / 420.0, 0.0, 1.0) * (0.45 + 0.55 * throttle)
	var idle_lin := (1.0 - 0.68 * load_blend) * 0.72
	var load_lin := load_blend * (0.76 + 0.30 * throttle)
	var trans_lin := clampf(speed_mps / 7.8, 0.0, 1.0) * (0.09 + 0.08 * throttle)
	var tire_lin := pow(clampf(speed_mps / 8.2, 0.0, 1.0), 1.35) * 0.34

	_p_idle.volume_db  = linear_to_db(maxf(0.001, idle_lin)) + base_db
	_p_load.volume_db  = linear_to_db(maxf(0.0005, load_lin)) + base_db
	_p_trans.volume_db = linear_to_db(maxf(0.0005, trans_lin)) + base_db
	_p_tire.volume_db  = linear_to_db(maxf(0.0005, tire_lin)) + base_db

func get_telemetry_string() -> String:
	var kmh := speed_mps * 3.6
	return "G%d %d RPM · %0.0f km/h" % [gear, int(round(rpm)), kmh]
