// Small NES core for the FF1 tests (driven from Python, see nes.py).
// CPU: all official 6502 instructions with cycle counts. PPU: one line at a
// time, with the real v/t scroll registers, 8x8 sprites, 8 per line. Mappers:
// MMC1 as the original game uses it (16 KB at $8000, last bank fixed) and MMC3
// (PRG banks only, CHR RAM in order, no IRQ). No sound.
#include <cstdint>
#include <cstring>
#include <cstdlib>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;

struct Trap { u16 pc; int bank; u32 hits; };
struct Hit { u32 trap, frame; u8 a, x, y, p, s; };

struct Nes {
  u8 ram[0x800], wram[0x2000], chr[0x2000], nt[0x1000], pal[32], oam[256];
  u8 *prg; u32 prgsize; int mapper;
  u8 a, x, y, s, p; u16 pc; u64 cyc; bool nmi, jam;
  u8 r2000, r2001, r2002, oamaddr, rdbuf, fx; u16 v, t; bool w;
  int line; double dot; u64 linecyc; u32 frame;
  u8 mm1sr, mm1n, mm1[4], mm3sel, mm3[8]; int mirror;
  u8 joy, joysh; bool strobe;
  u8 fb[256 * 240]; bool render;
  // checks
  u32 badvram; u16 badpc; u8 badbank;       // $2007 used while the screen is drawn
  u32 romwr;                                 // writes to ROM that are no bank switch
  u8 rd[0x10000], wr[0x10000]; bool watch; u16 wrpc[0x10000]; u8 wrbank[0x10000];
  Trap traps[256]; int ntraps; Hit hits[65536]; u32 nhits; u8 trapmap[0x10000];
  u16 stop; int stopbank; bool stopon, stopped;
  const u16 *dice; int ndice, dpos, dbank; u16 dpc;
  u16 ring[256]; u8 ringp;

