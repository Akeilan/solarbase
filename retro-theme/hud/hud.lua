-- Satellite-feed overlay: targeting reticle around the crystal and a leader line to the readout.
require 'cairo'
pcall(require, 'cairo_xlib')

local CX, CY, R = 260, 228, 200   -- crystal centre and reticle half-size, in window coordinates
local PANEL_X, PANEL_Y = 560, 22

local function rgba(cr, hex, a)
  local r = tonumber(hex:sub(1, 2), 16) / 255
  local g = tonumber(hex:sub(3, 4), 16) / 255
  local b = tonumber(hex:sub(5, 6), 16) / 255
  cairo_set_source_rgba(cr, r, g, b, a)
end

local function line(cr, x1, y1, x2, y2)
  cairo_move_to(cr, x1, y1)
  cairo_line_to(cr, x2, y2)
end

function conky_main()
  if conky_window == nil then return end
  local cs = cairo_xlib_surface_create(conky_window.display, conky_window.drawable,
    conky_window.visual, conky_window.width, conky_window.height)
  local cr = cairo_create(cs)
  local t = os.time()
  local blink = (t % 2 == 0)

  -- corner brackets
  cairo_set_line_width(cr, 2)
  rgba(cr, '5fe3ff', 0.85)
  local L = 34
  local x0, y0, x1, y1 = CX - R, CY - R, CX + R, CY + R
  line(cr, x0, y0 + L, x0, y0); cairo_line_to(cr, x0 + L, y0)
  line(cr, x1 - L, y0, x1, y0); cairo_line_to(cr, x1, y0 + L)
  line(cr, x1, y1 - L, x1, y1); cairo_line_to(cr, x1 - L, y1)
  line(cr, x0 + L, y1, x0, y1); cairo_line_to(cr, x0, y1 - L)
  cairo_stroke(cr)

  -- edge ticks and centre cross
  cairo_set_line_width(cr, 1)
  rgba(cr, '5fe3ff', 0.55)
  for i = -4, 4 do
    local d = i * (R / 5)
    line(cr, CX + d, y0, CX + d, y0 + (i % 2 == 0 and 10 or 5))
    line(cr, CX + d, y1, CX + d, y1 - (i % 2 == 0 and 10 or 5))
    line(cr, x0, CY + d, x0 + (i % 2 == 0 and 10 or 5), CY + d)
    line(cr, x1, CY + d, x1 - (i % 2 == 0 and 10 or 5), CY + d)
  end
  cairo_stroke(cr)
  cairo_set_dash(cr, {4, 6}, 2, 0)
  rgba(cr, '5fe3ff', 0.3)
  line(cr, CX - 26, CY, CX - 52, CY); line(cr, CX + 26, CY, CX + 52, CY)
  line(cr, CX, CY - 26, CX, CY - 52); line(cr, CX, CY + 26, CX, CY + 52)
  cairo_stroke(cr)

  -- leader line from the reticle to the readout
  rgba(cr, 'ffd966', 0.7)
  cairo_set_dash(cr, {6, 4}, 2, 0)
  line(cr, x1, y0 + 20, x1 + 40, PANEL_Y + 8)
  cairo_line_to(cr, PANEL_X - 12, PANEL_Y + 8)
  cairo_stroke(cr)
  cairo_set_dash(cr, {}, 0, 0)
  cairo_arc(cr, x1, y0 + 20, 3.5, 0, 2 * math.pi)
  cairo_fill(cr)

  -- labels on the reticle
  cairo_select_font_face(cr, 'DejaVu Sans Mono', CAIRO_FONT_SLANT_NORMAL, CAIRO_FONT_WEIGHT_BOLD)
  cairo_set_font_size(cr, 11)
  rgba(cr, '5fe3ff', 0.9)
  cairo_move_to(cr, x0, y0 - 8)
  cairo_show_text(cr, 'TRK-01  OBJ ICOSA-12 "HELIOS"')
  cairo_move_to(cr, x0, y1 + 18)
  if blink then rgba(cr, 'ff5a7a', 0.95) else rgba(cr, 'ff5a7a', 0.35) end
  cairo_show_text(cr, '● TARGET LOCK')
  rgba(cr, '5fe3ff', 0.7)
  cairo_move_to(cr, x1 - 120, y1 + 18)
  cairo_show_text(cr, string.format('AZ %05.1f  EL %04.1f', (t * 0.7) % 360, 31.4 + 2 * math.sin(t / 9)))


  cairo_destroy(cr)
  cairo_surface_destroy(cs)
end
