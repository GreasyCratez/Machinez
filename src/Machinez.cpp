// GreasyCratez Machinez: eight classic drum machines rebuilt as circuits. SPDX-License-Identifier: MIT
// Copyright (c) 2026 GreasyCratez
//
// Signal flow (each part's file says how it works):
//   pads / keys / the 16 keys on the screen / the built-in 16-step groove
//   -> sixteen voices (mc_voice.h; what each drum is: tools/sounds.py -> mc_sounds.h; our own calculated waves: mc_roms.h)
//   -> each: dirt -> its own filter (mc_filter.h) -> level, pan, echo and reverb sends
//   -> mc_fx.h: main filter -> fuzz -> old sampler -> phaser -> echo + reverb -> drive -> glue -> tone -> width -> volume
//
// Parameters: tools/panel.py (writes mc_params.h; never reorder a released list). 0 is Volume, which the MPC nudges on a load.
//   Kit          picks a machine for all sixteen drums at once; each drum can then be taken from another machine
//   e....        the chosen drum's controls: a mirror of that drum's own, so the Q-Links always turn the pad you hit
//   c....        the groove: four steps in one whole number, base three (rest, step, accent)
//   after kKey0  touch keys, and after kLive0 what the screen shows (names, the face, the lamps)
//   Last, the PADS page: Learn (which drum waits for a pad) and a read-out a drum. The map itself is pads_ (gc_padmap.h),
//   a note-to-note translation in front of midi(); it is saved in the project and in pads.dat.
//
// Realtime: no allocation, locks, files or logging in process(). Everything is built in the constructor.
#include "mc_params.h"
#include "mc_voice.h"
#include "mc_fx.h"
#include "mc_patterns.h"
#include "mc_bank.h"
#include "gc_preset_report.h"
#include "gc_padmap.h"
#include "mpc_resources.h"

#include <atomic>
#include <chrono>
#include <memory>

using namespace mc;

namespace {
int64_t nowMs() { return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
constexpr int laneParam(int l, int k) { return kp01mach + l * kLaneParams + k; }
constexpr int CELLS = 64;
static_assert(kp16level == laneParam(15, L_level) && kelevel == kemach + L_level && kc164 == kc011 + CELLS - 1, "the lanes lie side by side");
enum { KICK = 0, SNARE = 2, CLAP = 3, SNARE2 = 4, HAT = 6, SHAKER = 8, OPEN = 10, CRASH = 13, RIDE = 15, LATIN_KIT = 4 };
int digit(int cell, int i) { for (; i > 0; --i) cell /= 3; return cell % 3; }
}  // namespace

class Machinez : public mpc::Plugin
{
    struct Lane {
        Voice v; PadFilter f; Knobs k;
        float extra = 0, gl = 0, gr = 0, ge = 0, gs = 0, tl = 0, tr = 0, te = 0, ts = 0, cut = 0, res = 0, env = 0, dirt = 0, shown = 0;
        int mach = 0, hang = 0;
    };
    struct Core { Lane lane[kLanes]; Fx fx; };
    std::unique_ptr<Core> core_;
    gc::PadMap pads_;
    int learnFor_ = 0, learnLeft_ = 0;
    FxSet set_;
    float sr_ = 44100, bend_ = 0, pump_ = 0, pumpTo_ = 0;
    double seconds_ = 0, free_ = 0, lfo_ = 0;
    // the groove
    bool going_ = false; long next_ = 0; double expect_ = 0; int stepNow_ = -1, stepShown_ = -1;
    float stepVel_ = 0.7f;
    // the screen and the host
    std::atomic<bool> clear_{ true }, picking_{ false }, sync_{ true };
    std::atomic<int64_t> quietUntil_{ 0 };
    bool dirtyParam_[Count] = {}; int dirtyCount_ = 0, reportNext_ = 0, lampClock_ = 0, lampNext_ = 0, mirrored_ = -1, kit_ = -1, pattern_ = -1;
    float edit_[kLaneParams] = {}, keyLast_[kLive0 - kKey0] = {}, kept_[Count] = {};
    int said_[5] = { -1, -1, -1, -1, -1 };

