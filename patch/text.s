; English text renderer (ARM, keystone syntax). Assembled by tools/insert.py into the space of the game's own renderer:
; block "subs" at 02017AAC..02017E40 (the glyph routines only the old renderer called), blocks "draw" and "tables" at
; 02017E88..0201824C (TextDraw itself, same arguments and return value). docs/re/vwf.md explains the design.
;
; Labels don't cross blocks: subs starts with a branch table, so its routines have fixed addresses (SUB_*).

@block subs 02017AAC 02017E40
        b       glyph                   ; +0
        b       measure                 ; +4
        b       blit                    ; +8
        b       hint                    ; +12

; glyph: r0 = text pointer, r9 = bank -> r0 = 16 big-endian rows (0: nothing to draw), r1 = advance, r2 = bytes read.
; Uses r3, r12.
glyph:
        ldrb    r2, [r0]
        mov     r12, #1
        cmp     r2, #0x81
        blo     single
        cmp     r2, #0xA0
        blo     double
        cmp     r2, #0xE0
        blo     single
double:
        ldrb    r3, [r0, #1]
        orr     r3, r3, r2, lsl #8
        mov     r12, #2
        sub     r1, r3, #0x8200         ; full-width digits (the furigoma count is written by code) use the VWF
        sub     r1, r1, #0x4F
        cmp     r1, #9
        addls   r2, r1, #0x30
        bls     single
        ldrh    r1, [r9]
        add     r0, r9, #0x2100
find:
        subs    r1, r1, #1
        blt     missing
        ldrh    r2, [r0], #2
        cmp     r2, r3
        beq     found
        add     r0, r0, #32
        b       find
missing:
        mov     r0, #0
found:
        mov     r1, #16
        mov     r2, r12
        bx      lr
single:
        ldrb    r1, [r9, r2]
        add     r0, r9, #0x100
        add     r0, r0, r2, lsl #5
        mov     r2, r12
        bx      lr

; measure: r0 = text, r9 = bank -> r0 = width in pixels up to the line break or the end.
measure:
        push    {r4, r5, r6, lr}
        mov     r4, r0
        mov     r5, #0
mnext:
        ldrb    r1, [r4]
        cmp     r1, #0
        cmpne   r1, #0x2A
        beq     mdone
        mov     r0, r4
        bl      glyph
        add     r5, r5, r1
        add     r4, r4, r2
        b       mnext
mdone:
        mov     r0, r5
        pop     {r4, r5, r6, pc}

; blit: r0 = 16 rows, r4 = x, r5 = row, r7 = colour, r10 = cells per row. Sets only ink pixels.
; The canvas is a sheet of 16x16 cells, 16 per line; the text's cell n is sheet cell n + 1, and each screen map puts
; the sheet's cells where its box is.
blit:
        push    {r4, r5, r6, r7, r8, r9, r10, r11, r12, lr}
        mov     r11, r0
        ldr     r0, textwin
        ldr     r0, [r0, #4]
        ldr     r8, [r0, #0x14]
        mul     r5, r10, r5
        add     r5, r5, #1
        lsl     r10, r10, #4
        mov     r9, #0
brow:
        ldrb    r0, [r11], #1
        ldrb    r1, [r11], #1
        orr     r6, r1, r0, lsl #8
        lsl     r6, r6, #16
        mov     r3, r4
bpix:
        cmp     r6, #0
        beq     brownext
        lsls    r6, r6, #1
        bcc     bpixnext
        cmp     r3, r10
        bhs     bpixnext
        add     r0, r5, r3, lsr #4
        lsr     r1, r0, #4
        cmp     r1, #11
        bhs     bpixnext
        and     r0, r0, #15
        lsl     r1, r1, #1
        add     r1, r1, r9, lsr #3
        lsl     r1, r1, #5
        add     r1, r1, r0, lsl #1
        lsr     r0, r3, #3
        and     r0, r0, #1
        add     r1, r1, r0
        add     r1, r8, r1, lsl #6
        and     r0, r9, #7
        add     r1, r1, r0, lsl #3
        and     r0, r3, #7
        strb    r7, [r1, r0]
bpixnext:
        add     r3, r3, #1
        b       bpix
brownext:
        add     r9, r9, #1
        cmp     r9, #16
        blt     brow
        pop     {r4, r5, r6, r7, r8, r9, r10, r11, r12, pc}

; hint: replaces the call to MoveName (0201B244: r0 = position, r1 = move info, r2 = out) on the hint screen, then
; rewrites its Japanese move in place: 7-6-fu -> "P-7f", a capture -> "Sx7f", a drop -> "P'7f" with the printed
; asterisk, promotes "+", stays "=", and on a second line which piece it is (right, left, up, back, side, straight).
; The Japanese names a drop or a capture only now and then, so the sign comes from the move info, not from the name.
; The caller's buffer has 24 bytes (20 + a padding register).
hint:
        push    {r1, r2, r4, r5, r6, r7, r8, r9, r10, lr}
        bl      0x0201B244
        ldr     r4, [sp]
        ldr     r5, [sp, #4]
        sub     sp, sp, #40
        mov     r1, #0
hcopy:
        ldrb    r0, [r5, r1]
        strb    r0, [sp, r1]
        add     r1, r1, #1
        cmp     r1, #32
        blo     hcopy
        mov     r6, sp
        bl      code
        ldr     r1, same
        cmp     r0, r1
        bne     square
        ldr     r1, [r4, #8]            ; the move before: file at +2, rank at +3
        ldrb    r7, [r1, #2]
        add     r7, r7, #0x30
        ldrb    r8, [r1, #3]
        add     r8, r8, #0x60
        ldrb    r0, [r6]
        cmp     r0, #0x81               ; the blank after it
        addeq   r6, r6, #2
        b       rankdone
square:
        sub     r7, r0, #0x8200
        sub     r7, r7, #0x1F
        bl      code
        ldr     r1, ranks
        mov     r8, #0x61
rank:
        ldrb    r2, [r1], #1
        ldrb    r3, [r1], #1
        orr     r2, r3, r2, lsl #8
        cmp     r2, r0
        beq     rankdone
        add     r8, r8, #1
        cmp     r8, #0x6A
        blo     rank
rankdone:
        ldrb    r0, [r4]                ; from file: 0 for a drop
        ldrb    r1, [r4, #7]            ; the piece it takes: 0 for none
        mov     r4, #0x2D
        cmp     r1, #0
        movne   r4, #0x78
        cmp     r0, #0
        moveq   r4, #0xA7
piece:
        bl      code
        ldr     r1, piecetab            ; 4 bytes each: u16 code, one or two letters
pnext:
        ldrh    r2, [r1], #4
        cmp     r2, #0
        beq     pdone
        cmp     r2, r0
        bne     pnext
        ldrb    r2, [r1, #-2]
        strb    r2, [r5], #1
        ldrb    r2, [r1, #-1]
        cmp     r2, #0
        strbne  r2, [r5], #1
        ldrb    r2, [r1, #-2]           ; a lone "+" is the narikyo/narikei/narigin prefix: read the piece after it
        ldrb    r3, [r1, #-1]
        cmp     r2, #0x2B
        cmpeq   r3, #0
        beq     piece
pdone:
        mov     r9, r6                  ; the words after the piece
        mov     r10, #0                 ; first pass: promotion
mark:
        ldrb    r0, [r6]
        cmp     r0, #0
        beq     marked
        bl      code
        ldr     r1, nari
        cmp     r0, r1
        moveq   r10, #0x2B
        ldr     r1, fu
        cmp     r0, r1
        bne     mark
        mov     r10, #0x3D              ; fu-nari: skip the nari
        add     r6, r6, #2
        b       mark
marked:
        strb    r4, [r5], #1
        strb    r7, [r5], #1
        strb    r8, [r5], #1
        cmp     r10, #0
        strbne  r10, [r5], #1
        mov     r6, r9                  ; second pass: words
        mov     r8, #0x2A
word:
        ldrb    r0, [r6]
        cmp     r0, #0
        beq     hdone
        bl      code
        ldr     r1, wordtab             ; 12 bytes each: u16 code, the word and its NUL
wnext:
        ldrh    r2, [r1], #12
        cmp     r2, #0
        beq     word
        cmp     r2, r0
        bne     wnext
        sub     r1, r1, #10
        strb    r8, [r5], #1
        mov     r8, #0x20
wcopy:
        ldrb    r2, [r1], #1
        cmp     r2, #0
        beq     word
        strb    r2, [r5], #1
        b       wcopy
hdone:
        mov     r0, #0
        strb    r0, [r5]
        add     sp, sp, #40
        pop     {r1, r2, r4, r5, r6, r7, r8, r9, r10, pc}

code:                                   ; r0 = next double-byte character at r6 (0 at the end)
        ldrb    r0, [r6]
        cmp     r0, #0
        bxeq    lr
        ldrb    r1, [r6, #1]
        orr     r0, r1, r0, lsl #8
        add     r6, r6, #2
        bx      lr

textwin:
        .word   0x02230D58
ranks:
        .word   0x02150FF0              ; the game's kanji 1-9
same:
        .word   0x93AF
nari:
        .word   0x90AC
fu:
        .word   0x9573
piecetab:
        .word   PIECES
wordtab:
        .word   WORDS
@end

@block tables 020181C0 0201824C
; PIECES and WORDS for hint, built in tools/insert.py
@end

@block draw 02017E88 020181C0
; TextDraw(r0 = first row, r1 = text, r2 = cells per row, r3 = 1: one more cell per row for hanging punctuation,
; [sp] = ms per letter pair (0 = at once), [sp+4] = colour, [sp+8] = screen to refresh) -> r0 = row after the text
        push    {r0, r1, r2, r3}
        push    {r4, r5, r6, r7, r8, r9, r10, r11, lr}
        sub     sp, sp, #20             ; [0] outgoing argument, [4] box px, [8] line start x, [12] advance, [16] byte
        ldr     r0, fontptr             ; arguments: 56 row, 60 text, 64 cells, 68 hang, 72 delay, 76 colour, 80 screen
        ldr     r9, [r0]
        ldr     r6, [sp, #60]
        cmp     r6, #0x0C000000         ; a string in the bank
        subhs   r6, r6, #0x0C000000
        addhs   r6, r6, r9
        ldrb    r0, [r6]
        cmp     r0, #3                  ; 03 + 24-bit offset: the shogi problems' fixed slots point into the bank
        bne     started
        ldrb    r0, [r6, #1]
        ldrb    r1, [r6, #2]
        orr     r0, r0, r1, lsl #8
        ldrb    r1, [r6, #3]
        orr     r0, r0, r1, lsl #16
        add     r6, r9, r0
started:
        ldr     r5, [sp, #56]
        ldr     r7, [sp, #76]
        ldr     r8, [sp, #72]
        ldr     r10, [sp, #64]
        cmp     r10, #5                 ; the sketchbook's vertical columns of 5 are rows of 8 now
        moveq   r10, #8
        lsl     r1, r10, #4
        str     r1, [sp, #4]
        mov     r11, #0
        cmp     r5, #0
        beq     clear
        ldr     r1, [sp, #68]
        cmp     r1, #0
        beq     ready
        mov     r0, r6                  ; a message that would run off the page starts a new one
        mov     r2, r5
        mov     r3, #0x2A
count:
        ldrb    r1, [r0], #1
        cmp     r1, #0
        beq     counted
        cmp     r1, #0x2A
        addeq   r2, r2, #1
        mov     r3, r1
        b       count
counted:
        cmp     r3, #0x2A
        addne   r2, r2, #1
        cmp     r2, #11
        bls     ready
clear:
        mov     r5, #0
        mov     r0, #0x16
        str     r0, [sp]
        ldr     r0, textwin
        mov     r1, #0
        mov     r2, #0
        mov     r3, #0x20
        bl      0x0201220C
ready:
        ldr     r1, [sp, #68]
        cmp     r1, #0
        addne   r10, r10, #1
line:
        mov     r4, #0
        ldr     r0, [sp, #68]
        cmp     r0, #0
        bne     linestart
        mov     r0, r6                  ; no hanging cell = the sketchbook: centre the line
        bl      SUB_MEASURE
        ldr     r1, [sp, #4]
        subs    r0, r1, r0
        asrgt   r4, r0, #1
linestart:
        str     r4, [sp, #8]
loop:
        ldrb    r0, [r6]
        cmp     r0, #0
        beq     finish
        cmp     r0, #0x2A
        bne     letter
        add     r6, r6, #1
        ldr     r1, [sp, #8]
        cmp     r4, r1
        addne   r5, r5, #1
        b       line
letter:
        str     r0, [sp, #16]
        tst     r11, #1
        bne     timed
        bl      0x020106FC              ; start of this pair's time
timed:
        ldr     r0, [sp, #16]
        cmp     r0, #0xA1               ; speaker tag: blue, and at once in story mode
        bne     notag
        mov     r7, #3
        ldr     r1, storymode
        ldr     r1, [r1]
        cmp     r1, #0
        movne   r8, #0
notag:
        cmp     r0, #0xA3
        cmpne   r0, #0xA5
        moveq   r7, #0x2A
        mov     r0, r6
        bl      SUB_GLYPH
        str     r1, [sp, #12]
        add     r6, r6, r2
        cmp     r0, #0
        beq     drawn
        bl      SUB_BLIT
drawn:
        ldr     r1, [sp, #12]
        add     r4, r4, r1
        add     r11, r11, #1
        cmp     r8, #0
        beq     nodelay
        tst     r11, #1
        bne     nodelay
        mov     r0, r8
        mov     r1, #1
        bl      0x0201079C              ; wait; 1 = the player tapped: show the rest at once
        cmp     r0, #0
        movne   r8, #0
        ldr     r0, [sp, #80]
        bl      0x0201824C
nodelay:
        ldr     r0, [sp, #16]
        cmp     r0, #0xA2
        ldreq   r8, [sp, #72]
        cmpne   r0, #0xA4
        cmpne   r0, #0xA6
        ldreq   r7, [sp, #76]
        b       loop
finish:
        ldr     r0, [sp, #80]
        bl      0x0201824C
        ldr     r1, [sp, #8]
        cmp     r4, r1
        addne   r5, r5, #1
        mov     r0, r5
        add     sp, sp, #20
        pop     {r4, r5, r6, r7, r8, r9, r10, r11, lr}
        add     sp, sp, #16
        bx      lr
fontptr:
        .word   0x02230D2C
textwin:
        .word   0x02230D58
storymode:
        .word   0x022310CC
@end

; The move list (kifutext tiles). The game writes each move's name in Japanese (the opening book compares it) and drew it
; two tiles a character. ROW draws move r0 (0 = the first) at tile r1, r2 of screen r3 in the eight columns that took:
; "P-7f", "Sx3c+", "B*5e", "+R-2c"; where the Japanese says which piece it is (right, left ..), the square it came from:
; "G6i-5h". The sign (moves, takes, drops) comes from the move's record. Entries of the glyph table row: 0-9, a-i = 10-18, then - x + = * and P L N S G B R K = 24-31.
@block moverow 020244A0 02024610
        mov     r0, r10                 ; here from the ten-row list, r9 = column, r8 = row
        add     r1, r9, #5
        mov     r2, r8
        ldr     r3, listscreen
        bl      SUB_ROW
        b       0x02024610
row:                                    ; SUB_ROW = +24
        push    {r4, r5, r6, r7, r8, r9, r10, r11, lr}
        mov     r5, r1
        mov     r6, r2
        mov     r7, r3
        ldr     r8, movenames           ; 20 bytes each
        add     r1, r0, r0, lsl #2
        add     r8, r8, r1, lsl #2
        ldr     r9, moves               ; 32 bytes each: from file (0: a drop), from rank, to file, to rank, .., +7 taken
        add     r9, r9, r0, lsl #5
        ldrb    r0, [r9, #7]
        mov     r10, #19
        cmp     r0, #0
        movne   r10, #20
        ldrb    r0, [r9]
        cmp     r0, #0
        moveq   r10, #23
        bl      SUB_NEXT
        ldr     r1, rsame
        cmp     r0, r1
        bne     away
        ldrb    r0, [r8]
        cmp     r0, #0x81               ; the blank after it
        addeq   r8, r8, #2
        b       man
away:
        bl      SUB_NEXT
man:
        bl      SUB_NEXT
        cmp     r0, #0
        beq     rowdone
        ldr     r1, letters
lfind:
        ldrh    r2, [r1], #4
        cmp     r2, #0
        beq     rest
        cmp     r2, r0
        bne     lfind
        mov     r4, r1
        ldrb    r0, [r4, #-2]
        bl      SUB_PUT
        ldrb    r0, [r4, #-1]
        cmp     r0, #0xFF
        blne    SUB_PUT
        ldrb    r0, [r4, #-2]           ; a lone "+" is the narikyo/narikei/narigin prefix: the piece follows
        ldrb    r1, [r4, #-1]
        cmp     r0, #21
        cmpeq   r1, #0xFF
        beq     man
rest:
        mov     r11, #0
        mov     r4, #0
rmark:
        bl      SUB_NEXT
        cmp     r0, #0
        beq     rmarked
        ldr     r1, rnari
        cmp     r0, r1
        moveq   r11, #21
        beq     rmark
        ldr     r1, rfu
        cmp     r0, r1
        movne   r4, #1
        moveq   r11, #22
        addeq   r8, r8, #2
        b       rmark
rmarked:
        ldrb    r0, [r9]
        cmp     r4, #0
        cmpne   r0, #0                  ; a drop's extra word is the drop itself
        beq     dest
        bl      SUB_PUT
        ldrb    r0, [r9, #1]
        add     r0, r0, #9
        bl      SUB_PUT
dest:
        mov     r0, r10
        bl      SUB_PUT
        ldrb    r0, [r9, #2]
        bl      SUB_PUT
        ldrb    r0, [r9, #3]
        add     r0, r0, #9
        bl      SUB_PUT
        movs    r0, r11
        blne    SUB_PUT
rowdone:
        pop     {r4, r5, r6, r7, r8, r9, r10, r11, pc}
listscreen:
        .word   0x022310AC
movenames:
        .word   0x0223DE94
moves:
        .word   0x022440D4
letters:
        .word   LETTERS
rsame:
        .word   0x93AF
rnari:
        .word   0x90AC
rfu:
        .word   0x9573
@end

@block movelast 02024148 02024204
        mov     r0, r8                  ; here from the last two moves, r5 = column, r4 = row, r6 = screen
        add     r1, r5, #5
        mov     r2, r4
        mov     r3, r6
        bl      SUB_ROW
        b       0x02024204
put:                                    ; SUB_PUT = +24: glyph r0 at tile r5, r6 of screen r7, then one column on
        push    {r4, lr}
        sub     sp, sp, #16
        mov     r1, r0
        mov     r2, #2
        str     r2, [sp]
        str     r7, [sp, #4]
        str     r5, [sp, #8]
        str     r6, [sp, #12]
        add     r5, r5, #1
        mov     r2, #4                  ; the glyph table row of kifutext
        mov     r3, #1
        ldr     r0, kifutext
        bl      0x020120C4
        add     sp, sp, #16
        pop     {r4, pc}
kifutext:
        .word   0x02230D60
lettertab:                              ; LETTERS = +88: u16 character, one or two glyphs (FF: none)
        .word   0xFF1895E0              ; fu P
        .word   0xFF198D81              ; kyo L
        .word   0xFF1A8C6A              ; kei N
        .word   0xFF1B8BE2              ; gin S
        .word   0xFF1C8BE0              ; kin G
        .word   0xFF1D8A70              ; kaku B
        .word   0xFF1E94F2              ; hi R
        .word   0x181582C6              ; to +P
        .word   0x1D15946E              ; uma +B
        .word   0x1E1597B4              ; ryu +R
        .word   0xFF1F8BCA              ; gyoku K
        .word   0xFF1590AC              ; nari +
        .word   0
next:                                   ; SUB_NEXT = +140: r0 = next double-byte character at r8 (0 at the end)
        ldrb    r0, [r8]
        cmp     r0, #0
        bxeq    lr
        ldrb    r1, [r8, #1]
        orr     r0, r1, r0, lsl #8
        add     r8, r8, #2
        bx      lr
@end
