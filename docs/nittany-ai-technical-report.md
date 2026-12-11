# Wavelength: Nittany AI technical evidence report

Audit: December 11, 2026. Production revision examined:
`700d6256d2e767c381941da10049dd96205f67f0`. Proposed MVP window: January–March 2027.
This report separates source implementation, reproduced host results, historical
hardware records, user reports, estimates and proposed work. Source anchors refer
to the audited production revision. No production behavior was changed for this audit.

## 1. Executive technical summary

Wavelength combines two digital microphones, STM32 audio DSP, a continuous NLMS
strength control, a portable online preference learner, and an Expo browser app.
Its AI is bounded-memory kernel-regression-style estimation from user corrections,
not an LLM, pretrained neural network or semantic scene classifier. Only one learned
output—noise-reduction strength—is physically connected. [M1][M2][R1][D1][A1]

The strongest reproduced learning evidence uses synthetic microphone samples with
the actual learner, embedded adapter, Controls and CMSIS NLMS code on a host. One
correction per separated context recalls integer strengths80 and30 across ten A/B
round trips. Historical hardware records establish audio capture, filtering,
acknowledged controls and PC playback. They do not establish a successful ML-enabled
target build or the full physical learned A–B–A–B sequence. Saved v3 predates ML
integration. The proposal must preserve this distinction. [T1][H1][H2]

The public GitHub description incorrectly mentions a locally hosted LLM. Its API
confirmed the text; authenticated description/topic updates returned404 despite
source push access. The repository owner must apply the replacement in section14.
The README has been corrected on the documentation branch. No new license, release,
tag, hardware flash or directory reorganization is part of this work.

## 2. Prototype implementation and current capabilities

| Component | Implemented behavior | Evidence boundary |
| --- | --- | --- |
| Acquisition | Two INMP441 channels, 16 kHz, 64-frame blocks, circular DMA | Code and historical physical operation [D1][H1] |
| DSP | DC blockers, delayed primary, 128-tap NLMS, adjustable subtraction, EQ, compression, spatial blend | Host waveform tests and physical control/stream records [D2][D3][H1] |
| Learning | 16-context memory, masked corrections, baseline, foreground inference and hold | Real C host integration; ML-enabled target and physical recall unestablished [M1][R1][R2][T1] |
| App | Controls, release-to-learn, device target, profiles, reset, errors | App/transport tests and historical ordinary-control browser checks [A1][A2][H1] |
| Output | Processed PCM through ST-LINK serial, Windows C# player, PC audio device | Saved release and physical notes [B1][H2] |
| Standalone headphone output, BLE, persistence | Proposed work; preliminary analog hardware designs exist | No verified standalone personalized device [HW1][HW2] |

The root CMake project and `src/` are an earlier synthetic FIR/FFT scaffold.
`audio_passthrough/` is the current HAL audio project. Hardware drawings retain
the earlier AURA name and planned encoder/buttons; drawings do not establish those
controls were connected in the final PC-output prototype. PA4 is an early button
assignment and later the I2S3 WS loopback: the two wiring plans cannot simply be
combined. [SC1][D1][HW2]

Main is `700d625`. Retained branches are `feat/adaptive-ml`4d9b659 and
`feat/embedded-ml-integration`7bee41e. PR2 merged through07a90d2. One tag,
`Wavelength-v3`, and three saved release directories exist; the GitHub releases API
returned no published release objects. Every manifest-listed v1/v2/v3 file passed
SHA256 comparison. None of their source.zip archives contains `adaptive_audio.c`
or `ml_runtime.c`; v3 records source631a3a8, before the ML merge. [H2][G1]

Direct inspection of the saved v3 ELF found776 symbols, including Noise_Process,
Controls_Command and PC_Audio_Poll, but no Adaptive_, adaptive_runtime_ or pl_
symbols. Its BIN is30328 bytes. This independently supports treating it as the
non-ML checkpoint; it does not identify any later binary flashed on a teammate's
computer. [H2]

## 3. Exact learning algorithm

### Kernel-weighted estimator

The model is a bounded dataset and configuration, not neural-network parameters.
There are F=3 normalized features, O=2 abstract outputs and N<=16 contexts.
Only examples whose `corrected[k]` byte is nonzero influence output k. [M1][M2]

For query x and example x_j, the implemented distance is RMS Euclidean:

$$d_j(x)=\sqrt{\frac{1}{3}\sum_{f=0}^{2}(x_f-x_{jf})^2}.$$

The general radius accepts0<h<=1; deployed h=.15. Exclude d>=h. Within the radius:

$$s_j=1-d_j/h,\quad w_j=s_j^2,\quad
\bar y_k=\frac{\sum_{j\in E_k}w_jy_{jk}}{\sum_{j\in E_k}w_j},\quad
c_k=\max_{j\in E_k}s_j.$$

For non-exact matches:

$$\hat y_k=\operatorname{clip}_{[l_k,u_k]}
\bigl(b_k+c_k(\bar y_k-b_k)\bigr).$$

With no supporting example, return baseline b_k. An exact stored context takes
precedence separately for each output and returns its stored target. Thus
“kernel-regression-style” is accurate; plain Nadaraya–Watson omits the additional
max-similarity shrinkage and exact-match rule. There is no ridge penalty, learned
bandwidth, optimizer, probabilistic posterior or offline training step. [M2:pl_predict]

