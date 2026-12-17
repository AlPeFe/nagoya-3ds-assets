extends Node
## Procedural PS2 Street Golfer Audio Synthesizer (Pure GDScript AudioStreamWAV — Zero External Dependencies!)
## Generates crisp arcade golf impacts, asphalt/wall caroms, pinball bumpers, turbo pads, bus horns, cup rattle & fanfares!

const SR := 22050

var _streams: Dictionary = {}
var _pool: Array[AudioStreamPlayer] = []
var _pool_idx := 0
var muted := false

func _ready() -> void:
	for i in range(10):
		var p := AudioStreamPlayer.new()
		p.bus = "Master"
		add_child(p)
		_pool.append(p)
	_build_all_sfx()

func _make_wav(samples: PackedFloat32Array) -> AudioStreamWAV:
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = SR
	wav.stereo = false
	var bytes := PackedByteArray()
	bytes.resize(samples.size() * 2)
	for i in range(samples.size()):
		var v := int(clampf(samples[i], -1.0, 1.0) * 32767.0)
		bytes[i * 2] = v & 0xFF
		bytes[i * 2 + 1] = (v >> 8) & 0xFF
	wav.data = bytes
	return wav

func _build_all_sfx() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 2005

	# 1. Driver metallic PING + crisp air whoosh
	var s := PackedFloat32Array()
	var n := int(SR * 0.36)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		var env := exp(-t * 14.0)
		var ping := (sin(TAU * 1680.0 * t) * 0.55 + sin(TAU * 2840.0 * t) * 0.35 + sin(TAU * 620.0 * t) * 0.45) * exp(-t * 18.0)
		var crack := rng.randf_range(-1.0, 1.0) * exp(-t * 90.0) * 0.85
		var whoosh := rng.randf_range(-1.0, 1.0) * exp(-pow((t - 0.04) / 0.045, 2.0)) * 0.25
		s[i] = clampf((ping * 0.65 + crack + whoosh) * (0.4 + 0.6 * env), -0.95, 0.95)
	_streams["driver"] = _make_wav(s)

	# 2. Iron THWACK
	s = PackedFloat32Array()
	n = int(SR * 0.24)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		var body := (sin(TAU * 920.0 * t) * 0.5 + sin(TAU * 410.0 * t) * 0.45) * exp(-t * 28.0)
		var snap := rng.randf_range(-1.0, 1.0) * exp(-t * 75.0) * 0.75
		s[i] = clampf(body + snap, -0.95, 0.95)
	_streams["iron"] = _make_wav(s)

	# 3. Putter soft TOK
	s = PackedFloat32Array()
	n = int(SR * 0.14)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		s[i] = clampf((sin(TAU * 520.0 * t) * 0.65 + sin(TAU * 1120.0 * t) * 0.25) * exp(-t * 42.0), -0.9, 0.9)
	_streams["putt"] = _make_wav(s)

	# 4. Asphalt / Concrete Bounce TACK
	s = PackedFloat32Array()
	n = int(SR * 0.11)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		var clack := (sin(TAU * 1450.0 * t) * 0.55 + sin(TAU * 2380.0 * t) * 0.30) * exp(-t * 58.0)
		var grit := rng.randf_range(-1.0, 1.0) * exp(-t * 95.0) * 0.45
		s[i] = clampf(clack + grit, -0.9, 0.9)
	_streams["asphalt"] = _make_wav(s)

	# 5. Building / Sponsor Wall Carom BANG + Arcade Combo Chime
	s = PackedFloat32Array()
	n = int(SR * 0.34)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		var thump := sin(TAU * (240.0 - 110.0 * t) * t) * exp(-t * 22.0) * 0.75
		var chime := (sin(TAU * 1046.5 * t) * 0.40 + sin(TAU * 1568.0 * t) * 0.32) * exp(-maxf(0.0, t - 0.02) * 11.0)
		var hit := rng.randf_range(-1.0, 1.0) * exp(-t * 80.0) * 0.55
		s[i] = clampf(thump + chime * 0.55 + hit, -0.95, 0.95)
	_streams["carom"] = _make_wav(s)

	# 6. Mini-Golf Bumper BOING!
	s = PackedFloat32Array()
	n = int(SR * 0.30)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		var freq := 340.0 + 520.0 * (1.0 - exp(-t * 16.0)) + sin(TAU * 28.0 * t) * 35.0
		s[i] = clampf((sin(TAU * freq * t) * 0.68 + sin(TAU * freq * 1.5 * t) * 0.25) * exp(-t * 9.5), -0.95, 0.95)
	_streams["bumper"] = _make_wav(s)

	# 7. TURBO Boost Pad ZING!
	s = PackedFloat32Array()
	n = int(SR * 0.42)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		var f1 := 440.0 + 1320.0 * t
		var f2 := 660.0 + 1980.0 * t
		var env := exp(-t * 6.5) * minf(1.0, t * 45.0)
		s[i] = clampf((sin(TAU * f1 * t) * 0.45 + sin(TAU * f2 * t) * 0.35 + rng.randf_range(-0.15, 0.15)) * env, -0.95, 0.95)
	_streams["turbo"] = _make_wav(s)

	# 8. Bus / Traffic Hit CLANK + Dual-Tone Tokyo Bus Horn!
	s = PackedFloat32Array()
	n = int(SR * 0.55)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		var clank := (sin(TAU * 780.0 * t) + sin(TAU * 1210.0 * t)) * 0.35 * exp(-t * 32.0)
		var horn_env := 0.0
		if t > 0.05 and t < 0.48:
			horn_env = minf(1.0, (t - 0.05) * 35.0) * minf(1.0, (0.48 - t) * 20.0)
		var horn := (sin(TAU * 392.0 * t) * 0.45 + sin(TAU * 493.88 * t) * 0.45 + sin(TAU * 784.0 * t) * 0.18) * horn_env * 0.55
		s[i] = clampf(clank + horn, -0.95, 0.95)
	_streams["bus_hit"] = _make_wav(s)

	# 9. Turf Land THUP & Sand Gravel FSHH
	s = PackedFloat32Array()
	n = int(SR * 0.14)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		s[i] = clampf((sin(TAU * 185.0 * t) * 0.65 + rng.randf_range(-0.3, 0.3)) * exp(-t * 36.0), -0.85, 0.85)
	_streams["turf"] = _make_wav(s)

	s = PackedFloat32Array()
	n = int(SR * 0.24)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		s[i] = clampf((rng.randf_range(-0.85, 0.85) + sin(TAU * 140.0 * t) * 0.25) * exp(-t * 14.0), -0.85, 0.85)
	_streams["sand"] = _make_wav(s)

	# 10. Cup Rattle + Triumphant PS2 Hole-Out Fanfare!
	s = PackedFloat32Array()
	n = int(SR * 1.10)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		var cup := 0.0
		if t < 0.28:
			var r1 := exp(-pow((t - 0.03) / 0.014, 2.0)) * sin(TAU * 1760.0 * t)
			var r2 := exp(-pow((t - 0.09) / 0.016, 2.0)) * sin(TAU * 1380.0 * t)
			var r3 := exp(-pow((t - 0.16) / 0.022, 2.0)) * sin(TAU * 860.0 * t)
			cup = (r1 + r2 + r3) * 0.65
		var fan := 0.0
		if t >= 0.22:
			var ft := t - 0.22
			var fenv := minf(1.0, ft * 28.0) * exp(-ft * 2.8)
			var note := 523.25
			if ft > 0.12 and ft <= 0.24:
				note = 659.25
			elif ft > 0.24 and ft <= 0.36:
				note = 783.99
			elif ft > 0.36:
				note = 1046.50
			fan = (sin(TAU * note * ft) * 0.42 + sin(TAU * note * 1.5 * ft) * 0.24 + sin(TAU * 523.25 * ft) * 0.18) * fenv
		s[i] = clampf(cup + fan, -0.95, 0.95)
	_streams["cup_in"] = _make_wav(s)

	# 11. UI Tick
	s = PackedFloat32Array()
	n = int(SR * 0.06)
	s.resize(n)
	for i in range(n):
		var t := float(i) / float(SR)
		s[i] = clampf(sin(TAU * 1240.0 * t) * exp(-t * 58.0) * 0.42, -0.8, 0.8)
	_streams["ui"] = _make_wav(s)

func play_sfx(key: String, vol_db: float = -4.0, pitch: float = 1.0) -> void:
	if muted or not _streams.has(key) or _pool.is_empty():
		return
	var p: AudioStreamPlayer = _pool[_pool_idx]
	_pool_idx = (_pool_idx + 1) % _pool.size()
	p.stream = _streams[key]
	p.volume_db = vol_db
	p.pitch_scale = clampf(pitch, 0.65, 1.55)
	p.play()
