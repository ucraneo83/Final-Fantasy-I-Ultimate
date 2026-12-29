// A small Thumb interpreter: runs single routines of the user's GBA ROM, to
// compare the NES rules with the real ones (gba_compare.py). No hardware.
#include <cstdint>
#include <cstdlib>
#include <cstring>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef int32_t s32; typedef int8_t s8; typedef int16_t s16;

struct Gba {
  u8 *rom; u32 romsize; u8 ew[0x40000], iw[0x8000], io[0x400];
  u32 r[16]; bool n, z, c, v; const char *err; u32 errpc;
  struct Hook { u32 pc; int kind; } hooks[64]; int nhooks;
  const u16 *dice; int ndice, dpos;
  u8 cov[0x100000];                                        // which code has run (one byte for each instruction, 0x08000000-0x081FFFFF)
  u8 *at(u32 a, bool wr) {
    switch (a >> 24) {
      case 8: case 9: if (!wr && (a & 0x1FFFFFF) + 4 <= romsize) return rom + (a & 0x1FFFFFF); break;
      case 2: return ew + (a & 0x3FFFF);
      case 3: return iw + (a & 0x7FFF);
      case 4: case 5: case 6: case 7: { static u8 sink[8]; memset(sink, 0, 8); return sink; }
    }
    err = wr ? "bad write" : "bad read"; static u8 d[8]; return d;
  }
  u32 r32(u32 a) { u32 x; memcpy(&x, at(a & ~3u, false), 4); u32 k = (a & 3) * 8; return k ? x >> k | x << (32 - k) : x; }
  u16 r16(u32 a) { u16 x; memcpy(&x, at(a & ~1u, false), 2); return x; }
  u8 r8(u32 a) { return *at(a, false); }
  void w32(u32 a, u32 x) { memcpy(at(a & ~3u, true), &x, 4); }
  void w16(u32 a, u16 x) { memcpy(at(a & ~1u, true), &x, 2); }
  void w8(u32 a, u8 x) { *at(a, true) = x; }
  u32 nzs(u32 x) { n = x >> 31; z = !x; return x; }
  u32 add(u32 a, u32 b, u32 ci = 0) { uint64_t t = (uint64_t)a + b + ci; u32 x = (u32)t; c = t >> 32; v = (~(a ^ b) & (a ^ x)) >> 31; return nzs(x); }
  u32 sub(u32 a, u32 b, u32 ci = 1) { return add(a, ~b, ci); }
  bool cond(int k) {
    switch (k) { case 0: return z; case 1: return !z; case 2: return c; case 3: return !c; case 4: return n; case 5: return !n; case 6: return v; case 7: return !v;
      case 8: return c && !z; case 9: return !c || z; case 10: return n == v; case 11: return n != v; case 12: return !z && n == v; case 13: return z || n != v; } return true; }
  u32 shift(int op, u32 x, u32 k, bool imm) {
    if (op == 0) { if (k) { c = k <= 32 ? (x >> (32 - k)) & 1 : 0; x = k < 32 ? x << k : 0; } }
    else if (op == 1) { if (imm && !k) k = 32; if (k) { c = k <= 32 ? (x >> (k - 1)) & 1 : 0; x = k < 32 ? x >> k : 0; } }
    else if (op == 2) { if (imm && !k) k = 32; if (k) { if (k > 32) k = 32; c = ((s32)x >> (k > 31 ? 31 : k - 1)) & 1; x = k < 32 ? (u32)((s32)x >> k) : (u32)((s32)x >> 31); } }
    else { if (k) { k &= 31; if (k) x = x >> k | x << (32 - k); c = x >> 31; } }
    return nzs(x); }
  bool bios(int k) {   // the BIOS calls that the rules use: division, CpuSet
    if (k == 6 || k == 7) { s32 a = r[k == 6 ? 0 : 1], b = r[k == 6 ? 1 : 0]; if (!b) return false; r[0] = a / b; r[1] = a % b; r[3] = a / b < 0 ? -(a / b) : a / b; return true; }
    if (k == 11) { u32 s = r[0], d = r[1], n = r[2] & 0x1FFFFF, w = r[2] >> 26 & 1 ? 4 : 2; bool fix = r[2] >> 24 & 1;
      while (n--) { if (w == 4) w32(d, r32(s)); else w16(d, r16(s)); d += w; if (!fix) s += w; } return true; }
    return false; }
  // returns the number of steps, or -1
  int call(u32 pc, u32 a, u32 b, u32 cc, u32 d, int max) {
    r[0] = a; r[1] = b; r[2] = cc; r[3] = d; r[13] = 0x03007F00; r[14] = 0x0FFFFFF1; err = nullptr;
    u32 p = pc & ~1u;
    for (int i = 0; i < max; i++) {
      if ((p | 1) == 0x0FFFFFF1) return i;
      for (int h = 0; h < nhooks; h++) if (hooks[h].pc == p) {
        if (hooks[h].kind == 1) r[0] = ndice ? dice[dpos++ % ndice] : 0;
        else if (hooks[h].kind == 2) { u32 d = ndice ? dice[dpos++ % ndice] : 0; r[0] = d << 16 | d; }      // (all 32 bits)
        else r[0] = hooks[h].kind >= 256 ? hooks[h].kind - 256 : 0;                                         // (a fixed answer)
        p = r[14] & ~1u; goto next; }
      { u16 o = r16(p); if (err) { errpc = p; return -1; }
      if (p >> 21 == 0x40) cov[p >> 1 & 0xFFFFF] = 1;
      u32 nx = p + 2; r[15] = p + 4;
      int rd = o & 7, rs = o >> 3 & 7, rn = o >> 6 & 7;
      switch (o >> 13) {
        case 0: if ((o >> 11 & 3) != 3) r[rd] = shift(o >> 11 & 3, r[rs], o >> 6 & 31, true);
          else { u32 y = o & 0x400 ? (u32)rn : r[rn]; r[rd] = o & 0x200 ? sub(r[rs], y) : add(r[rs], y); } break;
        case 1: { int q = o >> 8 & 7; u32 k = o & 255; switch (o >> 11 & 3) { case 0: r[q] = nzs(k); break; case 1: sub(r[q], k); break; case 2: r[q] = add(r[q], k); break; case 3: r[q] = sub(r[q], k); } break; }
        case 2:
          if ((o >> 10) == 0x10) { u32 &x = r[rd]; u32 y = r[rs]; switch (o >> 6 & 15) {
              case 0: x = nzs(x & y); break; case 1: x = nzs(x ^ y); break; case 2: x = shift(0, x, y & 255, false); break; case 3: x = shift(1, x, y & 255, false); break;
              case 4: x = shift(2, x, y & 255, false); break; case 5: x = add(x, y, c); break; case 6: x = sub(x, y, c); break; case 7: x = shift(3, x, y & 255, false); break;
              case 8: nzs(x & y); break; case 9: x = sub(0, y); break; case 10: sub(x, y); break; case 11: add(x, y); break; case 12: x = nzs(x | y); break;
              case 13: x = nzs(x * y); break; case 14: x = nzs(x & ~y); break; case 15: x = nzs(~y); break; } }
          else if ((o >> 10) == 0x11) { int hd = rd | (o >> 4 & 8), hs = o >> 3 & 15; switch (o >> 8 & 3) {
              case 0: r[hd] += r[hs]; if (hd == 15) nx = r[15] & ~1u; break; case 1: sub(r[hd], r[hs]); break;
              case 2: r[hd] = r[hs]; if (hd == 15) nx = r[15] & ~1u; break;
              case 3: if (!(r[hs] & 1) && hs != 15) { err = "ARM code"; errpc = p; return -1; } nx = r[hs] & ~1u; } }
          else if ((o >> 11) == 9) r[o >> 8 & 7] = r32((r[15] & ~3u) + (o & 255) * 4);
          else { u32 a2 = r[rs] + r[rn]; switch (o >> 9 & 7) { case 0: w32(a2, r[rd]); break; case 1: w16(a2, r[rd]); break; case 2: w8(a2, r[rd]); break; case 3: r[rd] = (s32)(s8)r8(a2); break;
              case 4: r[rd] = r32(a2); break; case 5: r[rd] = r16(a2); break; case 6: r[rd] = r8(a2); break; case 7: r[rd] = (s32)(s16)r16(a2); } } break;
        case 3: { u32 k = o >> 6 & 31; switch (o >> 11 & 3) { case 0: w32(r[rs] + k * 4, r[rd]); break; case 1: r[rd] = r32(r[rs] + k * 4); break; case 2: w8(r[rs] + k, r[rd]); break; case 3: r[rd] = r8(r[rs] + k); } break; }
        case 4: { u32 k = o >> 6 & 31; int q = o >> 8 & 7; u32 im = (o & 255) * 4; switch (o >> 11 & 3) { case 0: w16(r[rs] + k * 2, r[rd]); break; case 1: r[rd] = r16(r[rs] + k * 2); break; case 2: w32(r[13] + im, r[q]); break; case 3: r[q] = r32(r[13] + im); } break; }
        case 5: { int q = o >> 8 & 7; u32 im = (o & 255) * 4;
          if (!(o & 0x1000)) r[q] = (o & 0x800 ? r[13] : r[15] & ~3u) + im;
          else if ((o >> 8 & 15) == 0) r[13] += o & 0x80 ? -(s32)((o & 127) * 4) : (o & 127) * 4;
          else if ((o & 0xF600) == 0xB400) {
            if (o & 0x800) { for (int k = 0; k < 8; k++) if (o >> k & 1) { r[k] = r32(r[13]); r[13] += 4; } if (o & 0x100) { nx = r32(r[13]) & ~1u; r[13] += 4; } }
            else { if (o & 0x100) { r[13] -= 4; w32(r[13], r[14]); } for (int k = 7; k >= 0; k--) if (o >> k & 1) { r[13] -= 4; w32(r[13], r[k]); } } }
          else { err = "bad opcode"; errpc = p; return -1; } break; }
        case 6: if (!(o & 0x1000)) { int q = o >> 8 & 7; u32 a2 = r[q]; bool ld = o & 0x800; for (int k = 0; k < 8; k++) if (o >> k & 1) { if (ld) r[k] = r32(a2); else w32(a2, r[k]); a2 += 4; } if (!ld || !(o >> q & 1)) r[q] = a2; }
          else { int k = o >> 8 & 15; if (k == 15 && bios(o & 255)) break; if (k >= 14) { err = "swi"; errpc = p; return -1; } if (cond(k)) nx = p + 4 + (s32)(s8)(o & 255) * 2; } break;
        case 7: if (!(o & 0x1800)) nx = p + 4 + ((s32)((u32)(o & 0x7FF) << 21) >> 20);
          else if ((o >> 11) == 0x1E) { u16 o2 = r16(p + 2); u32 t = p + 4 + ((s32)((u32)(o & 0x7FF) << 21) >> 9) + ((o2 & 0x7FF) << 1); r[14] = (p + 4) | 1; nx = t; }
          else { err = "bad opcode"; errpc = p; return -1; } break;
      }
      if (err) { errpc = p; return -1; }
      p = nx; }
      next:;
    }
    err = "too long"; errpc = p; return -1;
  }
};