With one relevant example, percentage-point deviation from its target is
|target−50|d/.15 before integer rounding. One exact correction therefore suffices
at an identical context. Near the radius edge the baseline dominates. Nearby
contradictory examples blend except for exact-match precedence, which can introduce
a sharp target change. Public `familiarity` is max_k c_k, proximity to any corrected
output; it is not calibrated confidence, a sample count or probability of correctness.
[M2][T2]

### Feature and output mapping

For input RMS integer r, foreground normalization is: [F1]

$$a=\min(r/32768,1),\qquad
z(r)=\operatorname{clip}_{[0,1]}
\left(\frac{\log_{10}(\max(a,10^{-5}))+5}{5}\right).$$

This maps digital amplitude −100..0 dBFS to0..1, not calibrated dB SPL. Deployed
context is [z(primary RMS),z(reference RMS),.5]. The third coordinate is reserved
but still contributes to the distance denominator. A shared change delta in both
measured coordinates has distance sqrt(2/3)|delta|. Integer quantization, floor and
saturation reduce distinctions. Exactly zero input is invalidated by the runtime.
[F1][R1]

For integer r=1 the amplitude is approximately−90.31 dBFS and z=.09691; therefore
usable integer feature resolution near silence is coarser than the analytic
−100 dBFS floor suggests. Window averaging also truncates to an integer before
normalization. This should be tested explicitly when adding quieter-scene data.
[F1][R1][R2]

The DSP exports RMS after its DC blockers. Primary RMS uses the32-sample-delayed
primary, reference RMS the current filtered reference. The adapter averages25
integer block RMS values: an approximately100 ms arithmetic mean of block RMS,
not RMS over concatenated samples. There are no spectral/VAD features or semantic
environment labels. [D2:Noise_Process][R2:Adaptive_ObserveBlock]

The embedded bounds are lower[0,.5], upper[1,.5], baseline[.5,.5]. Output0 maps
through lround(100*y) to0..100 NLMS strength; output1 is pinned. Feedback uses
target[percent/100,.5], mask[1,0]. Percentage is subtraction strength, not dB
attenuation, SNR gain or NLMS step size. [R1][D2:Noise_SetStrength]

### State, insertion and masking

An example stores float context[3], target[2], unsigned-char corrected[2], with
ABI padding. The model adds bounds/radius, baseline and size_t count/next. No
example timestamp, acoustic label, feedback count, source identity or explicit
confidence is stored. [M1]

`pl_correct_masked` validates finite normalized context and only selected target
bounds. Empty/null masks, selected NaNs and out-of-range targets fail without
mutation; unselected values are ignored. `pl_correct` explicitly supervises the
full vector. Exact float-identical contexts merge masks and replace selected
outputs, preserving previously corrected other dimensions. Nearly identical
contexts occupy separate slots. Conflicting identical-context corrections use
the latest selected target. New contexts insert into a16-slot FIFO; an exact
replacement does not refresh FIFO age. Eviction clears the whole example, including
mask bits. Reset preserves config/baseline; setting a new baseline clears memory.
[M1][M2:pl_correct_masked][T3]

Prediction is O(N(F+O)); correction O(NF+O); storage O(N(F+O)). N,F,O are fixed and
small. Local arrays are bounded; no heap, flash writes, cloud service or model
file is required. This bounds work but does not measure target math-library or
interrupt costs. Public model state is caller-owned and not thread-safe. [M1][M2]

### Runtime policies, separate from regression

- Three usable consecutive windows, per-feature change<=.03 and gaps<=250 ms are
  required. This tests local changes, not cumulative drift over many windows.
- Freshness is age<=250 ms plus valid and stable>=3. Zero/missing input, stale
  mailboxes, faults and spatial mode prevent inference/correction; the previous
  applied target can remain. Reference presence is also checked by DSP.
- Foreground Poll consumes the latest mailbox and predicts nominally once per
  100 ms. Normalization/model work is outside audio callbacks.
- Ordinary ID1 and legacy b/n pause autonomy without preference training. Valid
  ID14 stores output0, applies the correction, enables autonomy and holds2000 ms.
  It needs nonzero sequence,0..100 strength and fresh usable context.
- ID15 toggles autonomy and clears hold. ID16 clears preferences and disables;
  app Reset Learning serializes16 then15. Immediate duplicate sequences and the
  last accepted feedback sequence are deduplicated, not arbitrary historical replay.
- ID14 carries no acoustic context ID/time: firmware uses current context on
  receipt. These are freshness/transport policies, not kernel coefficients.

Sources: [R1:observe/predict/correct][R2:Command/Poll][B2].

### Memory accounting

| Allocation | Host measurement or source accounting | 32-bit ABI estimate | Target measurement |
| --- | --- | --- | --- |
| Example |24 bytes |24 bytes | unavailable |
| Model |432 bytes |420 bytes | unavailable |
| Runtime including model |472 bytes |460 bytes | unavailable |
| Complete adapter static declarations, including runtime/mailbox/stats |560 bytes before linker padding, calculated | about 548 bytes | unavailable |
| Additional target flash, stack, total system RAM with ML | unmeasured | no reliable estimate | unavailable |

Host size_t is64-bit. Target estimates assume4-byte float/size_t/unsigned and ordinary
alignment. Wrapper adds40 host bytes; adapter adds88 more: do not sum432+472+560
as independent allocations. None is a neural parameter count. Link map and stack
measurement are still required. [M1][R1][R2][T4]

