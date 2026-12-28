/* QEMU-only PID 1. No block device access. */
#define _GNU_SOURCE
#include <errno.h>
#include <stdlib.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifndef EXPECT_RELEASE
#define EXPECT_RELEASE "6.18.66-oppc031d2-sunxi"
#endif

static int counter(unsigned long long *value)
{
    FILE *f = fopen("/proc/oppc_short_wakes", "r");
    if (!f) return errno == ENOENT ? 0 : -1;
    int ok = fscanf(f, "%llu", value);
    fclose(f);
    return ok == 1 ? 1 : -1;
}

static int stress(unsigned n)
{
    pid_t children[8];
    unsigned count = 0, failed = 0;
    for (unsigned i = 0; i < n * 2; i++) {
        pid_t pid = fork();
        if (pid < 0) return 1;
        if (!pid) {
            cpu_set_t set;
            CPU_ZERO(&set);
            CPU_SET(i % n, &set);
            if (sched_setaffinity(0, sizeof set, &set)) _exit(1);
            volatile unsigned x = i;
            for (unsigned j = 0; j < 128; j++) {
                for (unsigned k = 0; k < 12000; k++) x = x * 33u + k;
                if (i < n) {
                    const struct timespec delay = { .tv_nsec = 500000 };
                    if (nanosleep(&delay, NULL)) _exit(2);
                } else if (sched_yield()) _exit(3);
                if (sched_getcpu() != (int)(i % n)) _exit(4);
            }
            _exit(0);
        }
        children[count++] = pid;
    }
    for (unsigned i = 0; i < count; i++) {
        int status = 0;
        if (waitpid(children[i], &status, 0) != children[i] ||
            !WIFEXITED(status) || WEXITSTATUS(status)) failed++;
    }
    printf("OPPC_STRESS children=%u failed=%u rounds=128\n", count, failed);
    return failed != 0;
}

int main(void)
{
    if (getpid() != 1) return 2;
    struct utsname u;
    char model[96] = {0};
    mkdir("/sys", 0555);
    mkdir("/proc", 0555);
    if (mount("sysfs", "/sys", "sysfs", 0, NULL) ||
        mount("proc", "/proc", "proc", 0, NULL) || uname(&u)) goto done;
    FILE *f = fopen("/sys/firmware/devicetree/base/model", "rb");
    if (!f) goto done;
    size_t read = fread(model, 1, sizeof model - 1, f);
    fclose(f);
    if (!read) goto done;
    long cpus = sysconf(_SC_NPROCESSORS_ONLN);
    printf("OPPC_PROBE release=%s machine=%s model=%s cpus=%ld\n",
           u.release, u.machine, model, cpus);
    unsigned long long before = 0, after = 0;
    int active = counter(&before);
    if (!strcmp(u.release, EXPECT_RELEASE) &&
        !strcmp(u.machine, "armv7l") && !strcmp(model, "Xunlong Orange Pi PC") &&
        cpus > 0 && cpus <= 4 && active >= 0 && !stress((unsigned)cpus) &&
        counter(&after) == active && after >= before) {
        printf("OPPC_WAKES active=%d delta=%llu\n", active, after-before);
        puts("OPPC_H3_INIT_OK");
    }
done:
    fflush(stdout);
    reboot(RB_POWER_OFF);
    for (;;) pause();
}
