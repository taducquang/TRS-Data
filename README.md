# TRS-Data

Tri-lingual (**English / Japanese / Vietnamese**) ROM-verified wiki, interactive reference, and binary data archive for **TearRing Saga: Yutona Heroes War Chronicles** (`SLPS_031.77`, PS1), built with **SvelteKit**, **Tailwind CSS v4**, and **Tailkit** (`@sveltejs/adapter-static`) in the warm **PS1 Olive-Gold & Antique Parchment** aesthetic (`#e4d8b4` / `#f6efd9` / `#c89a3c` / `#6e440c`, beveled parchment-gold top navigation bar).

## Wiki Routes

| Route | Description |
|---|---|
| `/` | Wiki Home Hub with title backdrop, live archive KPIs (`62` playable / `282` total characters, `130` maps, `127` support pairs, `227` scripts, `534` unused assets + `12` ID gaps), interactive Campaign Route Flow, module directory, and Credits. |
| `/walkthrough/` | Illustrated 40-chapter walkthrough (`46` chapters/interludes) with route/act filters, interactive Boss & Recruit portrait pins on chapter maps, clickable `(x,y)` & `(x1,y1)–(x2,y2)` zone highlights + floating mini-map, inline PS1 item & skill sprite icons (`Hellfire`, `Sea Fighter`, etc.), House/Event dialogue popup buttons (`54` spots), cleaned tri-lingual guide prose, localized JA/VI Turn Events, and `SXAEND` Ending Slides gallery. |
| `/maps/` | Interactive pan/zoom chapter & skirmish map viewer (`130` maps, `61` with UDATA/event rosters including `BM02` Enteh/Bartz/Julia/Plum) with `CharacterHoverCard` / `CharacterStatusSheet`, in-place Shop inventories & House/Visit dialogue popups (`86` spots), turn events, and live terrain tooltips. |
| `/characters/` | 6-group `rosterGroup` tabbed directory (`62` Playable Heroes, `56` Bosses, `33` Trial Units, `26` NPCs, `58` Common Enemies, `47` Named No Portrait = `282` total: `268` ROM units + `14` portrait-only Story NPCs) with transparent `BFxxx`/`EFxxx` portraits (Enteh merged with `EF425` Princess Maeve; Martha using `EF546`), `158` personal `UPAL` animated chibi sprites, `CharacterStatusSheet` (`baseStats`, `60/30/12` caps, tri-lingual lore & quotes, `appearances[]` with plain-language `UDATA*` notes, and `dialogueRefs[]`), and unused-dialogue/roster notices. |
| `/regions/` | Interactive Lieberia world map with `GM*.webp` region overlays and kingdom/faction lore (`regions.json`). |
| `/relationships/` | Interactive SVG Support Network Graph (`SLPS_031.77` FO `0xACF84`: `59` records, `127` directional edges) with Faction/Group tabs, cursor-centered mouse-wheel zoom (`0.4x–3.5x`), click-drag pan, and Charisma/Ran's Mirror/Mug aura reference. |
| `/database/` | Tabbed compendium for **Weapons & Magic** (`128`) & **Items & Consumables** (`104`) (`232` items with MIPS-exact `BF801..976` artwork & icons), Classes (`152` with `chibi` sprites & class cards), Skills (`32` with olive-green icons & playable learners), Terrains (`27`), and Shops (`85` with `6 | 9 | 12` per-page pagination & map location links). |
| `/mechanics/` | ROM-verified game mechanics (`9` unit stats, `10` formulas, live Combat & Crit simulator with Awareness nullification, `5` skill modifier groups covering all `32` skills, and `12` special character/mechanics notes). |
| `/mechanics/` | ROM-verified game mechanics (`9` unit stats, `10` formulas, live Combat & Crit simulator with Awareness nullification, `5` skill modifier groups covering all `32` skills, and `12` special character/mechanics notes). |
| `/dialogues/` | Tri-lingual `MB1`/`MG1` script browser (`227` files across Story, Location, Combat & Unused tabs) with localized `title: {en, ja, vi}`, Character Death Quotes, alternating Left/Right PS1 conversation stage (`w-20` speaker portrait columns), Single-language default, and `EN | JP | VN` comparison toggle. |
| `/animations/` | HTML5 Canvas player for verified `>=90`-frame `BUxxx` battle sprites (`530` across `99` `B.BIN` groups), `Uxxx` map units (`175`), and `EFxxx` portrait expressions (`356`). |
| `/secrets/` | Secrets A–G, Party Splits 1–3, Letena/Plum chains, Fort Ligria shopkeeper & no-Ezekiel Letena + Kreiss bypass notices, interactive Map 25 (`BM28`) Buried Desert Treasures (`10` pins), Morse Tower 1F–6F, Secret Shops/Arenas, and ROM Audit. |
| `/unused/` | Truthful Unused Content Explorer (`534` verified `Suspect` / `Stub` entries + `12` ID gaps: `148` Portraits, `118` Units, `33` Maps, `43` Items, `4` Scripts, `176` Events, `12` VFX; `0` active `Standard` files) with empty-stub filter, `5 | 10 | 20` pagination, and lightbox inspector. |

