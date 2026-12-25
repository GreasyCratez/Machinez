// GreasyCratez Machinez: one drum circuit. SPDX-License-Identifier: MIT. Copyright (c) 2026 GreasyCratez
//
// Every pad owns one Voice, as every button on the old machines owned one circuit, so a new hit lands on what still rings.
//   ringing filters (three)  drum skins, wood, claves: a trigger pulse kicks a decaying resonance
//   bass drum, two kinds     the ringing one (pitch starts high for 6 ms, then sighs down as it fades) and the swept oscillator
//   noise                    through a band / high / low pass, with one or two fades, or in bursts (clap, guiro)
//   square waves             two to six out of tune, through two band passes, each into a gate that clips toward its envelope
//   memory chips             our own calculated waves (mc_roms.h) with an analogue-style fade; Tune changes the reading speed
// then tone tilt, a low pass and a high pass. No allocation; everything per sample is adds and multiplies.
#pragma once
#include "mc_dsp.h"
#include "mc_roms.h"
#include "mc_sounds.h"

namespace mc {

struct Knobs { float tune = 0, decay = 0, tone = 0, snap = 0; };          // semitones, then -1..1 with 0 = the machine as it was

struct Svf2 {                                                              // clean two-pole filter (for noise and squares)
    float a1 = 0, a2 = 0, a3 = 0, k = 1, s1 = 0, s2 = 0;
    void clear() { s1 = s2 = 0; }
    void set(float hz, float q, float sr)
    {
        const float g = std::tan(kPi * clampf(hz, 10.0f, 0.46f * sr) / sr);
        k = 1.0f / q; a1 = 1.0f / (1.0f + g * (g + k)); a2 = g * a1; a3 = g * a2;
    }
    void run(float x, float& bp, float& lp)
    {
        const float v3 = x - s2, v1 = a1 * s1 + a2 * v3, v2 = s2 + a2 * s1 + a3 * v3;
        s1 = 2 * v1 - s1; s2 = 2 * v2 - s2; bp = v1; lp = v2;
    }
    float band(float x) { float b, l; run(x, b, l); return k * b; }        // 0 dB at the peak
    float high(float x) { float b, l; run(x, b, l); return x - k * b - l; }
    float low(float x) { float b, l; run(x, b, l); return l; }
};

struct Voice {
    const Spec* sp = nullptr;
    float sr = 44100, vel = 0;
    Knobs kn;
    bool on = false, dirty = true;
    long age = 0; int quiet = 0;
    Rng rng;
    // ringing filters
    float x[3] = {}, y[3] = {}, c[3] = {}, s[3] = {}, r[3] = {}, be = 0, beK = 0;
    // bass drums
    float kf = 0, kr = 0, ph = 0, env = 0, sw = 0, swK = 0, clickZ = 0, amp0 = 0; int kickAge = 1 << 30;
    // click
    float ck = 0, ckK = 0, ckG = 0;
    // noise
    Svf2 nz; float ne = 0, ne2 = 0, neK = 0, ne2K = 0, na = 0, naK = 1, ng = 0; int burst = 0, bursts = 0; float gapN = 0, gapLeft = 0;
    // squares
    float p[8] = {}, inc[8] = {}; Svf2 b1, b2, h1, h2; float me = 0, me2 = 0, ms = 0, meK = 0, me2K = 0, msK = 0;
    // memory
    int at = 0; float frac = 0, step = 0, re = 0, re2 = 0, reK = 0, re2K = 0;
    // out
    float tl = 0, tk = 0, hiG = 0, loG = 0, lz = 0, lk = 1, hz_ = 0, hk = 0, fade = 1, fadeStep = 0, atk = 0, atkK = 0, tail = 0, tailK = 0.98f, last = 0;

    void clear() { const uint32_t seed = rng.s; const float rate = sr; *this = Voice(); rng.s = seed; sr = rate; }
    float dec(float ms) const { return std::exp(-2.302585f / (std::max(0.4f, ms) * 0.001f * sr)); }      // falls to a tenth in ms

