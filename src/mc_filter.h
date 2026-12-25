// GreasyCratez Machinez: the filters. SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
// (Halfband, the OTA cascade and the op-amp "Scream" filter are our own Monoz's; the Acid ladder and the state-variable set are new.)
//
// All are solved without a delay in the loop, so cutoff and resonance stay true up high, and all saturate where the circuit does.
// The main filter runs at twice the sample rate, both ways through steep half-bands.
//   Round 24, Bright 24, Bright 12   four chip stages with a resonance loop (the polysynth filters of the same maker)
//   High 24                          the same four stages, high-pass outputs added up
//   Acid 18                          a diode ladder: stages load each other, resonance squelches and never quite whistles
//   Scream Low / Band                two slow op-amps that hit their rails
//   Clean Low / Band / High, Notch   a precise two-pole that only bends when driven
#pragma once
#include "mc_dsp.h"

namespace mc {

inline float tanh7(float x)                                                 // within 1e-4 of tanh
{
    x = clampf(x, -4.9f, 4.9f);
    const float q = x * x;
    return clampf(x * (135135.0f + q * (17325.0f + q * (378.0f + q))) / (135135.0f + q * (62370.0f + q * (3150.0f + q * 28.0f))), -1.0f, 1.0f);
}

struct Halfband {                                                           // twelve all-passes, better than 90 dB down
    float xa[6] = {}, ya[6] = {}, xb[6] = {}, yb[6] = {}, odd = 0;
    void clear() { *this = Halfband(); }
    static const float* ka() { static const float k[6] = { 0.036681502163648017f, 0.2746317593794541f, 0.56109896978791948f, 0.769741833862266f, 0.8922608180038789f, 0.962094548378084f }; return k; }
    static const float* kb() { static const float k[6] = { 0.13654762463195771f, 0.42313861743656667f, 0.6775400499741616f, 0.839889624849638f, 0.9315419599631839f, 0.9878163707328971f }; return k; }
    static float chain(const float* k, float* xs, float* ys, float v)
    {
        for (int i = 0; i < 6; ++i) { const float o = k[i] * (v - ys[i]) + xs[i]; xs[i] = v; ys[i] = o; v = o; }
        return v;
    }
    float down(float s0, float s1) { const float a = chain(ka(), xa, ya, s0), b = chain(kb(), xb, yb, odd); odd = s1; return 0.5f * (a + b); }
    void up(float v, float& s0, float& s1) { s0 = chain(ka(), xa, ya, v); s1 = chain(kb(), xb, yb, v); }   // separate object from down()
};

enum { F_OFF, F_ROUND, F_BRIGHT, F_BRIGHT12, F_ACID, F_SLOW, F_SBAND, F_CLOW, F_CBAND, F_CHIGH, F_HIGH24, F_NOTCH };

struct FilterCore {                                                         // one channel, one sample at the raised rate
    float s[4] = {}, bpPrev = 0, hpPrev = 0, dc = 0;
    void clear() { *this = FilterCore(); }

