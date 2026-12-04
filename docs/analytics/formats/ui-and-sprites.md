---
schema_version: 1
title: PS1 UI Assets, Terrain Cards & Unit Class Sprite Mappings
document_status: verified
platform: ps1
---

# PS1 UI Assets & Unit Sprite Mappings

## `[FACT]` `UDATA*.DAT` Class ID -> `/U1/` Map Sprite Mapping

- **Evidence 1 (`FO:0x5E` inside 100-byte `/GU/UDATA*.DAT` record):**
  - `UDATA01.DAT` (Start party) records contain class IDs `0x43` (`67` = Runan Lord), `0x09` (`9` = Rook Knight: Kreiss/Arkis), and `0x66` (`102` = Pirate: Garo).
  - `/I1/UDATA01.AR` contains exact matching preloaded sprite pack entries: `u009s.ar`, `u067s.ar`, `u102s.ar`.
- **Evidence 2 (`UDATA02.DAT` vs `/I1/UDATA02.AR`):**
  - `UDATA02.DAT` (Chapter 1 enemies) records contain class IDs `0x64` (`100` = Sword Brigand), `0x65` (`101` = Axe Brigand), `0x68` (`104` = Boss Brigand).
  - `/I1/UDATA02.AR` contains exact matching sprite pack entries: `u100s.ar`, `u101s.ar`, `u104s.ar`.
- **Visual Verification:** `U067/s_d.png` = brown-haired Runan in blue/gold cape; `U009/s_d.png` = mounted knight; `U102/s_d.png` = striped pirate Garo; `U100/s_d.png` = sword raider.

## `[FACT]` `/I1/` PS1 UI & Screen Asset Inventory

- **Window & HUD Kit (`/I1/WINTIM.AR` + `WINTIM1–4.AR`):**
  - `waku.tim` (`48x48` 4bpp): Window border 9-slice frame (`waku-1.tim` `36x36` variant).
  - `back.tim` (`64x64`), `back2.tim` (`72x72`): Translucent blue-navy window fill textures.
  - `map-kado.tim` (`64x64`): Animated corner brackets for the tactical map tile cursor.
  - `tairyoku.tim` (`76x7`), `tairyok2.tim` (`76x7`): Unit HP bar frame & fill.
  - `fukidasi.tim` (`64x48`), `fuki-2.tim`: Dialogue speech bubble corner & tail pieces.
  - `pala-1.tim` (`84x25`): Stat bar / gauge headers.
  - `messe.tim` (`48x48`), `tikei.tim` (`48x48`): Battle message & terrain box plates.
- **Terrain Preview Cards & Mini-Icons (`/I1/WINTIM1F.AR`):**
  - `01_heici.tim` (Plains), `02_sogen.tim` (Grass), `03_mici.tim` (Road), `04_hasi.tim` (Bridge), `05_doktu.tim` (Poison Swamp), `06_yuka.tim` (Floor), `07_kidan.tim` (Stairs), `08_mori.tim` (Forest), `10_kawa.tim` (River), `11_asase.tim` (Shallow/Beach), `12_yama.tim` (Mountain), `13_gake.tim` (Cliff), `14_areci.tim` (Wasteland), `15_umi.tim` (Sea), `16_snaci.tim` (Desert), `17_numa.tim` (Swamp), `18_jheki.tim` (Wall), `19_tou.tim` (Fort/Tower).
  - `aicon.tim`, `num16.tim`: Action/weapon icons and crisp 16px pixel numerals.
- **Phase & Objective Banners (`/I1/`):**
  - `PLTURN.TIM`, `ENTURN.TIM`, `PL1TURN.TIM`, `PL2TURN.TIM`, `SEIATU.TIM`, `SENMETU.TIM`, `GEKIHA.TIM`, `SHOUBU.TIM`, `TOUKOU.TIM`.
- **Title & Online Duel UI (`/I1/`):**
  - `01RYU.TIM` (`320x480` title dragon illustration) + `OPENING.AR` (`prr_bg1/2`, `prr_ji1/2/3`).
  - `TAISEN.AR` (`ebg_16.tim`, `batoru.tim`, `dekki.tim`, `icon.tim`, `loading.tim`) — 2-Player VS Duel menu graphics!
- **Map Overlays (`/BM1/BMAPCOM.AR`):**
  - `axe.tim`, `bow.tim`, `door.tim`, `lance.tim`, `map_hata.tim` (flag), `minirogo.tim`, `takara.tim` (treasure chest).
