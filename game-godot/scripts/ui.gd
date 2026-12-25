class_name Ui
## The look of panels and buttons: dark iron and parchment, colours of map-visualizer/app/globals.css.
const PANEL := Color(42 / 255.0, 31 / 255.0, 22 / 255.0, .93)
const DEEP := Color(28 / 255.0, 20 / 255.0, 14 / 255.0, .96)
const BORDER := Color("#765C3D")
const STRONG := Color("#9E7C50")
const ACCENT := Color("#C9A24A")
const THREAT := Color("#B8492F")
const MOVE := Color("#A9C2CC")
const HEAL := Color("#8DB07A")
const TEXT := Color("#F0E4CA")
const SOFT := Color("#C5B291")
const DIM := Color("#6B6151")
const HURT := Color("#D0503A")
const MISS := Color("#9C8F76")

static var _fonts := {}
static func _font(file: String, names: PackedStringArray, weight: int) -> Font:
	if not _fonts.has(file):
		if ResourceLoader.exists("res://art/fonts/" + file): _fonts[file] = load("res://art/fonts/" + file)
		else:      # until the free fonts of the browser version are here
			var f := SystemFont.new()
			f.font_names = names
			f.font_weight = weight
			_fonts[file] = f
	return _fonts[file]
static func display() -> Font: return _font("AlegreyaSC-Bold.ttf", ["Alegreya SC", "Constantia", "Georgia", "serif"], 700)
static func plain() -> Font: return _font("AlegreyaSans-Medium.ttf", ["Alegreya Sans", "Candara", "Segoe UI", "sans-serif"], 500)
static func strong() -> Font: return _font("AlegreyaSans-Bold.ttf", ["Alegreya Sans", "Candara", "Segoe UI", "sans-serif"], 700)

static func box(fill: Color, border: Color, pad := 10, shadow := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.border_color = border
	s.set_border_width_all(1)
	s.set_corner_radius_all(2)
	s.set_content_margin_all(pad)
	s.content_margin_top = pad * .7
	s.content_margin_bottom = pad * .7
	s.shadow_color = Color(.03, .024, .02, .5)
	s.shadow_size = shadow
	return s

static var _theme: Theme
static func theme() -> Theme:
	if _theme: return _theme
	var t := Theme.new()
	t.default_font = plain()
	t.default_font_size = 18
	t.set_color("font_color", "Label", TEXT)
	t.set_stylebox("panel", "PanelContainer", box(PANEL, BORDER, 14, 10))
	t.set_stylebox("normal", "Button", box(Color(PANEL, .96), BORDER, 12))
	t.set_stylebox("hover", "Button", box(Color("#3A2B1D"), ACCENT, 12))
	t.set_stylebox("pressed", "Button", box(Color("#4B381B"), ACCENT, 12))
	t.set_stylebox("disabled", "Button", box(Color(DEEP, .7), Color("#4A3D2F"), 12))
	var f := box(Color(0, 0, 0, 0), ACCENT, 12)
	f.set_border_width_all(2)
	f.draw_center = false
	t.set_stylebox("focus", "Button", f)
	t.set_color("font_color", "Button", TEXT)
	t.set_color("font_hover_color", "Button", Color("#F4E9CE"))
	t.set_color("font_pressed_color", "Button", Color("#F4E6C6"))
	t.set_color("font_disabled_color", "Button", DIM)
	t.set_stylebox("panel", "TooltipPanel", box(DEEP, STRONG, 12))
	t.set_color("font_color", "TooltipLabel", TEXT)
	t.set_font_size("font_size", "TooltipLabel", 17)
	_theme = t
	return t

static func label(text: String, size := 18, colour := TEXT, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", colour)
	if font: l.add_theme_font_override("font", font)
	return l

static func button(text: String, name_: String, press: Callable, kind := "") -> Button:
	var b := Button.new()
	b.text = text
	b.name = name_
	b.pressed.connect(press)
	b.focus_mode = Control.FOCUS_NONE
	if kind:
		var gold := kind == "gold"
		b.add_theme_font_override("font", display())
		b.add_theme_font_size_override("font_size", 20)
		b.add_theme_stylebox_override("normal", box(Color("#3C2C16") if gold else Color("#5A2418"), ACCENT if gold else THREAT, 16))
		b.add_theme_stylebox_override("hover", box(Color("#54401F") if gold else Color("#7A3020"), Color("#E2BD66") if gold else Color("#DB6A4C"), 16))
	return b

static func picture(folder: String, id: Variant) -> Texture2D:
	var p := "res://art/%s/%s.webp" % [folder, id]
	return load(p) if id and ResourceLoader.exists(p) else null
