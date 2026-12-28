// Machinez probe: runs the real plugin class with no host.   build/probe [voices|filters|parts0..3|bank0..3|groove|panel|stress|speed]
// voices: writes every one of the 128 drums to build/voices.f32 for tools/measure.py.  filters: responses to build/filters.f32.
// parts: every sound parameter changes the sound, no clicks.  bank: every program audible, bounded, balanced, ends; build/bank<n>.txt.
// groove: steps land on their sample, shuffle, song lock.  panel: kit, mirror, step keys, patterns, reload.  stress, speed.
#include "../src/Machinez.cpp"
#include <cstdio>
#include <cstdlib>
#include <string>
using E = mpc::MidiEvent;
using Clock = std::chrono::steady_clock;
static int fails = 0;
static void check(bool ok, const std::string& what) { if (!ok) { std::printf("FAIL %s\n", what.c_str()); std::fflush(stdout); ++fails; } }
static Machinez* P;
static float L[512], R[512], *out[] = { L, R };
static double rate = 44100, spent = 0, ppq = 0, tempo = 120;
static long rendered = 0;
static bool rolling_ = false;
static std::vector<float> tape;
static bool record = false, trace = false;

static void block(int n, std::initializer_list<E> ev = {})
{
    mpc::ProcessContext c;
    c.outputs = out; c.numOutputs = 2; c.numFrames = n; c.midi = ev.begin(); c.numMidiEvents = (int)ev.size(); c.sampleRate = rate;
    c.transport.valid = c.transport.tempoValid = c.transport.ppqValid = true; c.transport.playing = rolling_; c.transport.bpm = tempo; c.transport.ppqPos = ppq;
    if (rolling_) ppq += n * tempo / (60 * rate);
    const auto t0 = Clock::now();
    P->process(c);
    spent += std::chrono::duration<double>(Clock::now() - t0).count(); rendered += n;
    for (int i = 0; i < n; ++i)
    {
        if (!std::isfinite(L[i]) || !std::isfinite(R[i]) || std::fabs(L[i]) > 1 || std::fabs(R[i]) > 1) { check(false, "finite and bounded"); break; }
        if (record) { tape.push_back(L[i]); tape.push_back(R[i]); }
    }
}
static void run(double s) { for (long i = 0; i < (long)(s * rate); i += 128) block(128); }
static void fresh(int program = -1)
{
    delete P; P = new Machinez(); P->prepare(rate, 512);
    if (program >= 0) { P->beforePick(); P->setProgram(program); P->afterPick(); }
    rolling_ = false; ppq = 0; tempo = 120;
    block(128);
}
static double rms(const std::vector<float>& x) { double s = 0; for (float v : x) s += (double)v * v; return std::sqrt(s / std::max<size_t>(1, x.size())); }
static double db(double a) { return 20 * std::log10(a + 1e-12); }
static void save(const char* path, const std::vector<float>& x) { if (FILE* f = std::fopen(path, "wb")) { std::fwrite(x.data(), 4, x.size(), f); std::fclose(f); } }
static void wav(const std::string& path)
{
    FILE* f = std::fopen(path.c_str(), "wb");
    if (!f) return;
    const uint32_t bytes = (uint32_t)tape.size() * 2, sr = (uint32_t)rate;
    auto u32 = [&](uint32_t v) { std::fwrite(&v, 4, 1, f); }; auto u16 = [&](uint16_t v) { std::fwrite(&v, 2, 1, f); };
    std::fwrite("RIFF", 4, 1, f); u32(36 + bytes); std::fwrite("WAVEfmt ", 8, 1, f); u32(16); u16(1); u16(2); u32(sr); u32(sr * 4); u16(4); u16(16); std::fwrite("data", 4, 1, f); u32(bytes);
    for (float s : tape) { const int16_t v = (int16_t)std::lround(clampf(s, -1, 1) * 32767); std::fwrite(&v, 2, 1, f); }
    std::fclose(f);
}

