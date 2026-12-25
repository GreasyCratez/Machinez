// GreasyCratez Machinez: what people plug drum machines into. SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
//
//   filtered bus -> main filter (mc_filter.h, 2x) -+-> low cut -> fuzz (2x) -> old sampler -> phaser -+-> desk drive -> glue
//   the other drums -------------------------------+                                                  |   -> bass/treble -> width
//   echo sends -> tape echo (three heads) ------------------------------------------------------------+   -> volume -> limiter
//   reverb sends (and a little echo) -> plate / room / gate / spring ---------------------------------+
// A part whose knob is at zero costs nothing. Gains are always ramped.
#pragma once
#include "mc_filter.h"

namespace mc {

struct FxSet {
    float sr = 44100;
    int model = 0, trig = 0, lshape = 0;
    float cut = 1, res = 0.2f, fdrive = 0.2f, fenv = 0, fatt = 0, fdec = 0.35f, ldepth = 0, lspread = 0, fmix = 1, flow = 0, fbass = 0.4f, lbeats = 4;
    float fuzz = 0, ftone = 0.55f, fkeep = 0.6f, fzmix = 1;
    int bits = 0; float srate = 26040, grit = 0.4f, smix = 1;
    float pmix = 0, prate = 0.5f, pdepth = 0.6f, pfb = 0.35f;
    float eamt = 0.6f, esamp = 16000, efb = 0.4f, etone = 0.45f, ewow = 0.25f, esat = 0.35f, espread = 0.6f, esend = 0; int heads = 1;
    int rtype = 0; float ramt = 0.6f, rsize = 0.45f, rtone = 0.55f, rsend = 0, rlow = 0.4f, rduck = 0;
    float drive = 0, glue = 0, bass = 0, treble = 0, width = 1, volume = 0.7f;
};

struct Fx {
    Rng rng;
    // filter
    FilterCore core[2]; Halfband fu[2], fd[2]; int model = 0, nextModel = 0; float g[2] = { 0.3f, 0.3f }, on = 0, env = 0, loud = 0, seen = 0; bool rising = false;
    double lph = 0; float hold[2] = { 0, 0 }; long cell = -1;
    float lcS[2][2] = {}, lcG = 0;
    // fuzz
    Halfband zu[2], zd[2]; float zHp[2] = {}, zLp[2] = {}, zTone[2] = {}, zBass[2] = {}, zOn = 0;
    // sampler
    float sLp[2][2] = {}, sHeld[2] = {}, sOut[2][2] = {}, sAcc = 1, sOn = 0;
    // phaser
    float pS[2][4] = {}, pLast[2] = {}, pPh = 0, pOn = 0;
    // echo
    static constexpr int EL = 131072;
    std::vector<float> eb[2]; int ew = 0; float eTime = 0, eLp[2] = {}, eHp[2] = {}, wowP = 0, wowP2 = 0, fluP = 0, drift = 0, headG[3] = {}, eOn = 0; long eIdle = 1 << 30;
    // reverb
    Reverb room; float rLowS[2] = {}, gate = 0, gateHold = 0, gateEnv = 0, chirp[12][8] = {}, spLp[2] = {}; int chW = 0; float duck = 0, wetG = 1, rAir[2] = {}; long rIdle = 1 << 30; int rType = 0; float rFade = 1;
    // bus
    Valve valve[2]; float dOn = 0, cEnv = 0, cGain = 1, bz[2] = {}, tz[2] = {}, still[2] = {};
    float vol = 0, limit = 1, hot = 0, level = 0; long idle = 1 << 30;

