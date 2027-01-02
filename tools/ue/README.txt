Unreal version. Whole neighborhoods: city.js (with city_page.js) exports tile by tile in its own Chrome: node city.js <out>. One corner: export.js runs in the page (tools under test server) and posts meshes to recv.js; pack.py, blkpaint.py and folk.py write .glb files; motion.js + motion_pack.py write motion.json.
ue_build.py builds the level inside Unreal 5.9. Nothing here is used by the web page.

Building information in Unreal. The page itself is the panel: index.html?ui draws no 3D, keeps search, panel, layers, compass and time of day on a clear background, and talks to Unreal through site/ue.js.
SFCity/ is a small Unreal plugin (C++) with one actor, SFCityUI, that shows the page over the walking mode: click a building or press F to search, Tab for the cursor, W A S D to walk on.
layers.py writes the top view of building numbers and the colors of each layer; layers.hlsl is the body of the post-process material that tints buildings with them and marks the chosen one.
species.py gives every placed tree its real species from the city's Street Tree List (street_trees.json).