static void voices()
{
    std::vector<float> all;
    auto v = std::make_unique<Voice>();
    for (int m = 0; m < kMachines; ++m) for (int l = 0; l < kLanes; ++l)
    {
        v->sr = 44100; v->clear(); v->rng.s = 12345u + (uint32_t)l;
        v->trigger(kSound[m][l], Knobs(), 1.0f, 0.3 + 0.017 * l);
        const int N = 44100 * 3; float b[TICK];
        for (int i = 0; i < N; i += TICK) { v->render(b, TICK); const int k = std::min(TICK, N - i); all.insert(all.end(), b, b + k); }
    }
    save("build/voices.f32", all);
    // a second hit while the first still rings must not step; knob ends stay finite and end
    for (int m = 0; m < kMachines; ++m) for (int l = 0; l < kLanes; ++l) for (int e = 0; e < 8; ++e)
    {
        Knobs k; k.tune = e & 1 ? 24.0f : -24.0f; k.decay = e & 2 ? 1.0f : -1.0f; k.tone = e & 4 ? 1.0f : -1.0f; k.snap = e & 1 ? 1.0f : -1.0f;
        v->clear(); v->trigger(kSound[m][l], k, 1, 1);
        float b[TICK]; double pk = 0; bool bad = false; long n = 0;
        for (; n < 44100 * 40 && v->on; n += TICK) { v->render(b, TICK); for (float s : b) { if (!std::isfinite(s)) bad = true; pk = std::max(pk, (double)std::fabs(s)); } }
        const std::string id = std::string(kMachineName[m]) + " " + kLaneName[l] + " knobs " + std::to_string(e);
        check(!bad && pk < 40, id + " finite (peak " + std::to_string(pk) + ")"); check(!v->on, id + " ends");
    }
}

static void filters()
{
    // impulse-free measure: small sines through each model at cutoff 1 kHz; then louder at full resonance
    std::vector<float> all;
    for (int model = 1; model <= F_NOTCH; ++model) for (int r = 0; r < 3; ++r)
    {
        FilterCore c; Halfband u, d;
        const float hz = 1000 * (model == F_ACID ? 1.55f : model == F_ROUND ? 0.95f : model == F_SLOW || model == F_SBAND ? 1.2f : 1.0f), g = std::tan(kPi * hz / 88200), res[3] = { 0, 0.5f, 1 };
        for (int i = 0; i < 16384; ++i) { float a, b; u.up(i == 64 ? 0.02f : 0.0f, a, b); a = c.run(model, a, g, res[r], 0); b = c.run(model, b, g, res[r], 0); all.push_back(d.down(a, b)); }
        // drive it hard: must stay finite and calm down
        Rng q; double pk = 0;
        for (int i = 0; i < 88200; ++i) { const float y = c.run(model, i < 60000 ? 6 * q.bi() : 0, std::tan(kPi * (20 + 18000 * q.uni()) / 88200), res[r], 1); if (!std::isfinite(y)) pk = 1e9; pk = std::max(pk, (double)std::fabs(y)); }
        check(pk < 60, "filter " + std::to_string(model) + " survives noise and jumps, peak " + std::to_string(pk));
    }
    // half-band pair alone: flat and clean
    { Halfband u, d; for (int i = 0; i < 16384; ++i) { float a, b; u.up(i == 64 ? 1.0f : 0.0f, a, b); all.push_back(d.down(a, b)); } }
    save("build/filters.f32", all);
}

