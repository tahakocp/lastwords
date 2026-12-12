#include <stdint.h>

#include "FreeRTOS.h"
#include "lastwords.h"
#include "task.h"

static void sh_call(uint32_t op, const void *arg)
{
    register uint32_t r0 __asm("r0") = op;
    register const void *r1 __asm("r1") = arg;
    __asm volatile("bkpt 0xab" : "+r"(r0) : "r"(r1) : "memory");
}

static void say(const char *s)
{
    sh_call(0x04, s);
}

static void say_line(const char *line, void *ctx)
{
    (void)ctx;
    say(line);
}

static void sh_exit(int ok)
{
    sh_call(0x18, (const void *)(uintptr_t)(ok ? 0x20026u : 0x20024u));
    for (;;) {
    }
}

__attribute__((noinline)) static void fault_in_task(void)
{
    *(volatile uint32_t *)0x30000000u = 1;
}

static void crashing_task(void *arg)
{
    (void)arg;
    uint32_t control;
    __asm volatile("mrs %0, control" : "=r"(control));
    if ((control & 2u) == 0) {
        say("task did not switch to PSP\n");
        sh_exit(0);
    }
    lw_log(LW_INFO, "faulting from FreeRTOS task on PSP");
    say("task is running on PSP\n");
    fault_in_task();
    sh_exit(0);
}

int main(void)
{
    enum lw_start start = lw_init(0);
    struct lw_stats stats;
    lw_get_stats(&stats);

    if (stats.boot == 0) {
        say("boot 0: starting FreeRTOS task\n");
        if (xTaskCreate(crashing_task, "crash", 256, 0, 2, 0) != pdPASS) {
            say("task creation failed\n");
            sh_exit(0);
        }
        vTaskStartScheduler();
        say("scheduler returned\n");
        sh_exit(0);
    }

    say(start == LW_START_CRASHED ? "boot 1: recovered task fault\n" : "boot 1: no crash recovered\n");
    lw_print(say_line, 0);
    sh_exit(start == LW_START_CRASHED);
    return 0;
}
