# Historical CMSIS-DSP scaffold build

The root CMake project is an earlier synthetic CMSIS-DSP demonstration, not the
current microphone/ML firmware. Its build instructions are retained here for
reproducibility. Build `audio_passthrough/` for the hearing-assistance prototype.
See [the current overview](../README.md).

## Build

Install CMake 3.25+, Ninja, and Arm GNU Toolchain (`arm-none-eabi-gcc`, including
newlib). Put their `bin` directories on PATH. The GCC toolchain bundled with
STM32CubeIDE also works when its `tools/bin` directory is on PATH.

```powershell
cmake --preset debug
cmake --build --preset debug
# Optimized firmware:
cmake --preset release
cmake --build --preset release
```

Outputs: `build/debug/firmware.elf`, `.hex`, `.bin`, and `.map` (or
`build/release/`). Debug builds prioritize debugging; use Release for DSP timing.
The compiler and linker both select Cortex-M4, FPv4-SP-D16, and hard-float ABI.
Unused functions and data are discarded at link time.

If you use Make instead of Ninja:

```powershell
cmake -S . -B build/make -G "MinGW Makefiles" "-DCMAKE_TOOLCHAIN_FILE=cmake/arm-none-eabi.cmake" "-DCMAKE_BUILD_TYPE=Debug"
cmake --build build/make
```

Offline configuration supports these CMake variables pointing to extracted
release directories (repository roots):

- `FETCHCONTENT_SOURCE_DIR_CMSIS_CORE`: CMSIS_5 5.9.0
- `FETCHCONTENT_SOURCE_DIR_STM32_DEVICE`: cmsis-device-f4 v2.6.10
- `FETCHCONTENT_SOURCE_DIR_CMSIS_DSP`: CMSIS-DSP v1.16.2

For example, append `"-DFETCHCONTENT_SOURCE_DIR_CMSIS_DSP=C:/deps/CMSIS-DSP"`
to the configure command. All three dependencies must be available offline.

## Firmware and DSP

`src/main.c` runs once, then sleeps. It uses the internal 16 MHz HSI reset
clock, so it requires no external crystal or board-specific pin configuration.
The FPU is enabled by ST's `SystemInit`. ADC, DMA, UART, and GPIO are not
configured; add your acquisition and output code when your wiring is known.

`src/dsp_demo.c` generates 256 synthetic samples at an assumed 8 kHz sample
rate, applies an eight-tap moving-average FIR, computes RMS, and runs a real FFT.
The sample rate describes the synthetic data; it does not configure a timer.
Inspect `g_dsp_results` in a debugger after `dsp_demo_run()`:

- `status`: 0 (`ARM_MATH_SUCCESS`).
- `input_rms`: approximately 0.7071.
- `peak_bin`: 32; `peak_frequency_hz`: 1000.
- `filtered_rms`: much smaller; the example filter has a null at 1 kHz.

The whole CMSIS-DSP library is available via `#include "arm_math.h"` and the
`CMSISDSP` CMake target, including:

| Area | Examples |
| --- | --- |
| Transforms | Real/complex FFT, DCT |
| Filtering | FIR, biquad IIR, convolution, correlation, adaptive filters |
| Math | Basic vector, complex, fast trig, matrix, quaternion |
| Analysis | Statistics, distance, interpolation, windows |
| Control/classification | PID, transforms, Bayes, SVM |

Use `float32_t`, `q31_t`, or `q15_t` as appropriate. Float16 kernels are disabled
for this target. State buffers must persist between blocks for streaming filters.

## Flash and debug

With an ST-LINK connected over SWD, open STM32CubeProgrammer, select ST-LINK,
connect, and program the `.elf` or `.hex`. For `.bin`, use address `0x08000000`.
Reset to run. You can also use OpenOCD if installed:

```powershell
openocd -f interface/stlink.cfg -f target/stm32f4x.cfg -c "program build/debug/firmware.elf verify reset exit"
```

## Upstream references

- [ST STM32F411RE product documentation](https://www.st.com/en/microcontrollers-microprocessors/stm32f411re.html)
- [CMSIS-DSP documentation](https://arm-software.github.io/CMSIS-DSP/)
- [CMSIS-DSP source and license](https://github.com/ARM-software/CMSIS-DSP/tree/v1.16.2)
- [CMSIS-Core source and license](https://github.com/ARM-software/CMSIS_5/tree/5.9.0)
- [ST device source and license](https://github.com/STMicroelectronics/cmsis-device-f4/tree/v2.6.10)

Upstream license files are retained in the fetched dependency directories.