static std::vector<float> phrase(int id, float v)                         // the groove of a busy pattern with everything a little on
{
    fresh();
    for (int k : { kfuzz, kpmix, kxsend, krsend, kglue, kdrive, kpump, kfdepth, krduck }) P->set(k, 25);
    P->set(kfmodel, 2); P->set(kfcut, 60); P->set(ksampler, 1); P->set(kfenv, 20); P->set(kxheads, 3);
    for (int l = 0; l < kLanes; ++l) { P->set(laneParam(l, L_dirt), 20); P->set(laneParam(l, L_echo), 45); P->set(laneParam(l, L_room), 45); P->set(laneParam(l, L_cut), l & 1 ? 20.0f : -20.0f); P->set(laneParam(l, L_env), 15); P->set(laneParam(l, L_mach), (float)(l % 8)); }
    P->set(kpattern, 18); block(128); block(128);
    for (int l = 0; l < kLanes; ++l) for (int q = 0; q < 4; ++q) P->set(kc011 + 4 * l + q, (l + q) % 4 == 0 ? 2 : (l + q) % 4 == 2 ? 3 : q == 3 && l >= 14 ? 9 : 0);   // every drum plays
    if (id >= 0) P->set(id, v);
    P->set(krun, 2);
    if (id == krun) P->set(krun, v);
    tape.clear(); record = true; run(1.9); record = false;
    return tape;
}
static void parts(int part)
{
    static std::vector<int> ids;
    for (int j = 0; j < kc011; ++j)
    {
        if (j == kface || j == kkeys || j == kfollow || j == kup || j == kvel || j == kpattern || j == ksteps || j == kkit || j == klane || (j >= kemach && j <= kelevel)) continue;       // see panel()
        if (j >= kp01mach && (j - kp01mach) / kLaneParams % 4 != 0 && (j - kp01mach) % kLaneParams != (j / 7) % kLaneParams) continue;       // the same code for every lane: all of four lanes, one of the others
        ids.push_back(j);
    }
    const auto a = phrase(-1, 0);
    for (size_t i = (size_t)part; i < ids.size(); i += 4)
    {
        const int j = ids[i];
        const mpc::Param d = P->param(j);              // a copy: phrase() makes a new plugin
        const float now = P->get(j);
        const float to = std::fabs(now - d.min) > std::fabs(d.max - now) ? d.min : d.max;
        if (trace) { std::printf("%s\n", d.name.c_str()); std::fflush(stdout); }
        const auto b = phrase(j, to);
        double e = 0, s = 0;
        for (size_t k = 0; k < a.size(); ++k) { e += (a[k] - b[k]) * (a[k] - b[k]); s += a[k] * a[k]; }
        const double change = 10 * std::log10(e / s + 1e-12);
        check(change > -56 || j == kchoke || j == laneParam(8, L_mach), d.name + " does something (" + std::to_string(change) + " dB)");
    }
}

static void bank(int part)
{
    char path[64]; std::snprintf(path, sizeof path, "build/bank%d.txt", part);
    FILE* f = std::fopen(path, "w");
    fresh();
    const int count = P->numPrograms();
    for (int k = part; k < count; k += 4)
    {
        fresh(k); P->set(krun, 2); tempo = 120;
        run(0.5); P->effects().hot = 0;
        tape.clear(); record = true; run(6); record = false;
        double pk = 0, lp[2] = {}, a[2] = {}, sum[2] = {}, hot = P->effects().hot;
        // loudness: rms after a gentle weighting that ignores the deepest bass
        for (size_t i = 0; i < tape.size(); ++i) { const int m = i & 1; const double x = tape[i]; pk = std::max(pk, std::fabs(x)); lp[m] += 0.017 * (x - lp[m]); const double h = x - 0.75 * lp[m]; a[m] += h * h; sum[m] += x * x; }
        const double loud = 10 * std::log10((a[0] + a[1]) / (double)tape.size() + 1e-12), bal = 10 * std::log10((sum[0] + 1e-9) / (sum[1] + 1e-9));
        const std::string name = P->programName(k);
        std::fprintf(f, "%s\t%.2f\t%.2f\n", name.c_str(), loud, hot);
        std::printf("%-20s loud %6.1f dB  peak %.2f  asked %.2f  L/R %+.1f dB\n", name.c_str(), loud, pk, hot, bal);
        check(loud > -30 && pk > 0.15, name + " is audible"); check(std::fabs(bal) < 1.5, name + " is balanced " + std::to_string(bal));
        wav("build/demo/" + std::to_string(k + 1) + " " + name + ".wav");
        P->set(krun, 0); run(14); tape.clear(); record = true; run(0.5); record = false;
        check(db(rms(tape)) < -70, name + " ends (" + std::to_string(db(rms(tape))) + " dB)");
    }
    std::fclose(f);
}

