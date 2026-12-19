.section .rodata
msg: .ascii "OPPC Tiny86: hello from i386!\n"
.set len, .-msg
.text
.globl _start
_start:
    mov $4, %eax
    mov $1, %ebx
    mov $msg, %ecx
    mov $len, %edx
    int $0x80
    xor %ebx, %ebx
    mov $1, %eax
    int $0x80
