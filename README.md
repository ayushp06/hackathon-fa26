# Wavelength

Wavelength is a personalized hearing-assistance proof of concept built during
HackPSU Fall 2026. It combines STM32 audio processing, adaptive noise filtering,
and an embedded learner that recalls a user's preferred noise-reduction strength
from measured acoustic context. The aim is to reduce repeated manual adjustments
as listening conditions change. The AI component is a small online regression
model; it is not an LLM or a generative AI system.

[HackPSU project](https://devpost.com/software/wavelength-t51lp6) |
[Demonstration video](https://www.youtube.com/watch?v=UszAZC0a1w4) |
[Technical evidence and proposed 2027 MVP](docs/nittany-ai-technical-report.md)

## Current prototype

Two INMP441 digital microphones feed a NUCLEO-F411RE. Firmware processes 64-sample
blocks at 16 kHz using a 128-tap NLMS adaptive filter. A continuous 0-100 strength
control sets how much estimated correlated noise is subtracted. Volume, seven EQ
controls, speech-band emphasis, loud-sound compression and a broadside spatial
blend are also implemented. Spatial mode suspends NLMS cancellation and preference
inference. See [DSP implementation and limitations](audio_passthrough/NLMS.md).

The browser app uses React Native, Expo and TypeScript. Releasing a changed Noise
Reduction dial sends one learning correction after the final ordinary setting is
acknowledged. Telemetry updates the displayed target without generating training
events. Settings > Reset Learning clears RAM preferences and re-enables autonomy.
[App learning workflow](hearing-app/LEARNING.md)

The working output path is **STM32 > USB serial > Windows playback bridge > PC
audio output**. The PC also hosts the local control server. Standalone headphone
output, wireless control and persistent preferences are future work. This is an
engineering prototype, with no demonstrated clinical efficacy.

```mermaid
flowchart LR
  MIC[Two digital microphones] --> DSP[STM32 capture and NLMS DSP]
  DSP --> PCM[Processed PCM over USB serial]
  PCM --> WIN[Windows C# serial and playback bridge]
  WIN --> OUT[PC audio output]
  DSP --> RMS[Input RMS aggregated over 100 ms]
  RMS --> ML[Foreground preference learner]
  ML -->|strength at block boundary| DSP
  APP[Browser companion app] --> API[Local Node HTTP queue]
  API --> WIN
  WIN -->|framed controls and explicit corrections| ML
  WIN -->|framed ordinary controls| DSP
  WIN -->|status JSON via HTTP| APP
```

## Learning and evidence

The C11 learner uses bounded-memory kernel-regression-style estimation: up to 16
corrected contexts, distance-weighted targets, per-output feedback masks and a
baseline fallback. Deployed features are normalized primary/reference RMS and one
constant reserved input. Only noise-reduction strength is connected to adaptive
output; the second abstract output is pinned. User corrections train the model;
autonomous inference never trains on its own predictions. Host model state is
432 bytes; this is not a measured STM32 footprint.
[Exact algorithm](docs/nittany-ai-technical-report.md#3-exact-learning-algorithm)

| Evidence | What it establishes |
| --- | --- |
| Real learner/runtime/DSP host test | One correction at 80% and one at 30%; ten A/B round trips recall both integer targets, with two examples and no further corrections |
| Synthetic held-out evaluation | Nearby MAE 0.0165 versus constant-baseline MAE 0.165; unfamiliar queries fall back to baseline; no real-user accuracy claim |
| Saved hardware release and validation notes | Dual-mic audio, DSP controls and PC playback were built/flashed and tested; intermittent framing faults remain |
| ML-enabled target and physical recall | Source integration exists; successful ARM build and the full physical A-B-A-B learning sequence are not established by available records |

[Methodology, results and source references](docs/nittany-ai-technical-report.md)
distinguish these evidence levels. Saved [Wavelength-v3](releases/Wavelength-v3/README.md)
predates preference-learning integration and **does not include adaptive ML**.
Earlier [v1](releases/Wavelength-v1/README.md) and [v2](releases/Wavelength-v2/README.md)
artifacts are retained unchanged.

[Supplementary host CSVs and proposal figures](docs/evidence/nittany-ai-2026-12-11/README.md)
include a recall trace and locality/conflict sweep, explicitly labeled as new
December 2026 synthetic observations.

## Reproduce and run

For host ML/DSP tests, use a C11 compiler, Make and libm (Linux/WSL):

```sh
make -C adaptive-ml test evaluate test-dsp benchmark
```

For app checks, use Node.js 24.3+ (audit environment: 24.14.1) and npm:

```sh
cd hearing-app
npm ci
npm test
npm run typecheck
npm run lint
cd ..
node --experimental-strip-types --test tests/*.test.mjs adaptive-ml/tests/*.test.mjs
```

HTTP tests emulate firmware acknowledgments; they do not connect to the board.
See [the technical report](docs/nittany-ai-technical-report.md#13-reproduction-instructions)
for host-platform caveats and dated results.

On the Windows bridge computer, after installing app dependencies and coordinating
with the hardware owner, use `scripts/start-hardware-app.ps1` and open
`http://localhost:8081`. This helper restarts playback; do not run it over another
active validation session. [Hardware app setup](audio_passthrough/APP_CONTROL.md)
and [PC playback details](audio_passthrough/PC_AUDIO.md) cover port/output selection.

ML is experimental and **`AUDIO_ADAPTIVE_ML` defaults OFF**. Building the current
firmware requires Arm GNU Toolchain with newlib, CMake and Ninja:

```powershell
$toolchain = (Resolve-Path cmake/arm-none-eabi.cmake).Path
cmake -S audio_passthrough -B build/audio-adaptive -G Ninja "-DCMAKE_TOOLCHAIN_FILE=$toolchain" -DCMAKE_BUILD_TYPE=Release -DAUDIO_PC_STREAM=ON -DAUDIO_NLMS=ON -DAUDIO_DUAL_DATA=ON -DAUDIO_APP_CONTROL=ON -DAUDIO_ADAPTIVE_ML=ON
cmake --build build/audio-adaptive
```

Use a separate build directory and retain a known-good image. These commands do
not flash hardware. [Embedded integration guide](adaptive-ml/docs/embedded-integration.md)
documents the experiment and remaining target checks. The root CMake project is an
earlier synthetic DSP scaffold; its useful setup instructions are preserved in
[scaffold-build.md](docs/scaffold-build.md).

## Repository guide and limitations

| Path | Purpose |
| --- | --- |
| `audio_passthrough/` | Current HAL firmware, bundled CMSIS/HAL code, DSP and validation notes |
| `adaptive-ml/` | Portable learner, embedded runtime, simulation and host integration tests |
| `hearing-app/` | Expo companion app and event/transport tests |
| `scripts/`, `tests/` | Windows bridge, local server, helpers and audio/queue regressions |
| `docs/`, `hardware/` | Technical report, wiring/BOM proposals and KiCad schematic exports |
| `releases/` | Preserved firmware, player and source checkpoints |
| `src/`, `include/`, `cmake/`, `linker/`, `examples/` | Earlier CMSIS scaffold, toolchain and bring-up example |

RMS levels do not identify semantic environments; similarly measured scenes can
blend or overwrite conflicting preferences. Exact-match precedence and noisy
features can cause target changes; audio smoothing does not smooth the reported
integer target. Preferences are RAM-only and reset on power loss. The prototype
depends on Windows playback, and intermittent I2S3 framing faults may stop capture.
End-to-end acoustic latency, real-room speech preservation, output levels and
long-duration reliability have not been established. Richer features, persistence,
stable local output and reproducible user evaluation are proposed MVP work for
January-March 2027, not current capabilities.

## Team

Darsh Tejusinghani, Aditya Turaga, Ayush Pandejee and Ethan Myles Elemento --
Penn State University Park, College of Engineering.

Upstream licenses remain with their source dependencies. A project-wide software
license has not been selected by the team.
