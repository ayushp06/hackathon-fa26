/* December 2026 supplementary host observation, not firmware or physical data.
 * Reuse the original test's deterministic generator and actual DSP/adapter loop. */
#define main original_two_context_test_main
#include "../../adaptive-ml/tests/test_two_environments.c"
#undef main
#include <string.h>

static void row(const char *phase, int expected, unsigned visit)
{
    printf("%.3f,%s,%u,%d,%d,%u,%u,%.9f,%.9f,%.9f,%u,%u,%u,%u,%u,%u\n",
           block * 0.004, phase, visit, expected, g_control_stats.value[1],
           g_noise_stats.primary_rms, g_noise_stats.reference_rms,
           g_adaptive_stats.context[0], g_adaptive_stats.context[1],
           g_adaptive_stats.context[2], g_adaptive_stats.predictions,
           g_adaptive_stats.corrections, g_adaptive_stats.examples,
           g_adaptive_stats.enabled, g_control_stats.sequence, g_control_stats.status);
}
static void observe_blocks(unsigned count, float amplitude, const char *phase,
                           int expected, unsigned visit, int check)
{
    for (unsigned i = 0; i < count; ++i) {
        (void)run(1, amplitude);
        if (check) {
            assert(abs(g_control_stats.value[1] - expected) <= 10);
            assert(g_adaptive_stats.corrections == 2 && g_adaptive_stats.examples == 2);
            assert(g_adaptive_stats.enabled && g_control_stats.sequence == 4);
        }
        if (block % 25U == 0) row(phase, expected, visit);
    }
}
static void sensitivity(void)
{
    const pl_config config = {{0, .5f}, {1, .5f}, .15f};
    const float baseline[2] = {.5f, .5f};
    const float a[3] = {.70f, .75f, .5f}, b[3] = {.30f, .35f, .5f};
    const float high[2] = {.8f, .5f}, low[2] = {.3f, .5f};
    const unsigned char mask[2] = {1, 0};
    const char *names[] = {"baseline", "one_correction", "two_corrections", "conflicting_same_A"};
    pl_model model;
    assert(pl_init(&model, &config, baseline));
    puts("stage,primary_feature,reference_feature,predicted_percent,familiarity,examples");
    for (unsigned stage = 0; stage < 4; ++stage) {
        if (stage == 1) assert(pl_correct_masked(&model, a, high, mask));
        if (stage == 2) assert(pl_correct_masked(&model, b, low, mask));
        if (stage == 3) assert(pl_correct_masked(&model, a, low, mask));
        for (unsigned i = 0; i <= 140; ++i) {
            float x[3] = {i / 140.0f, fminf(1, i / 140.0f + .05f), .5f};
            pl_prediction p;
            assert(pl_predict(&model, x, &p));
            assert(p.value[0] >= 0 && p.value[0] <= 1 && p.value[1] == .5f);
            printf("%s,%.9f,%.9f,%.9f,%.9f,%zu\n", names[stage], x[0], x[1],
                   p.value[0] * 100, p.familiarity, model.count);
        }
    }
    assert(model.count == 2); /* conflicting identical A replaces, never adds */
}
int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "sensitivity") == 0) {
        sensitivity();
        return 0;
    }
    Noise_Init(); Controls_Init(); Adaptive_Init();
    puts("simulated_seconds,phase,visit,reference_percent,applied_percent,primary_rms,reference_rms,feature0,feature1,feature2,predictions,corrections,examples,enabled,command_sequence,command_status");
    command(16, 0, 1); command(15, 1, 2);
    observe_blocks(600, .15f, "baseline_A", 50, 0, 0);
    assert(g_control_stats.value[1] == 50);
    command(14, 80, 3); row("teach_A", 80, 0);
    observe_blocks(400, .15f, "hold_A", 80, 0, 0);
    assert(g_control_stats.value[1] == 80);
    observe_blocks(600, .0015f, "unfamiliar_B", 50, 0, 0);
    assert(g_control_stats.value[1] == 50);
    command(14, 30, 4); row("teach_B", 30, 0);
    observe_blocks(400, .0015f, "hold_B", 30, 0, 0);
    assert(g_control_stats.value[1] == 30);
    for (unsigned visit = 1; visit <= 10; ++visit) {
        observe_blocks(600, .15f, "recall_A_settle", 80, visit, 0);
        observe_blocks(200, .15f, "recall_A_tail", 80, visit, 1);
        observe_blocks(600, .0015f, "recall_B_settle", 30, visit, 0);
        observe_blocks(200, .0015f, "recall_B_tail", 30, visit, 1);
    }
    assert(block == 18000 && g_noise_stats.resets == 0 && g_control_stats.clips == 0);
    return 0;
}