    static mpc::PluginInfo infoForHost()
    {
        mpc::PluginInfo i;
        i.name = "Machinez";
        i.vendor = "GreasyCratez";
        i.uniqueId = MPC_FOURCC('M', 'c', 'n', 'z');    // == "uid" in plugin.json
        i.version = 2000;                                // 0.2.0
        i.isInstrument = true;
        i.numInputs = 0;
        i.numOutputs = 2;
        i.tailSamples = 441000;
        return i;
    }

public:
    Machinez() : mpc::Plugin(infoForHost()), core_(std::make_unique<Core>())
    {
        std::vector<float> seed((size_t)Count);
        for (int j = 0; j < Count; ++j)
        {
            mpc::Param d = descriptor(j);
            if (j >= kc011 && j < kc011 + CELLS) d.def = (float)kPatternCells[1][j - kc011];      // the first groove is there from the start
            addParam(d);
            seed[(size_t)j] = d.def;
        }
        for (const auto& b : factoryBank)
        {
            std::vector<float> v = seed;
            for (int j = kc011; j < kc011 + CELLS; ++j) v[(size_t)j] = (float)kPatternCells[b.pattern][j - kc011];
            v[kpattern] = (float)b.pattern; v[kkit] = (float)b.kit;
            for (int l = 0; l < kLanes; ++l) v[(size_t)laneParam(l, L_mach)] = (float)b.kit;
            v[kemach] = (float)b.kit;
            for (int j = 0; j < b.count; ++j) v[(size_t)b.values[j].id] = b.values[j].value;
            for (int k = 0; k < kLaneParams; ++k) v[(size_t)(kemach + k)] = v[(size_t)laneParam(0, k)];
            v[kfacenow] = (float)b.kit;
            addProgram(b.name, v);
        }
        for (int l = 0; l < kLanes; ++l) core_->lane[l].v.rng.s = 0x9E3779B9u * (uint32_t)(l + 1) | 1u;
        quietUntil_.store(nowMs() + 2000);
        int first[kLanes];
        for (int l = 0; l < kLanes; ++l) first[l] = 36 + l;                 // A01..A16
        pads_.start(mpc::detail::computePluginFolder(), first, kLanes);
    }
    void padsAsBuilt() { pads_.clear(); }                                    // a project is about to load

    void prepare(double, int) override { reset(); }
    void reset() override { clear_.store(true, std::memory_order_release); }

    // a program changes the sound and the groove; what your hands are on (run, keys, face, chosen drum) stays
    void beforePick() { picking_.store(true, std::memory_order_release); for (int j = 0; j < Count; ++j) kept_[j] = getNormalised(j); }
    void afterPick()
    {
        for (int j : { (int)krun, (int)kfollow, (int)kkeys, (int)kface, (int)kup, (int)klane }) setNormalised(j, kept_[j]);
        for (int j = kKey0; j < Count; ++j) if (j != kfacenow) setNormalised(j, kept_[j]);
        sync_.store(true, std::memory_order_release);
        picking_.store(false, std::memory_order_release);
    }

