// Original 128x80 RGB landscape. No host drawing primitives.
.text
.global draw
.type draw,%function
draw:
    mov w1, #0
row:
    mov w2, #0
pixel:
    sub w6,w2,#64
    sub w7,w1,#31
    cmp w1,#48
    b.hs floor
    mov w3,#9
    add w3,w3,w1,lsl #2
    add w4,w1,#12
    mov w5,#52
    add w5,w5,w1,lsl #1
    mul w8,w6,w6
    madd w8,w7,w7,w8
    cmp w8,#361
    b.hi stars
    cmp w1,#30
    b.lo sun
    lsr w8,w1,#2
    sub w8,w1,w8,lsl #2
    cbz w8,mountain
sun:
    mov w3,#255
    mov w4,#254
    sub w4,w4,w1,lsl #2
    mov w5,#55
    add w5,w5,w1,lsl #1
    b mountain
stars:
    cmp w1,#25
    b.hs mountain
    mov w8,#157
    madd w8,w2,w8,w1
    madd w8,w1,w1,w8
    lsr w9,w8,#7
    sub w8,w8,w9,lsl #7
    cbnz w8,mountain
    mov w3,#219
    mov w4,#242
    mov w5,#255
mountain:
    mov w10,#0
    cmp w2,#64
    b.lo left
    sub w6,w10,w6
left:
    add w8,w6,#64
    lsr w9,w8,#5
    sub w9,w8,w9,lsl #5
    cmp w9,#16
    b.lo ramp
    mov w10,#32
    sub w9,w10,w9
ramp:
    add w9,w9,w8,lsr #2
    add w9,w9,#23
    cmp w1,w9
    b.lo emit
    mov w3,#30
    mov w4,#15
    mov w5,#65
    b emit
floor:
    mov w3,#12
    mov w4,#9
    mov w5,#36
    sub w7,w1,#46
    mul w8,w7,w7
    lsr w9,w8,#7
    sub w8,w8,w9,lsl #7
    cmp w8,#20
    b.lo line
    add w8,w6,w7,lsl #5
    udiv w9,w8,w7
    mul w9,w9,w7
    cmp w8,w9
    b.ne emit
line:
    mov w3,#84
    mov w4,#185
    mov w5,#255
emit:
    strb w3,[x0],#1
    strb w4,[x0],#1
    strb w5,[x0],#1
    add w2,w2,#1
    cmp w2,#128
    b.lo pixel
    add w1,w1,#1
    cmp w1,#80
    b.lo row
    ret
.size draw,.-draw