    Fx() { for (auto& b : eb) b.assign(EL, 0.0f); }
    void reset(float sr)
    {
        for (int m = 0; m < 2; ++m)
        {
            core[m].clear(); fu[m].clear(); fd[m].clear(); zu[m].clear(); zd[m].clear(); valve[m].clear();
            zHp[m] = zLp[m] = zTone[m] = zBass[m] = sHeld[m] = pLast[m] = eLp[m] = eHp[m] = rLowS[m] = spLp[m] = rAir[m] = bz[m] = tz[m] = still[m] = 0;
            lcS[m][0] = lcS[m][1] = sLp[m][0] = sLp[m][1] = sOut[m][0] = sOut[m][1] = 0;
            for (float& v : pS[m]) v = 0;
            std::fill(eb[m].begin(), eb[m].end(), 0.0f);
        }
        std::memset(chirp, 0, sizeof chirp);
        room.setup(sr);
        env = loud = seen = zOn = sOn = pOn = eOn = dOn = cEnv = duck = gate = gateEnv = gateHold = vol = hot = level = on = 0;
        cGain = limit = wetG = rFade = 1; eTime = 0; idle = eIdle = rIdle = 1 << 30; model = -1; headG[0] = headG[1] = headG[2] = 0;
    }
    void hit() { rising = true; }

    static float wave(int shape, float t, float held)
    {
        switch (shape)
        {
            case 0: return sinT(t);
            case 1: return 1 - 4 * std::fabs(t - 0.5f);
            case 2: return 2 * t - 1;
            case 3: return 1 - 2 * t;
            case 4: return t < 0.5f ? 1.0f : -1.0f;
            default: return held;
        }
    }
    static float hash(long n) { uint32_t h = (uint32_t)n * 2654435761u; h ^= h >> 15; h *= 2246822519u; h ^= h >> 13; return (float)(h >> 8) / 8388608.0f - 1; }

    // beat: where the LFO is in its cycle (locked to the song by the caller)
    void filter(const FxSet& c, float* x[2], int n, double cycles)
    {
        const float sr = c.sr, dt = (float)n / sr;
        // the envelope: a rise and a fall, in octaves
        if (rising) { seen = 1; rising = false; }
        const float ka = 1 - std::exp(-dt / (0.0008f + 0.25f * c.fatt * c.fatt)), kd = std::exp(-dt / (0.012f + 1.1f * c.fdec * c.fdec));
        if (seen > 0) { env += ka * (1.05f - env); if (env >= 1) { env = 1; seen = 0; } } else env *= kd;
        float pk = 0;
        for (int i = 0; i < n; ++i) pk = std::max(pk, std::fabs(x[0][i] + x[1][i]) * 0.5f);
        loud += (pk - loud) * (pk > loud ? std::min(1.0f, dt / 0.003f) : std::min(1.0f, dt / (0.03f + 0.5f * c.fdec)));
        const float e = c.trig == 4 ? std::min(1.0f, loud * 2.2f) : env;
        const long now = (long)std::floor(cycles);
        if (now != cell) { cell = now; hold[0] = hash(now); hold[1] = hash(now + 7919); }
        if (model != c.model) { if (on < 0.01f || model < 0) { model = c.model; core[0].clear(); core[1].clear(); } }      // it fades out, changes, fades in
        // a low pass that stands wide open, undriven and unmoved does nothing: it sleeps, and wakes when a knob moves
        const bool low = model == F_ROUND || model == F_BRIGHT || model == F_BRIGHT12 || model == F_ACID || model == F_SLOW || model == F_CLOW;
        const bool open = low && c.cut > 0.995f && c.fdrive < 0.205f && c.fenv >= 0 && c.ldepth < 0.004f;
        const float wantOn = c.model != F_OFF && model == c.model && !open ? c.fmix : 0.0f, kOn = 1 - std::exp(-1.0f / (0.004f * sr));
        if (model <= F_OFF || (wantOn == 0 && on < 1e-4f)) { if (on > 0) { core[0].clear(); core[1].clear(); } on = 0; g[0] = g[1] = 0; lowcut(c, x, n); return; }
        const float base = 20.0f * std::exp2(9.85f * c.cut);
        const float trim = model == F_ACID ? 1.55f : model == F_ROUND ? 0.95f : model == F_SLOW || model == F_SBAND ? 1.2f : 1.0f;
        const float pre = 0.7f * std::exp2(3.4f * c.fdrive), post = 1.0f / (0.7f * std::pow(pre / 0.7f, 0.74f));
        for (int m = 0; m < 2; ++m)
        {
            float ph = (float)(cycles - std::floor(cycles)) + (m ? 0.5f * c.lspread : 0.0f);
            ph -= std::floor(ph);
            const float oct = 6.0f * c.fenv * e + 3.2f * c.ldepth * wave(c.lshape, ph, c.lspread > 0.5f ? hold[m] : hold[0]);
            const float hz = clampf(base * trim * std::exp2(clampf(oct, -10.0f, 10.0f)), 16.0f, 0.42f * sr);
            const float to = std::tan(kPi * hz / (2 * sr));
            if (g[m] <= 0) g[m] = to;
            const float st = (to - g[m]) / (float)n;
            const float res = c.res;
            float o = on;
            for (int i = 0; i < n; ++i)
            {
                g[m] += st; o += kOn * (wantOn - o);
                float a, b; fu[m].up(x[m][i] * pre, a, b);
                a = core[m].run(model, a, g[m], res, c.fbass); b = core[m].run(model, b, g[m], res, c.fbass);
                x[m][i] += o * (fd[m].down(a, b) * post - x[m][i]);
            }
            if (m) on = o;
            core[m].heal();
        }
        lowcut(c, x, n);
    }
    void lowcut(const FxSet& c, float* x[2], int n)
    {
        if (c.flow < 0.005f && lcG < 1e-4f) return;
        const float want = c.flow < 0.005f ? 0.0f : 1.0f, gg = std::tan(kPi * 20.0f * std::exp2(5.6f * c.flow) / c.sr), k = 1.3f, a1 = 1 / (1 + gg * (gg + k));
        const float o0 = lcG, o1 = lcG + (want - lcG) * std::min(1.0f, (float)n / (0.01f * c.sr));
        for (int m = 0; m < 2; ++m) for (int i = 0; i < n; ++i)
        {
            const float hp = (x[m][i] - (k + gg) * lcS[m][0] - lcS[m][1]) * a1, bp = gg * hp + lcS[m][0], lp = gg * bp + lcS[m][1];
            lcS[m][0] = bp + gg * hp; lcS[m][1] = lp + gg * bp;
            x[m][i] += (o0 + (o1 - o0) * (float)(i + 1) / (float)n) * (hp - x[m][i]);
        }
        lcG = o1;
    }