    void derive()
    {
        dirty = false;
        const Spec& q = *sp;
        const float ratio = std::exp2(kn.tune / 12.0f), len = std::pow(6.0f, kn.decay), bright = std::exp2(0.8f * kn.tone);
        if (q.kick == 0) for (int i = 0; i < 3; ++i)
        {
            const float w = std::min(2.9f, 2 * kPi * q.f[i] * ratio / sr);
            c[i] = std::cos(w); s[i] = std::sin(w); r[i] = dec(q.t[i] * len);
        }
        else { kf = 2 * kPi * std::min(q.f[0] * ratio, 1200.0f) / sr; kr = dec(q.t[0] * len); }
        beK = std::exp(-2.302585f * (float)TICK / (q.bendT * 0.001f * sr));
        swK = dec(q.bendT * std::exp2(1.6f * kn.tone));
        ckK = dec(q.kick == 2 ? 1.6f : 0.5f);
        if (q.ntype)
        {
            nz.set(q.nf * bright * (q.metal ? 1.0f : std::sqrt(ratio)), q.nq, sr);
            const float l = q.kick ? 1.0f : q.bursts ? 1.0f : len;
            neK = dec(q.nt * l); ne2K = dec(std::max(1.0f, q.nt2) * len); naK = q.natk > 0 ? 1 - std::exp(-1.0f / (q.natk * 0.001f * sr)) : 1.0f;
            ng = q.n * (q.kick ? 1.0f : q.a[0] > 0 ? std::exp2(2.0f * kn.snap) * (kn.snap < -0.98f ? 0.0f : 1.0f) : 1.0f);
        }
        if (q.metal)
        {
            for (int i = 0; i < q.metal; ++i) inc[i] = std::min(0.45f, q.m[i] * ratio / sr);
            const float up = bright * std::pow(ratio, q.metal == 2 ? 1.0f : 0.35f);
            b1.set(q.mf1 * up, q.mq1, sr); if (q.mb > 0) b2.set(q.mf2 * up, q.mq2, sr);
            h1.set(std::min(q.mhp * up, 0.40f * sr), q.metal == 2 ? 0.7f : 0.95f, sr); h2.set(1700 * up, 0.8f, sr);
            meK = dec(q.mt1 * len); me2K = dec(q.mt2 * len); msK = dec(q.mstrT);
        }
        if (q.rom >= 0) { step = kRoms[q.rom].rate / sr * ratio; reK = dec(q.t[0] * len); re2K = dec(q.t[1]); }
        const float tilt = q.kick ? 0.0f : q.rom >= 0 ? kn.tone : 0.6f * kn.tone;
        tk = onePole(q.rom >= 0 ? 2600.0f : 1500.0f, sr);
        hiG = dB(tilt > 0 ? 9 * tilt : 15 * tilt) - 1; loG = dB(tilt > 0 ? -5 * tilt : 2 * -tilt) - 1;
        const float cut = q.lp * (q.kick ? std::exp2(2.4f * kn.tone) : 1.0f);
        lk = q.lp > 0 && cut < 0.4f * sr ? onePole(cut, sr) : 1.0f;
        hk = onePole(q.hp * (ratio < 1 ? ratio : 1.0f), sr);
    }