## 4. Data sources and feature representation

Inputs are live microphones for DSP/features and deliberate completed dial changes
for supervision. The MCU stores context/target, not raw recordings, and has no
preference persistence. C# has optional recording support, but recording is not
needed for learning. Browser profile storage is separate from MCU RAM. [M1][B1][A3]

Existing experiments use generated waveforms or arbitrary normalized functions.
The tree supplies no annotated real-room preference dataset, participant outcomes
or clinical trial. Describe data availability as synthetic evaluation and an audio
acquisition path, with representative real-world collection still needed. [T1][T5]

Proposed MVP data: consented scene recordings/features, correction timestamps,
selected/applied strength, override/reset events, build/feature schema, microphone
geometry and independent session labels. Hold out entire sessions/recordings to
avoid leakage from adjacent frames. Compare baseline/manual/personalized conditions
using correction burden, recall error and false adjustments. Define retention and
access before recruitment; minimize stored speech. These are proposed methods.

## 5. Experimental methodology

### Original two-context learner/DSP test

`test_two_environments.c` uses xorshift32 seed12345, 16-bit-derived uniform samples,
reference amplitude A=.15 or B=.0015, primary=.6*reference, converted to signed
24-bit integers by multiplying8388608. The100-fold level difference is40 dB. This
is an intentionally easy level test with perfect input correlation, not a recording
of speech/restaurants. Labels select generated inputs only; the model never sees
them. Real CMSIS NLMS, Controls, adapter/runtime and learner execute. CONTROL_HOST_TEST
replaces MCU-specific interrupt handling, and ticks advance4 ms/block. DMA, actual
interrupt scheduling, serial transport, browser and hardware do not execute. [T1:run]

Sequence: ID16 clear,15 enable;600 A blocks baseline50; ID14/value80/sequence3;
400 A blocks prove1.6 s hold;600 B blocks baseline50; ID14/value30/sequence4;
400 B blocks hold; ten A/B round trips, each scene600 settling plus200 checked
blocks. Total18000 DSP blocks/72 simulated seconds. Recall checks4000 block-level
targets over20 visits, not4000 independent acoustic scenes or distinct model
inferences. The original test does not print total inference-call count. [T1:main/recall]

80/30 are contrasting illustrative demo preferences, not fitted optima or medical
values. The predeclared tolerance is±10 points, stable-tail span<=2. With one
supporting example, this permits d<=.05 for80 and d<=.075 for30 before rounding;
cross-example exclusion also matters. Training separation>.30 ensures disjoint
.15-radius neighborhoods. Assertions require two corrections/examples, autonomy
enabled, unchanged command sequence4, bounded strength/PCM, no NLMS resets or
Controls clips. No setters/corrections are sent during recall. [T1]

### Broader test coverage

| Test | What it exercises |
| --- | --- |
| `test_scenarios.c` |1000 far/near transitions; deterministic output;1001-point bounds sweep;21 inserts proving FIFO16; reset/interpolation |
| `test_partial.c` | Independent masks, exact-context merge, repeated corrections, ignored unselected NaNs, transactional rejection, per-output normalization and mask eviction |
| `test_preference.c`, features/runtime tests | Finite/range checks, normalization extremes, baseline, freshness, hold, stable windows and override |
| `test_audio_integration.c` | Actual adapter/Controls handoff, acknowledgments, replay/stale rejection; Noise is stubbed |
| `test_dsp_loop.c` | Actual DSP50→correct90→unknown50→recall90, with output-energy comparison |
| `simulation/evaluate.c` | Synthetic target y0=.2+.6*x0,y1=.75−.5*x1;4 centers,24 distinct nearby queries repeated10 times (480 scalar outputs),20 unfamiliar queries (40 outputs); radius.2, not embedded.15 |

Repetition tests determinism, not sample diversity. No participant accuracy,
stochastic microphone-noise trial, cross-validation or superiority over competing
ML methods follows. Sources: [T2][T3][T4][T5][T6][T7][T8].

## 6. Verified results

Reproduced December11 with Ubuntu WSL GCC15.2.0, C11, Make, libm and -O2 -Wall
-Wextra -Wpedantic -Werror. App environment is Windows Node24.14.1. [T1][T4][T5]

| Experiment | Result | Scope |
| --- | --- | --- |
| Original two-context DSP | Training distance .329683; A80..80/B30..30, integer error0, stable-tail span0; corrections2/examples2 across20 visits | Synthetic correlated samples |
| A endpoint features | Primary .741920..745518, reference .786528..789987, reserved .5 | Recorded visit endpoints, not original complete trace |
| B endpoint features | Primary .337734, reference .383183..386342, reserved .5 | Low-level integer RMS quantization |
| Identical-context contradiction | RMS100/200 corrected80 then30: count1, recall30, error−50 against earlier80 | Expected representational failure |
| Synthetic nearby evaluation | MAE .016500/RMSE .021508 vs baseline .165000/.166109 | Normalized output units,24 distinct nearby queries |
| Unfamiliar evaluation | Both MAE .030000/RMSE .049112; prediction always baseline | Conservative fallback, not zero ground-truth error |
| Correct90 DSP experiment | Corrected/recalled output-energy ratio .0405/.0406 vs baseline | Ideal correlated noise, not room attenuation |
| Existing PCM/NLMS/EQ/compression/spatial regressions | Rebuilt and passed; synthetic correlated-noise attenuation106.4 dB, tone output SNR111.8 dB, side-tone attenuation15.18 dB at4 kHz | Ideal numerical checks, not physical acoustic performance |
| Host benchmark | model432/runtime472 bytes; about .085 microseconds inference/.014 update this run | Host timing, not STM32 estimate |