  int bank8() { return mapper == 4 ? (mm3[6] >> 1) & (prgsize / 0x4000 - 1) : mm1[3] & 15; }
  u8 prgr(u16 ad) {
    u32 n = prgsize;
    if (mapper == 4) {
      u32 b8 = n / 0x2000, b;
      bool sw = mm3sel & 0x40;
      switch ((ad >> 13) & 3) {
        case 0: b = sw ? b8 - 2 : mm3[6]; break;
        case 1: b = mm3[7]; break;
        case 2: b = sw ? mm3[6] : b8 - 2; break;
        default: b = b8 - 1;
      }
      return prg[(b & (b8 - 1)) * 0x2000 + (ad & 0x1FFF)];
    }
    if (ad >= 0xC000) return prg[n - 0x4000 + (ad & 0x3FFF)];
    return prg[(mm1[3] & 15) * 0x4000 + (ad & 0x3FFF)];
  }
  u16 ntad(u16 ad) { ad &= 0xFFF; return mirror ? ((ad >> 1) & 0x400) | (ad & 0x3FF) : ad & 0x7FF; }
  u8 vr(u16 ad) { ad &= 0x3FFF; if (ad < 0x2000) return chr[ad]; if (ad < 0x3F00) return nt[ntad(ad)];
    ad &= 31; if ((ad & 0x13) == 0x10) ad &= 15; return pal[ad]; }
  void vw(u16 ad, u8 d) { ad &= 0x3FFF; if (ad < 0x2000) chr[ad] = d; else if (ad < 0x3F00) nt[ntad(ad)] = d;
    else { ad &= 31; if ((ad & 0x13) == 0x10) ad &= 15; pal[ad] = d & 63; } }
  bool drawing() { return (r2001 & 0x18) && line < 240; }
  u8 rdb(u16 ad) {
    if (watch) rd[ad] = 1;
    if (ad < 0x2000) return ram[ad & 0x7FF];
    if (ad < 0x4000) switch (ad & 7) {
      case 2: { u8 r = r2002; r2002 &= 0x7F; w = false; return r; }
      case 4: return oam[oamaddr];
      case 7: { if (drawing()) bad(); u8 r = rdbuf; rdbuf = vr(v); if ((v & 0x3FFF) >= 0x3F00) { r = rdbuf; rdbuf = nt[ntad(v)]; }
        v += r2000 & 4 ? 32 : 1; return r; }
      default: return 0;
    }
    if (ad == 0x4016) { u8 r = 0x40 | (joysh & 1); if (strobe) return 0x40 | (joy & 1); joysh = (joysh >> 1) | 0x80; return r; }
    if (ad < 0x6000) return 0x40;
    if (ad < 0x8000) return wram[ad & 0x1FFF];
    return prgr(ad);
  }
  void bad() { if (!badvram++) { badpc = pc; badbank = bank8(); } }
  void wrb(u16 ad, u8 d) {
    if (watch) { if (!wr[ad]) { wrpc[ad] = pc; wrbank[ad] = bank8(); } wr[ad] = 1; }
    if (ad < 0x2000) { ram[ad & 0x7FF] = d; return; }
    if (ad < 0x4000) { switch (ad & 7) {
      case 0: if (!(r2000 & 0x80) && (d & 0x80) && (r2002 & 0x80)) nmi = true; r2000 = d; t = (t & 0x73FF) | ((d & 3) << 10); break;
      case 1: r2001 = d; break;
      case 3: oamaddr = d; break;
      case 4: oam[oamaddr++] = d; break;
      case 5: if (!w) { fx = d & 7; t = (t & 0x7FE0) | (d >> 3); } else t = (t & 0x0C1F) | ((d & 7) << 12) | ((d & 0xF8) << 2); w = !w; break;
      case 6: if (!w) t = (t & 0xFF) | ((d & 0x3F) << 8); else { t = (t & 0x7F00) | d; v = t; } w = !w; break;
      case 7: if (drawing()) bad(); vw(v, d); v += r2000 & 4 ? 32 : 1; break; } return; }
    if (ad == 0x4014) { for (int i = 0; i < 256; i++) oam[(oamaddr + i) & 255] = rdb((d << 8) + i); cyc += 513; return; }
    if (ad == 0x4016) { strobe = d & 1; if (strobe) joysh = joy; return; }
    if (ad < 0x6000) return;
    if (ad < 0x8000) { wram[ad & 0x1FFF] = d; return; }
    if (mapper == 4) {
      switch (ad & 0xE001) {
        case 0x8000: mm3sel = d; break;
        case 0x8001: mm3[mm3sel & 7] = d; break;
        case 0xA000: mirror = d & 1; break;
      }
      return;
    }
    if (d & 0x80) { mm1sr = 0; mm1n = 0; mm1[0] |= 12; return; }
    mm1sr |= (d & 1) << mm1n;
    if (++mm1n == 5) { int r = (ad >> 13) & 3; mm1[r] = mm1sr; if (r == 0) mirror = (mm1sr & 3) == 3; mm1sr = mm1n = 0; }
  }
  void drawline() {
    u8 *o = fb + line * 256; u8 g = r2001 & 1 ? 0x30 : 0x3F;
    u8 bg[256 + 16];
    memset(bg, 0, sizeof bg);
    bool son = r2001 & 0x10, bon = r2001 & 8;
    if (bon) {
      u16 vv = v; int px = -fx;
      for (int i = 0; i < 33; i++, px += 8) {
        u8 tile = nt[ntad(vv)], at = nt[ntad(0x3C0 | (vv & 0xC00) | ((vv >> 4) & 0x38) | ((vv >> 2) & 7))];
        at = (at >> (((vv >> 4) & 4) | (vv & 2))) & 3;
        u16 c = ((r2000 & 0x10) << 8) + tile * 16 + ((vv >> 12) & 7);
        u8 lo = chr[c], hi = chr[c + 8];
        for (int k = 0; k < 8; k++) { int q = px + k; if (q < 0 || q > 255) continue;
          u8 b = ((lo >> (7 - k)) & 1) | (((hi >> (7 - k)) & 1) << 1); bg[q] = b ? at * 4 + b : 0; }
        if ((vv & 31) == 31) vv = (vv & ~31) ^ 0x400; else vv++;
      }
      if (!(r2001 & 2)) memset(bg, 0, 8);
    }
    for (int i = 0; i < 256; i++) o[i] = pal[bg[i]] & g;
    if (son) {
      int n = 0; u8 done[256]; memset(done, 0, 256); int h = r2000 & 0x20 ? 16 : 8;
      for (int i = 0; i < 64; i++) {
        u8 *q = oam + i * 4; int d = line - 1 - q[0];
        if (d < 0 || d >= h) continue;
        if (++n > 8) break;
        if (q[2] & 0x80) d = h - 1 - d;
        u16 c = h == 16 ? ((q[1] & 1) << 12) + (q[1] & 0xFE) * 16 + (d & 7) + (d & 8) * 2 : ((r2000 & 8) << 9) + q[1] * 16 + d;
        for (int k = 0; k < 8; k++) { int xx = q[3] + k; if (xx > 255) break;
          int bit = q[2] & 0x40 ? k : 7 - k; u8 b = ((chr[c] >> bit) & 1) | (((chr[c + 8] >> bit) & 1) << 1);
          if (!b || done[xx]) continue; done[xx] = 1;
          if (i == 0 && bg[xx] && xx < 255) r2002 |= 0x40;
          if (!(q[2] & 0x20) || !bg[xx]) o[xx] = pal[16 + (q[2] & 3) * 4 + b] & g; }
      }
    }
  }
  void endline() {
    if (line < 240) {
      if (render) drawline();
      if (r2001 & 0x18) {
        if ((v & 0x7000) != 0x7000) v += 0x1000; else { v &= ~0x7000; int cy = (v >> 5) & 31;
          if (cy == 29) { cy = 0; v ^= 0x800; } else if (cy == 31) cy = 0; else cy++; v = (v & ~0x3E0) | (cy << 5); }
        v = (v & ~0x41F) | (t & 0x41F);
      }
    }
    line++;
    if (line == 241) { r2002 |= 0x80; if (r2000 & 0x80) nmi = true; frame++; }
    if (line == 261) { r2002 &= 0x1F; }
    if (line == 262) { line = 0; if (r2001 & 0x18) v = t; }
  }
  // ---- cpu
  u8 low = 0xFF;                                         // how deep the stack ever went
  void push(u8 d) { wrb(0x100 + s--, d); if (s < low) low = s; } u8 pull() { return rdb(0x100 + ++s); }
  void nz(u8 r) { p = (p & 0x7D) | (r & 0x80) | (r ? 0 : 2); }
  void adc(u8 d) { int r = a + d + (p & 1); p = (p & 0x3C) | (r > 255) | ((~(a ^ d) & (a ^ r) & 0x80) >> 1); a = r; nz(a); }
  void cmp(u8 r, u8 d) { p = (p & 0xFE) | (r >= d); nz(r - d); }
  void br(bool c) { signed char d = rdb(pc++); if (c) { cyc++; u16 n = pc + d; if ((n ^ pc) & 0xFF00) cyc++; pc = n; } }
  u16 w16(u16 ad) { return rdb(ad) | rdb(ad + 1) << 8; }
  void step() {
    if (nmi) { nmi = false; push(pc >> 8); push(pc); push((p & 0xEF) | 0x20); p |= 4; pc = w16(0xFFFA); cyc += 7; }
    if (trapmap[pc]) for (int i = 0; i < ntraps; i++) if (traps[i].pc == pc && (traps[i].bank < 0 || pc >= 0xC000 || traps[i].bank == bank8())) {
      traps[i].hits++; if (nhits < 65536) hits[nhits++] = {(u32)i, frame, a, x, y, p, s}; }
    if (dice && pc == dpc && dbank == bank8()) {   // the game's Roll: a number below XA comes from the test
      u32 n = a | x << 8, v = n ? dice[dpos++ % ndice] % n : 0; a = v; x = v >> 8; y = 0; pc = pull(); pc |= pull() << 8; pc++; }
    if (stopon && pc == stop && (stopbank < 0 || pc >= 0xC000 || stopbank == bank8())) { stopped = true; return; }
    ring[ringp++] = pc;
    u8 op = rdb(pc++); u16 ad = 0; int m = op & 0x1F; static const u8 C[256] = {
      7,6,0,0,0,3,5,0,3,2,2,0,0,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0, 6,6,0,0,3,3,5,0,4,2,2,0,4,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
      6,6,0,0,0,3,5,0,3,2,2,0,3,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0, 6,6,0,0,0,3,5,0,4,2,2,0,5,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
      0,6,0,0,3,3,3,0,2,0,2,0,4,4,4,0, 2,6,0,0,4,4,4,0,2,5,2,0,0,5,0,0, 2,6,2,0,3,3,3,0,2,2,2,0,4,4,4,0, 2,5,0,0,4,4,4,0,2,4,2,0,4,4,4,0,
      2,6,0,0,3,3,5,0,2,2,2,0,4,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0, 2,6,0,0,3,3,5,0,2,2,2,0,4,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0 };
    if (!C[op]) { jam = true; pc--; stopped = true; return; }
    cyc += C[op];
    bool st = (op & 0xE0) == 0x80;   // stores pay no page-cross cycle here (counted in the table)
    #define PX(b, i) { ad = (b) + (i); if (!st && (op & 0x0F) != 0x0E && (((b) ^ ad) & 0xFF00)) cyc++; }
    bool yi = (op & 0xC0) == 0x80 && ((op & 3) == 2);   // LDX/STX use Y
    switch (m) {
      case 0x01: { u8 z = rdb(pc++) + x; ad = rdb(z) | rdb((u8)(z + 1)) << 8; break; }
      case 0x04: case 0x05: case 0x06: ad = rdb(pc++); break;
      case 0x09: case 0x00: case 0x02: ad = pc; if (m == 0x09 || (op >= 0xA0 && m != 9) ) pc++; break;
      case 0x0C: case 0x0D: case 0x0E: ad = w16(pc); pc += 2; break;
      case 0x11: { u8 z = rdb(pc++); u16 b = rdb(z) | rdb((u8)(z + 1)) << 8; PX(b, y); break; }
      case 0x14: case 0x15: case 0x16: ad = (u8)(rdb(pc++) + (yi ? y : x)); break;
      case 0x19: { u16 b = w16(pc); pc += 2; PX(b, y); break; }
      case 0x1C: case 0x1D: case 0x1E: { u16 b = w16(pc); pc += 2; u8 i = yi ? y : x; PX(b, i); break; }
    }
    if ((op & 3) == 1) { switch (op >> 5) {
      case 0: a |= rdb(ad); nz(a); break; case 1: a &= rdb(ad); nz(a); break; case 2: a ^= rdb(ad); nz(a); break;
      case 3: adc(rdb(ad)); break; case 4: wrb(ad, a); break; case 5: a = rdb(ad); nz(a); break;
      case 6: cmp(a, rdb(ad)); break; case 7: adc(~rdb(ad)); break; } return; }
    switch (op) {
      #define RMW(z, e) case z: case z + 8: case z + 16: case z + 24: { u8 d = rdb(ad); e; wrb(ad, d); nz(d); break; }
      #define CY(b) p = (p & 0xFE) | (b)
      RMW(0x06, { u8 c = d >> 7; d <<= 1; CY(c); }) RMW(0x26, { u8 c = d >> 7; d = d << 1 | (p & 1); CY(c); })
      RMW(0x46, { u8 c = d & 1; d >>= 1; CY(c); }) RMW(0x66, { u8 c = d & 1; d = d >> 1 | (p & 1) << 7; CY(c); })
      RMW(0xC6, d--) RMW(0xE6, d++)
      case 0x0A: { u8 c = a >> 7; a <<= 1; CY(c); nz(a); break; } case 0x2A: { u8 c = a >> 7; a = a << 1 | (p & 1); CY(c); nz(a); break; }
      case 0x4A: { u8 c = a & 1; a >>= 1; CY(c); nz(a); break; } case 0x6A: { u8 c = a & 1; a = a >> 1 | (p & 1) << 7; CY(c); nz(a); break; }
      case 0x86: case 0x8E: case 0x96: wrb(ad, x); break; case 0x84: case 0x8C: case 0x94: wrb(ad, y); break;
      case 0xA2: case 0xA6: case 0xAE: case 0xB6: case 0xBE: x = rdb(ad); nz(x); break;
      case 0xA0: case 0xA4: case 0xAC: case 0xB4: case 0xBC: y = rdb(ad); nz(y); break;
      case 0xE0: case 0xE4: case 0xEC: cmp(x, rdb(ad)); break; case 0xC0: case 0xC4: case 0xCC: cmp(y, rdb(ad)); break;
      case 0x24: case 0x2C: { u8 d = rdb(ad); p = (p & 0x3D) | (d & 0xC0) | (a & d ? 0 : 2); break; }
      case 0x10: br(!(p & 0x80)); break; case 0x30: br(p & 0x80); break; case 0x50: br(!(p & 0x40)); break; case 0x70: br(p & 0x40); break;
      case 0x90: br(!(p & 1)); break; case 0xB0: br(p & 1); break; case 0xD0: br(!(p & 2)); break; case 0xF0: br(p & 2); break;
      case 0x18: p &= ~1; break; case 0x38: p |= 1; break; case 0x58: p &= ~4; break; case 0x78: p |= 4; break;
      case 0xB8: p &= ~0x40; break; case 0xD8: p &= ~8; break; case 0xF8: p |= 8; break; case 0xEA: break;
      case 0xAA: x = a; nz(x); break; case 0xA8: y = a; nz(y); break; case 0x8A: a = x; nz(a); break; case 0x98: a = y; nz(a); break;
      case 0xBA: x = s; nz(x); break; case 0x9A: s = x; break;
      case 0xCA: x--; nz(x); break; case 0x88: y--; nz(y); break; case 0xE8: x++; nz(x); break; case 0xC8: y++; nz(y); break;
      case 0x48: push(a); break; case 0x68: a = pull(); nz(a); break; case 0x08: push(p | 0x30); break; case 0x28: p = (pull() & 0xCF); break;
      case 0x20: { u16 n = w16(pc); pc++; push(pc >> 8); push(pc); pc = n; break; }
      case 0x60: { pc = pull(); pc |= pull() << 8; pc++; break; }
      case 0x40: { p = pull() & 0xCF; pc = pull(); pc |= pull() << 8; break; }
      case 0x4C: pc = ad; break;
      case 0x6C: { u16 q = ad; pc = rdb(q) | rdb((q & 0xFF00) | ((q + 1) & 0xFF)) << 8; break; }
      default: jam = true; pc--; stopped = true;   // BRK: the game never uses it
    }
  }
  void ppu() { while (cyc >= linecyc) { endline(); dot += 341.0 / 3; linecyc = (u64)dot; } }
};

