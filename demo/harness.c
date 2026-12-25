#include <stddef.h>
#include <stdint.h>
#include <math.h>
#include "app_config.h"
#include "control_logic.h"
#include "thermal_model.h"
#include "signal_filter.h"

static AppConfig_t g_cfg;
static ThermalPlant_t g_plant;
static EmaFilter_t g_ema;
static ControlPolicy_t g_policy;
static FanState_t g_state;
static SensorFault_t g_last_fault;
static uint32_t g_noise_state;
static uint32_t g_sequence;
static uint32_t g_tick_ms;
static float g_last_raw;
static float g_raw;
static float g_filtered;
static int g_transitions;
static float g_peak;
static uint32_t g_stuck_at;
static int g_inited = 0;

static float next_noise(uint32_t* state) {
    uint32_t x = *state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    if (x == 0) x = 0x9E3779B9u;
    *state = x;
    return (float)(x & 0xFFFFFFu) / 8388607.5f - 1.0f;
}

void rtos_reset(uint32_t stuck_at) {
    g_cfg.sensor_period_ms = 200;
    g_cfg.display_period_ms = 200;
    g_cfg.watchdog_ms = 1000;
    g_cfg.run_duration_ms = 16000;
    g_cfg.seed = 2026;
    g_cfg.thresholds.low_c = 30.0f;
    g_cfg.thresholds.high_c = 50.0f;
    g_cfg.thresholds.critical_c = 75.0f;
    g_cfg.thresholds.hysteresis_c = 2.0f;
    g_cfg.ema_alpha = 0.35f;
    g_cfg.noise_amplitude_c = 0.35f;
    g_cfg.ambient_c = 25.0f;
    g_cfg.heater_power_w = 25.0f;
    g_cfg.heat_capacity_j_per_k = 5.0f;
    g_cfg.conductance_w_per_k = 0.35f;
    g_cfg.fan_gain_w_per_k = 2.2f;
    g_cfg.burst_start_ms = 6000;
    g_cfg.burst_end_ms = 9500;
    g_cfg.burst_multiplier = 6.0f;
    g_cfg.stuck_at_sample = stuck_at;
    g_stuck_at = stuck_at;
    thermal_plant_init(&g_plant, &g_cfg);
    ema_init(&g_ema, g_cfg.ema_alpha);
    control_policy_init(&g_policy, &g_cfg.thresholds);
    g_state = FAN_OFF;
    g_last_fault = SENSOR_OK;
    g_noise_state = g_cfg.seed ? g_cfg.seed : 1u;
    g_sequence = 0;
    g_tick_ms = 0;
    g_last_raw = g_plant.temp_c;
    g_raw = g_plant.temp_c;
    g_filtered = g_plant.temp_c;
    g_transitions = 0;
    g_peak = g_plant.temp_c;
    g_inited = 1;
}

void rtos_step(int samples) {
    if (!g_inited) rtos_reset(0);
    const double dt_s = (double)g_cfg.sensor_period_ms / 1000.0;
    for (int i = 0; i < samples; i++) {
        g_tick_ms += g_cfg.sensor_period_ms;
        const double t_s = (double)g_tick_ms / 1000.0;
        const uint8_t duty = fan_duty_pct(g_state);
        const float load = thermal_plant_load(&g_plant, t_s);
        float plant_c = thermal_plant_step(&g_plant, duty, load, dt_s);
        float raw = plant_c + g_cfg.noise_amplitude_c * next_noise(&g_noise_state);
        g_sequence++;
        if (g_stuck_at > 0 && g_sequence >= g_stuck_at) raw = g_last_raw;
        g_last_raw = raw;
        g_raw = raw;
        g_filtered = ema_update(&g_ema, raw);
        const SensorFault_t fault = control_policy_check(&g_policy, raw);
        if (fault != SENSOR_OK) {
            if (g_last_fault != fault) g_last_fault = fault;
            continue;
        }
        g_last_fault = SENSOR_OK;
        FanState_t next = fan_next_state(g_state, g_filtered, &g_cfg.thresholds);
        if (next != g_state) {
            g_state = next;
            g_transitions++;
        }
        if (g_filtered > g_peak) g_peak = g_filtered;
    }
}

int rtos_fan_state(void) { return (int)g_state; }
int rtos_duty(void) { return (int)fan_duty_pct(g_state); }
int rtos_fault(void) { return (int)g_last_fault; }
int rtos_transitions(void) { return g_transitions; }
int rtos_sequence(void) { return (int)g_sequence; }
int rtos_time_ms(void) { return (int)g_tick_ms; }
float rtos_raw_c(void) { return g_raw; }
float rtos_filtered_c(void) { return g_filtered; }
float rtos_peak_c(void) { return g_peak; }
