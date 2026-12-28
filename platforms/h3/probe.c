/* Disposable QEMU initramfs smoke test. Never accesses a disk. */
#include <stdio.h>
#include <unistd.h>
#include <sys/utsname.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/reboot.h>
#include <string.h>
int main(void)
{
    char model[200] = {0};
    struct utsname u;
    mkdir("/proc", 0555);
    mkdir("/sys", 0555);
    mount("proc", "/proc", "proc", 0, NULL);
    mount("sysfs", "/sys", "sysfs", 0, NULL);
    FILE *f = fopen("/sys/firmware/devicetree/base/model", "rb");
    if (f) { (void)fgets(model, sizeof model, f); fclose(f); }
    if (uname(&u) == 0 && getpid() == 1) {
        printf("OPPC_PROBE release=%s machine=%s model=%s cpus=%ld\n",
               u.release, u.machine, model, sysconf(_SC_NPROCESSORS_ONLN));
        if (strcmp(u.release,"6.18.66-oppc031-sunxi") == 0 &&
            strcmp(u.machine,"armv7l") == 0 && strstr(model,"Orange Pi PC"))
            puts("OPPC_H3_INIT_OK");
    }
    fflush(stdout);
    reboot(RB_POWER_OFF);
    for (;;) pause();
}
