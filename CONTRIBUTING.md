# How to add detail to a building

One pull request covers one building or one short stretch of street. Only files in `buildings/` and `art/` change.

## Steps

1. Find the building file: `grep -rl '"address": "1011 Bush' buildings/`. The number at the end of the file name is the building's id.
2. Look at how it stands now: `node tools/picture.js buildings/bush-st/1011-352.json` writes a picture of each front into `pictures/`.
3. Look at what is really there, in sources you may use (see below), and edit the file. [docs/FORMAT.md](docs/FORMAT.md) explains every field.
4. Pack it and take the picture again:
   ```
   python3 tools/cityfile.py close
   node tools/picture.js buildings/bush-st/1011-352.json
   ```
5. Run the checks: `python3 tools/check_city.py buildings/bush-st/1011-352.json`
6. Undo the packed data before you commit, because it is packed again at each release: `git checkout site/data`
7. Open a pull request with the pictures before and after, and say where each measurement and fact comes from.

## What helps most

- **Real shopfronts**: the right number of panes and doors, the right base height and color, what stands in the window.
- **Real signs**: the right words, place, size, colors and kind (box, raised letters, lettering on glass, awning, blade sign).
- **Buildings marked `"guessed": true`**: no usable photo was found, so their fronts are borrowed from similar buildings.
- **Ornament** of notable buildings: cornices, moldings, arches, columns, made from the feature types in the format.
- **Facts**: a summary that says what makes the building itself, and dated events with a source.

## Rules

1. **Model it, never paste it.** No photo goes onto a wall. A photo is for measuring.
2. **Sources you may use:** Mapillary photos (CC BY-SA 4.0, name the image id), the city's open data, public-domain archives, news and reference pages for facts, your own photos.
   **Not allowed:** Google Street View, Google Maps and Apple Look Around, in any form: no copying, no tracing, no measuring.
3. **Nothing made up.** If you can't see it or cite it, leave it as it is. A better guess is still a guess: keep `"guessed": true`.
4. **Every new fact has a source** with a link that opens. Write it in your own words.
5. **No private people.** No names of residents or owners living today, no sole practitioners under their own name, no readable license plates or faces.
6. **Keep ids.** `building`, `address`, `parcel` and `front` stay as they are, and so do `from`, `to` and `sidewalk_level`, which come from the city's survey. Building files are never deleted or renamed.
7. **Page code** (`site/*.js`) and tools change only in a pull request of their own, agreed on first.

Every pull request is checked automatically, and the checks attach a picture of each changed building. A person looks at it before it is merged.