extern "C" {
Gba *gba_new(const u8 *rom, u32 n) { Gba *g = (Gba *)calloc(1, sizeof(Gba)); g->rom = (u8 *)malloc(n); memcpy(g->rom, rom, n); g->romsize = n; return g; }
u8 *gba_ew(Gba *g) { return g->ew; }
int gba_call(Gba *g, u32 pc, u32 a, u32 b, u32 c, u32 d, int max) { return g->call(pc, a, b, c, d, max); }
u32 gba_r0(Gba *g) { return g->r[0]; }
u8 *gba_cov(Gba *g) { return g->cov; }
void gba_hook(Gba *g, u32 pc, int kind) { g->hooks[g->nhooks++] = {pc & ~1u, kind}; }
void gba_unhook(Gba *g, u32 pc) { for (int i = 0; i < g->nhooks; i++) if (g->hooks[i].pc == (pc & ~1u)) g->hooks[i--] = g->hooks[--g->nhooks]; }
void gba_dice(Gba *g, const u16 *d, int n) { g->dice = d; g->ndice = n; g->dpos = 0; }
int gba_dpos(Gba *g) { return g->dpos; }
const char *gba_err(Gba *g) { return g->err ? g->err : ""; }
u32 gba_errpc(Gba *g) { return g->errpc; }
}
