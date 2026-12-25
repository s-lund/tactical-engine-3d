extends SceneTree
## Plays every movement of every model and measures: does it move, does the lowest point stay on the ground, does the weapon stay in the hand?
##   godot --headless --path game-godot --script res://tests/movements.gd [-- kind]
func _initialize() -> void:
	await process_frame
	var kinds: Node = root.get_node("Kinds")
	var only := OS.get_cmdline_user_args()
	var bad := 0
	for k: String in kinds.models:
		if (only.size() and not only.has(k)) or kinds.is_scenery(k): continue
		var m: Node3D = kinds.make(k, "3d")
		root.add_child(m)
		m.update(0)
		var bodies := []
		for mi: MeshInstance3D in m.meshes: bodies.append(_points(mi))
		var line := "%-20s" % k
		for a: String in m.card.animations:
			if not m.player.has_animation(a):
				line += " %s MISSING" % a
				bad += 1
				continue
			var length: float = m.player.get_animation(a).length
			var low := 9.0
			var lows := -9.0
			var far := 0.0
			var last := 0.0
			var first: Array = []
			var moved := 0.0
			for i in 13:
				m.player.play(a)
				m.player.seek(length * i / 12.0, true)
				m.skeleton.force_update_all_bone_transforms()
				var y := 9.0
				for b in bodies: y = minf(y, _lowest(m, b))
				low = minf(low, y)
				lows = maxf(lows, y)
				last = y
				var now := []
				for b in m.skeleton.get_bone_count(): now.append(m.skeleton.get_bone_global_pose(b).origin)
				if first.is_empty(): first = now
				for b in now.size(): moved = maxf(moved, (now[b] - first[b]).length())
				far = maxf(far, _off(m, a))
			var note := ""
			if low < -.06 or lows > (.30 if a in ["down", "rise", "hit", "attack", "attack_2", "defend", "walk"] else .04) or (a == "down" and absf(last) > .04): note += "!"
			if moved < .004: note += " STILL"
			if far > .30: note += " WEAPON %.2f" % far
			if note != "": bad += 1
			line += "  %s %.1fs %+.0f..%+.0f%s%s" % [a, length, low * 100, lows * 100, (" end %+.0f" % (last * 100)) if a == "down" else "", note]
		print(line)
		m.free()
	print("lowest points in cm; ", "all fine" if bad == 0 else "%d to look at" % bad)
	quit(0)

## Where a node is now.  Attachments to bones follow only with the next picture, so the bone itself is asked.
func _place(m: Node3D, n: Node) -> Transform3D:
	if n == m: return Transform3D.IDENTITY
	if n is BoneAttachment3D: return _place(m, m.skeleton) * m.skeleton.get_bone_global_pose(m.skeleton.find_bone(n.bone_name))
	return _place(m, n.get_parent()) * (n as Node3D).transform

func _points(mi: MeshInstance3D) -> Dictionary:
	var pts := []
	for s in mi.mesh.get_surface_count():
		var ar := mi.mesh.surface_get_arrays(s)
		var v: PackedVector3Array = ar[Mesh.ARRAY_VERTEX]
		var bo: Variant = ar[Mesh.ARRAY_BONES]
		var we: Variant = ar[Mesh.ARRAY_WEIGHTS]
		var n: int = 0 if bo == null else bo.size() / v.size()
		for i in range(0, v.size(), maxi(1, v.size() / 400)): pts.append([v[i], [] if n == 0 else bo.slice(i * n, i * n + n), [] if n == 0 else we.slice(i * n, i * n + n)])
	return {mesh = mi, points = pts}

func _lowest(m: Node3D, b: Dictionary) -> float:
	var mi: MeshInstance3D = b.mesh
	var s: Skeleton3D = m.skeleton
	var t := _place(m, mi)
	if t.basis.get_scale().length() < .1: return 9.0      # hidden
	var y := 9.0
	if mi.skin and s:
		var world := _place(m, s)
		var mats := []
		for i in mi.skin.get_bind_count():
			var bone := mi.skin.get_bind_bone(i)
			if bone < 0: bone = s.find_bone(mi.skin.get_bind_name(i))
			mats.append(world * s.get_bone_global_pose(bone) * mi.skin.get_bind_pose(i))
		for p in b.points:
			var h := 0.0
			for j in p[1].size():
				if p[2][j] > 0: h += p[2][j] * (mats[p[1][j]] * p[0]).y
			y = minf(y, h)
	else:
		for p in b.points: y = minf(y, (t * p[0]).y)
	return y

## How far a held thing is from the hand that holds it (at a fall it may drop).
func _off(m: Node3D, a: String) -> float:
	if a in ["down", "rise"]: return 0.0
	var far := 0.0
	for n in m.find_children("slot_*", "Node3D", true, false):
		if n.transform.basis.get_scale().length() < .1 or "arrow" in n.name: continue
		var at: Vector3 = (_place(m, m.skeleton).affine_inverse() * _place(m, n)).origin
		var near := 9.0
		for b in m.skeleton.get_bone_count():
			var bn: String = String(m.skeleton.get_bone_name(b)).to_lower()
			if "hand" in bn or "wrist" in bn or "palm" in bn: near = minf(near, (m.skeleton.get_bone_global_pose(b).origin - at).length())
		if near < 9: far = maxf(far, near)
	return far
