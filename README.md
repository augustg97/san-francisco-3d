# San Francisco in 3D

**See it: <https://augustg97.github.io/san-francisco-3d/>**

A 3D model of downtown San Francisco you can walk through in the browser: Nob Hill, the Tenderloin, Chinatown and the Financial District, with facts and history for each building. The street fronts, signs, awnings, cars and people are models. Photos only supply measurements, paint colors and lettering.

**Want to add detail to a building?** Read [CONTRIBUTING.md](CONTRIBUTING.md). AI models: start with [AGENTS.md](AGENTS.md).

## What is where

| Folder | Contents |
|---|---|
| `buildings/<street>/<number>-<id>.json` | **What contributors edit.** One readable file per building: its street fronts, signs and facts |
| `art/<street>/…` | Traced lettering and logos of that building's signs, as outlines |
| `docs/FORMAT.md` | Every field of a building file, with sizes and examples |
| `site/` | The page. Plain JavaScript and three.js 0.159, no build step |
| `site/data/` | Packed data the page loads. Made from the building files. Not edited by hand |
| `tools/` | `cityfile.py` (packing), `check_city.py` (checks), `picture.js` (pictures), and the programs that made the first version of the data. Many of those expect a `raw/` folder that is not in the repository |

## Run it on your computer

```
python3 tools/cityfile.py close
python3 -m http.server -d site 8000
```

The first line packs the building files into the data the page loads; run it again after each change.

Then open <http://localhost:8000>.

Every change merged into `main` goes online by itself a few minutes later (`.github/workflows/site.yml`).

## Sources and licenses

- Street photos: [Mapillary](https://www.mapillary.com) contributors, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Photos are measured for sizes, paint colors and lettering. Sign lettering (`art/`, `site/real/b0.webp`, `site/real/b1.webp`) and the pavement patterns in `site/blk/` are adapted from them and carry the same license. The credit on the page must stay.
- Photographs in `site/photos/`: Wikimedia Commons. Each one's author, license and original are listed on the page under "Sources".
- Buildings, businesses, curbs, trees, signals: City and County of San Francisco, [data.sf.gov](https://data.sf.gov)
- Parks, paths and newer building outlines: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, through Overture Maps (ODbL)
- Heights: USGS 3DEP laser scan, public domain
- Aerial pictures of parks and the far shore: USDA NAIP, public domain. The city's own aerial pictures state no license, so none of them are here. They were only used to measure where paint, parked cars and rooftop equipment are, and the colors of roofs.
- People: MakeHuman's own body, clothes and hair files, CC0
- Leaves and bark: [EZ-Tree](https://github.com/dgreenheck/ez-tree), MIT ([license](licenses/ez-tree.txt))
- Sky reflections: [San Giuseppe Bridge](https://polyhaven.com/a/san_giuseppe_bridge), Poly Haven, CC0
- Typefaces: Overpass for the page itself; for the signs thirteen open typefaces and Noto CJK, cut down to the letters in use, SIL Open Font License and Apache License 2.0 ([list and license](licenses/fonts.txt))
- three.js 0.159 (`site/three.min.js`): MIT, its notice is at the top of the file

Google Street View images may not be copied, traced or used to build anything here.

Is a photo, a name or a fact here that shouldn't be? Open an issue and it will be taken out.
