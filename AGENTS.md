# AGENTS.md

Guidance for coding agents working in `TRS-Data`.

## Purpose & Overview

- **Mission:** Structured **tri-lingual (EN / JA / VI) archive, wiki, and visual reference** for *TearRing Saga: Yutona Heroes War Chronicles* (`SLPS_031.77`, PS1), built with **SvelteKit**, **Tailwind CSS v4**, and **Tailkit** components.
- **Read-Only Reference Role:** This workspace houses game data, the SvelteKit static wiki, and reverse-engineering documentation. The companion game engine lives in sibling `../TRS-Remake/`, which discovers and reads `extracted/base/` and `unused-report/` automatically (or via `TRS_DATA_DIR`).
- **GitHub Pages Static Bundle:** Optimized WebP visuals under `static/assets/` (`132.17 MB`+, `15,640` files including `641` TIM-decoded `BF*.webp` status portraits under `static/assets/sprites/portraits_bf/` and the `256×256` olive-green PS1 skill icon sheet `static/assets/ui/icons/skills_sheet.webp`) alongside ROM-verified JSON datasets under `static/data/` (`371` files; `145.31 MB` total `static/`, max single file `static/data/characters.json` `2.58 MB`) power the GitHub Pages static build (`.github/workflows/deploy.yml`). Raw `extracted/`, `unused-report/`, audio renders, and disc/ROM archives are excluded from git via `.gitignore`.
- **Strict Repo Hygiene:** Never include absolute local filesystem paths, Windows drive letters, local file URI schemes, user home directories, or local agent metadata directories in any tracked source, script, config, or documentation file. Always use repo-relative paths or CLI flags/environment variables.

## Directory Layout

- `src/` — SvelteKit + Tailwind CSS v4 + Tailkit wiki application:
  - `src/app.html`, `src/app.css` — Single **Warm PS1 Olive-Gold & Antique Parchment** theme (`#e4d8b4` parchment ground, `#f6efd9` / `#eee4c4` scroll panels, `#b8a567` / `#c89a3c` olive-gold frames & active accents, `#6e440c` headings, `#2b1e10` ink; `#e6dcba` -> `#d6c797` beveled parchment-gold top navigation bar; zero dark/black menus or dark theme toggle).
  - `src/lib/` — Shared TypeScript types (`types.ts`), tri-lingual i18n store (`stores/i18n.svelte.ts` defaulting to `en`, supporting `en` / `ja` / `vi`), theme store (`stores/theme.svelte.ts` fixed to classic parchment), asset/icon helpers (`utils/assets.ts`, `utils/icons.ts` with `skillIconStyle`), and shared components (`AppShell.svelte`, `CommandPalette.svelte`, `DataTable.svelte`, `PortraitBox.svelte` with `transparentBg` support, `SkillBadge.svelte` with PS1 olive-green icon & viewport-clamped explanation popover, `CharacterStatusSheet.svelte` with single top Close bar, full green HP bar + `Max Cap 60`, Innate & Level-Up skills, `Class & Promotion` for playable heroes / `Map Encounters` for non-playable units, and `Dialogues` tab, `CharacterHoverCard.svelte` viewport-clamped `position: fixed` popover, `DialogueModal.svelte`, `MapViewerCanvas.svelte`, `SupportGraph.svelte` faction tabs + wheel zoom + pan, `BattleAnimPlayer.svelte`, `MapSpritePlayer.svelte`).
  - `src/routes/` — 11 prerendered static routes (`trailingSlash = 'always'`):
    1. `/` — Wiki Home Hub (parchment hero banner, summary cards, interactive Campaign Route Flow, module directory)
    2. `/walkthrough/` — 40-Chapter Walkthrough (`46` entries, route/act filters, single-highlight sticky sidebar, cleaned human-readable prose, uniform CSS Grid `recruits` & `bosses` hoverable cards opening `CharacterStatusSheet`, in-place `DialogueModal` script popups, Ending Slides gallery)
    3. `/maps/` — Interactive Pan/Zoom Map Viewer (`130` maps, UDATA spawns with `CharacterHoverCard` / `CharacterStatusSheet`, interactive spots, hover terrain tooltip, in-place `DialogueModal` popup, `?id=BMxx`)
    4. `/characters/` — Role-tabbed Roster (`62` Playable Heroes + Bosses + NPCs, `268` total) with transparent `BFxxx` primary portraits (`220` chars) + `EFxxx` `talkPortraitPath` (`181` chars), `maxHpCap: 60` / `luckCap: 30` / `movCap: 12`, multi-portrait switcher (Zieg `BF029` / `BF044`, Runan `+BF499`, Holmes `+BF214`, generic `BF501..652` enemy class cards), human-readable `appearances[]`, and cross-indexed `dialogueRefs[]` (`124` chars)
    5. `/regions/` — Interactive Lieberia World Map, region overlays (`GM*.webp`), Kingdoms/Factions (`regions.json`, `teams.json`)
    6. `/relationships/` — Interactive Support Network Graph (`0xACF84` `59` records / `127` directional edges) with Faction/Group tabs, cursor-centered mouse-wheel zoom (`0.4x–3.5x`), click-drag pan, and `?char=<id>`
    7. `/database/` — Tabbed Compendium (Items `232` with `176` `BF801..976` full-color PS1 artwork, Classes `152` with `110` non-placeholder `BF501..652` class cards + `classBaseHp`/`60/30/12` caps, Skills `32` with default List/Cards toggle & `skills_sheet.webp` olive-green PS1 icons, Terrains `27`, Shops `85`)
    8. `/dialogues/` — Tri-lingual `MB1`/`MG1` Dialogue Browser (`227` files with `0` `□` / `0` `[G:` via `mes_glyph_map.json`, localized `title: {en, ja, vi}` grouped cleanly, alternating Left/Right PS1 conversation stage with aligned `w-20` speaker portraits, Single/Compare toggle, `?file=...`)
    9. `/animations/` — HTML5 Canvas Battle Sprite (`530` verified `>=90`-frame `BUxxx`), Map Unit (`175` `Uxxx`), & Portrait Expression (`356` `EFxxx`) Player
    10. `/secrets/` — Secrets A–G, Party Splits 1–3, Leteena/Plum chains, Morse Tower 1F–6F, Secret Shops/Arenas, ROM & Ghidra Audit
    11. `/unused/` — Unused Content Explorer (`627` verified `Suspect`/`Stub` items + `12` ID gaps from `unused.json`; `0` active `Standard` files or active `BF214`/`BF499`/`BF501..652`/`BF801..976` portraits)
