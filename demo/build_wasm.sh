#!/usr/bin/env sh
# Rebuild control.wasm from the real control logic, EMA filter and thermal plant.
# Needs Zig 0.13 or newer on PATH.
set -eu
cd "$(dirname "$0")/.."
zig cc -target wasm32-wasi -Os -D_WASI_EMULATED_SIGNAL -I include \
  demo/harness.c src/control_logic.c src/thermal_model.c src/signal_filter.c \
  -lwasi-emulated-signal -Wl,--no-entry -Wl,--strip-all \
  -Wl,--export=rtos_reset -Wl,--export=rtos_step -Wl,--export=rtos_fan_state \
  -Wl,--export=rtos_duty -Wl,--export=rtos_fault -Wl,--export=rtos_transitions \
  -Wl,--export=rtos_sequence -Wl,--export=rtos_time_ms -Wl,--export=rtos_raw_c \
  -Wl,--export=rtos_filtered_c -Wl,--export=rtos_peak_c \
  -Wl,--export-memory -o demo/control.wasm
echo "built demo/control.wasm"