These values come from original tests rerun, not invented time series. Any new
CSV/figure in the evidence package is labeled December2026 supplemental host
instrumentation and must not be described as original physical data. [T1][T4][T5][T8]

### Supplementary December export

[CSV files, figures, manifest and captions](evidence/nittany-ai-2026-12-11/README.md)
now accompany this report. The isolated harness reuses the original generator/run
function and actual production DSP/adapter. It records722 observations across72
simulated seconds. Training A=[.743407607,.788213611,.5], B=[.337734044,.386341631,.5],
distance .3296827404. It counts630 foreground prediction applications over the
whole scenario;160 exported settled-tail rows have MAE/max error0 points. All4000
tail blocks are asserted, but they repeat values between inference windows.
Two examples/corrections and sequence4 persist through recall.

A separate564-row actual-estimator sweep demonstrates locality, unknown-region
fallback and replacement of contradictory identical-context feedback. It bypasses
runtime/feature capture/DSP and uses explicit normalized queries. Neither export
adds participant data, physical measurements or statistical independence. Source
hashes, compiler and flags are in experiment.json; the runner is
[reproduce.py](../scripts/evaluation/reproduce.py), C harness
[capture_two_contexts.c](../scripts/evaluation/capture_two_contexts.c), and figures
are produced by [plot.py](../scripts/evaluation/plot.py).

App: 44 tests passed; TypeScript and lint passed. A transport rerun failed in the
command-file emulator for both 0 ms and 40 ms publication cases: Windows returned
EPERM while renaming hardware-status.json.tmp over hardware-status.json, after
the existing replaceFile retry budget. The fixture surfaced an unhandled rejection
and the test process needed interruption. This identifies an audit-environment
file-publication failure, not a demonstrated STM32 rejection. Prior isolated runs
passed; the audit cannot label the complete transport suite green or claim the
problem is fixed. A passing file emulator still would not establish actual C#
serial/STM32 execution. [A4][T9][B2:replaceFile]

## 7. Hardware and DSP architecture

STM32F411RE supports Cortex-M4F up to100 MHz,512 KiB flash,128 KiB SRAM. Firmware
sets96 MHz. At16 kHz/64 frames there are4 ms/384000 cycles per block. A double
buffer has128 stereo frames,4 halfwords/frame,512 halfwords/1024 bytes per ring.
Startup warmup is64 blocks. Primary SD=PB14, reference SD=PC12, both L/R low;
PB13→PC10 and PB12→PA4 loop shared clocks into I2S3. Older shared-SD/opposite-L/R
plans are different configurations. [D1][H1][H2][V1]

The128-tap float NLMS uses CMSIS arm_lms_norm_f32, mu=.08 while adaptation is
permitted and0 otherwise. DC blockers have pole.99; primary/reference delay lines
are32 samples,2 ms algorithmic delay. Reference presence requires mean power>1e−10;
clipping/speech-energy guards inhibit adaptation. Initial500 adapting blocks form
the nominal2 s noise-training interval. This coefficient adaptation differs from
user-preference training, which occurs only on ID14. [D2]

Ignoring spatial blending, y=delayed_primary−wet*estimated_noise, equivalent to a
mix of delayed primary and NLMS error. Wet changes<=.002/sample; full-range slew
is500 samples/31.25 ms (calculation). Strength0 disables cancellation; missing or
invalid reference bypasses it. Nonfinite/unstable kernels reset;24-bit output clips.
Coefficient design/request publication is foreground; BeginBlock hands targets
to DSP. DMA callbacks execute DSP and cheap integer RMS/mailbox operations;
logarithms, preference inference/corrections run in foreground. [D2][D3][R2]

Other real DSP controls:125 Hz bass shelf,1 kHz mid peak,4 kHz treble shelf; fine
EQ250/500/2000/4000 Hz, each−12..12 dB. Speech emphasis is a2 kHz peak with0..12 dB
gain, not speech recognition. Volume, envelope-based compression and clipping are
implemented. Spatial focus blends broadside delay-and-sum for parallel microphones,
nominal38.1 mm spacing; it is not arbitrary localization/angular selection. Spatial
mode prevents NLMS cancellation and preference inference/training. [D2][D3][H1]

UART921600 baud carries MIC4:56-byte header+128 bytes mono PCM16+2 CRC=186 bytes
per64 samples. At250 packets/s this is46500 bytes/s, approximately465 kbit/s8N1
before overhead (calculation). Commands: A5 5A, ID byte, signed int8 value, uint32
little-endian sequence, CRC16-CCITT-FALSE over8 bytes, little-endian CRC. The sole
C# serial owner retries pending command files around250 ms. Node allocates a
sequence and only accepts its matching status0; status1 is generic rejection,
without a reason code. MIC4 alone does not prove ML support. [B1][B2][D4][R2]

Telemetry reports applied targets, RMS, reference clock, sequence/status, stream
and faults. It lacks ML capability, authoritative mode, normalized context and
model counters; those need the debugger. Fault packets reuse RMS fields for
diagnostics, so interpret them only with streaming/error state. [B1][D4][R2]