    // The rodent-coloured kind of distortion: bass is rolled off before a huge gain, the op-amp is too slow to follow, two diodes chop it.
    void fuzz(const FxSet& c, float* x[2], int n)
    {
        const float want = c.fuzz > 0.004f ? c.fzmix : 0.0f, sr = c.sr;
        if (want == 0 && zOn < 1e-4f) { zOn = 0; return; }
        const float gain = std::exp2(1.0f + 7.6f * c.fuzz), khp = onePole(60 + 240 * c.fuzz, sr), slow = onePole(std::min(18000.0f, 900000.0f / gain), 2 * sr);
        const float tone = onePole(500.0f * std::exp2(5.2f * c.ftone), sr), kb = onePole(140, sr), out = 0.62f / (1 + 0.75f * c.fuzz), kOn = 1 - std::exp(-1.0f / (0.004f * sr));
        const float oStart = zOn;
        for (int m = 0; m < 2; ++m)
        {
            float o = oStart;
            for (int i = 0; i < n; ++i)
            {
                const float in = x[m][i];
                zHp[m] += khp * (in - zHp[m]); zBass[m] += kb * (in - zBass[m]);
                float s[2]; zu[m].up((in - zHp[m]) * gain, s[0], s[1]);
                for (float& v : s) { zLp[m] += slow * (clampf(v, -9, 9) - zLp[m]); const float q = zLp[m] * 1.5f; v = q / std::sqrt(std::sqrt(1 + q * q * q * q)); }
                zTone[m] += tone * (zd[m].down(s[0], s[1]) - zTone[m]);
                o += kOn * (want - o);
                x[m][i] += o * (out * zTone[m] + 1.25f * c.fkeep * zBass[m] - in);
            }
            zOn = o;
        }
    }