    void trigger(const Spec& next, const Knobs& k, float velocity, double seconds)
    {
        const bool changed = sp != &next;
        const float was = on ? last : 0.0f;
        if (changed) { clear(); sp = &next; }
        kn = k; vel = velocity;
        derive();
        const Spec& q = next;
        const float snap = std::exp2(2.0f * kn.snap) * (kn.snap < -0.98f ? 0.0f : 1.0f);
        if (q.kick == 0) for (int i = 0; i < 3; ++i) if (q.a[i] > 0 && q.rom < 0)
        {
            const float bal = i == 0 ? std::exp2(-1.2f * kn.tone) : std::exp2(1.2f * kn.tone);
            const float a = q.a[i] * (q.a[1] > 0 ? bal : 1.0f), top = 1.35f * a * velocity;
            x[i] += a * velocity;
            const float m = std::sqrt(x[i] * x[i] + y[i] * y[i]);
            if (m > top) { x[i] *= top / m; y[i] *= top / m; }
        }
        be = 1;
        if (q.kick == 1)
        {
            x[0] += velocity; kickAge = 0; amp0 = velocity;
            const float m = std::sqrt(x[0] * x[0] + y[0] * y[0]), top = 1.25f * velocity;
            if (m > top) { x[0] *= top / m; y[0] *= top / m; }
        }
        if (q.kick == 2) { ph = 0; env = velocity; sw = 1; amp0 = velocity; }
        ck = 1; ckG = q.click * snap * velocity;
        if (q.ntype)
        {
            ne = velocity * (q.kick ? snap : 1.0f); ne2 = q.n2 * velocity * (q.bursts ? snap : 1.0f); na = 0;
            burst = 1; bursts = q.bursts; gapN = q.gap * 0.001f * sr; gapLeft = gapN;
        }
        if (q.metal)
        {
            if (!on || changed) for (int i = 0; i < q.metal; ++i) { const double z = seconds * q.m[i]; p[i] = (float)(z - std::floor(z)); }      // they never stopped running
            me = velocity; me2 = velocity * q.mb; ms = q.mstr * velocity * snap;
        }
        if (q.rom >= 0) { at = 0; frac = 0; re = velocity * q.a[0]; re2 = velocity * q.a[1] * snap; }
        // a circuit that starts afresh must not step: what sounded a moment ago slides out in two milliseconds
        if (changed || q.kick == 2 || q.rom >= 0) tail = was;
        tailK = std::exp(-1.0f / (0.0012f * sr));
        // sounds with no click, wires or bursts of their own: Snap sharpens or softens the first few milliseconds instead
        const bool plain = q.kick == 0 && q.click <= 0 && q.mstr <= 0 && !(q.ntype && ((q.a[0] > 0 && q.n > 0) || (q.bursts && (q.bursts <= 4 || q.n2 > 0)))) && !(q.rom >= 0 && q.a[1] > 0);
        atk = plain ? (kn.snap > 0 ? 1.8f : 1.0f) * kn.snap : 0.0f; atkK = std::exp(-1.0f / ((kn.snap > 0 ? 0.004f : 0.009f) * sr));
        fade = 1; fadeStep = 0; on = true; age = 0; quiet = 0;
    }
    void choke() { if (on && fadeStep == 0) fadeStep = 1.0f / (0.004f * sr); }

    // Up to eight square waves at once, their corners rounded (two-sample polynomial), four to a vector.
    void squares(int count, float* sum, int n)
    {
        typedef int i4 __attribute__((vector_size(16)));
        const v4 one = splat(1.0f), duty = splat(0.48f), two = splat(2.0f);
        for (int i = 0; i < n; ++i) sum[i] = 0;
        for (int k = 0; k < count; k += 4)
        {
            v4 ph, st, rt, use;
            for (int j = 0; j < 4; ++j) { const bool on_ = k + j < count; ph[j] = on_ ? p[k + j] : 0.2f; st[j] = on_ ? inc[k + j] : 0.0f; rt[j] = on_ ? 1.0f / std::max(1e-6f, inc[k + j]) : 0.0f; use[j] = on_ ? 1.0f : 0.0f; }
            const v4 edge = one - st;
            auto pick = [](i4 m, v4 v) { return (v4)(m & (i4)v); };
            auto blep = [&](v4 t) {
                const v4 a = t * rt, b = (t - one) * rt;
                return pick(t < st, a * (two - a) - one) + pick(t > edge, b * (b + two) + one);
            };
            for (int i = 0; i < n; ++i)
            {
                ph += st; ph -= pick(ph >= one, one);
                v4 u = ph - duty; u += pick(u < splat(0.0f), one);
                const v4 v = (pick(ph < duty, two) - one + blep(ph) - blep(u)) * use;
                sum[i] += v[0] + v[1] + v[2] + v[3];
            }
            for (int j = 0; j < 4 && k + j < count; ++j) p[k + j] = ph[j];
        }
    }
    // the old gates: the wave opens a transistor as far as the envelope lets it, so it clips toward the envelope
    static float swing(float v, float e) { v = 0.5f + 1.7f * v; return e * (v < 0 ? 0.0f : v > 1 ? 1.0f : v * v * (3 - 2 * v)); }

