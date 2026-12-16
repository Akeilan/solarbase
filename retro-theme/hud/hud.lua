-- The card behind the system monitor: night-purple glass with a thin neon rim,
-- the same look as Orrery's window frames.
require 'cairo'
pcall(require, 'cairo_xlib')

local function rounded(cr, x, y, w, h, r)
  cairo_new_sub_path(cr)
  cairo_arc(cr, x + w - r, y + r, r, -math.pi / 2, 0)
  cairo_arc(cr, x + w - r, y + h - r, r, 0, math.pi / 2)
  cairo_arc(cr, x + r, y + h - r, r, math.pi / 2, math.pi)
  cairo_arc(cr, x + r, y + r, r, math.pi, 3 * math.pi / 2)
  cairo_close_path(cr)
end

function conky_main()
  if conky_window == nil then return end
  local w, h = conky_window.width, conky_window.height
  local cs = cairo_xlib_surface_create(conky_window.display, conky_window.drawable,
    conky_window.visual, w, h)
  local cr = cairo_create(cs)

  rounded(cr, 1.5, 1.5, w - 3, h - 3, 12)
  local g = cairo_pattern_create_linear(0, 0, 0, h)
  cairo_pattern_add_color_stop_rgba(g, 0, 0.17, 0.14, 0.38, 0.72)
  cairo_pattern_add_color_stop_rgba(g, 1, 0.11, 0.09, 0.24, 0.66)
  cairo_set_source(cr, g)
  cairo_fill_preserve(cr)
  cairo_pattern_destroy(g)

  local rim = cairo_pattern_create_linear(0, 0, w, 0)
  cairo_pattern_add_color_stop_rgba(rim, 0, 0.24, 0.91, 1.0, 0.85)
  cairo_pattern_add_color_stop_rgba(rim, 1, 0.54, 0.36, 1.0, 0.85)
  cairo_set_source(cr, rim)
  cairo_set_line_width(cr, 1.5)
  cairo_stroke(cr)
  cairo_pattern_destroy(rim)

  cairo_destroy(cr)
  cairo_surface_destroy(cs)
end
