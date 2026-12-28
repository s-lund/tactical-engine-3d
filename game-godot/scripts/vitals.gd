class_name Vitals
## Small lines about somebody that several panels show the same way.

## Lost maximum hit points (HitPointMaximumLoss.tsx).  The maximum the server names is already without them.
static func loss(n: Variant, short := false) -> Label:
	var l := Ui.label("−%d max HP" % n if short else "Max HP reduced by %d · Long Rest restores it" % n, 14 if short else 16, Color("#E08A68"), Ui.strong())
	l.tooltip_text = "Hit Point maximum reduced by %d until a Long Rest." % n
	l.accessibility_name = l.tooltip_text
	l.mouse_filter = Control.MOUSE_FILTER_PASS
	return l

static func effect(e: Dictionary) -> String:
	var r: String = e.label + (" · " + e.detail if e.get("detail") else "")
	if e.get("remaining_rounds") == null: return r
	var n := int(e.remaining_rounds)
	if e.id == "guiding_bolt": return r + (" · this side" if n == 1 else " · %d sides" % n)
	return r + " · %d %s" % [n, "round" if n == 1 else "rounds"]

## Spells and conditions, one line each.
static func effects(list: Array, wide: float, most := 99) -> VBoxContainer:
	var v := Ui.column(2)
	for e: Dictionary in list.slice(0, most):
		var row := Ui.row(6)
		var pic := Ui.picture("icons", e.get("icon") if e.get("icon") else Signs.LIKE.get(e.id, e.id))
		if pic:
			var p := TextureRect.new()
			p.texture = pic
			p.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			p.custom_minimum_size = Vector2(18, 18)
			p.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
			p.mouse_filter = Control.MOUSE_FILTER_IGNORE
			row.add_child(p)
		row.add_child(Ui.words(effect(e), wide - 24, 15, Ui.HEAL))
		v.add_child(row)
	return v
