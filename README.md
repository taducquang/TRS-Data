# TRS-Data

Tri-lingual (**English / Japanese / Vietnamese**) ROM-verified wiki, interactive reference, and binary data archive for **TearRing Saga: Yutona Heroes War Chronicles** (`SLPS_031.77`, PS1), built with **SvelteKit**, **Tailwind CSS v4**, and **Tailkit** (`@sveltejs/adapter-static`) in the warm **PS1 Olive-Gold & Antique Parchment** aesthetic (`#e4d8b4` / `#f6efd9` / `#c89a3c` / `#6e440c`, beveled parchment-gold top navigation bar).

## Wiki Routes

| Route | Description |
|---|---|
| `/` | Wiki Home Hub with title backdrop, archive KPIs, interactive Campaign Route Flow, and module directory. |
| `/walkthrough/` | Illustrated 40-chapter walkthrough (`46` chapters/interludes) with route/act filters, single-highlight sticky sidebar, cleaned prose, uniform CSS Grid **Featured Allies & Recruits** and **Chapter Bosses** cards (`CharacterHoverCard` / `CharacterStatusSheet`), in-place `DialogueModal` script popups, and `SXAEND` Ending Slides gallery. |
| `/maps/` | Interactive pan/zoom chapter & skirmish map viewer (`130` maps) with UDATA unit spawns (`CharacterHoverCard` / `CharacterStatusSheet`), interactive spots, turn events, in-place `DialogueModal` popups, and live terrain tooltips. |
| `/characters/` | Role-tabbed `268`-character directory (`62` Playable Heroes, Bosses, NPCs) with transparent ROM-decoded `BFxxx` status portraits (`641` `/EM1/BF*.TIM` with CLUT index-0 transparency), `EFxxx` talking portraits, `CharacterStatusSheet` (`baseStats`, `HP / 60`, `Luck / 30`, `Move / 12`, multi-portrait switcher including Zieg `BF029`/`BF044`, Runan `BF499`, Holmes `BF214`, generic `BF501..652` enemy cards, human-readable `appearances[]`, and cross-indexed `dialogueRefs[]` opening `DialogueModal`). |
| `/regions/` | Interactive Lieberia world map with `GM*.webp` region overlays, kingdom/faction lore, and `TEAMDT.DAT` (`78` teams). |
| `/relationships/` | Interactive SVG Support Network Graph (`SLPS_031.77` FO `0xACF84`: `59` records, `127` directional edges) with Faction/Group tabs, cursor-centered mouse-wheel zoom (`0.4x–3.5x`), click-drag pan, and Charisma/Ran's Mirror/Mug aura reference. |
| `/database/` | Tabbed compendium for Items/Weapons (`232` with `176` `BF801..976` full-color PS1 artwork), Classes (`152` with `124` `BF501..652` class portraits + `classBaseHp`/`60/30/12` caps), Skills (`32` + learner index), Terrains (`27`), and Shops (`85`). |
| `/dialogues/` | Tri-lingual `MB1`/`MG1` script browser (`227` files) with localized `title: {en, ja, vi}` grouped cleanly, alternating Left/Right PS1 conversation stage (`turns[]` aligned with `w-20` speaker portrait columns), Single-language default, and `EN | JA | VN` comparison toggle. |
| `/animations/` | HTML5 Canvas player for verified `>=90`-frame `BUxxx` battle sprites (`530`), `Uxxx` map units (`175`), and `EFxxx` portrait expressions (`356`). |
| `/secrets/` | Secrets A–G, Party Splits 1–3, Leteena/Plum chains, Morse Tower 1F–6F, Secret Shops/Arenas, and ROM & Ghidra audit notes. |
| `/unused/` | Truthful Unused Content Explorer (`627` verified `Suspect` / `Stub` entries + `12` ID gaps; `0` active `Standard` files or active `BF214`/`BF499`/`BF501..652`/`BF801..976` portraits) with reason/category filters and lightbox inspector. |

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

Optimized WebP visuals (`static/assets/`, `132.17 MB`, including `641` TIM-decoded transparent/opaque `BF*.webp` status portraits under `static/assets/sprites/portraits_bf/`) and tri-lingual JSON datasets (`static/data/`, `13.07 MB`; `145.24 MB` total under `static/`, max single file `static/data/characters.json` `2.51 MB`) power the static wiki, while raw `extracted/`, `unused-report/`, audio renders, and disc/ROM archives remain excluded via `.gitignore`.

To verify all datasets, alignment rates, `BFxxx`/`EFxxx` portraits, TIM index-0 transparency, `baseStats` & stat caps, sprite frame filters, walkthrough/dialogue cleanliness, `unused.json` truthfulness, size budgets, and repo path hygiene:

```powershell
python scripts/verify_data.py
```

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