- `static/data/` — Web-ready ROM-verified JSON datasets (`characters.json`, `classes.json`, `items.json`, `skills.json`, `terrains.json`, `shops.json`, `teams.json`, `relationships.json`, `regions.json`, `walkthrough.json`, `animations.json`, `unused.json`, `maps/*.json`, `dialogues/files/*.json`).
- `static/assets/` — Optimized WebP maps, `EFxxx` & `BFxxx` (`sprites/portraits_bf/`) portraits, battle/unit sprites, battle backgrounds, world overlays, item icon sheets, ending slides, and unused-report visuals.
- `scripts/` — Data extraction & verification tooling:
  - `extract_trilingual_data.py` — Decodes `/EM1/BF*.TIM` (CLUT index-0 transparency) and `/I1/WINTIM.AR` olive-green skill icons (`skills_sheet.webp`) directly from JP ROM, filters `BF533`-matching X-box class placeholders, resolves `1,751` JA glyph hashes (`mes_glyph_map.json`), extracts EN/JA/VI datasets (`UDATA` `baseStats`, `60/30/12` caps, structured `promotion` & `joinInfo`, localized `appearances[]`, `dialogueRefs[]`, `turns[]`, cleaned `walkthrough.json`, filtered `unused.json`) and converts visual assets to WebP.
  - `verify_data.py` — Verifies tri-lingual coverage, `>90%` dialogue alignment with `0` opcode leaks and `0` `□` / `[G:` JA placeholders, `62/62` playable `promotion`/`joinInfo` & `BF`/`EF` portraits (transparency + zero X-box class placeholders), `skills_sheet.webp` & `32/32` `iconIndex`, Zieg/Runan/Holmes/Bandit/Gram Soldier rules, `0xACF84` counts, `>=90`-frame `BUxxx` filter, `0` walkthrough jargon, `0` `Standard` or active portrait leaks in `unused.json`, `<250 MB` static size budget, and zero hardcoded local paths.
- `docs/` — Disc structure, format notes, and reverse-engineering references (`DISC_FORMAT.md`, `UNUSED_CONTENT.md`, `analytics/`).
- `unused-report/` — Local standalone offline HTML Unused Content Explorer (git-ignored raw/offline dump).
- `extracted/base/` — Complete deterministic extraction of `SLPS_031.77` consumed by `scripts/extract_trilingual_data.py` and sibling `../TRS-Remake/` (git-ignored).