static void groove()
{
    for (int shuffle : { 0, 60 }) for (double bpm : { 97.3, 171.0 }) for (int bl : { 128, 97, 512 })
    {
        fresh(); tempo = bpm;
        for (int i = 0; i < CELLS; ++i) P->set(kc011 + i, 0);
        for (int q = 0; q < 4; ++q) P->set(kc011 + 4 * 14 + q, 80);        // every step an accent on the claves (short)
        P->set(kshuffle, (float)shuffle); P->set(krun, 1);
        for (int j = 0; j < 40; ++j) block(bl);
        rolling_ = true; ppq = 4.0;
        // watch the voice's own clock: it restarts at each hit
        std::vector<double> at; long prev = 1 << 30, t = 0;
        while (at.size() < 24 && t < 44100 * 8) { block(bl); t += bl; const long age = P->voice(14).age; if (P->voice(14).on && age < prev + bl && age <= bl) at.push_back((double)(t - age)); prev = age; }
        const double step = 60 * rate / bpm / 4;
        double worst = 0;
        for (size_t i = 1; i < at.size(); ++i) { const double want = (double)i * step + (i & 1 ? 0.005 * shuffle * step : 0); worst = std::max(worst, std::fabs(at[i] - at[0] - want)); }
        check(at.size() == 24 && std::fabs(at[0]) <= 1.5 && worst <= 1.6, "steps on time: bpm " + std::to_string(bpm) + " shuffle " + std::to_string(shuffle) + " block " + std::to_string(bl) + " worst " + std::to_string(worst) + " first " + std::to_string(at.empty() ? -1 : at[0]));
    }
}

static void panel()
{
    fresh();
    check(P->get(kc011) == (float)kPatternCells[1][0], "the first groove is there from the start");
    P->set(kkit, 5); block(128);
    bool all = true; for (int l = 0; l < 16; ++l) all &= P->getInt(laneParam(l, L_mach)) == 5;
    check(all && P->getInt(kemach) == 5, "Kit moves all sixteen drums"); check(P->getInt(kfacenow) == 5, "the face follows the kit");
    P->set(kface, 1); block(128); check(P->getInt(kfacenow) == 0, "a face can be pinned"); P->set(kface, 0); block(128);
    block(128, { E::noteOn(0, 38, 100) }); check(P->getInt(klane) == 2, "hitting a pad chooses it"); block(128);
    P->set(ketune, 5); block(128); check(std::fabs(P->get(laneParam(2, L_tune)) - 5) < 0.01f, "the mirror writes to the drum");
    P->set(laneParam(2, L_pan), 40); block(128); check(std::fabs(P->get(kepan) - 40) < 0.01f, "the drum writes to the mirror");
    P->set(laneParam(2, L_mach), 1); block(128); check(P->getInt(kkit) == 5, "one drum may come from another machine");
    std::string s; P->formatValue(ktkit, 0, s); check(s == "Lounge +", "the glass says the kit is mixed: " + s);
    P->formatValue(ktsound, 0, s); check(s == "Snare Drum", "sound name " + s);
    // keys: not within two seconds of a load
    P->set(kpatnext, 1); block(128); check(P->getInt(kpattern) == 1, "keys sleep right after a load");
    const auto t0 = Clock::now(); while (std::chrono::duration<double>(Clock::now() - t0).count() < 2.1) block(512);
    P->set(kpatnext, 0); block(128); check(P->getInt(kpattern) == 2, "Pattern Next"); block(128);
    bool same = true; for (int i = 0; i < CELLS; ++i) same &= P->getInt(kc011 + i) == kPatternCells[2][i];
    check(same, "a pattern fills the steps");
    P->set(kmode, 1); block(128); check(P->getInt(kkeys) == 1, "Steps key");
    const int was = P->getInt(kc011 + 4 * 2);
    P->set(ktap01, 1); block(128); check(P->getInt(kc011 + 4 * 2) == was + 1, "a step goes on"); P->set(ktap01, 0); block(128); check(P->getInt(kc011 + 4 * 2) == was + 2, "then accent");
    P->set(ktap01, 1); block(128); check(P->getInt(kc011 + 4 * 2) == was, "then off");
    P->set(kgo, 1); block(128); check(P->getInt(krun) == 2, "Run"); P->set(kgo, 0); block(128); check(P->getInt(krun) == 0, "Stop");
    // an edited groove survives a save and load; so does a mixed kit
    P->set(ktap01 + 3, 1); block(128);
    std::vector<float> v; for (int j = 0; j < kKey0; ++j) v.push_back(P->get(j));
    auto st = P->internalSaveState();
    Machinez* q = new Machinez(); q->prepare(rate, 512); q->internalLoadState(st.data(), st.size());
    delete P; P = q; for (int i = 0; i < 20; ++i) block(128);
    for (int j = 0; j < kKey0; ++j) if (std::fabs(P->get(j) - v[(size_t)j]) > 0.01f) { check(false, P->param(j).name + " survives a reload"); }
    // program picks keep the hands' settings
    P->set(krun, 2); P->set(klane, 7); block(128); P->beforePick(); P->setProgram(3); P->afterPick(); block(128);
    check(P->getInt(krun) == 2 && P->getInt(klane) == 7 && P->getInt(kkit) == 3 && P->getInt(laneParam(9, L_mach)) == 3 && P->getInt(kc011) == kPatternCells[P->getInt(kpattern)][0], "a program pick keeps the groove running");
    // the first page's Cutoff works on a fresh kit, and an open filter is no filter at all
    {
        std::vector<float> t[3];
        for (int k = 0; k < 3; ++k) { fresh(); if (k == 1) P->set(kfmodel, 0); if (k == 2) P->set(kfcut, 40); P->set(krun, 2); tape.clear(); record = true; run(1); record = false; t[k] = tape; }
        double same2 = 0, diff = 0; for (size_t i = 0; i < t[0].size(); ++i) { same2 = std::max(same2, (double)std::fabs(t[0][i] - t[1][i])); diff = std::max(diff, (double)std::fabs(t[0][i] - t[2][i])); }
        check(same2 == 0, "an open filter changes nothing"); check(diff > 0.1, "Cutoff works at once");
    }
    // choke
    fresh(); block(128, { E::noteOn(0, 46, 120) }); run(0.05); check(P->voice(10).on, "open hat rings"); block(128, { E::noteOn(0, 42, 120) }); run(0.02); check(!P->voice(10).on, "closed hat stops it");
    for (int j = 0; j < Count; ++j) for (float t : { 0.0f, 0.5f, 1.0f }) { std::string o; P->formatValue(j, P->param(j).min + t * (P->param(j).max - P->param(j).min), o); check(o.size() < 40, "text fits"); }
}