extern "C" {
Nes *nes_new(const u8 *rom, u32 n, const u8 *sav) {
  Nes *m = (Nes *)calloc(1, sizeof(Nes)); m->low = 0xFF;
  m->prgsize = rom[4] * 0x4000; m->mapper = (rom[6] >> 4) | (rom[7] & 0xF0);
  m->prg = (u8 *)malloc(m->prgsize); memcpy(m->prg, rom + 16, m->prgsize);
  memset(m->ram, 0xFF, 0x800); memset(m->wram, 0xFF, 0x2000);      // at power-on nothing is 0 (QuickNES, the harshest case)
  if (sav) memcpy(m->wram, sav, 0x2000);
  m->mm1[0] = 15; m->mm3[7] = 1; m->render = true; m->s = 0xFD; m->p = 4; m->stopbank = -1;
  m->pc = m->prgr(0xFFFC) | m->prgr(0xFFFD) << 8; m->dot = 341.0 / 3; m->linecyc = 113;
  return m;
}
void nes_free(Nes *m) { free(m->prg); free(m); }
Nes *nes_clone(Nes *m) { Nes *c = (Nes *)malloc(sizeof(Nes)); memcpy(c, m, sizeof(Nes)); c->prg = (u8 *)malloc(m->prgsize); memcpy(c->prg, m->prg, m->prgsize); return c; }
void nes_copy(Nes *d, Nes *m) { u8 *q = d->prg; memcpy(q, m->prg, m->prgsize); memcpy(d, m, sizeof(Nes)); d->prg = q; }
void nes_reset(Nes *m) { m->pc = m->prgr(0xFFFC) | m->prgr(0xFFFD) << 8; m->r2000 = m->r2001 = 0; m->jam = m->stopped = false; }
// run one frame (to the next vblank); returns 1 if stopped at the stop address, 2 if the cpu jammed
int nes_frame(Nes *m, u8 joy) { m->joy = joy; u32 f = m->frame; m->stopped = false;
  while (m->frame == f) { m->step(); if (m->jam) return 2; if (m->stopped) return 1; m->ppu(); } return 0; }
int nes_run(Nes *m, u64 cycles) { u64 e = m->cyc + cycles; m->stopped = false;
  while (m->cyc < e) { m->step(); if (m->jam) return 2; if (m->stopped) return 1; m->ppu(); } return 0; }
void nes_stop(Nes *m, int pc, int bank) { m->stopon = pc >= 0; m->stop = pc; m->stopbank = bank; }
// call a routine: returns 1 when it has returned, 0 if it ran out of cycles, 2 if jammed
int nes_call(Nes *m, u16 pc, u8 a, u8 x, u8 y, u8 p, u64 cycles) {
  m->a = a; m->x = x; m->y = y; m->p = p; m->push(0x40); m->push(0x1F); u8 s = m->s + 2; (void)s;  // returns to $4020
  m->pc = pc; m->nmi = false; m->stopon = true; m->stop = 0x4020; m->stopbank = -1; m->jam = false;
  u8 o = m->r2000; m->r2000 &= 0x7F;   // (the frame wait that was going on must not end inside of it)
  int r = nes_run(m, cycles); m->stopon = false; m->r2000 = o; return r; }
int nes_trap(Nes *m, u16 pc, int bank) { m->traps[m->ntraps] = {pc, bank, 0}; m->trapmap[pc] = 1; return m->ntraps++; }
void nes_dice(Nes *m, int pc, int bank, const u16 *d, int n) { m->dice = n ? d : 0; m->ndice = n; m->dpos = 0; m->dpc = pc; m->dbank = bank; }
int nes_dpos(Nes *m) { return m->dpos; }
void nes_untrap(Nes *m) { m->ntraps = 0; m->nhits = 0; memset(m->trapmap, 0, sizeof m->trapmap); }
void nes_watch(Nes *m, int on) { m->watch = on; if (on) { memset(m->rd, 0, 0x10000); memset(m->wr, 0, 0x10000); } }
void nes_render(Nes *m, int on) { m->render = on; }
int nes_bank(Nes *m) { return m->bank8(); }
void *nes_ptr(Nes *m, int k) { switch (k) { case 0: return m->ram; case 1: return m->wram; case 2: return m->chr; case 3: return m->nt; case 4: return m->pal;
  case 5: return m->oam; case 6: return m->prg; case 7: return m->fb; case 8: return m->rd; case 9: return m->wr; case 10: return m->wrpc; case 11: return m->wrbank;
  case 12: return m->hits; case 13: return m->ring; } return 0; }
u32 nes_get(Nes *m, int k) { switch (k) { case 0: return m->a; case 1: return m->x; case 2: return m->y; case 3: return m->s; case 4: return m->p; case 5: return m->pc;
  case 6: return m->frame; case 7: return m->badvram; case 8: return m->badpc; case 9: return m->badbank; case 10: return m->nhits; case 11: return m->ringp; case 12: return m->line; case 13: return (u32)m->cyc; case 14: return m->low; } return 0; }
void nes_set(Nes *m, int k, u32 d) { switch (k) { case 0: m->a = d; break; case 1: m->x = d; break; case 2: m->y = d; break; case 3: m->s = d; break; case 4: m->p = d; break;
  case 5: m->pc = d; m->jam = false; break; case 7: m->badvram = d; break; case 10: m->nhits = d; break; } }
void nes_bankset(Nes *m, int b) { if (m->mapper == 4) { m->mm3[6] = b * 2; m->mm3[7] = b * 2 + 1; m->mm3sel = 7; } else m->mm1[3] = b; }
u8 nes_read(Nes *m, u16 a) { bool w = m->watch; m->watch = false; u8 r = m->rdb(a); m->watch = w; return r; }
}
