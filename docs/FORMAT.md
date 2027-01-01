# The building file

`buildings/<street>/<number>-<id>.json`. All sizes in meters, all colors like `"#a1b2c3"`.

Along a wall, `left` and `right` count from the corner `from` toward `to`, left to right as you stand in the street and look at the building. `bottom` and `top` count upward from the sidewalk (`sidewalk_level` at the corner `from`; on a hill the sidewalk may lie a little above or below 0 at the other end).

## Top level

| Name | Meaning |
|---|---|
| `building`, `address`, `parcel` | Fixed, from the city. Don't change |
| `name`, `built`, `use` | For reading only. The page takes them from `site/data/buildings.json` |
| `facts` | Texts on the page, see below |
| `facts_in` | The facts of this parcel are in that other file |
| `fronts` | The walls with modelled detail, one entry each |

## A front

| Name | Meaning |
|---|---|
| `front` | Fixed id |
| `from`, `to`, `sidewalk_level` | Fixed, from the survey: corners in meters east and north of the page's origin, height above sea level |
| `set_back` | How far the wall stands behind (minus) or before that line |
| `height` | Height of the wall |
| `wall` | `material` and `color` of the wall upstairs |
| `ground_floor` | `up_to` this height the wall has its own `material` and `color` |
| `paint` | Areas with their own paint, each `left`, `right`, `bottom`, `top`, `color` and optionally `material`. -9 and 99 or 999 mean "to the edge". The first area that holds a spot wins |
| `trim_color`, `window_frame_color` | Cornices, casings and moldings; sashes |
| `window_style` | `kind`: `dh` sash window that slides up, `fx` fixed glass, `sl` slides sideways, `tr` with a transom, `grid` many panes. `frame`: 0 plain hole, 1 sill, 2 sill and lintel board, 3 flat casing, 4 casing with a small cornice, 5 lintel board. `recess`: how deep it sits. `surround`: width of the casing |
| `windows` | Each `left`, `right`, `bottom`, `top`, `across` (sashes side by side), `arched` (1 half round, below 1 flatter) |
| `bays` | Bay windows: `left`, `right`, `bottom`, `top`, `depth`, `slant` (width of the angled sides; 0 is a square bay), `floors` (`[bottom, top]` of the glass on each floor), `windows_across`, `reaches_roof`, `wall` (`[color, material number]`, 9 is paint), `panel_color` |
| `street_level` | Shops, entries, doors, garages, see below |
| `features` | Everything that is fixed to the wall, see below |
| `wall_ends` | Where the wall is cut at a street corner. Leave it |
| `guessed` | `true`: borrowed from similar buildings, no usable photo. Remove it when you have modelled the real front |
| `more` | Values that only a program understands. Leave them |

**Materials:** `brick`, `stucco`, `stone`, `concrete`, `granite`, `tile`, `solid_brick`, `wood_siding`, `paint`, `metal`, `roll_shutter`, `fabric`.

## `street_level`

Each has `type`, `left`, `right`, `bottom`, `top`. `bottom` follows the sidewalk.

- **`shop`**: `base` `[height, color]` of the wall below the glass; `frame_color`; `door` and `second_door` `[left, right, how far set back, "g" glass or 0 solid]`; `transom_height`: height of the small panes along the top; `goods`: what stands inside: `hardware grocery clothes cafe salon plants office dine bar jewel gift herbs bakery laundry rack gallery books phone bank gym slats curtain paper film empty`; `blinds` (0 to 1 of the height, from the top) and `blinds_color`; `pane_width`.
- **`entry`**: front door of a building: `arched`, `steps`, `recess`, `trim_width`, `door_color`, `door_frame_color`, `door_kind` (`g` glass, `gp` glass panel, `w` wood, `p` panels).
- **`door`**: plain door: `kind`, `color`, `recess`.
- **`garage`**: `kind` `roll` for a roll-up shutter, else a paneled door; `color`.

## `features`

The fields of each type have an order. You may leave fields out only from the end.