Supports **EN / JA / VI** switching (defaulting to `en`) and `Ctrl+K` global command palette.

## Local Development & Static Build

```powershell
npm install
npm run check
npm run dev
```

Build the static site into `build/` (automatically deployed to GitHub Pages via `.github/workflows/deploy.yml`):

```powershell
# Root build
npm run build

# Subpath build for GitHub Pages (PowerShell)
$env:BASE_PATH = "/TRS-Data"
npm run build
```

Preview the compiled `build/` output locally:

```powershell
python -m http.server 8766 --directory build --bind 127.0.0.1
```

## Data Extraction & Verification

Optimized WebP visuals (`static/assets/`, `14,949` files including `641` TIM-decoded transparent/opaque `BF*.webp` status portraits under `static/assets/sprites/portraits_bf/` and `158` personal `UPAL` hero/boss idle sprite strips under `static/assets/sprites/units_chars/`) and tri-lingual JSON datasets (`static/data/`, `372` files; `145.59 MB` total under `static/`, max single file `static/data/characters.json` `3.96 MB`) power the static wiki, while raw `extracted/`, `unused-report/`, audio renders, and disc/ROM archives remain excluded via `.gitignore`.

To verify all datasets, alignment rates, `BFxxx`/`EFxxx` portraits, TIM index-0 transparency, `baseStats` & stat caps, sprite frame filters, walkthrough/dialogue cleanliness, `unused.json` truthfulness, size budgets, and repo path hygiene:

```powershell
python scripts/verify_data.py
```

Supplementary enrichment scripts under `scripts/` (all idempotent and repo-relative):
- `scripts/sync_story_npcs.py` — Syncs portrait-only Story NPCs and speaker links.
- `scripts/sync_walkthrough_pins.py` — Syncs ROM-verified boss & recruit `(mapX, mapY)` pins onto `static/data/walkthrough.json`.
- `scripts/clean_walkthrough_data.py` — Strips developer/ROM jargon, normalizes `(x1,y1)–(x2,y2)` ranges, enriches JA/VI turn events & event houses, and attaches verified `spotDialogues`.

To regenerate `static/data/` and `static/assets/` from your own legal ROM/patch sources using CLI flags (no local paths are stored in tracked files):

```powershell
python scripts/extract_trilingual_data.py `
  --extracted extracted/base `
  --jp-rom "<path-to-jp-rom.zip>" `
  --en-rom "<path-to-en-patched-rom.zip>" `
  --vn-dir "<path-to-vn-patch-dir>" `
  --unused-dir unused-report `
  --out-data static/data `
  --out-assets static/assets
```

To regenerate `extracted/base/` or `unused-report/` from sibling `../TRS-Remake/`:

```powershell
dotnet run --project src/TRS.Extractor.Cli -- unpack --rom "Tearing Saga (JPN).zip" --out "../TRS-Data/extracted/base" --no-raw
dotnet run --project src/TRS.Extractor.Cli -- media --rom "Tearing Saga (JPN).zip" --out "../TRS-Data/extracted/base"
dotnet run --project src/TRS.Extractor.Cli -- unused-report --rom "Tearing Saga (JPN).zip" --out "../TRS-Data/unused-report"
```

## Documentation

- `docs/DISC_FORMAT.md` — PS1 ISO9660 `MODE2/2352` layout, `.AR` archives, `.TIM`, `/BM1/`, `/U1/`, `/BU/`, `.MES`, and `.XA`/`.STR`/`.SEQ` specs.
- `docs/UNUSED_CONTENT.md` — Unused-content scanner methodology and findings.
- `docs/analytics/` — Reverse-engineering notes and format indexes.

## Credits

- **Original Game:** *TearRing Saga: Yutona Heroes War Chronicles* (`SLPS_031.77`, PS1) by Tirnanog / Enterbrain.
- **English Translation Patch (v1.04):** **Aethin** (`serenesforest.net`) — [TearRing Saga New Translation Finished (v1.04)](https://forums.serenesforest.net/topic/53111-tearring-saga-new-translation-finished-v104/)
- **Vietnamese Translation Patch:** **Sufami** — [Vietnamese Localization Post (SuperFamicom65816)](https://www.facebook.com/SuperFamicom65816/posts/tear-ring-saga-t%C3%AAn-ban-%C4%91%E1%BA%A7u-l%C3%A0-emblem-saga-%C4%91%C6%B0%E1%BB%A3c-r%E1%BA%A5t-nhi%E1%BB%81u-tay-ch%C6%A1i-game-vi%E1%BB%87t-nam/407995081814809/)
- **Community Contributor & Fact-Checker:** **Nam Nguyen** ([Facebook](https://www.facebook.com/nam.nguyen.731430/)) — Helped verify and correct Secrets & Events guides: Party Split 2 item routing (Meriel/Rishel `*Aura Rain`, Vega `*Lukuud`), Shigen's Sierra rescue & White Star mechanics, sequential Weapon/Item Crafting houses, Fort Ligria shopkeeper rejoin & the no-Ezekiel Letena + Kreiss bypass trick, and the Julia & Garo by the Sea choice (After Map 3).
