# TearRing Saga (`SLPS_031.77`) Reverse-Engineering Index

Structured following the evidence-tier and addressing standards of `ss-park-0930/tearing-saga-series-publish/analysis-guide`.

## Evidence Status Legend

- `[FACT]` — Verified deterministically (checksum, header bytes, cross-referenced tables, or visual PNG inspection).
- `[OBSERVED]` — Directly seen in raw bytes or extracted output; semantics partially mapped.
- `[LIKELY]` — Strong alignment across multiple files; awaiting MIPS disassembly verification.
- `[HYPOTHESIS]` — Provisional model with falsifiable next experiment.

## Documents

- [disc/targets.md](disc/targets.md) — Canonical PS1 disc target metadata, sector math, and `PS-X EXE` memory layout.
- [formats/ui-and-sprites.md](formats/ui-and-sprites.md) — Verified `[FACT]` mappings between `UDATA*.DAT` class IDs, `/U1/` sprites, `/I1/` `WINTIM` UI assets, title graphics, terrain cards, and phase banners.