| Type | Fields in order |
|---|---|
| `cornice` | `left right at style size color end_left end_right color_2`. `at` is its top edge. `style`: `cl` classic with brackets, `sm` slim, `cap` plain cap, `mis` tiled eave, `pag` pagoda eave. `size` 1 is about 1.25 m high |
| `molding` | `at left right profile color`. `profile` is a list of `[stands out, height]` points from the bottom up |
| `awning` | `left right bottom top depth color text options` |
| `sign` | `left right bottom top stands_out color lines mount thickness`. `lines`: `[text, across 0..1, down 0..1, letter height 0..1, color, font, options]`. Fonts: 0 plain, 1 serif, 2 heavy, 3 friendly, 4 slab, 5 script |
| `letters` | `left right bottom top stands_out text color font options`: single letters on the wall |
| `blade_sign` | `at bottom top width color lines thickness from_wall`: hangs out over the sidewalk |
| `awning_traced`, `sign_traced` | The same with lettering traced from photos. `art: "traced:3"` is entry 3 in this building's file under `art/`. `mount`: `box` lit box, `let` letters on the wall, `vin` lettering on glass, `pos` board behind glass |
| `fire_escape` | `left right floors color ladder_down ladder_length`. `floors`: heights of the landings |
| `box` | `left right bottom top from_wall to_wall color material number`: any block: pilaster, sill, panel, base |
| `shape` | `points stands_out color material number`: any flat outline |
| `disc`, `arch` | Round ornament; ring segment over a window |
| `gate` | `left right bottom top stands_out color`: iron bars |
| `patch` | `left right bottom top color material number`: part of the wall in another paint or material. Windows and doors stay open |
| `grooves` | `left right bottom top spacing kind`: joints cut in the wall. `h` courses, `hv` blocks |
| `column`, `pilaster` | `at bottom top thickness color`; `left right bottom top color` |
| `corner_blocks` | `at direction bottom top color`: quoins. `direction` 1 runs to the right of `at`, -1 to the left |
| `panel` | `left right bottom top color`: a framed field |
| `gable` | `left right bottom top kind color`: a parapet above the rest. `point`, `step` or `round` |
| `pent_roof` | `left right bottom top depth kind color`: small sloping roof. `tile`, `shingle` or `metal` |
| `balcony` | `left right floor depth kind color`. `bars`, `solid` or `glass` |
| `canopy` | `left right height thickness depth color`: flat roof over an entrance |
| `ornament` | `at height size kind color`. `round`, `shield`, `swag` or `keystone` |
| `wall_lamp`, `air_conditioner` | `at height color`; `at height` |
| `pipe` | `at bottom top color` |
| `flag` | `at height stripe_1 stripe_2 stripe_3`: on a slanted pole, with its stripes' colors |
| `mural` | `left right bottom top color_1 color_2 color_3 color_4`: a painted wall, by its main colors |
| `street_goods` | `kind at width extra`: what stands outside: `produce flowers garden planter pots bench tables aboard news heater cart boxes` |

Material numbers: 0 brick, 1 stucco, 2 stone, 3 concrete, 5 granite, 6 tile, 7 solid brick, 8 wood siding, 9 paint, 10 metal, 11 roll shutter, 12 fabric.

A traced file is a list of pieces of art. Each is a list of `[color, [outline, …]]`, first one at the back. An outline is `[x, y, dx, dy, dx, dy, …]` in steps of 4 mm from the lower left corner of the sign. `["t", text, x, y, height, width, color, typeface, italic, stacked]` is a line of set type: `x y` is its middle, `height` from the lowest to the highest point of the letters, `width` the length of the line, all in the same 4 mm steps. `italic` and `stacked` (letters under each other) are 0 or 1. Typefaces by number: 0-7 plain from very narrow to wide, each in regular and bold (0 narrowest regular, 1 narrowest bold, ... 7 widest bold), 8 9 slab regular and bold, 10 11 serif regular and bold, 12 round, 13 high-contrast serif, 14 15 brush scripts, 16 formal script, 17 art deco, 18 blackletter, 19 Chinese plain, 20 Chinese serif, 21 Chinese brush, 99 the system's own. A letter that the page's cut-down typefaces lack is drawn in the system's typeface. To replace traced lettering that came out badly, change the type to `sign` or `awning` and write the text.

## `facts`

| Name | Meaning |
|---|---|
| `summary` | One to four sentences at the top of the page |
| `history` | Paragraphs |
| `timeline`, `before_this_building`, `news` | Entries with `when`, `what`, `source` |
| `today` | `on_the_street` and `inside`: businesses, as `"Name, kind, since 1998"` |
| `once_here` | Former shops with `from`, `to`, `name` |
| `sources` | `name` and `link` |
| `city_records` | Zoning, permits, surveys. A program fills it, leave it |

## Example: a small shop

```json
{
 "type": "shop", "left": 1.94, "right": 7.2, "bottom": 0.1, "top": 3.6,
 "base": [0.55, "#17181b"], "frame_color": "#c9ccd0", "door": [5.5, 6.9, 0.55, "g"],
 "transom_height": 0.7, "goods": "hardware"
}
```

with its sign:

```json
{
 "type": "sign", "left": 1.94, "right": 7.2, "bottom": 3.8, "top": 4.6, "stands_out": 0.12, "color": "#1a1b20",
 "lines": [["SMITH HARDWARE", 0.5, 0.5, 0.5, "#f4f3ee", 0]], "mount": "box", "thickness": 0.12
}
```
