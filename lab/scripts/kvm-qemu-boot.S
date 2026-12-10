.code16
.global _start
_start:
    cli
    xor %ax, %ax
    mov %ax, %ds
    mov %ax, %ss
    mov $0x7c00, %sp
    sti
    mov $0x3fb, %dx
    mov $0x80, %al
    out %al, %dx
    mov $0x3f8, %dx
    mov $3, %al
    out %al, %dx
    inc %dx
    xor %al, %al
    out %al, %dx
    mov $0x3fb, %dx
    mov $3, %al
    out %al, %dx
repeat:
    mov $message, %si
next:
    lodsb
    test %al, %al
    jz wait_tick
    mov $0x3f8, %dx
    out %al, %dx
    jmp next
wait_tick:
    hlt
    jmp repeat
message:
    .asciz "TVI_KVM_QEMU_READY\r\n"
    .org 510
    .word 0xaa55
