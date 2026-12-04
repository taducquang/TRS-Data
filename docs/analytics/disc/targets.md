---
schema_version: 1
title: Disc Target & Executable Layout
document_status: verified
platform: ps1
---

# Disc Target & Executable Layout (`SLPS_031.77`)

## Primary Target

- **Game:** TearRing Saga: Yutona Heroes War Chronicles (`TEARRINGSAGA`)
- **Platform:** PlayStation (PS1)
- **Region / Serial:** NTSC-J / `SLPS_031.77`
- **Media:** `MODE2/2352` `.bin`/`.cue` (`252,574` sectors, `594,054,048` bytes)
- **Main Executable:** `/SLPS_031.77` (`776,192` bytes)
  - **SHA-256:** `95926fa15a00b57089ca0ef62fdaa6d94eefc6afe692140bea035050fe969e0b`
  - **Header (`FO:0x00..0x30`):** `[FACT]` `Magic = "PS-X EXE"`, `PC = VA:0x8009add0`, `LoadAddr = VA:0x80010000`, `TextSize = 774,144` bytes.
  - **Address Conversion:** `FO = VA - 0x80010000 + 0x800` (valid within main executable body).

## Sector & Container Addressing

- `[FACT]` Raw disc offset: `DO = (LBA * 2352) + 24` for 2048-byte ISO9660 user sector payload.
- `[FACT]` Total ISO9660 entries: `7,526` files across `22` directories plus root `/`.
- `[FACT]` Root overlays: `B.BIN` (`486,465` B), `E.BIN` (`18,728` B), `G.BIN` (`171,308` B, contains `tgbattle.c` strings), `H.BIN` (`65,652` B), `J.BIN` (`467,645` B), `T.BIN` (`33,248` B).