    // A twelve-bit box: a gentle filter, a clock near 26 kHz (or whatever you set), few bits, and a filter that lets some of the images out.
    void sampler(const FxSet& c, float* x[2], int n)
    {
        static const float depth[5] = { 12, 12, 10, 8, 6 };
        const float want = c.bits > 0 ? c.smix : 0.0f, sr = c.sr;
        if (want == 0 && sOn < 1e-4f) { sOn = 0; return; }
        const float rate = std::min(1.0f, c.srate / sr), half = 0.5f * rate * sr, in = onePole(half * (0.75f + 1.2f * c.grit), sr), ou = onePole(half * (0.8f + 1.8f * c.grit), sr);
        const float step = std::exp2(1 - depth[c.bits]), inv = 1 / step, hot = 1 + 2.2f * c.grit, back = 1 / (1 + 1.2f * c.grit), kOn = 1 - std::exp(-1.0f / (0.004f * sr));
        for (int i = 0; i < n; ++i)
        {
            sAcc += rate;
            const bool take = sAcc >= 1;
            if (take) sAcc -= 1;
            sOn += kOn * (want - sOn);
            for (int m = 0; m < 2; ++m)
            {
                sLp[m][0] += in * (x[m][i] - sLp[m][0]); sLp[m][1] += in * (sLp[m][0] - sLp[m][1]);
                if (take) sHeld[m] = step * std::floor(shape(sLp[m][1] * hot) * inv + 0.5f);
                sOut[m][0] += ou * (sHeld[m] - sOut[m][0]); sOut[m][1] += ou * (sOut[m][0] - sOut[m][1]);
                x[m][i] += sOn * (sOut[m][1] * back - x[m][i]);
            }
        }
    }

    void phaser(const FxSet& c, float* x[2], int n)
    {
        const float want = c.pmix, sr = c.sr;
        if (want < 0.003f && pOn < 1e-4f) { pOn = 0; return; }
        pPh += c.prate * (float)n / sr; pPh -= std::floor(pPh);
        const float o1 = pOn + (want - pOn) * std::min(1.0f, (float)n / (0.01f * sr));
        for (int m = 0; m < 2; ++m)
        {
            const float hz = 620.0f * std::exp2(2.4f * c.pdepth * sinT(pPh + (m ? 0.22f : 0.0f))), t = std::tan(kPi * std::min(hz, 0.4f * sr) / sr), a = (t - 1) / (t + 1);
            for (int i = 0; i < n; ++i)
            {
                float v = x[m][i] - 0.82f * c.pfb * shape(pLast[m]);
                for (float& s : pS[m]) { const float y = a * v + s; s = v - a * y; v = y; }
                pLast[m] = v;
                const float o = pOn + (o1 - pOn) * (float)(i + 1) / (float)n;
                x[m][i] = x[m][i] * (1 - 0.35f * o) + 0.65f * o * v;
            }
        }
        pOn = o1;
    }

