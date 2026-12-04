# PS1 Disc Format Notes (`SLPS_031.77` / `TEARRINGSAGA`)

Observed directly from the clean Japanese `MODE2/2352` disc image (`Yutona Eiyuu Senki - TearRingSaga (Japan).bin`, 594,054,048 bytes, 252,574 sectors, volume ID `TEARRINGSAGA`).

## 1. ISO9660 & Sector Framing

- **Track Format:** `MODE2/2352`
- **Sector Layout:** Each 2352-byte sector contains a 24-byte sync/header/XA-subheader prefix followed by **2048 bytes** of ISO9660 user data (`offset = lba * 2352 + 24`).
- **PVD:** Located at LBA `16`; Root Directory at LBA `22` (size `2048`).
- **Total Files:** 7,526 files across 22 directories (plus root `/`).
- **`SYSTEM.CNF`:**
  - `BOOT = cdrom:\SLPS_031.77;1`
  - `TCB = 4`, `EVENT = 16`, `STACK = 0X801FFF00`

## 2. Disc Directory Map

| Directory | Files | Size | Primary Formats | Role |
|---|---:|---:|---|---|
| `/` | 12 | 2.90 MB | `.77`, `.BIN`, `.FAT`, `.DAT` | `SLPS_031.77` PS-X EXE (776 KB), `EMBLEM.FAT` (200 KB), overlays/tables (`B/E/G/H/J/T.BIN`), `TMP.CTI`, `LICENSEJ.DAT` |
| `/BM1/` | 132 | 23.38 MB | `.AR` | 130 battle maps (`BM00.AR`–`BM206.AR`, non-contiguous IDs) + `BMAPCOM.AR` + `WPNPAL.AR` |
| `/BBG/` | 936 | 43.62 MB | `.AR` | Battle background layers (`BG*P*.AR`, `BG*EP*.AR`, `BG*SP*.AR`) |
| `/BT/` | 108 | 3.43 MB | `.TIM` | Map/battle background graphics (`MBG*.TIM`) |
| `/BU1/`, `/BU2/`, `/BU3/`, `/SG/` | 622 × 4 | 99.56 MB | `.ARS`, `.AR`, `.ART`, `.ARI` | Battle unit animation scripts, frame tables, textures, and metadata (`BU0`–`BU624`) |
| `/U1/` | 1,490 | 16.34 MB | `.AR` | Map unit sprites (`U000`–`U340`: 8 directions + Move `M` + Stand `S`, containing `.agd` + `.tim`) |
| `/IE1/` | 356 | 11.58 MB | `.AR` | Magic, skill, and hit VFX (`EF000.AR`–`EF355.AR`) |
| `/EM1/` | 641 | 2.84 MB | `.TIM` | Character bust/face portraits (`BF000.TIM`–`BF640.TIM`, 64×64 8bpp) |
| `/SB/` | 254 | 0.15 MB | `.TIM` | Unit CLUT palettes (`UPAL001.TIM`–`UPAL254.TIM`, 608 bytes each) |
| `/EBG/` | 146 | 9.40 MB | `.TIM`, `.AR` | Event & battle backgrounds (`BTL_BG*`, `EBG*`, `OPBG*.AR`) |
| `/E/` | 42 | 0.98 MB | `.TIM`, `.AR`, `.DAT` | `DMBG_11`–`DMBG_64`, `DMFT_01–02`, `EVENT1–10.AR`, `EVINIT.DAT` |
| `/G/` | 29 | 5.55 MB | `.AR`, `.TIM` | World map (`AMAP.AR`, `GM00–32[R].AR`, `OVERVIEW.TIM`, `PLACE.TIM`, `POSNAME.AR`, `SPBJ.AR`) |
| `/GU/` | 223 | 0.21 MB | `.DAT` | `TEAMDT.DAT` (2,652 B) + `UDATA00.DAT`–`UDATA221.DAT` (300 B each) |
| `/I1/` | 272 | 8.88 MB | `.AR`, `.TIM` | UI, menus, title screen (`ARSPACK.AR`), cut-ins (`01RYU.TIM`, etc.) |
| `/M/` | 1 | 0.01 MB | `.AR` | `ITEMEXP.AR` (232 numbered entries) |
| `/MB1/` | 156 | 7.70 MB | `.MES` | Battle/map dialogue & event scripts (`ESMD` header) |
| `/MG1/` | 71 | 3.59 MB | `.MES` | World map & global event scripts (`ESMD` header) |
| `/S/` | 164 | 192.65 MB | `.AR`, `.XA`, `.VH`/`.VB`, `.000` | Audio (`BGM*.AR` SEQ, 4 soundbanks `BGM99/EMBLEMS/EVENT/SE_ALL`, 39 `.XA` streams) |
| `/MOV/` | 4 | 13.70 MB | `.STR` | PS1 FMV cutscenes (`OPENING.STR`, `EVMOV1–3.STR`) |
| `/Z/` | 1 | 40.00 MB | `.DAT` | `NULL.DAT` (40 MB disc padding) |