WinMM waveOut playback uses a rate-adjusting resampler and384-frame target queue:
24 ms before Windows device latency. This and the2 ms algorithmic delay are not
measured end-to-end latency. Block phase, serial transfer, OS buffers and acoustic
hardware add delay. No measured microphone-to-ear latency is available. [B1][D1][D2]

## 8. Companion application

React19/React Native.88, Expo58, TypeScript, Expo Router, Zustand and AsyncStorage
provide Home, Manual, Mission and Settings. Browser mode uses localhost8765;
native/mobile retains simulated transport. There is no implemented BLE radio/GATT
transport. Profiles restore local state; reconnect/hydration do not replay noise
setters. [A3][A5]

Gesture finalize flows through DialInteraction to NoiseLearning.finish. Canceled
gestures and unchanged taps do not train. Keyboard changes finish400 ms after
last key release; accessibility actions debounce. Completed edits are serialized
behind earlier feedback; final setter acknowledgment precedes one ID14. The
service consumes each decision before posting so failed/ambiguous requests cannot
silently replay. Telemetry invokes state updates, not setters. [A1][A2][A6]

ID1 pauses autonomy; ID14 stores feedback and enables with2 s hold. The app shows
a four-second checkmarked confirmation directly below Noise Reduction after
accepted ID14; target-refresh failure is a separate warning. Device target stays
telemetry-derived. Settings Reset Learning invalidates unfinished/queued edits,
waits for in-flight work, then queues16(success)→15/1(success), followed by status,
without ID1. Baseline50 waits for valid features; software reset requires no
reboot. Actual ML-enabled board repeatability is unestablished. [A1][A2][B2]

Acknowledgments travel through the real queue, command file, C# writer,
PC_Audio_Poll/Adaptive_Command, Controls_AdaptiveAck, BeginBlock, MIC4 and
ReportStatus. Host HTTP tests emulate the serial/hardware publisher. Their A/B
map is a fixture; the C real-DSP tests exercise the actual learner. [B1][B2][D4][R2][T9]

## 9. Physical validation status

| Record | Observation | Legitimate claim |
| --- | --- | --- |
| VALIDATION.md full DSP/MIC4 | Build/flash/readback;30328 flash bytes/10208 RAM bytes;12 matching control acknowledgments; mute output RMS0 | Historical non-ML image operated physically |
| Same record | Callback max256458 cycles/2.67 ms at96 MHz; earlier transport errors; synchronization fault recurred | Recorded interval met4 ms deadline, not indefinite reliability |
| v3 manifest |177206 packets; recorded zero missing/CRC/drops/underruns/queue resets; callback256446 cycles | Saved checkpoint observation, not ML timing |
| v2 validation |1269 packets in5 s retry with no reported transport errors; callback163634 cycles | Short dual-input NLMS operation |
| Earlier live browser check | Volume40→75, bass+3 dB reflected in telemetry | Physical ordinary controls worked |
| User reports in conversation and retrospective audit brief | Target appeared to change automatically; rejection reportedly recovered after reset | Anecdotal, without build/context/sequence trace |
| Full physical learned recall | No paired build hash, two accepted corrections and hands-off recall/counter trace available | A–B–A–B physical learning remains unverified |

These are historical records, not new audit measurements. Successful intervals
coexist with I2S3 faults. Reset/restart restored operation, but no diagnostic trace
establishes the rejected command or software root cause. No later rejection-fix
commit exists remotely after700d625. Do not invent one. [H1][H2][G1]

Tracked evidence includes ELF/HEX/BIN/player/source snapshots and schematic PDFs.
No standalone hardware-photo or app-screenshot image files were found; the only
tracked PNG is blank-splash.png. PDFs were not inspected for embedded images.
The supplied YouTube link is retained, but its contents could
not be retrieved and are not independently reviewed learning proof. A physical
evidence package needs dated photos, exact flashed build/flags/hash, command and
target logs, and the complete hands-off recall sequence. [H2][HW2][V2][V3]

## 10. Known limitations and failure cases

- Same-level scenes are ambiguous. Exact conflicting contexts overwrite; nearby
  ones blend. Quantization/floor/saturation and microphone geometry affect distance.
- Local stability gates do not bound slow drift. Support changes/exact precedence
  can move targets; wet audio smoothing does not smooth displayed target integers.
  A physical10 s steady-scene context/target/traffic trace is still needed.
- FIFO can forget, memory is volatile, and there is no MCU user identity,
  calibration import or persistence schema. Baseline50 is not clinical calibration.
- Correction associates receipt-time context, without audio timestamp alignment.
  Generic rejection and missing capability/mode telemetry complicate diagnosis.
- Spatial mode/reference loss prevents learning/inference. Receiver faults and
  PC serial/playback issues can stop audio.
- No established real-room attenuation/intelligibility, comfort, output-level
  calibration, end-to-end latency, standalone operation or clinical efficacy.
- Host math performance and handoff tests do not establish target CPU/stack/flash
  or actual interrupt scheduling. [M1][M2][R1][R2][B1][H1]

## 11. Proposed MVP technical roadmap

All items below are proposed January–March2027 work. A credible MVP is a reliable
audio/evaluation platform with repeatable personalized recall. Miniaturization and
clinical validation are not assumed deliverables in this schedule.