    // in: mono send. out: added to w (the wet bus)
    void echo(const FxSet& c, const float* in, float* w[2], int n, bool fed)
    {
        const float sr = c.sr;
        if (fed) eIdle = 0; else eIdle += n;
        if (eIdle > (long)(12 * sr)) return;
        const float want = clampf(c.esamp, 0.02f * sr, ((float)EL - 0.05f * sr) / 3);
        if (eTime < 1) eTime = want;
        const float dt = (float)n / sr;
        wowP += 0.55f * dt; wowP -= std::floor(wowP); wowP2 += 1.13f * dt; wowP2 -= std::floor(wowP2); fluP += 9.1f * dt; fluP -= std::floor(fluP);
        drift += (rng.bi() - drift) * std::min(1.0f, 4 * dt);
        const float ww = c.ewow * c.ewow, wob = 0.001f * sr * ww * (2.6f * sinT(wowP) + 1.1f * sinT(wowP2) + 0.16f * sinT(fluP) + 2.0f * drift);
        const float glide = timeCoef(0.16f, sr), lp = onePole(700.0f * std::exp2(3.8f * c.etone), sr), hp = onePole(130, sr), ks = timeCoef(0.01f, sr);
        const float push = 0.7f + 7.5f * c.esat * c.esat, inv = 1 / push, fb = c.efb * 1.06f, amt = c.eamt * c.eamt * 1.5f;
        static const unsigned char set[7] = { 1, 2, 4, 3, 6, 5, 7 };
        const int mask = set[c.heads];
        const float share = mask == 7 ? 0.62f : (mask & (mask - 1)) ? 0.76f : 1.0f;
        const float pl[3] = { 1 - 0.7f * c.espread * (mask != 1 ? 1.0f : 0.0f), 1 - (mask == 2 ? 0.0f : 0.0f), 1.0f };
        const float left[3] = { 1, mask & 1 ? pl[0] : 1, 1 }, right[3] = { mask & 2 ? pl[0] : 1, 1, 1 };
        for (int i = 0; i < n; ++i)
        {
            eTime += glide * (want - eTime);
            ew = (ew + 1) & (EL - 1);
            float a = 0, b = 0;
            for (int h = 0; h < 3; ++h)
            {
                headG[h] += ks * (((mask >> h) & 1 ? share : 0.0f) - headG[h]);
                if (headG[h] < 1e-4f) continue;
                const float d = eTime * (float)(h + 1) + 0.006f * sr;
                a += headG[h] * left[h] * hermite(eb[0].data(), EL - 1, ew, d + wob);
                b += headG[h] * right[h] * hermite(eb[1].data(), EL - 1, ew, d - wob * (0.4f + 0.6f * c.espread));
            }
            eLp[0] += lp * (a - eLp[0]); eHp[0] += hp * (eLp[0] - eHp[0]); a = eLp[0] - eHp[0];
            eLp[1] += lp * (b - eLp[1]); eHp[1] += hp * (eLp[1] - eHp[1]); b = eLp[1] - eHp[1];
            const float cross = 0.5f * c.espread, fa = a + cross * (b - a), f2 = b + cross * (a - b);
            eb[0][(size_t)ew] = shape((in[i] + fb * fa) * push) * inv;
            eb[1][(size_t)ew] = shape((in[i] + fb * f2) * push) * inv;
            w[0][i] += amt * a; w[1][i] += amt * b;
        }
    }

    void reverb(const FxSet& c, const float* in, float* w[2], int n, bool fed)
    {
        const float sr = c.sr;
        if (fed) rIdle = 0; else rIdle += n;
        if (rIdle > (long)(9 * sr)) return;
        if (rType != c.rtype) { rFade = std::max(0.0f, rFade - (float)n / (0.03f * sr)); if (rFade == 0) rType = c.rtype; }
        else rFade = std::min(1.0f, rFade + (float)n / (0.03f * sr));
        const float size = c.rsize;
        const bool gated = rType == 2, spring = rType == 3;
        room.decay(gated ? 2.4f : spring ? 0.9f + 2.6f * size : rType == 1 ? 0.18f + 0.9f * size : 0.4f + 5.0f * size * size);
        const float tone = c.rtone, damp = onePole((spring ? 2600.0f : 1700.0f) * std::exp2((spring ? 1.0f : 2.8f) * tone), sr), low = onePole(40.0f * std::exp2(4.0f * c.rlow), sr);
        const int late = rType == 1 ? (int)(0.006f * sr) : gated ? 0 : spring ? (int)(0.024f * sr) : (int)((0.008f + 0.02f * size) * sr);
        const float amt = c.ramt * c.ramt * (gated ? 3.4f : rType == 1 ? 2.9f : 2.3f) * rFade, spk = onePole(3600, sr);
        const float open = (0.09f + 0.42f * size) * sr, up = 1 - std::exp(-1.0f / (0.002f * sr)), down = 1 - std::exp(-1.0f / (0.014f * sr));
        for (int i = 0; i < n; ++i)
        {
            float v = in[i];
            rLowS[0] += low * (v - rLowS[0]); v -= rLowS[0]; rLowS[1] += low * (v - rLowS[1]); v -= rLowS[1];
            if (gated)
            {
                gateEnv += (std::fabs(v) > gateEnv ? 0.4f : 0.0007f) * (std::fabs(v) - gateEnv);
                if (std::fabs(v) > 0.03f && std::fabs(v) > 0.55f * gateEnv) gateHold = open;      // a hit opens it, for as long as Size says
                const float want = gateHold > 0 ? 1.0f : 0.0f;
                gateHold -= 1; gate += (want > gate ? up : down) * (want - gate);
            }
            else gate = 1;
            if (spring)                                                       // high notes arrive late: the drip
            {
                spLp[0] += spk * (v - spLp[0]); spLp[1] += spk * (spLp[0] - spLp[1]); v = spLp[1] * 1.5f;
                for (int q = 0; q < 12; ++q) { float* z = chirp[q]; const int at = chW & 3; const float y = -0.62f * v + z[at]; z[at] = v + 0.62f * y; v = y; }
                ++chW;
            }
            float a, b;
            room.run(v, late, damp, a, b);
            w[0][i] += amt * gate * a; w[1][i] += amt * gate * b;
        }
    }