## 3. Verified Container Formats

### `.AR` / `.ARS` / `.ART` / `.ARI` Archive
Used uniformly across `/BM1/`, `/BBG/`, `/BU1–3/`, `/SG/`, `/U1/`, `/IE1/`, `/G/`, `/I1/`, `/M/`, `/S/`, `/E/`, `/EBG/`.

```text
0x00  uint32  count
0x04  Entry[count]  (24 bytes each):
        +0x00  uint32  offset   (byte offset from start of archive)
        +0x04  uint32  size     (payload size in bytes)
        +0x08  char[16] name    (null-terminated ASCII)
```

### Sony PS1 `.TIM` Image + TRS Quirk
- Magic: `0x00000010`
- Flags (`uint32` at `+0x04`):
  - `bppCode = flags & 0x03`: `0` = 4bpp, `1` = 8bpp, `2` = 16bpp ABGR1555, `3` = 24bpp RGB888
  - `hasClut = (flags & 0x08) != 0`
- **Important TRS Quirk (`/EBG/EBG*.TIM`, `/SB/UPAL*.TIM`):**
  The image block's `len` field (`uint32` right after CLUT) stores only the raw pixel byte count (`65536` for `EBG001.TIM`, `64` for `UPAL001.TIM`) instead of `12 + pixelBytes`. Always determine pixel byte count from `imgWidthHalfwords * 2 * imgHeight` rather than `imgBlockLen - 12`.

### Battle Map Archives (`/BM1/BM*.AR`)
Typical contents (e.g. `BM00.AR`, 42 entries; `BM01.AR`, 54 entries):
- `MA.BD`: 20-byte header (`uint32 pixelWidth, pixelHeight, tilesX, tilesY, tileCount`), followed by `tileCount * 8`-byte tile records (`byte[0] & 0x3F` = terrain ID `0x00`–`0x1A`; `byte[0] & 0xC0` = interactive/event flags; bytes `1..7` = auxiliary flags/elevation).
- `MS.BD`: `tileCount * 1`-byte per-tile script/region IDs.
- `MO.BD`: Array of 18-byte map object/sprite placement records (`byte type, byte id, ushort x, ushort y, ...`).
- `CP.BD`, `MI.BD`: Map camera/path/aux tables.
- `MOPT.TIM`: Minimap / overview palette & thumbnail TIM.
- `tRRCC.tim` + `cRRCC.tim`: Stitched map background tiles in `160x80` pixel chunks (`RR` = chunk row `00..`, `CC` = chunk column `00..`):
  - `tRRCC.tim`: 4bpp TIM (`raw=40x80` -> `160x80` px) holding a `10 x 5` grid of `16x16` pixel tiles.
  - `cRRCC.tim`: 16bpp TIM (`raw=32x25`), containing `50` 16-color ABGR1555 CLUT palettes in row-major order (`palIdx = tileY * 10 + tileX`) paired 1:1 with the `10 x 5` tiles in `tRRCC.tim`.

### Units & Rosters (`/GU/`)
- `TEAMDT.DAT`: `78` records × `34` bytes (`ushort teamId, ushort gold, ushort flags, char[28] udataFileName`).
- `UDATA*.DAT`: Variable counts of `100`-byte unit deployment records (files of `100` zero bytes are unused slots).

### Audio (`/S/`)
- `BGM*.AR`: `.AR` archive containing Sony PS1 `pQES` v1 `.seq` sequences (`uint16 BE` TPQN at `+8`, 3-byte BE tempo at `+10`, MIDI event stream at `+15`).
- `*.VH` + `*.VB`: Sony PS1 VAB soundbanks (`pBAV` header with 256-entry VAG size table at `32 + 128*16 + ps*16*32`, paired with 16-byte PSX S-ADPCM blocks in `.VB`).

### Text & Script Containers (`/MB1/`, `/MG1/`, `/M/ITEMEXP.AR`)
- `.MES` files start with magic `ESMD` (`45 53 4D 44`) and use a custom 1-byte/multi-byte glyph encoding rather than standard Shift-JIS (to be decoded in Milestone 1).

### `/EBG/` Background Texture Packing (`EBG*.TIM`, `BTL_BG*.TIM`)
- Visual inspection of rendered `/EBG/EBG001.TIM` and `/EBG/BTL_BG00.TIM` shows these 256×256 8bpp TIMs store **16×16 deduplicated VRAM tiles** rather than a flat linear picture; reassembling full 320×240 screens requires the companion tilemap indices (to be decoded in Milestone 1/4).
- By contrast, `/BT/MBG*.TIM` (256×128) and `/E/DMBG_*.TIM` are flat linear backgrounds directly viewable as PNGs.