| Priority | Existing foundation / change needed | Dependencies, difficulty and resources | Evaluation and fallback |
| --- | --- | --- | --- |
| Richer features | RMS path; add a small schema of band energy/spectral ratios and possibly VAD | FFT/buffer CPU/RAM, normalization, representative recordings; invalidate old contexts on schema change | Held-out session recall and same-level scene separation; retain RMS baseline if added features fail |
| Listening situations | Local regression exists; test representation before a semantic classifier | Sparse feedback, conflicting preferences, correlated frames/leakage | Distance analysis, regret and correction count; manual control for ambiguity |
| Stability/uncertainty | Freshness/baseline/hold exist; assess dwell, hysteresis or abstention from logs | Predeclare jitter versus reaction-delay targets; avoid tuning to two chosen scenes | Stationary/transition traces and false-adjustment rate; conservative fallback |
| Persistence | Bounded model; add versioned integrity-checked storage | Flash endurance, power-loss-safe two-slot writes, migration | Power-cycle/interrupted-write/reset tests; session memory until safe |
| Local output | Schematics and firmware path; validate receiver/output/gain | Clock reliability, actual module revision, power/load/level limits; bench work | Dummy-load waveform, startup/clipping and measured latency; PC output fallback |
| Less Windows dependence | MCU already infers; independent output/control transport | Codec/I2S; optional radio or MCU change, GATT and native app transport | PC-disconnected operation and reconnect tests; USB as interim control |
| Mode/override clarity | Ordinary override and UI feedback exist | Versioned capability/mode/counter protocol coordinated across four layers | Rejection/mode tests and user comprehension |
| Accessibility | Labels, keyboard and accessibility actions exist | Touch/focus/contrast/screen readers and unintended-feedback semantics | Task completion, cancellation and adjustment-burden studies |
| Reproducible validation | Deterministic tests/manifests exist; collect real scenes/traces | Consent/privacy, fixtures, frozen builds and methods | Baseline/manual/personalized comparison; publish aggregate methods/results |

Suggested order: January freezes reliable hardware/transport and records baseline
traces; February compares richer features and then persistence after schema choice;
March integrates local output and evaluates repeated sessions with a final freeze.
Output engineering and model evaluation can run in parallel with a PC fallback.
Wireless and miniaturization should not gate a useful research MVP. Foundations:
[M1][R1][HW1][A1].

## 12. Resource requirements and feasibility

The existing BOM is an early bare-IC schematic list, not a procurement-ready BOM
for the actual two-mic PC release. Investigated boards include ShillehTek INMP441,
Adafruit PCM5102 product6250 and MAX97220AEVKIT+. The latter two are candidate local
output modules, not confirmed working prototype outputs. Vendor capability does
not establish assembled-system output safety or latency. [HW1][HW2][V4][V5]

| Category | Known/candidate item | Quantity basis | Budget status |
| --- | --- | --- | --- |
| Controller/debugger | Existing NUCLEO-F411RE |1 | Reuse existing platform; replacement quote needed |
| Input | INMP441 modules |2 | Verify actual module revision before procurement |
| DAC/interface | PCM5102 family; Adafruit6250 investigated |1 stereo path if retained | Candidate, not a production selection |
| Amplifier/output | Correct-gain MAX97220A board, jack, mute/limiting |1 stereo output path | Supply/load/level design must be validated |
| Communications | USB; optional BLE module/controller |0–1 wireless path | No selected radio/GATT implementation or quote |
| Power/mechanical | Regulated supply; optional protected battery/charger, enclosure/mount | Design-dependent | Requires current measurements and component selection |
| Measurement | Scope/logic analyzer, SWD, calibrated audio interface/microphone, dummy loads/SPL fixture | Shared lab resources | Availability and quotes to confirm |

No defensible total or retail price follows from the repository. Obtain current
quotes for selected boards, mechanical/power parts and measurement access. Do not
turn a bare-IC BOM or evaluation-kit capability into a finished-product budget.

### Team and workstreams

User-provided roster: Darsh Tejusinghani, Aditya Turaga, Ayush Pandejee and Ethan
Myles Elemento, Penn State University Park College of Engineering. Git history
attributes learner/embedded integration and feedback visibility to DT2948 (Darsh),
app/interface work to Ayush, and firmware/DSP/release records to Adi-Turaga.
Devpost lists Ethan as a creator; Git alone does not establish his exact allocation.
Commit counts do not capture non-code contributions. [G1][V2]

Proposed assignments, requiring team agreement: Darsh—features/learner evaluation
and persistence; Aditya—audio reliability/output/target profiling; Ayush—app,
accessibility and telemetry; Ethan—experimental protocol, evidence capture,
data stewardship and integration QA, or another agreed role. Cross-review each
interface. Feasibility assumes sustained access to all four members and bench
equipment; no actual weekly-hours commitment is recorded.

## 13. Reproduction instructions

Linux/WSL: C11 compiler, Make, libm. The following rebuilds original tests and does
not flash hardware:

```sh
cc --version
make -C adaptive-ml -B test evaluate test-dsp benchmark
python3 scripts/evaluation/reproduce.py
# Optional figures, on a machine with matplotlib:
python3 scripts/evaluation/plot.py
```

For the app, use Node24.3+ and lockfile dependencies. December audit used Windows
Node24.14.1. HTTP tests emulate command/status files, not a physical serial port:

```sh
cd hearing-app
npm ci
npm test
npm run typecheck
npm run lint
cd ..
node --experimental-strip-types --test tests/*.test.mjs adaptive-ml/tests/*.test.mjs
```

Restricted environments can reject child-process test isolation with spawnEPERM.
Separate `--test-isolation=none` runs are possible, but do not casually combine
global-fetch emulators. Record observed timing/order failures rather than tuning
production behavior to hide them. DSP C regressions are in tests/ and use the
same CMSIS/host flags as adaptive-ml/Makefile. [T9][T10]

For target build install Arm GCC/newlib, CMake>=3.24 and Ninja. None was exposed on
the audit PATH. The audio project vendors HAL/CMSIS; the separate root scaffold
fetches pinned dependencies. ML defaultsOFF, requires APP_CONTROL/NLMS/PC_STREAM;
saved v3 and unchanged CubeIDE settings do not automatically enable it. [D5][SC1]

```powershell
$toolchain = (Resolve-Path cmake/arm-none-eabi.cmake).Path
cmake -S audio_passthrough -B build/audio-adaptive -G Ninja "-DCMAKE_TOOLCHAIN_FILE=$toolchain" -DCMAKE_BUILD_TYPE=Release -DAUDIO_PC_STREAM=ON -DAUDIO_NLMS=ON -DAUDIO_DUAL_DATA=ON -DAUDIO_APP_CONTROL=ON -DAUDIO_ADAPTIVE_ML=ON
cmake --build build/audio-adaptive
```

Record source/flags/ELF hash/map; compare OFF/ON images before approved flashing.
No target build or board connection occurred in this audit. Physical protocol:
fresh stream/reference, spatial0, known ML-enabled build; app Reset Learning;
valid features give target50; stable A adjust80/release and confirm acknowledgment;
wait>2 s; distinct stable B adjust30/release; hands-off return A/B. Record target,
command sequence and debugger examples/corrections/enabled/context. Require no
new commands/corrections during recall; repeat ten round trips and10 s stationary
segments after hold. Capture callback/error counters and latency. [R2][T1][H1]

## 14. Source references and submission discrepancies

Anchors identify relevant source symbols at700d625; source existence does not
establish physical execution.