    // f: the drums that go through the filter; x: all the others. es / rs: sends. pump: a gain per sample for the wet sound.
    void process(const FxSet& c, float* f[2], float* x[2], float* es, float* rs, const float* pump, int n, double cycles, bool playing)
    {
        const float sr = c.sr;
        float in = 0;
        for (int i = 0; i < n; ++i) in = std::max(in, std::fabs(f[0][i]) + std::fabs(f[1][i]) + std::fabs(x[0][i]) + std::fabs(x[1][i]) + std::fabs(es[i]) + std::fabs(rs[i]));
        if (idle > (long)(4 * sr)) vol = c.volume;                      // asleep: the note that wakes it starts at its full level
        if (playing || in > 1e-6f || level > 3e-6f) idle = 0; else idle += n;
        if (idle > (long)(4 * sr))
        {
            for (int m = 0; m < 2; ++m) std::memset(x[m], 0, sizeof(float) * (size_t)n);
            level = 0; rising = false;
            return;
        }
        filter(c, f, n, cycles);
        for (int m = 0; m < 2; ++m) for (int i = 0; i < n; ++i) x[m][i] += f[m][i];
        fuzz(c, x, n); sampler(c, x, n); phaser(c, x, n);
        float wl[TICK] = {}, wr[TICK] = {}, *w[2] = { wl, wr };
        float top = 0;
        if (c.esend > 0.003f) for (int i = 0; i < n; ++i) es[i] += c.esend * c.esend * 0.5f * (x[0][i] + x[1][i]);
        if (c.rsend > 0.003f) for (int i = 0; i < n; ++i) rs[i] += c.rsend * c.rsend * 0.5f * (x[0][i] + x[1][i]);
        for (int i = 0; i < n; ++i) top = std::max(top, std::fabs(es[i]));
        echo(c, es, w, n, top > 1e-6f);
        top = 0;
        for (int i = 0; i < n; ++i) { rs[i] += 0.12f * (wl[i] + wr[i]); top = std::max(top, std::fabs(rs[i])); }
        reverb(c, rs, w, n, top > 1e-6f);
        // the space steps aside while the drums hit
        top = 0;
        for (int i = 0; i < n; ++i) top = std::max(top, std::fabs(x[0][i] + x[1][i]) * 0.5f);
        duck += (top - duck) * std::min(1.0f, (float)n / ((top > duck ? 0.004f : 0.18f) * sr));
        const float to = 1 / (1 + 9 * c.rduck * duck), ds = (to - wetG) / (float)n;
        for (int i = 0; i < n; ++i) { wetG += ds; x[0][i] += wl[i] * wetG * pump[i]; x[1][i] += wr[i] * wetG * pump[i]; }
        bus(c, x, n);
    }