    // g = tan(pi f / rate), r = resonance 0..1, bass = how much of the lost bass is given back
    float cascade(int kind, float x, float g, float r, float bass)
    {
        const bool two = kind == F_BRIGHT12, round = kind == F_ROUND;
        const float satv = round ? 3.0f : 2.2f, head = round ? 3.4f : 2.5f, fbs = round ? 0.8f : 0.6f;
        const float k = two ? r * 3.4f : r < 0.8f ? r * 4.75f : 3.8f + (r - 0.8f) * 4.0f;                  // whistles near 85 %
        const float G = g / (1 + g), G2 = G * G, G4 = G2 * G2;
        const float in = head * tanh7(x * (1 + bass * k) / head);
        const float sum = (1 - G) * (((s[0] * G + s[1]) * G + s[2]) * G + s[3]);
        const float fb = fbs * tanh7((G4 * in + sum) / (1 + k * G4) / fbs);
        const float u = in - k * fb;
        float y = u, o[4];
        const float knee = 0.8f * satv, inv = round ? 1 / 2.4f : 1 / 1.76f, Gs = G * knee;
        for (int i = 0; i < 4; ++i)
        {
            const float t = clampf((y - s[i]) * inv, -1.5f, 1.5f), w = Gs * t * (1 - 0.148148f * t * t);   // the chip's bend, no division
            y = w + s[i]; s[i] = y + w; o[i] = y;
        }
        if (kind == F_HIGH24) return u - 4 * o[0] + 6 * o[1] - 4 * o[2] + o[3];
        return two ? o[1] : o[3];
    }
    // Diode ladder: each stage is pulled by its neighbours, so the poles spread; solved as one little matrix per sample.
    float acid(float x, float g, float r, float bass)
    {
        const float k = 15.5f * r;                                          // the real ladder needs about 17 to sing
        const float in = 1.6f * tanh7(x * (1 + 0.35f * bass * k) / 1.6f);
        const float a = 0.5f * g;                                           // the first capacitor is half the size of the rest
        // unknowns y0..y3:  y0 = s0 + g*(in - k*y3 - 2*y0 + y1)... back substitution from the far end
        const float d3 = 1 / (1 + a), b3 = a * d3, c3 = s[3] * d3;          // y3 = b3*y2 + c3
        const float d2 = 1 / (1 + 2 * a - a * b3), b2 = a * d2, c2 = (s[2] + a * c3) * d2;
        const float d1 = 1 / (1 + 2 * a - a * b2), b1 = a * d1, c1 = (s[1] + a * c2) * d1;
        // y3 as a line in y0
        const float m = b3 * b2 * b1, q = b3 * (b2 * c1 + c2) + c3;
        const float den = 1 + 2 * g - g * b1 + g * k * m;
        const float y0l = (s[0] + g * (in - k * q + c1)) / den;
        const float y3l = m * y0l + q;
        const float drive = in - 1.4f * tanh7(k * y3l / 1.4f);              // the loop clips first
        const float y0 = (s[0] + g * (drive + c1)) / (1 + 2 * g - g * b1), y1 = b1 * y0 + c1, y2 = b2 * y1 + c2, y3 = b3 * y2 + c3;
        s[0] = 2 * y0 - s[0]; s[1] = 2 * y1 - s[1]; s[2] = 2 * y2 - s[2]; s[3] = 2 * y3 - s[3];
        for (float& v : s) v = clampf(v, -4, 4);
        dc += 0.0008f * (y3 - dc);
        return 2.1f * (y3 - dc);
    }
    float scream(bool band, float x, float g, float r)
    {
        const float q = 1 - r, R = -0.02f + 1.02f * q * q, sl = 0.7f * (0.3f + 2 * std::min(g, 1.5f));
        const float in = 1.4f * tanh7(x * 1.2f);
        const float g1 = g / (1 + sl * std::fabs(hpPrev)), g2 = g / (1 + sl * std::fabs(bpPrev));
        const float hp = (in - (2 * R + g2) * s[0] - s[1]) / std::max(0.2f, 1 + 2 * R * g1 + g1 * g2), bp = g1 * hp + s[0], lp = g2 * bp + s[1];
        s[0] = clampf(bp + g1 * hp, -1.5f, 1.5f); s[1] = clampf(lp + g2 * bp, -1.5f, 1.5f);
        hpPrev = clampf(hp, -8, 8); bpPrev = clampf(bp, -1.5f, 1.5f);
        return band ? 1.3f * bpPrev * std::sqrt(2 * std::max(R, 0.05f)) : clampf(lp, -1.5f, 1.5f);
    }
    float clean(int kind, float x, float g, float r)
    {
        const float k = 2 - 1.96f * std::sqrt(r) * (0.5f + 0.5f * r);
        const float bend = 1 + 0.12f * s[0] * s[0];                         // the resonance leans on a soft diode pair
        const float kk = k * std::min(3.0f, bend), hp = (x - (kk + g) * s[0] - s[1]) / (1 + g * (g + kk)), bp = g * hp + s[0], lp = g * bp + s[1];
        s[0] = clampf(bp + g * hp, -6, 6); s[1] = clampf(lp + g * bp, -6, 6);
        return kind == F_CLOW ? lp : kind == F_CBAND ? bp * std::max(0.5f, k) : kind == F_CHIGH ? hp : hp + lp;
    }
    float run(int kind, float x, float g, float r, float bass)
    {
        switch (kind)
        {
            case F_ROUND: case F_BRIGHT: case F_BRIGHT12: case F_HIGH24: return cascade(kind, x, g, r, bass);
            case F_ACID: return acid(x, g, r, bass);
            case F_SLOW: return scream(false, x, g, r);
            case F_SBAND: return scream(true, x, g, r);
            case F_OFF: return x;
            default: return clean(kind, x, g, r);
        }
    }
    void heal() { if (!std::isfinite(s[0] + s[1] + s[2] + s[3] + bpPrev + hpPrev + dc)) clear(); for (float& v : s) if (std::fabs(v) < 1e-15f) v = 0; }
};

// Each pad's own filter: one knob, left closes a low pass, right opens a high pass. Runs only when turned.
struct PadFilter {
    float s1 = 0, s2 = 0, mix = 0, g = 0.1f;
    void clear() { s1 = s2 = mix = 0; }
    void run(float* x, int n, float cut, float res, float sr)
    {
        const float want = cut == 0 ? 0.0f : 1.0f;
        if (want == 0 && mix < 1e-3f) { mix = 0; s1 = s2 = 0; return; }
        const float a = std::fabs(cut), hz = cut < 0 ? 18000.0f * std::exp2(-9.0f * a) : 24.0f * std::exp2(8.9f * a);
        const float to = std::tan(kPi * std::min(hz, 0.44f * sr) / sr), st = (to - g) / (float)n, k0 = 1.9f - 1.82f * std::sqrt(res), mk = 1 - std::exp(-1.0f / (0.002f * sr));
        const bool high = cut > 0 || (cut == 0 && highWas); highWas = high;
        for (int i = 0; i < n; ++i)
        {
            g += st; mix += mk * (want - mix);
            const float k = k0 + 0.25f * s1 * s1, hp = (x[i] - (k + g) * s1 - s2) / (1 + g * (g + k)), bp = g * hp + s1, lp = g * bp + s2;
            s1 = clampf(bp + g * hp, -4, 4); s2 = clampf(lp + g * bp, -4, 4);
            x[i] += mix * ((high ? hp : lp) - x[i]);
        }
    }
    bool highWas = false;
};

}  // namespace mc