// the PADS page: swap, the 10 s wait, Reset All, state round trip, an old project. MPC_PLUGIN_FOLDER keeps pads.dat in build/.
static void remap()
{
    std::remove("build/pads.dat");
#if defined(_WIN32)
    _putenv("MPC_PLUGIN_FOLDER=build");
#else
    setenv("MPC_PLUGIN_FOLDER", "build", 1);
#endif
    auto pad = [](int l) { return P->getInt(kpad0 + l); };
    fresh();
    check(pad(0) == 36 && pad(2) == 38 && pad(15) == 51, "as built");
    P->set(klearn, 1); block(128); block(128, { E::noteOn(0, 38, 100) }); block(128);
    check(pad(0) == 38 && pad(2) == 36 && P->getInt(klearn) == 0, "swap kick and snare");
    check(P->getInt(klane) == 0, "the hit pad plays its new drum");
    block(128, { E::noteOn(0, 36, 100) }); block(128); check(P->getInt(klane) == 2, "the old pad plays the other drum");
    std::string s; P->formatValue(kpad0, 38, s); check(s == "A03", "read-out " + s);
    P->beforePick(); P->setProgram(3); P->afterPick(); block(128); check(pad(0) == 38, "a program pick keeps the pads");
    auto st = P->internalSaveState();
    P->set(klearn, kLanes + 1); block(128); check(pad(0) == 36 && pad(2) == 38 && P->getInt(klearn) == 0, "Reset All");
    P->internalLoadState(st.data(), st.size()); block(128); check(pad(0) == 38 && pad(2) == 36, "state round trip");
    P->set(klearn, 4); block(128); run(10.1); check(P->getInt(klearn) == 0 && pad(3) == 39, "the wait ends by itself");
    // tuned upper keys are not pads
    P->set(kup, 1); P->set(klearn, 1); block(128); block(128, { E::noteOn(0, 64, 100) }); check(P->getInt(klearn) == 1, "a tuned key is not learned"); P->set(klearn, 0); P->set(kup, 0);
    // an old project: its extra bytes are only 'MCN1'; the dispatcher clears the map first
    const uint8_t old[4] = { 'M', 'C', 'N', '1' };
    P->padsAsBuilt(); P->loadExtraState(old, 4); block(128); check(pad(0) == 36 && pad(2) == 38, "an old project is as built");
    delete P; P = nullptr;
    std::remove("build/pads.dat");
}

