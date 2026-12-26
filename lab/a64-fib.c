// Freestanding AArch64 Linux program. No libc or emulator-specific instructions.
static volatile unsigned count = 13;
static char text[128];

__attribute__((noinline))
static unsigned fib(unsigned n) {
    if (n < 2) return n;
    return fib(n-1) + fib(n-2);
}

__attribute__((noinline))
static char *decimal(char *p, unsigned n) {
    if (n >= 10) p = decimal(p, n / 10);
    *p++ = '0' + n % 10;
    return p;
}

void _start(void) {
    char *p = text;
    if (text[0] != 0 || count > 14) __builtin_trap();
    for (unsigned i = 0; i < count; ++i) {
        p = decimal(p, fib(i));
        *p++ = ' ';
    }
    *p++ = '\n';
    register long fd asm("x0") = 1;
    register char *buf asm("x1") = text;
    register long len asm("x2") = p - text;
    register long nr asm("x8") = 64;
    asm volatile("svc #0" : "+r"(fd) : "r"(buf), "r"(len), "r"(nr) : "memory");
    fd = 0;
    nr = 93;
    asm volatile("svc #0" :: "r"(fd), "r"(nr));
    __builtin_unreachable();
}