| ID | Source |
| --- | --- |
| M1 | [preference.h:7](../adaptive-ml/include/preference.h#L7), dimensions/structures/API |
| M2 | [preference.c:17](../adaptive-ml/src/preference.c#L17), init; [45](../adaptive-ml/src/preference.c#L45), correction; [78](../adaptive-ml/src/preference.c#L78), prediction |
| F1 | [ml_features.c:4](../adaptive-ml/embedded/ml_features.c#L4), normalization |
| R1 | [ml_runtime.c:7](../adaptive-ml/embedded/ml_runtime.c#L7), fresh; init11, observe19, predict32, correct43 |
| R2 | [adaptive_audio.c:10](../audio_passthrough/Core/Src/adaptive_audio.c#L10), storage; ObserveBlock29, Command40, Poll74 |
| D1 | [audio.h:4](../audio_passthrough/Core/Inc/audio.h#L4), constants; [audio.c:154](../audio_passthrough/Core/Src/audio.c#L154), process_half; [main.c:187](../audio_passthrough/Core/Src/main.c#L187), clock |
| D2 | [noise_filter.h:4](../audio_passthrough/Core/Inc/noise_filter.h#L4); [noise_filter.c:57](../audio_passthrough/Core/Src/noise_filter.c#L57), Noise_Process; strength46, wet116, RMS130 |
| D3 | [audio_controls.c:54](../audio_passthrough/Core/Src/audio_controls.c#L54), design_all; Command79, BeginBlock115, adaptive setter134, Process24 at159 |
| D4 | [pc_audio.c:104](../audio_passthrough/Core/Src/pc_audio.c#L104), queue; Poll165 |
| D5 | [audio CMakeLists.txt:13](../audio_passthrough/CMakeLists.txt#L13), ML source/flag gate |
| A1 | [noiseLearning.ts:11](../hearing-app/src/device/noiseLearning.ts#L11), message; apply113, reset166 |
| A2 | [hardwareDeviceService.ts:98](../hearing-app/src/device/hardwareDeviceService.ts#L98), confirmation; reset112 |
| A3 | [useAppStore.ts](../hearing-app/src/state/useAppStore.ts), local profiles/hydration; [HardwareConnection.tsx](../hearing-app/src/components/HardwareConnection.tsx), polling |
| A4 | [noiseLearning.test.mjs](../hearing-app/src/device/noiseLearning.test.mjs); [package.json](../hearing-app/package.json) |
| A5 | [deviceService.ts](../hearing-app/src/device/deviceService.ts), hardware mode; [app routes](../hearing-app/src/app) |
| A6 | [RotaryDial.tsx](../hearing-app/src/components/RotaryDial.tsx), [dialInteraction.ts](../hearing-app/src/components/dialInteraction.ts), [gesture hook](../hearing-app/src/components/useRotaryGesture.ts) |
| B1 | [MicSpeakerBridge.cs:94](../scripts/MicSpeakerBridge.cs#L94), command writer; ReportStatus116, target queue155, CRC281 |
| B2 | [hardware-server.mjs:59](../scripts/hardware-server.mjs#L59), sendCommand; enqueue78, reset route |
| T1 | [test_two_environments.c:11](../adaptive-ml/tests/test_two_environments.c#L11), run; recall46, main64 |
| T2 | [test_scenarios.c](../adaptive-ml/tests/test_scenarios.c) |
| T3 | [test_partial.c](../adaptive-ml/tests/test_partial.c) |
| T4 | [benchmark.c](../adaptive-ml/simulation/benchmark.c); [memory note](../adaptive-ml/docs/embedded-integration.md#verification-and-resource-findings) |
| T5 | [evaluate.c:20](../adaptive-ml/simulation/evaluate.c#L20), synthetic evaluator |
| T6 | [test_preference.c](../adaptive-ml/tests/test_preference.c), [test_features.c](../adaptive-ml/tests/test_features.c), [test_runtime.c](../adaptive-ml/tests/test_runtime.c) |
| T7 | [test_audio_integration.c](../adaptive-ml/tests/test_audio_integration.c) |
| T8 | [test_dsp_loop.c](../adaptive-ml/tests/test_dsp_loop.c) |
| T9 | [app_learning.test.mjs](../tests/app_learning.test.mjs), [hardware_server.test.mjs](../tests/hardware_server.test.mjs), [app-queue.test.mjs](../adaptive-ml/tests/app-queue.test.mjs) |
| T10 | [audio_sample_test.c](../tests/audio_sample_test.c), [noise_filter_test.c](../tests/noise_filter_test.c), [audio_controls_test.c](../tests/audio_controls_test.c), [spatial_focus_test.c](../tests/spatial_focus_test.c) |
| H1 | [VALIDATION.md:3](../audio_passthrough/VALIDATION.md#L3), historical physical records |
| H2 | [v3 manifest](../releases/Wavelength-v3/manifest.json), [v3 README](../releases/Wavelength-v3/README.md), [v2 manifest](../releases/Wavelength-v2/manifest.json) |
| HW1 | [requirements](component_requirements.md), [BOM](BOM.csv), [open questions](open_questions.md) |
| HW2 | [breadboard wiring](breadboard_wiring.md), [hardware README](../hardware/README.md) and schematic PDFs |
| SC1 | [root CMake](../CMakeLists.txt), [dsp_demo.c](../src/dsp_demo.c), [retained scaffold instructions](scaffold-build.md) |
| G1 | Git commits cd50588,6e5038f,ba961a4,07a90d2,030728d,c3ac5a3,700d625; audit API/manifests |
| V1 | [ST STM32F411RE specification](https://www.st.com/en/microcontrollers-microprocessors/stm32f411re.html) |
| V2 | [Devpost](https://devpost.com/software/wavelength-t51lp6), retrieved December11,2026 |
| V3 | [Supplied demo video](https://www.youtube.com/watch?v=UszAZC0a1w4), contents unavailable to audit browser |
| V4 | [Adafruit6250](https://www.adafruit.com/product/6250), candidate output board |
| V5 | [MAX97220AEVKIT](https://www.analog.com/en/resources/evaluation-hardware-and-software/evaluation-boards-kits/max97220aevkit.html), candidate amplifier |

### Devpost and metadata discrepancies

The accessible Devpost broadly matches the regression/DSP/PC architecture. Its
80/30 narrative should explicitly say synthetic host experiment wherever reused.
Read adaptation claims as implemented intent unless a physical trace supports
them; its final status statement distinguishes audio hardware from host learning.
The432-byte value is host state, not compiled MCU memory. Analog schematics and
assistive motivation do not establish standalone operation or efficacy. [V2][T1][H1]

No corresponding LLM implementation or other current first-party Markdown LLM
claim was found in the audited tree. GitHub metadata is **still incorrect**:
PATCH description and PUT topics returned404; permissions report push=true but
admin/maintain=false. An owner can edit About or run:

```sh
gh repo edit ayushp06/hackathon-fa26 --description "Personalized hearing-assistance prototype combining STM32-based audio processing, adaptive noise filtering, and on-device online learning of user preferences."
gh repo edit ayushp06/hackathon-fa26 --add-topic stm32 --add-topic embedded-systems --add-topic machine-learning --add-topic online-learning --add-topic kernel-regression --add-topic digital-signal-processing --add-topic adaptive-filtering --add-topic assistive-technology --add-topic react-native --add-topic hearing-assistance
```

No project-wide license is selected; team approval is required. Dependency
licenses remain. Saved source archives (largest v3 approximately3.85 MB) are
intentional release evidence. Local generated builds/dependencies remain ignored.
No history rewrite or folder move is warranted. [G1][H2]

A limited current-tree text scan found no private-key blocks, GitHub-token or AWS
access-key patterns in first-party source/docs. Archive entry-name scans found no
credential-named files. This is not an exhaustive history/PDF audit. Existing
VALIDATION.md line6 includes a debugger identifier; manifests/setup docs contain
machine-specific ports/output-device settings. Git authors contain personal email
addresses. Values are not repeated here. Root hackathon PDF and schematic PDF
content/metadata still need manual privacy review before proposal attachment;
the available text scan did not parse PDFs. No private contact data is added.

Before stronger claims: obtain ML-enabled build/flash evidence and hands-off
physical recall/stationary traces; capture exact rejection ID/status/sequence if
it recurs; owner must remove the remote LLM claim; freeze compatible app/player/
firmware; confirm lab resources, quotes and team availability.
