/* Lab initramfs only. No block devices or network shares are mounted. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <unistd.h>

static int has_fs(const char *name)
{
    FILE *f = fopen("/proc/filesystems", "r");
    if (!f) return -1;
    char kind[80];
    int found = 0;
    while (fscanf(f, "%79s", kind) == 1) {
        if (!strcmp(kind, name)) { found = 1; break; }
    }
    fclose(f);
    return found;
}

static int read_memory(const char *stage)
{
    FILE *f = fopen("/proc/meminfo", "r");
    if (!f) return 1;
    unsigned long total = 0, available = 0, slab = 0;
    char line[160];
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "MemTotal: %lu", &total) == 1) continue;
        if (sscanf(line, "MemAvailable: %lu", &available) == 1) continue;
        (void)sscanf(line, "Slab: %lu", &slab);
    }
    fclose(f);
    printf("OPPC_MEMORY stage=%s total_kib=%lu available_kib=%lu slab_kib=%lu nfs=%d nfs4=%d\n",
           stage, total, available, slab, has_fs("nfs"), has_fs("nfs4"));
    return !(total && available && slab);
}

static int check(void)
{
    struct utsname u;
    mkdir("/proc", 0555);
    if (mount("proc", "/proc", "proc", 0, NULL) || uname(&u)) return 1;
    int sd = !strcmp(u.release, "6.18.66-oppc-meridian-sd");
    if (!sd && strcmp(u.release, "6.18.66-oppc032d1-sunxi")) return 1;
    printf("OPPC_MEMORY_KERNEL %s\n", u.release);
    if (read_memory("boot") || has_fs("nfs") != !sd || has_fs("nfs4") != !sd) return 1;
    if (!sd) return 0;
    FILE *list = fopen("/load.list", "r");
    if (!list) return 1;
    char path[512];
    int loaded = 0;
    while (fscanf(list, "%511s", path) == 1) {
        int fd = open(path, O_RDONLY);
        if (fd < 0 || syscall(SYS_finit_module, fd, "", 0)) {
            perror(path);
            return 1;
        }
        close(fd);
        loaded++;
    }
    fclose(list);
    printf("OPPC_MODULES loaded=%d\n", loaded);
    return !loaded || read_memory("loaded") || has_fs("nfs") != 1 || has_fs("nfs4") != 1;
}

int main(void)
{
    if (getpid() != 1) return 2;
    setbuf(stdout, NULL);
    puts(check() ? "OPPC_MEMORY_FAIL" : "OPPC_MEMORY_OK");
    reboot(RB_POWER_OFF);
    for (;;) pause();
}