    // ----- state: parameters hold everything; this block only tells us that a project was loaded -------------------------
    void saveExtraState(std::vector<uint8_t>& out) override { out = { 'M', 'C', 'N', '1' }; pads_.save(out); }
    void loadExtraState(const uint8_t* data, size_t size) override { pads_.load(data, size); quietUntil_.store(nowMs() + 2000); sync_.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override
    {
        if (ctx.numOutputs < 1 || ctx.numFrames < 1) return;
        const float rate = ctx.sampleRate >= 16000.0 && ctx.sampleRate <= 192000.0 ? (float)ctx.sampleRate : 44100.0f;
        if (clear_.exchange(false, std::memory_order_acq_rel) || sr_ != rate) wake(rate);
        const auto& t = ctx.transport;
        double bpm = t.bpm;
        if (!t.tempoValid || !(bpm >= 20 && bpm <= 400)) bpm = 120;
        const bool song = t.playing && t.ppqValid && std::isfinite(t.ppqPos) && std::fabs(t.ppqPos) < 1e7;
        const bool busy = picking_.load(std::memory_order_acquire);
        if (!busy) { follow(); keys(); }
        derive((float)bpm);
        learning(ctx.numFrames);
        report();
        const int fl = getInt(kfollow), run = getInt(krun);
        const bool select = fl == 2 || (fl == 1 && !(t.valid && t.playing)), go = run == 2 || (run == 1 && song);
        const double perBeat = bpm / (60.0 * sr_);
        if (!go) { going_ = false; stepNow_ = -1; }
        else if (!going_ && !song) free_ = 0;
        int event = 0, done = 0;
        while (done < ctx.numFrames)
        {
            while (event < ctx.numMidiEvents && ctx.midi[event].sampleOffset <= done) midi(ctx.midi[event++], select);
            int n = std::min(TICK, ctx.numFrames - done);
            if (event < ctx.numMidiEvents) n = std::min(n, std::max(1, ctx.midi[event].sampleOffset - done));
            const double beat = song ? t.ppqPos + done * perBeat : free_;
            if (go) n = groove(beat, perBeat, n);
            if (song) lfo_ = beat; else lfo_ += n * perBeat;
            float l[TICK], r[TICK];
            render(l, r, n, t.playing);
            for (int i = 0; i < n; ++i)
            {
                ctx.outputs[0][done + i] = ctx.numOutputs > 1 ? l[i] : 0.5f * (l[i] + r[i]);
                if (ctx.numOutputs > 1) ctx.outputs[1][done + i] = r[i];
            }
            free_ += n * perBeat; seconds_ += n / (double)sr_; done += n;
        }
        while (event < ctx.numMidiEvents) midi(ctx.midi[event++], select);
        if (seconds_ > 3000) seconds_ -= 3000;
        for (int l = 0; l < kLanes; ++l) put(kpad0 + l, (float)pads_.padOf(l));
        lamps(ctx.numFrames);
    }

    bool formatValue(int j, float v, std::string& out) override
    {
        char b[64];
        auto print = [&](const char* f, double x) { std::snprintf(b, sizeof b, f, x); out = b; return true; };
        const int n = (int)std::lround(v), sel = std::clamp(getInt(klane), 0, kLanes - 1);
        if (j < 0 || j >= Count) return false;
        if (j >= klearn)
        {
            if (j == klearn) return false;
            if (n >= gc::PadMap::kNone) out = "None";
            else if (n >= 36 && n < 100) { std::snprintf(b, sizeof b, "%c%02d", 'A' + (n - 36) / 16, 1 + (n - 36) % 16); out = b; }
            else { std::snprintf(b, sizeof b, "Note %d", n); out = b; }
            return true;
        }
        auto sound = [&](int l) {
            const int m = std::clamp(getInt(laneParam(l, L_mach)), 0, kMachines - 1);
            const Spec& s = kSound[m][l];
            out = s.name;
            if (s.source >= 0) { out += " ("; out += kMachineName[s.source]; out += ")"; }
            return true;
        };
        if (j >= kLive0)
        {
            out.clear();
            if (j == ktdrum) { std::snprintf(b, sizeof b, "A%02d  %s", sel + 1, kLaneName[sel]); out = b; }
            else if (j == ktsound) sound(sel);
            else if (j == ktkit) { const int m = std::clamp(getInt(kkit), 0, kMachines - 1); out = kMachineName[m]; for (int l = 0; l < kLanes; ++l) if (getInt(laneParam(l, L_mach)) != m) { out += " +"; break; } }
            else if (j == ktpat) param(kpattern).choices.empty() ? (void)0 : (void)(out = param(kpattern).choices[(size_t)std::clamp(getInt(kpattern), 0, kPatterns - 1)]);
            else if (j == ktinfo) out = getInt(krun) == 0 ? (getInt(kkeys) ? "Keys: steps" : "Keys: play") : getInt(krun) == 1 ? "Runs with the song" : "Running";
            else if (j == kfacenow) out = kMachineName[std::clamp(n, 0, kMachines - 1)];
            return true;
        }
        if (j >= kKey0) { out.clear(); return true; }
        if (j >= kc011 && j < kc011 + CELLS) { for (int i = 0; i < 4; ++i) b[i] = ".xX"[digit(std::clamp(n, 0, 80), i)]; b[4] = 0; out = b; return true; }
        int k = -1;
        if (j >= kp01mach) k = (j - kp01mach) % kLaneParams; else if (j >= kemach) k = j - kemach;
        auto two = [&](const char* lo, const char* hi, const char* mid) { if (n == 0) { out = mid; return true; } std::snprintf(b, sizeof b, "%s %d", n < 0 ? lo : hi, std::abs(n)); out = b; return true; };
        switch (k)
        {
            case L_mach: return false;
            case L_tune: if (std::fabs(v) < 0.05f) { out = "Stock"; return true; } return print("%+.1f st", v);
            case L_decay: case L_tone: case L_snap: if (std::fabs(v - 50) < 0.5f) { out = "Stock"; return true; } return print("%+.0f", 2 * (v - 50));
            case L_cut: return two("Low", "High", "Open");
            case L_env: return two("-", "+", "Off");
            case L_pan: return two("L", "R", "Centre");
            default: break;
        }
        switch (j)
        {
            case kfcut: { const double hz = 20.0 * std::pow(2.0, 9.85 * v / 100); return hz >= 1000 ? print("%.1f kHz", hz * 0.001) : print("%.0f Hz", hz); }
            case kfenv: return two("-", "+", "Off");
            case ksteps: return print("%.0f", n);
            case klane: out = kLaneName[std::clamp(n, 0, kLanes - 1)]; return true;
            case kflow: if (n == 0) { out = "Off"; return true; } return print("%.0f Hz", 20.0 * std::pow(2.0, 5.6 * v / 100));
            case kshuffle: return print("%.0f %%", 50 + 0.25 * v);
            case kprate: return print("%.2f Hz", phaserHz(v * 0.01f));
            default: break;
        }
        const char* u = kUnit[j];
        if (!*u) return false;
        out = param(j).display(v) + " " + u;                             // the MPC shows only this text, so the unit goes in it
        return true;
    }

private:
    static float phaserHz(float x) { return 0.05f * std::exp2(6.6f * x); }

    void wake(float rate)
    {
        sr_ = rate; bend_ = 0; pump_ = pumpTo_ = 0; going_ = false; stepNow_ = stepShown_ = -1; lampClock_ = 0;
        for (Lane& l : core_->lane) { l.v.sr = rate; l.v.clear(); l.f.clear(); l.extra = 0; l.hang = 0; l.shown = 0; }
        core_->fx.reset(rate);
        derive(120);
        for (Lane& l : core_->lane) { l.gl = l.tl; l.gr = l.tr; l.ge = l.te; l.gs = l.ts; }
    }

    // ================================================ playing =========================================================
    void hit(int l, float vel, float pitch = 0)
    {
        Lane& a = core_->lane[l];
        const float depth = get(kvel) * 0.01f, amp = 1 - depth * (1 - std::pow(clampf(vel, 0.01f, 1.0f), 1.7f));
        const int m = std::clamp(getInt(laneParam(l, L_mach)), 0, kMachines - 1);
        a.mach = m; a.extra = pitch;
        Knobs k = a.k; k.tune += pitch + 12 * bend_;
        a.v.trigger(kSound[m][l], k, amp, seconds_);
        a.hang = 4096;
        a.shown = std::max(a.shown, 0.35f + 0.65f * amp);
        if (getInt(kchoke) == 1 && (l == HAT || l == OPEN))
        {
            Lane& o = core_->lane[l == HAT ? OPEN : HAT];
            if (l == HAT && o.mach != LATIN_KIT) o.v.choke();
        }
        if (l == KICK) pumpTo_ = 1;
        const int f = getInt(kftrig);
        const bool snare = l == SNARE || l == CLAP || l == SNARE2, hat = l == HAT || l == OPEN || l == CRASH || l == RIDE || l == SHAKER;
        if (f == 0 || (f == 1 && l == KICK) || (f == 2 && snare) || (f == 3 && hat)) core_->fx.hit();
    }
    void midi(const mpc::MidiEvent& e, bool select)
    {
        if (e.isPitchBend()) { bend_ = (float)e.pitchBend() / 8192.0f; return; }
        if (e.isAllNotesOff()) { for (Lane& l : core_->lane) l.v.choke(); return; }
        if (!e.isNoteOn()) return;
        const int raw = e.note() & 127;
        const float vel = (float)e.velocity() / 127.0f;
        const bool tuned = raw >= 60 && getInt(kup) == 1;                    // a keyboard note, not a pad: never remapped
        const int wait = getInt(klearn);
        if (!tuned && wait >= 1 && wait <= kLanes) { pads_.learn(wait - 1, raw); stopLearning(); }
        const int n = tuned ? raw : pads_.translate(raw);
        if (tuned) { hit(std::clamp(getInt(klane), 0, kLanes - 1), vel, (float)(n - 60)); return; }
        const int l = ((n - 36) % kLanes + kLanes) % kLanes;
        hit(l, vel);
        if (select && l != getInt(klane)) put(klane, (float)l);
    }

    // The PADS page: a tile that waits gives up after 10 s; the last choice puts every pad back.
    void stopLearning() { put(klearn, 0); learnFor_ = 0; }
    void learning(int frames)
    {
        const int wait = getInt(klearn);
        if (wait > kLanes) { pads_.reset(); stopLearning(); }
        else if (wait != learnFor_) { learnFor_ = wait; learnLeft_ = (int)(10 * sr_); }
        else if (wait > 0 && (learnLeft_ -= frames) <= 0) stopLearning();
    }

    // Sixteen steps a bar, locked to the song when it plays. Every second step comes late by Shuffle. Returns how many samples may
    // be rendered before the next step is due, so each step lands on its own sample.
    int groove(double beat, double perBeat, int n)
    {
        const double pos = beat * 4, per = perBeat * 4, late = 0.5 * get(kshuffle) * 0.01;
        auto when = [&](long k) { return (double)k + ((k & 1) ? late : 0.0); };
        if (!going_ || std::fabs(pos - expect_) > 0.05) { next_ = (long)std::floor(pos) - 1; while (when(next_) < pos - 1e-3) ++next_; going_ = true; }
        const int len = std::clamp(getInt(ksteps), 1, 16);
        for (int guard = 0; guard < 4 && when(next_) <= pos + 0.5 * per; ++guard)
        {
            const int s = (int)(((next_ % len) + len) % len);
            stepNow_ = s;
            for (int l = 0; l < kLanes; ++l)
                if (const int d = digit(std::clamp(getInt(kc011 + 4 * l + s / 4), 0, 80), s % 4)) hit(l, d == 2 ? 1.0f : stepVel_);
            ++next_;
        }
        const double until = (when(next_) - pos) / per;
        if (until < n) n = std::max(1, (int)std::lround(until));
        expect_ = pos + n * per;
        return n;
    }

    void derive(float bpm)
    {
        auto pc = [&](int j) { return get(j) * 0.01f; };
        for (int l = 0; l < kLanes; ++l)
        {
            Lane& a = core_->lane[l];
            const int o = laneParam(l, 0);
            Knobs k;
            k.tune = get(o + L_tune); k.decay = (get(o + L_decay) - 50) * 0.02f; k.tone = (get(o + L_tone) - 50) * 0.02f; k.snap = (get(o + L_snap) - 50) * 0.02f;
            a.k = k;
            k.tune += a.extra + 12 * bend_;
            if (k.tune != a.v.kn.tune || k.decay != a.v.kn.decay || k.tone != a.v.kn.tone || k.snap != a.v.kn.snap) { a.v.kn = k; a.v.dirty = true; }
            a.cut = pc(o + L_cut); a.res = pc(o + L_res); a.env = pc(o + L_env); a.dirt = pc(o + L_dirt);
            const float lv = get(o + L_level) / 80.0f, g = lv * lv, p = pc(o + L_pan);
            a.tl = g * std::sqrt(std::min(1.0f, 1 - p)); a.tr = g * std::sqrt(std::min(1.0f, 1 + p));
            const float e = pc(o + L_echo), r = pc(o + L_room);
            a.te = g * e * e; a.ts = g * r * r;
        }
        const float acc = pc(kaccent);
        stepVel_ = 0.95f - 0.5f * acc;
        FxSet& f = set_;
        f.sr = sr_;
        f.model = getInt(kfmodel); f.cut = pc(kfcut); f.res = pc(kfres); f.fdrive = pc(kfdrive); f.fenv = pc(kfenv); f.fatt = pc(kfattack); f.fdec = pc(kfdecay);
        f.trig = getInt(kftrig); f.lshape = getInt(kfshape); f.ldepth = pc(kfdepth); f.lspread = pc(kfspread); f.fmix = pc(kfmix); f.flow = pc(kflow); f.fbass = pc(kfbass);
        static const float beats[12] = { 0.125f, 1.0f / 6, 0.25f, 1.0f / 3, 0.5f, 0.75f, 1, 1.5f, 2, 4, 8, 16 };
        f.lbeats = beats[std::clamp(getInt(kfrate), 0, 11)];
        f.fuzz = pc(kfuzz); f.ftone = pc(kftone); f.fkeep = pc(kfkeep); f.fzmix = pc(kfzmix);
        f.bits = getInt(ksampler); f.srate = get(ksrate) * 1000; f.grit = pc(ksgrit); f.smix = pc(ksmix);
        f.pmix = pc(kpmix); f.prate = phaserHz(pc(kprate)); f.pdepth = pc(kpdepth); f.pfb = pc(kpfb);
        static const float et[7] = { 0.25f, 1.0f / 3, 0.5f, 0.75f, 1, 1.5f, 2 };
        f.eamt = pc(kxamt); f.esamp = et[std::clamp(getInt(kxtime), 0, 6)] * 60.0f / bpm * sr_; f.efb = pc(kxfb); f.heads = getInt(kxheads); f.etone = pc(kxtone);
        f.ewow = pc(kxwow); f.esat = pc(kxsat); f.espread = pc(kxspread); f.esend = pc(kxsend);
        f.rtype = getInt(krtype); f.ramt = pc(kramt); f.rsize = pc(krsize); f.rtone = pc(krtone); f.rsend = pc(krsend); f.rlow = pc(krlow); f.rduck = pc(krduck);
        f.drive = pc(kdrive); f.glue = pc(kglue); f.bass = get(kbass); f.treble = get(ktreble); f.width = pc(kwidth); f.volume = dB(get(kvolume));
    }

    // does this drum go through the main filter?
    static bool routed(int route, int l)
    {
        const bool hat = l == HAT || l == OPEN || l == CRASH || l == RIDE || l == SHAKER;
        switch (route) { case 1: return l != KICK; case 2: return l == KICK; case 3: return hat; case 4: return !hat; case 5: return l == SNARE || l == CLAP || l == SNARE2; default: return true; }
    }

    void render(float* L, float* R, int n, bool playing)
    {
        float fl[TICK] = {}, fr[TICK] = {}, es[TICK] = {}, rs[TICK] = {}, pg[TICK], v[TICK];
        std::memset(L, 0, sizeof(float) * (size_t)n); std::memset(R, 0, sizeof(float) * (size_t)n);
        // the pump: the kick pushes everything else down (a 3 ms ramp, never a step) and Pump Time lets it back up
        const float depth = get(kpump) * 0.01f, up = 1 - std::exp(-1.0f / (0.003f * sr_)), back = std::exp(-1.0f / ((0.03f + 0.25f * get(kptime) * 0.01f) * sr_));
        for (int i = 0; i < n; ++i)
        {
            if (pumpTo_ > 0) { pump_ += up * (1.05f - pump_); if (pump_ >= 1) { pump_ = 1; pumpTo_ = 0; } } else pump_ *= back;
            pg[i] = 1 - 0.92f * depth * pump_;
        }
        const int route = getInt(kfroute);
        const float inv = 1.0f / (float)n, glide = std::min(1.0f, (float)n / (0.006f * sr_));
        for (int l = 0; l < kLanes; ++l)
        {
            Lane& a = core_->lane[l];
            const float gl = a.gl + glide * (a.tl - a.gl), gr = a.gr + glide * (a.tr - a.gr), ge = a.ge + glide * (a.te - a.ge), gs = a.gs + glide * (a.ts - a.gs);
            const float l0 = a.gl, r0 = a.gr, e0 = a.ge, s0 = a.gs;
            a.gl = gl; a.gr = gr; a.ge = ge; a.gs = gs;
            if (!a.v.on) { if (a.hang <= 0) { a.gl = a.tl; a.gr = a.tr; a.ge = a.te; a.gs = a.ts; continue; } a.hang -= n; }
            a.v.render(v, n);
            if (a.dirt > 0.004f)
            {
                const float d = a.dirt, pre = 1 + 3 * d + 22 * d * d * d, post = 1 / std::pow(pre, 0.72f), mixd = std::min(1.0f, d * 10);
                for (int i = 0; i < n; ++i) { const float w = v[i] * pre; v[i] += mixd * ((shape(w + 0.12f * d) - shape(0.12f * d)) * post - v[i]); }
            }
            float cut = a.cut;
            if (a.env != 0 && cut != 0)
            {
                const float e = std::exp(-(float)a.v.age / (0.09f * sr_ * std::pow(6.0f, a.v.kn.decay * 0.5f)));
                cut = cut < 0 ? clampf(cut + a.env * e, -1.0f, -0.001f) : clampf(cut - a.env * e, 0.001f, 1.0f);
            }
            a.f.run(v, n, cut, a.res, sr_);
            float *ol = L, *orr = R;
            if (set_.model != F_OFF && routed(route, l)) { ol = fl; orr = fr; }
            for (int i = 0; i < n; ++i)
            {
                const float t = (float)(i + 1) * inv, x = l == KICK ? v[i] : v[i] * pg[i];
                ol[i] += x * (l0 + (gl - l0) * t); orr[i] += x * (r0 + (gr - r0) * t);
                es[i] += x * (e0 + (ge - e0) * t); rs[i] += x * (s0 + (gs - s0) * t);
            }
        }
        float *f[2] = { fl, fr }, *x[2] = { L, R };
        core_->fx.process(set_, f, x, es, rs, pg, n, lfo_ / set_.lbeats, playing);
    }

    // ================================================ the panel ========================================================
    // Kit, Pattern and the nine mirrored knobs: whichever side moved, the other follows. After a load nothing is moved.
    void follow()
    {
        const int l = std::clamp(getInt(klane), 0, kLanes - 1), kit = std::clamp(getInt(kkit), 0, kMachines - 1), pat = std::clamp(getInt(kpattern), 0, kPatterns - 1);
        const bool all = sync_.exchange(false, std::memory_order_acq_rel);
        if (all) { for (int j = kKey0; j < kLive0; ++j) keyLast_[j - kKey0] = getNormalised(j); kit_ = kit; pattern_ = pat; put(klearn, 0); }
        if (kit != kit_) { kit_ = kit; for (int i = 0; i < kLanes; ++i) put(laneParam(i, L_mach), (float)kit); }
        if (pat != pattern_) { pattern_ = pat; for (int i = 0; i < CELLS; ++i) put(kc011 + i, (float)kPatternCells[pat][i]); }
        if (all || l != mirrored_)
        {
            for (int k = 0; k < kLaneParams; ++k) { edit_[k] = getNormalised(laneParam(l, k)); putNorm(kemach + k, edit_[k], true); }
            mirrored_ = l;
        }
        else for (int k = 0; k < kLaneParams; ++k)
        {
            const float e = getNormalised(kemach + k), p = getNormalised(laneParam(l, k));
            if (e != edit_[k]) { edit_[k] = e; putNorm(laneParam(l, k), e, false); }
            else if (p != edit_[k]) { edit_[k] = p; putNorm(kemach + k, p, false); }
        }
        const int face = getInt(kface);
        put(kfacenow, (float)(face == 0 ? kit : face - 1));
        // the glass: a text is read again when its value moves
        int mixed = 0;
        for (int i = 0; i < kLanes; ++i) mixed |= getInt(laneParam(i, L_mach)) != kit;
        const int now[5] = { l, l * 16 + getInt(laneParam(l, L_mach)), kit * 2 + mixed, pat, getInt(krun) * 2 + getInt(kkeys) };
        for (int i = 0; i < 5; ++i) if (now[i] != said_[i]) { said_[i] = now[i]; put(ktdrum + i, get(ktdrum + i) > 0.5f ? 0.0f : 1.0f); }
    }

    bool pressed(int j)
    {
        const float v = getNormalised(j);
        float& last = keyLast_[j - kKey0];
        if (std::fabs(v - last) <= 0.25f) return false;
        last = v;
        return nowMs() >= quietUntil_.load(std::memory_order_relaxed);
    }
    void step(int j, int by, int count) { put(j, (float)((std::clamp(getInt(j), 0, count - 1) + by + count) % count)); }
    void keys()
    {
        if (pressed(kkitprev)) step(kkit, -1, kMachines);
        if (pressed(kkitnext)) step(kkit, 1, kMachines);
        if (pressed(kdrumprev)) step(klane, -1, kLanes);
        if (pressed(kdrumnext)) step(klane, 1, kLanes);
        if (pressed(kpatprev)) step(kpattern, -1, kPatterns);
        if (pressed(kpatnext)) step(kpattern, 1, kPatterns);
        if (pressed(kgo)) put(krun, getInt(krun) ? 0.0f : 2.0f);
        if (pressed(kmode)) put(kkeys, getInt(kkeys) ? 0.0f : 1.0f);
        const int sel = std::clamp(getInt(klane), 0, kLanes - 1);
        for (int k = 0; k < 16; ++k)
        {
            if (!pressed(ktap01 + k)) continue;
            if (getInt(kkeys) == 0) { hit(k, 0.85f); if (k != getInt(klane)) put(klane, (float)k); continue; }
            const int j = kc011 + 4 * sel + k / 4, cell = std::clamp(getInt(j), 0, 80), d = digit(cell, k % 4);
            int unit = 1;
            for (int i = 0; i < k % 4; ++i) unit *= 3;
            const int to = d == 2 ? 0 : d + 1;                          // rest, step, accent, rest
            put(j, (float)(cell + (to - d) * unit));
            if (to && !going_) hit(sel, to == 2 ? 1.0f : stepVel_);
        }
    }

    void lamps(int frames)
    {
        lampClock_ -= frames;
        const bool steps = getInt(kkeys) == 1, moved = stepNow_ != stepShown_;
        if (lampClock_ > 0 && !(steps && moved)) return;
        const bool tick = lampClock_ <= 0;
        if (tick) lampClock_ = (int)(sr_ / 15.0f);
        if (nowMs() < quietUntil_.load(std::memory_order_relaxed)) return;   // a load is settling
        stepShown_ = stepNow_;
        const int sel = std::clamp(getInt(klane), 0, kLanes - 1), len = std::clamp(getInt(ksteps), 1, 16);
        int sent = 0;
        for (int i = 0; i < 16; ++i)
        {
            const int k = (lampNext_ + i) % 16;
            float& h = core_->lane[k].shown;
            int f;
            if (steps)
            {
                const int d = k < len ? digit(std::clamp(getInt(kc011 + 4 * sel + k / 4), 0, 80), k % 4) : 0;
                f = k == stepNow_ ? (d ? kLamps - 1 : 3) : d == 2 ? kLamps - 2 : d == 1 ? 4 : 0;
            }
            else f = h > 0.08f ? 1 + std::clamp((int)std::lround(h * (float)(kLamps - 2)), 1, kLamps - 2) : k == sel ? 1 : 0;
            if (tick) h *= 0.72f;
            if (f == getInt(klamp01 + k)) continue;
            if (sent >= 8) { if (tick) h /= 0.72f; continue; }           // its turn comes at the next tick
            put(klamp01 + k, (float)f);
            ++sent;
        }
        lampNext_ = (lampNext_ + 5) % 16;
        put(klrun, going_ ? (float)(stepNow_ % 4 == 0 ? kLamps - 1 : 4) : 0.0f);
        put(klmode, steps ? (float)(kLamps - 2) : 0.0f);
    }

    // ----- telling the host: at most eight a block, none for two seconds after a load (audio thread only) -------------------
    void mark(int j) { if (!dirtyParam_[j]) { dirtyParam_[j] = true; ++dirtyCount_; } }
    void putNorm(int j, float n, bool always) { if (getNormalised(j) != n) { setNormalised(j, n); mark(j); } else if (always) mark(j); }
    void put(int j, float v)
    {
        const mpc::Param& d = param(j);
        v = clampf(v, d.min, d.max);
        if (get(j) == v) return;
        set(j, v);
        mark(j);
    }
    void report()
    {
        if (dirtyCount_ <= 0 || nowMs() < quietUntil_.load(std::memory_order_relaxed)) return;
        for (int sent = 0, i = 0; i < Count && sent < 8 && dirtyCount_ > 0; ++i)
        {
            const int j = reportNext_;
            reportNext_ = (reportNext_ + 1) % Count;
            if (!dirtyParam_[j]) continue;
            dirtyParam_[j] = false; --dirtyCount_;
            notifyHostParameterChanged(j);
            ++sent;
        }
    }

public:
    Voice& voice(int l) { return core_->lane[l].v; }                     // for the probe
    Fx& effects() { return core_->fx; }
};

// The entry: GC_PLUGIN_ENTRY's, plus the look before and after a program pick.
namespace {
VstIntPtr machinezDispatcher(AEffect* e, VstInt32 opcode, VstInt32 index, VstIntPtr value, void* ptr, float opt)
{
    Machinez* p = e != nullptr && e->object != nullptr && opcode == effSetProgram ? static_cast<Machinez*>(static_cast<mpc::Plugin*>(e->object)) : nullptr;
    if (p != nullptr) p->beforePick();
    if (opcode == effSetChunk && e != nullptr && e->object != nullptr && ptr != nullptr && value >= 12 && std::memcmp(ptr, "MPCP", 4) == 0)
        static_cast<Machinez*>(static_cast<mpc::Plugin*>(e->object))->padsAsBuilt();   // the project's own pads, or those as built
    const VstIntPtr r = gc::PresetReporting<Machinez>::dispatcher(e, opcode, index, value, ptr, opt);
    if (p != nullptr) p->afterPick();
    return r;
}
}  // namespace

extern "C" MPC_EXPORT AEffect* VSTPluginMain(audioMasterCallback host)
{
    AEffect* e = gc::PresetReporting<Machinez>::create(host);
    if (e != nullptr) e->dispatcher = &machinezDispatcher;
    return e;
}
#if defined(__APPLE__)
extern "C" MPC_EXPORT AEffect* main_macho(audioMasterCallback host) { return VSTPluginMain(host); }
#endif