static void stress()
{
    Rng q; q.s = 77;
    for (double sr : { 44100.0, 48000.0, 96000.0 })
    {
        rate = sr; fresh((int)(q.next() % 40)); P->set(krun, 2);
        for (int k = 0; k < 9000; ++k)
        {
            const int j = (int)(q.next() % (uint32_t)kKey0);
            const float x = q.uni();
            if (j != 0) P->setNormalised(j, x < 0.12f ? 0 : x > 0.88f ? 1 : q.uni());
            const int n = 1 + (int)(q.next() % 512);
            tempo = 40 + 200 * q.uni();
            if (q.next() % 40 == 0) rolling_ = !rolling_;
            if (q.next() % 90 == 0) { P->beforePick(); P->setProgram((int)(q.next() % 40)); P->afterPick(); P->set(krun, 2); }
            block(n, { E::noteOn(0, (int)(q.next() % 128), 1 + (int)(q.next() % 127), (int)(q.next() % (uint32_t)n)) });
        }
    }
    rate = 44100;
}

static void speed()
{
    fresh(); spent = 0; rendered = 0; run(10); std::printf("asleep          %.3f %% of one core\n", 100 * spent / (rendered / rate));
    for (int pat : { 1, 18 }) { fresh(); P->set(kpattern, (float)pat); P->set(krun, 2); spent = 0; rendered = 0; run(10); std::printf("groove %2d, dry   %.3f %%\n", pat, 100 * spent / (rendered / rate)); }
    struct Part { const char* name; std::vector<std::pair<int, float>> v; };
    std::vector<std::pair<int, float>> pads; for (int l = 0; l < kLanes; ++l) pads.push_back({ laneParam(l, L_cut), -30.0f });
    std::vector<std::pair<int, float>> dirts; for (int l = 0; l < kLanes; ++l) dirts.push_back({ laneParam(l, L_dirt), 30.0f });
    const Part parts_[] = { { "nothing", {} }, { "Round 24", { { kfcut, 60 } } }, { "Acid 18", { { kfmodel, 4 }, { kfcut, 60 } } }, { "Scream", { { kfmodel, 5 }, { kfcut, 60 } } }, { "Clean", { { kfmodel, 7 }, { kfcut, 60 } } }, { "fuzz", { { kfuzz, 50 } } },
        { "sampler", { { ksampler, 1 } } }, { "phaser", { { kpmix, 50 } } }, { "echo", { { kxsend, 30 } } }, { "echo 3 heads", { { kxsend, 30 }, { kxheads, 6 } } }, { "reverb", { { krsend, 30 } } }, { "spring", { { krsend, 30 }, { krtype, 3 } } },
        { "drive", { { kdrive, 50 } } }, { "glue", { { kglue, 50 } } }, { "16 pad filters", pads }, { "16 dirts", dirts } };
    double base = 0;
    for (const Part& q : parts_)
    {
        fresh(); P->set(krun, 2); for (auto& x : q.v) P->set(x.first, x.second);
        run(0.5); double best = 1e9;
        for (int k = 0; k < 4; ++k) { spent = 0; rendered = 0; run(2); best = std::min(best, 100 * spent / (rendered / rate)); }
        if (base == 0) base = best;
        std::printf("  + %-16s %.2f %%\n", q.name, best - (&q == parts_ ? 0 : base));
    }
    phrase(-1, 0); spent = 0; rendered = 0; run(10); std::printf("everything on   %.3f %%\n", 100 * spent / (rendered / rate));
}

int main(int argc, char** argv)
{
    const std::string a = argc > 1 ? argv[1] : "voices"; trace = argc > 2;
    if (a == "voices") voices(); else if (a == "filters") filters(); else if (a == "groove") groove(); else if (a == "panel") panel();
    else if (a == "remap") remap(); else if (a == "stress") stress(); else if (a == "speed") speed();
    else if (a.rfind("parts", 0) == 0) parts(a.back() - '0'); else if (a.rfind("bank", 0) == 0) bank(a.back() - '0');
    std::printf("probe %s: %s\n", a.c_str(), fails ? "FAILED" : "PASS");
    return fails ? 1 : 0;
}