    void render(float* out, int n)
    {
        if (!on) { std::memset(out, 0, sizeof(float) * (size_t)n); return; }
        if (dirty) derive();
        const Spec& q = *sp;
        for (int i = 0; i < n; ++i) out[i] = 0;
        if (q.kick == 0 && q.rom < 0) for (int j = 0; j < 3; ++j) if (q.a[j] > 0)
        {
            float cc = c[j], ss = s[j];
            if (q.bend > 0 && be > 0.004f) { const float w = std::min(2.9f, 2 * kPi * q.f[j] * std::exp2(kn.tune / 12) * (1 + q.bend * be) / sr); cc = std::cos(w); ss = std::sin(w); }
            cc *= r[j]; ss *= r[j];
            float a = x[j], b = y[j];
            for (int i = 0; i < n; ++i) { const float t = cc * a - ss * b; b = ss * a + cc * b; a = t; out[i] += b; }
            x[j] = a; y[j] = b;
        }
        if (q.bend > 0) be *= beK;
        if (q.body > 0) { const float g = q.body, m = 1 / shape(g); for (int i = 0; i < n; ++i) out[i] = shape(out[i] * g) * m * 0.7f; }
        if (q.kick == 1)
        {
            float a = x[0], b = y[0];
            const float hold = 0.0055f * sr, lead = 1.0f / (0.0009f * sr), sigh = q.bend;
            const float level = std::min(1.0f, amp0 * 1.2f);
            for (int i = 0; i < n; ++i)
            {
                // first 6 ms: the shaper holds the centre more than an octave up; then it lets go
                const float left = hold - (float)kickAge, up = left > 0 ? 1.45f : left * lead > -1 ? 1.45f * (1 + left * lead) : 0.0f;
                // the leak: while the wave swings below a diode drop the circuit runs faster, so a loud wave is sharp and sighs down
                const float low = -b - 0.10f * (1 - 0.5f * level), leak = low > 0 ? std::min(1.0f, low * 1.8f) : 0.0f;
                const float w = kf * (1 + up + 1.55f * sigh * leak), w2 = w * w;
                const float co = 1 - w2 * (0.5f - w2 * (1.0f / 24)), si = w * (1 - w2 * (1.0f / 6 - w2 * (1.0f / 120)));
                const float rr = left > 0 ? 1.0f : kr;
                const float t = rr * (co * a - si * b); b = rr * (si * a + co * b); a = t;
                ++kickAge;
                out[i] += b;
            }
            x[0] = a; y[0] = b;
        }
        if (q.kick == 2)
        {
            for (int i = 0; i < n; ++i)
            {
                sw *= swK; env *= kr;
                ph += kf * (1.0f / (2 * kPi)) * (1 + q.bend * sw);
                if (ph >= 1) ph -= 1;
                const float tr = ph < 0.25f ? 4 * ph : ph < 0.75f ? 2 - 4 * ph : 4 * ph - 4;      // the triangle, then its diode shaper
                out[i] += env * 1.06f * (tr * (1.42f - 0.42f * tr * tr));
            }
        }
        if (ckG > 0 && ck > 1e-4f)
            for (int i = 0; i < n; ++i) { ck *= ckK; const float v = ckG * ck; out[i] += v - clickZ; clickZ += 0.25f * (v - clickZ); }
        else clickZ *= 0.5f;
        if (q.ntype && (ne > 1e-6f || ne2 > 1e-6f || burst < bursts))
        {
            for (int i = 0; i < n; ++i)
            {
                if (burst < bursts && (gapLeft -= 1) <= 0)
                {
                    ++burst; ne = vel;
                    const float t = (float)burst / (float)bursts;
                    gapLeft = 0.001f * sr * (t < 0.55f ? q.gap : q.gap2) * (bursts <= 4 ? std::exp2(0.8f * kn.snap) : std::pow(6.0f, 0.35f * kn.decay));
                    if (burst == bursts && bursts <= 4) neK = dec(q.nt * 2.0f);
                }
                ne *= neK; ne2 *= ne2K;
                const float e = ne + ne2;
                na += naK * (e - na);
                const float w = rng.bi(), f = q.ntype == 1 ? nz.band(w) * 1.6f : q.ntype == 2 ? nz.high(w) : nz.low(w) * 2.0f;
                out[i] += ng * (e < na ? e : na) * f;
            }
        }
        if (q.metal && (me > 1e-6f || me2 > 1e-6f))
        {
            const float g = q.metal == 2 ? 0.5f : q.metal == 3 ? 0.4f : 1.0f / std::sqrt((float)q.metal) * 0.62f;
            float sum[TICK];
            squares(q.metal, sum, n);
            if (q.mn > 0) for (int i = 0; i < n; ++i) sum[i] += q.mn * rng.bi() * 1.4f;
            const bool low = q.mb > 0;
            for (int i = 0; i < n; ++i)
            {
                const float v = sum[i] * g;
                me *= meK; ms *= msK;
                float o = h1.high(swing(b1.band(v), me + ms));
                if (low) { me2 *= me2K; o += h2.high(swing(b2.band(v), me2 + 0.6f * ms)); }
                out[i] += o;
            }
        }
        if (q.rom >= 0)
        {
            const Rom& m = kRoms[q.rom];
            for (int i = 0; i < n && at < m.len; ++i)
            {
                auto cell = [&](int k) { if (k < 0) return 0.0f; if (k >= m.len) { if (!m.loop) return 0.0f; k -= m.len - m.loop; } return (float)m.data[k]; };
                const float xm = cell(at - 1), x0 = cell(at), x1 = cell(at + 1), x2 = cell(at + 2), f = frac;
                const float c1 = 0.5f * (x1 - xm), c2 = xm - 2.5f * x0 + 2 * x1 - 0.5f * x2, c3 = 0.5f * (x2 - xm) + 1.5f * (x0 - x1);
                re *= reK; re2 *= re2K;
                out[i] += (((c3 * f + c2) * f + c1) * f + x0) * (1.0f / 127) * (re + re2);
                frac += step; const int adv = (int)frac; frac -= (float)adv; at += adv;
                if (m.loop && at >= m.len) at -= m.len - m.loop;
            }
        }
        float peak = 0;
        for (int i = 0; i < n; ++i)
        {
            float v = out[i];
            tl += tk * (v - tl); v += hiG * (v - tl) + loG * tl;
            lz += lk * (v - lz); v = lz;
            hz_ += hk * (v - hz_); v -= hz_;
            v *= q.gain * fade * (1 + atk); atk *= atkK;
            if (fadeStep > 0) fade = std::max(0.0f, fade - fadeStep);
            if (tail != 0) { v += tail; tail *= tailK; if (std::fabs(tail) < 1e-7f) tail = 0; }
            out[i] = v;
            peak = std::max(peak, std::fabs(v));
        }
        last = out[n - 1];
        age += n;
        if (peak < 5e-5f && burst >= bursts) quiet += n; else quiet = 0;
        if (fade <= 0 || quiet > 1024) { on = false; for (int i = 0; i < 3; ++i) x[i] = y[i] = 0; env = me = me2 = ne = ne2 = 0; last = tail = 0; tl = lz = hz_ = 0; }
    }
};

}  // namespace mc
