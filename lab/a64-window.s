// AArch64 Linux PIE, also runnable with the real dynamic linker on AArch64.
// The child renders pixels in shared memory. The parent waits, then writes RGB.
.global _start
.section .tdata,"awT",@progbits
.balign 8
counter:
    .quad 17
.text
_start:
    mrs x21, tpidr_el0
    ldr x22, [x21, #16]
    cmp x22, #17
    b.ne error
    mov x8, #222
    mov x0, #0
    mov x1, #65536
    mov x2, #3
    mov x3, #34
    mov x4, #0
    mov x5, #0
    svc #0
    mov x19, x0
    add x20, x19, #8, lsl #12
    add x1, x19, #16, lsl #12
    add x3, x19, #9, lsl #12
    mov x22, #42
    str x22, [x3, #16]
    movz x0, #0xf00
    movk x0, #13, lsl #16
    mov x8, #220
    svc #0
    cmp x0, #0
    b.lt error
    cbz x0, worker
wait:
    ldr w1, [x20]
    cbnz w1, display
    mov x0, x20
    mov x1, #128
    mov x2, #0
    mov x3, #0
    mov x8, #98
    svc #0
    b wait
display:
    dmb ish
    ldr x22, [x21, #16]
    cmp x22, #17
    b.ne error
    ldr x22, [x20, #8]
    cmp x22, #43
    b.ne error
    mov x0, #1
    mov x1, x19
    mov x2, #30720
    mov x8, #64
    svc #0
    mov x0, #0
    mov x8, #94
    svc #0
worker:
    mrs x21, tpidr_el0
    ldr x22, [x21, #16]
    add x22, x22, #1
    str x22, [x21, #16]
    str x22, [x20, #8]
    mov x0, x19
    bl draw
    dmb ish
    mov w0, #1
    str w0, [x20]
    mov x0, x20
    mov x1, #129
    mov x2, #1
    mov x8, #98
    svc #0
    mov x0, #0
    mov x8, #93
    svc #0
error:
    mov x0, #1
    mov x8, #94
    svc #0