## Verified ROM Data Ground Truth & Critical Pitfalls

- **Authoritative ROM Tables:** Live in `extracted/base/data/slps_tables.json` and `extracted/base/data/rosters/UDATA*.json` (`isZeroStub: false`).
  - `charNames` (`268` entries) and `classes` (`152` entries) use **1-based IDs** indexing `0xAA060 + charId * 16` and `0xA9328 + classId * 16`.
  - `terrainEntries` (`27` entries) live at FO `0xA0B08` with a 15-byte inline stride (distinct from the 22-entry location-spot `terrainNames` at `0xA3824`).
- **Portrait IDs vs Character IDs (`\x00P\x02<u16>`):** Dialogue `\x00P\x02<u16>` opcodes encode **Portrait IDs (`imgId` -> `EFxxx`/`BFxxx`)**, never `charId`. `extract_trilingual_data.py` builds `imgId -> charId` from `UDATA*.json` plus story speaker entries (e.g., `EF498` -> Runan, `EF132` -> Eugen, `EF333` -> Sasha), collects `BFxxx` primary status avatars + `EFxxx` dialogue portraits (e.g., Zieg `id=12` uses `BF029` `Zieg` primary + `BF044` `Dark Knight`; Runan `+BF499`; Holmes `+BF214`), and maps generic `imgId == 0` units to `BF(500 + classId)` cards.
- **Support / Relationship Table (`0xACF84`):** `SLPS_031.77` FO `0xACF84` stores `59` target records and `127` directional supporter edges (`+3%` to `+15%`, 3-tile range), enriched with ROM-grounded `type`/`relationType` (`lover`, `sibling`, `family`, `retainer`, `comrade`, `rival`), alongside Charisma (`skillId: 23`), Ran's Mirror (`itemId: 202`), and Mug (`skillId: 18`) aura data.
- **Battle Sprites (`BUxxx`):** Directories under `extracted/base/sprites/battle/` with `<30` frames (e.g., `BU001`, `BU015`) are class block headers, **not** combat animations. `static/data/animations.json` strictly filters to verified `>=90`-frame `BUxxx` directories (`530` sprites, min `98` frames).
- **Battle Animation Scripts:** `M0_0` = idle, `M0_1` = run/recoil, `M0_4` = dodge, `M1_0` = attack, `M1_1` = crit, `M1_8` = special; `M2_*` are VFX/slash overlays.
- **Verified PS1 Audio Mapping (`extracted/base/audio/`):**
  - `SXA5_ch0` = Title (*Tapestry*), `SXA5_ch1` = Prologue
  - `BGM01` / `BGM12` = Player Phase, `BGM54_1` = Enemy Phase, `BGM54_2` = Normal Combat, `BGM54_3` = Boss Combat
  - `BGM42` = Interlude / Prep, `BGM19` = Town / Shop / Victory, `BGM99` = Arena / VS rock
- **i18n & Theme Defaults:** UI and datasets support `en`, `ja`, and `vi` (default `en`, persisted in `localStorage`). Styling uses the single **Warm PS1 Olive-Gold & Antique Parchment** theme (`#e4d8b4` / `#f6efd9` / `#c89a3c` / `#6e440c`).

## Development, Build & Regeneration

```powershell
# Install dependencies & type-check
npm install
npm run check

# Verify extracted static/data/ & repo hygiene
python scripts/verify_data.py

# Local dev server & static builds
npm run dev
npm run build

# GitHub Pages subpath build (PowerShell)
$env:BASE_PATH = "/TRS-Data"
npm run build
```

To regenerate `static/data/` and `static/assets/` via `scripts/extract_trilingual_data.py`, pass all source ROM/patch paths via CLI flags (never hardcode local paths in tracked files):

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

To regenerate `extracted/base/` or `unused-report/` from a clean Japanese `SLPS_031.77` ROM, run `TRS.Extractor.Cli` in sibling `../TRS-Remake/`:
- `dotnet run --project src/TRS.Extractor.Cli -- unpack --rom "Tearing Saga (JPN).zip" --out "../TRS-Data/extracted/base" --no-raw`
- `dotnet run --project src/TRS.Extractor.Cli -- media --rom "Tearing Saga (JPN).zip" --out "../TRS-Data/extracted/base"`
- `dotnet run --project src/TRS.Extractor.Cli -- unused-report --rom "Tearing Saga (JPN).zip" --out "../TRS-Data/unused-report"`