    void bus(const FxSet& c, float* x[2], int n)
    {
        const float sr = c.sr;
        if (c.drive > 0.004f || dOn > 1e-4f)
        {
            const float d = c.drive, pre = 0.8f + 6.5f * d * d + 1.2f * d, post = 1 / std::pow(pre, 0.80f), o1 = dOn + ((d > 0.004f ? std::min(1.0f, d * 8) : 0.0f) - dOn) * std::min(1.0f, (float)n / (0.01f * sr));
            for (int m = 0; m < 2; ++m) for (int i = 0; i < n; ++i)
            {
                const float v = valve[m].run(x[m][i], pre, post, 0.16f), o = dOn + (o1 - dOn) * (float)(i + 1) / (float)n;
                x[m][i] += o * (v - x[m][i]);
            }
            dOn = o1;
        }
        if (c.glue > 0.003f || cGain < 0.999f || cGain > 1.001f)
        {
            const float q = c.glue, thr = dB(-10 - 16 * q), ratio = 0.72f * std::min(1.0f, 0.3f + q), ka = timeCoef(0.012f - 0.007f * q, sr), kr = timeCoef(0.13f, sr);
            for (int i = 0; i < n; ++i) { const float p = std::max(std::fabs(x[0][i]), std::fabs(x[1][i])); cEnv += (p > cEnv ? ka : kr) * (p - cEnv); }
            const float to = q > 0.003f ? (cEnv > thr ? std::pow(thr / cEnv, ratio) : 1.0f) * dB(7.5f * q) : 1.0f, st = (to - cGain) / (float)n;
            for (int i = 0; i < n; ++i) { cGain += st; x[0][i] *= cGain; x[1][i] *= cGain; }
        }
        const float bg = dB(c.bass) - 1, tg = dB(c.treble) - 1, kb = onePole(140, sr), kt = onePole(3600, sr), kd = onePole(5, sr), gK = timeCoef(0.012f, sr), relax = timeCoef(0.08f, sr);
        float peak = 0;
        for (int i = 0; i < n; ++i)
        {
            float o[2];
            for (int m = 0; m < 2; ++m)
            {
                still[m] += kd * (x[m][i] - still[m]);                       // lopsided dirt leaves an offset: take it out
                const float v = x[m][i] - still[m];
                bz[m] += kb * (v - bz[m]); tz[m] += kt * (v - tz[m]);
                o[m] = v + bg * bz[m] + tg * (v - tz[m]);
            }
            vol += gK * (c.volume - vol);
            const float md = 0.5f * (o[0] + o[1]) * vol, sd = 0.5f * (o[0] - o[1]) * c.width * vol, l = md + sd, r = md - sd;
            const float top = std::max(std::fabs(l), std::fabs(r));
            hot = std::max(hot, top);
            limit += relax * (1 - limit);
            if (top * limit > 0.84f) limit = 0.84f / top;                    // the last safety: drums are all peak, so catch them and let go quickly
            const float a = soft(l * limit), b = soft(r * limit);
            x[0][i] = std::fabs(a) < 1e-9f ? 0.0f : a; x[1][i] = std::fabs(b) < 1e-9f ? 0.0f : b;
            peak = std::max(peak, std::max(std::fabs(a), std::fabs(b)));
        }
        for (int m = 0; m < 2; ++m) if (std::fabs(still[m]) < 1e-12f) still[m] = 0;
        level += (peak - level) * (peak > level ? 1.0f : std::min(1.0f, (float)n / (0.3f * sr)));
        if (!std::isfinite(level)) { reset(sr); for (int m = 0; m < 2; ++m) std::memset(x[m], 0, sizeof(float) * (size_t)n); }
    }
    static float soft(float v) { const float a = std::fabs(v); if (a <= 0.78f) return v; const float o = 0.78f + 0.21f * shape((a - 0.78f) * 4.5f); return v < 0 ? -o : o; }
};

}  // namespace mc
