// Linux AArch64, static, no libc. Exercise high bits and a backward branch.
.global _start
.text
_start:
    movz x4, #1, lsl #48
    cbz x4, fail
    movz w4, #2
loop:
    sub x4, x4, #1
    cbnz x4, loop
    mov x0, #1
    adr x1, message
    mov x2, #length
    mov x8, #64
    svc #0
    sub x0, x0, #length
    mov x8, #93
    svc #0
fail:
    mov x0, #1
    mov x8, #93
    svc #0
message:
    .ascii "Hello, World! OPPC A64\n"
.equ length, . - message
