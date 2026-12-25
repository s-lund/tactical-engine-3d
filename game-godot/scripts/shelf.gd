class_name Shelf extends RefCounted
## A file with many arrays, as tools/import_bodies.py writes it: length of the head, the head as JSON, then every array packed for itself.  What is asked for is unpacked once and kept until forget().
## Everybody gets the same array: whoever wants to change it takes a duplicate().
## Several threads may read at the same time.
static var _all := {}
static var _door := Mutex.new()
var meta := {}
var _data: PackedByteArray
var _got := {}
var _lock := Mutex.new()

static func at(path: String) -> Shelf:
	_door.lock()
	if not _all.has(path): _all[path] = Shelf.new(path)
	var s: Shelf = _all[path]
	_door.unlock()
	return s

## Frees everything that nobody holds any more.
static func forget() -> void:
	_door.lock()
	_all.clear()
	_door.unlock()

func _init(path: String) -> void:
	var all := FileAccess.get_file_as_bytes(path)
	if all.size() < 4:
		push_error("Missing: " + path)
		meta = {blocks = {}, meshes = []}
		return
	var n := all.decode_u32(0)
	meta = JSON.parse_string(all.slice(4, 4 + n).get_string_from_utf8())
	_data = all.slice(4 + n)

func has(k: String) -> bool: return meta.blocks.has(k)
func _take(k: String, as_: Callable) -> Variant:
	_lock.lock()
	if not _got.has(k):
		var b: Array = meta.blocks[k]
		_got[k] = as_.call(_data.slice(int(b[0]), int(b[0] + b[1])).decompress(int(b[2]), FileAccess.COMPRESSION_DEFLATE))
	var r: Variant = _got[k]
	_lock.unlock()
	return r
func bytes(k: String) -> PackedByteArray: return _take(k, func(b: PackedByteArray) -> PackedByteArray: return b)
func ints(k: String) -> PackedInt32Array: return _take(k, func(b: PackedByteArray) -> PackedInt32Array: return b.to_int32_array())
func floats(k: String) -> PackedFloat32Array: return _take(k, func(b: PackedByteArray) -> PackedFloat32Array: return b.to_float32_array())
func spots(k: String) -> PackedVector2Array: return _take(k, func(b: PackedByteArray) -> PackedVector2Array: return b.to_vector2_array())
func points(k: String) -> PackedVector3Array: return _take(k, func(b: PackedByteArray) -> PackedVector3Array: return b.to_vector3_array())
func colours(k: String) -> PackedColorArray: return _take(k, func(b: PackedByteArray) -> PackedColorArray: return b.to_color_array())
