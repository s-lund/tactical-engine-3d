class_name Cli
## What was written after "--" on the command line: --name value, or --name alone.
static func read() -> Dictionary:
	var r := {}
	var a := OS.get_cmdline_user_args()
	var i := 0
	while i < a.size():
		if a[i].begins_with("--"):
			var plain := i + 1 >= a.size() or a[i + 1].begins_with("--")
			r[a[i].substr(2)] = "" if plain else a[i + 1]
			i += 1 if plain else 2
		else: i += 1
	return r

## Saves what a viewport shows.  .png exact, .jpg small.
static func save(view: Viewport, path: String) -> void:
	if DisplayServer.window_can_draw(): await RenderingServer.frame_post_draw
	else: RenderingServer.force_draw(false)      # a window that somebody has put away draws nothing by itself
	var im := view.get_texture().get_image()
	im.convert(Image.FORMAT_RGB8)
	if path.is_relative_path(): path = ProjectSettings.globalize_path("res://").path_join(path)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var bad := im.save_jpg(path, .92) if path.ends_with(".jpg") else im.save_png(path)
	print("saved " if bad == OK else "NOT SAVED ", path)
