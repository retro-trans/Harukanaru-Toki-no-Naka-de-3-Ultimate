"""Names typed with English letters: letter codes (name_codes.py), the letter page of the name screen, and "given name, family name" where the game joins the two.
Name screen object: +0x477EE family name (3 cells), +0x477F4 given name (4 cells), +0x477FC cell of the cursor. The names in use: family 812EB016, given 812EB01E."""
import os, string, struct
import name_codes

FAM, GIV = 0x812EB016, 0x812EB01E


def codes(p):
    """names: r0, r1 = first and second byte (below 0x40) -> fp = its letters, ending in 0; r3 is lost."""
    p.letters = p.far(name_codes.table(), "names: letter groups")
    p.names = p.far("""
        cmp r0, #0xe0; ite hs; subhs.w r3, r0, #%d; sublo.w r3, r0, #0x87; cmp r3, #%d; it hs; movhs r3, #0; lsls r3, r3, #8; add.w r3, r3, r1, lsl #2
        @fp,0x%x
        add fp, r3; bx lr
    """ % (0xE0 - 25, len(name_codes.LEADS), p.letters), "names: letters of a code")


def grid():
    """90 cells, two blocks of 5 columns: capitals on the left, small letters on the right, hyphen and apostrophe below."""
    g = [0] * 90
    for i, c in enumerate(string.ascii_uppercase): g[i] = ord(c)
    for i, c in enumerate(string.ascii_lowercase): g[50 + i] = ord(c)
    g[35], g[36] = ord("-"), ord("'")
    return struct.pack("<90H", *(0x8820 + c if c else 0 for c in g))


def screen(p, hstr, V):
    # r0 = cells, r1 = how many, r2 = target -> the letters; r0 = length, or -1 when a cell holds something else
    dec = p.far("""
        push.w {r4,r5,r6,r7,fp,lr}; mov r4, r0; mov r5, r1; mov r6, r2; mov r7, r2
    loop: cmp r5, #0; beq end; ldrh r2, [r4]; cmp r2, #0; beq end; movw r3, #0x8840; subs r3, r2, r3; cmp r3, #0x5f; bhs group; adds r3, #0x20; strb r3, [r6]; adds r6, #1; b nx
    group: uxtb r1, r2; cmp r1, #0x40; bhs bad; lsrs r0, r2, #8; bl #0x%x
    c: ldrb.w r3, [fp]; cmp r3, #0; beq nx; strb r3, [r6]; adds r6, #1; add.w fp, fp, #1; b c
    nx: adds r4, #2; subs r5, #1; b loop
    end: movs r0, #0; strb r0, [r6]; subs r0, r6, r7; pop.w {r4,r5,r6,r7,fp,pc}
    bad: mov.w r0, #-1; pop.w {r4,r5,r6,r7,fp,pc}
    """ % p.names, "names: letters of a field")
    # r0 = letters, r1 = cells, r2 = how many -> r0 = 1 and the cells (the rest is 0), or 0 when they do not fit. Tries three letters a cell, then two, then one
    pack = p.far("""
    self: push.w {r4,r5,r6,r7,r8,lr}; mov r4, r0; mov r5, r1; mov r6, r2; ldrb r3, [r4]; cmp r3, #0; bne more
    zero: cmp r6, #0; beq ok; strh r3, [r5]; adds r5, #2; subs r6, #1; b zero
    ok: movs r0, #1; pop.w {r4,r5,r6,r7,r8,pc}
    more: cmp r6, #0; beq fail; movs r7, #3
    try: movs r0, #0; movs r3, #0
    word: ldrb r1, [r4, r3]; cmp r1, #0; beq nextn; lsls r2, r3, #3; lsls r1, r2; orrs r0, r1; adds r3, #1; cmp r3, r7; bne word
        cmp r7, #1; beq single; movs r2, #0; movw r3, #%d
        @r1,0x%x
    look: ldr.w ip, [r1, r2, lsl #2]; cmp ip, r0; beq hit; adds r2, #1; cmp r2, r3; bne look; b nextn
    hit: lsrs r1, r2, #6; and r2, r2, #63; cmp r1, #25; ite hs; addhs r1, #%d; addlo r1, #0x87; orr.w r8, r2, r1, lsl #8; b rec
    single: movw r1, #0x8820; add.w r8, r0, r1
    rec: adds r0, r4, r7; adds r1, r5, #2; subs r2, r6, #1; bl self; cmp r0, #0; beq nextn; strh.w r8, [r5]; b ok
    nextn: subs r7, #1; bne try
    fail: movs r0, #0; pop.w {r4,r5,r6,r7,r8,pc}
    """ % (len(name_codes.LEADS) * 64, p.letters, 0xE0 - 25), "names: letters to cells")
    # r0 = screen -> r0 = cells of the field with the cursor, r1 = how many, r2 = number of the first
    field = p.far("""
        add.w r0, r0, #0x47000; ldr.w r1, [r0, #0x7fc]; cmp r1, #3; bge giv; addw r0, r0, #0x7ee; movs r1, #3; movs r2, #0; bx lr
    giv: addw r0, r0, #0x7f4; movs r1, #4; movs r2, #3; bx lr
    """, "names: field of the cursor")
    # the cursor stands behind the last letter (r0 = screen); fields with other characters are left alone
    norm = p.far("""
        push.w {r4,r5,r6,r7,lr}; sub sp, #20; mov r4, r0; bl #0x%x; mov r5, r0; mov r6, r1; mov r7, r2; mov r2, sp; bl #0x%x; cmp r0, #0; blt out
        movs r0, #0
    n: ldrh r1, [r5]; cmp r1, #0; beq set; adds r5, #2; adds r0, #1; cmp r0, r6; bne n; subs r0, #1
    set: add r0, r7; add.w r4, r4, #0x47000; str.w r0, [r4, #0x7fc]
    out: add sp, #20; pop.w {r4,r5,r6,r7,pc}
    """ % (field, dec), "names: place of the cursor")
    buzz = p.far("""
        push {r0,r1,r2,lr}; movs r1, #0x64; str r1, [sp]; movs r1, #0; str r1, [sp, #4]
        @r0,0x811c49e0
        ldr r0, [r0]; movw r1, #0x73b0; movt r1, #6; add r0, r1; movs r1, #2; mov.w r2, #-1; movs r3, #0x3c; bl #0x810d0a60; pop {r0,r1,r2,pc}
    """, "names: sound for no")
    # r0 = screen, r1 = character that was chosen -> r0 = 1 when it was a letter and is dealt with
    add = p.far("""
        push.w {r4,r5,r6,r7,r8,lr}; sub sp, #32; mov r4, r0; mov r5, r1; movw r2, #0x8840; subs r2, r1, r2; cmp r2, #0x5f; bhs old
        bl #0x%x; mov r6, r0; mov r7, r1; mov r2, sp; bl #0x%x; cmp r0, #0; blt old
        add.w r1, sp, r0; subs r5, #0x20; strb r5, [r1]; movs r2, #0; strb r2, [r1, #1]
        mov r0, sp; add r1, sp, #20; mov r2, r7; bl #0x%x; cmp r0, #0; bne fits; bl #0x%x; b yes
    fits: add r1, sp, #20
    cp: ldrh r2, [r1]; strh r2, [r6]; adds r1, #2; adds r6, #2; subs r7, #1; bne cp; mov r0, r4; bl #0x%x
    yes: movs r0, #1; b out
    old: movs r0, #0
    out: add sp, #32; pop.w {r4,r5,r6,r7,r8,pc}
    """ % (field, dec, pack, buzz, norm), "names: add a letter")
    for at in (0x8105663A, 0x81056872):                                       # by touch, by button
        h = p.far("""
            mov r0, r5; ldrh.w r1, [sb, #0x20]; bl #0x%x; cmp r0, #0; beq old; b.w #0x810565be
        old: ldr.w r0, [sl, #0x7fc]; b.w #0x%x
        """ % (add, at + 4), "names: a character was chosen")
        p.org(at, "b.w #0x%x" % h, note="names: a character was chosen")
    # delete takes the last letter
    h = p.far("""
        sub sp, #32; mov r0, r5; bl #0x%x; push {r0, r1}; add r2, sp, #8; bl #0x%x; pop {r1, r2}; cmp r0, #0; ble old
        push {r1, r2}; add r3, sp, #7; movs r1, #0; strb r1, [r3, r0]; pop {r1, r2}; mov r0, sp; bl #0x%x; mov r0, r5; bl #0x%x; add sp, #32; b.w #0x810565be
    old: add sp, #32; ldr.w r1, [sl, #0x7fc]; b.w #0x81056b2a
    """ % (field, dec, pack, norm), "names: delete a letter")
    p.org(0x81056B26, "b.w #0x%x" % h, note="names: delete a letter")
    # L and the arrows go from field to field when the field holds letters
    has = p.far("push {r4,lr}; sub sp, #20; mov r0, r5; bl #0x%x; mov r2, sp; bl #0x%x; add sp, #20; cmp r0, #0; pop {r4,pc}" % (field, dec), "names: does the field hold letters?")
    h = p.far("""
        bl #0x%x; ldr.w r0, [sl, #0x7fc]; ble old; cmp r0, #3; bge giv; b.w #0x810565be
    giv: movs r0, #3
    old: b.w #0x81056a04
    """ % has, "names: to the left"); p.org(0x81056A00, "b.w #0x%x" % h, note="names: to the left")
    h = p.far("""
        bl #0x%x; ldr.w r1, [sl, #0x7fc]; ble old; cmp r1, #3; blt fam; b.w #0x810565be
    fam: movs r1, #3; b.w #0x81056a9c
    old: b.w #0x81056a80
    """ % has, "names: to the right"); p.org(0x81056A7C, "b.w #0x%x" % h, note="names: to the right")
    # drawing: a field with letters is one text at its first cell, narrower when it is long
    buf = p.bss(24); wide = p.bss(4)
    fit = p.far("""
        push.w {r4,r5,r6,r7,lr}; sub sp, #12; mov r5, r0; mov r6, r1
        @r4,0x%x
        ldr r7, [r4, #0x14]; movs r1, #16; str r1, [r4, #0x14]; mov r2, r5; movs r0, #0; movs r1, #0; movs r3, #0; str r0, [sp]; str r0, [sp, #4]; bl #0x%x; str r7, [r4, #0x14]
        mov r5, r0; movs r1, #0; cmp r0, r6; ble got; mov r1, r0; lsls r0, r6, #4; bl #0x81157d10; rsb.w r1, r0, #16; cmp r1, #8; it gt; movgt r1, #8
    got: rsb.w r0, r1, #16; muls r0, r5, r0; lsrs r0, r0, #4
        @r2,0x%x
        str r0, [r2]; mov r0, r1; add sp, #12; pop.w {r4,r5,r6,r7,pc}
    """ % (V, hstr, wide), "names: how much to squeeze (r0 = text, r1 = width)")
    # r0 = first cell, r1 = how many, r2 = width -> r0 = text of a field with letters, or 0
    line = p.far("""
        push.w {r4,r5,r6,lr}; sub sp, #24; mov r4, r0; mov r5, r1; mov r6, r2; mov r2, sp; bl #0x%x; cmp r0, #0; ble none
        @r1,0x%x
        adds r2, r1, #1
    c: ldrh r3, [r4]; cmp r3, #0; beq end; lsrs r0, r3, #8; strb r0, [r2]; strb r3, [r2, #1]; adds r2, #2; adds r4, #2; subs r5, #1; bne c
    end: movs r3, #0; strb r3, [r2]; adds r0, r1, #1; mov r4, r1; mov r1, r6; bl #0x%x; cmp r0, #0; bne sq; adds r0, r4, #1; b out
    sq: strb r0, [r4]; mov r0, r4; b out
    none: movs r0, #0
    out: add sp, #24; pop.w {r4,r5,r6,pc}
    """ % (dec, buf, fit), "names: text of a field")
    # one cell of the row (sb = its number, [sp+0xec] = its place in the screen object); r3 = text to draw
    draw = p.far("""
        strh.w r2, [sp, #0x28]; add r3, sp, #0x10; push.w {r3,r4,r5,lr}; ldr r4, [sp, #0xfc]; ldr r5, [sp, #0x124]; mov r0, sb; cmp r0, #3; bge giv
        sub.w r4, r4, r0, lsl #1; movs r1, #3; movs r2, #88; b go
    giv: subs r0, #3; sub.w r4, r4, r0, lsl #1; movs r1, #4; movs r2, #98
    go: push {r0, r1}; mov r0, r4; bl #0x%x; pop {r1, r2}; cmp r0, #0; beq out; cmp r1, #0; beq head
    skip: ldrb r1, [r0]; cmp r1, #0; beq tail; adds r0, #1; b skip
    head: str r0, [sp]; mov r0, r5; bl #0x%x; b out
    tail: str r0, [sp]
    out: pop.w {r3,r4,r5,pc}
    """ % (line, norm), "names: draw a field")
    p.org(0x81057410, "bl #0x%x" % draw, size=6, note="names: draw a field")
    # the cursor stands right behind the letters (r8 = place of its cell, r4 = result)
    h = p.far("""
        push.w {r0,r1,r2,r3,r5,lr}; sxth.w r4, r8; ldr.w r0, [sp, #0x12c]; bl #0x%x; sub.w r5, sb, r2; rsb r5, r5, r5, lsl #3; lsls r5, r5, #2; subs r5, r4, r5; movs r3, #88; cmp r2, #0; it ne; movne r3, #98
        mov r2, r3; bl #0x%x; cmp r0, #0; beq out
        @r1,0x%x
        ldr r1, [r1]; adds r4, r5, r1
    out: pop.w {r0,r1,r2,r3,r5,pc}
    """ % (field, line, wide), "names: cursor behind the letters")
    p.org(0x8105746E, "bl #0x%x" % h, size=4, note="names: cursor behind the letters")
    # besides the left stick up and down: stick left and right, and L and R where they are free (L deletes a kana on the page for kanji)
    h = p.far("""
        bic.w r0, r1, r2; movw r1, #0x404; ldr.w r2, [sb]; cmp r2, #10; it ne; orrne r1, r1, #0x100; ands r0, r1; bne hit; b.w #0x810569ec
    hit: b.w #0x81056a00
    """, "names: buttons to the left"); p.org(0x810569E0, "b.w #0x%x" % h, note="names: buttons to the left")
    h = p.far("""
        ldr r3, [r1, #0x20]; bic.w r0, r2, r3; movw r1, #0x802; ldr.w r2, [sb]; cmp r2, #10; it ne; orrne r1, r1, #0x200; ands r0, r1; bne hit; b.w #0x81056a68
    hit: b.w #0x81056a7c
    """, "names: buttons to the right"); p.org(0x81056A5A, "b.w #0x%x" % h, note="names: buttons to the right")
    # the third tab holds the letters, and the cursor starts there
    g = p.far(grid(), "names: letter page")
    h = p.far("""
        @r1,0x%x
        mov r0, r4; bx lr
    """ % g, "names: letter page")
    p.org(0x810550A0, "bl #0x%x" % h, note="names: letter page"); p.org(0x8105702E, "movs r2, #2", note="names: start at the letters")
    return fit


def joined(p, fit, old_log):
    """Places that show both names. English: given name, space, family name."""
    isen = p.far("""
    l: ldrb r2, [r0]; cmp r2, #0; beq n; ldrb r3, [r0, #1]; cmp r3, #0; beq n; adds r0, #2; cmp r3, #0x40; blt y; cmp r2, #0x88; bne l; cmp r3, #0x9f; bge l
    y: movs r0, #1; cmp r0, #0; bx lr
    n: movs r0, #0; cmp r0, #0; bx lr
    """, "names: English letters?")
    # r0 = family, r1 = given -> r0 = text, or 0 when neither has English letters; the default of the other one is written in English, too
    out = p.bss(48)
    def swap(reg, lo, hi, num): return """
        ldrb r0, [%s]; cmp r0, #%d; bne k%d; ldrb r0, [%s, #1]; cmp r0, #%d; bne k%d; ldrb r0, [%s, #2]; cmp r0, #%d; bne k%d; ldrb r0, [%s, #3]; cmp r0, #%d; bne k%d; ldrb r0, [%s, #4]; cmp r0, #0; bne k%d
        movw r3, #%d; bl #0x%x; cmp.w ip, #0; it ne; movne %s, ip
    k%d: nop
    """ % (reg, lo & 255, num, reg, lo >> 8, num, reg, hi & 255, num, reg, hi >> 8, num, reg, num, num, p.find, reg, num)
    both = p.far("""
        push.w {r4,r5,r6,lr}; mov r4, r0; mov r5, r1; bl #0x%x; bne go; mov r0, r5; bl #0x%x; bne go; movs r0, #0; pop.w {r4,r5,r6,pc}
    go: %s; %s
        @r6,0x%x
        adds r1, r6, #1
    a: ldrb r2, [r5]; cmp r2, #0; beq sp1; strb r2, [r1]; adds r1, #1; adds r5, #1; b a
    sp1: movs r2, #0x88; strb r2, [r1]; movs r2, #0x40; strb r2, [r1, #1]; adds r1, #2
    b1: ldrb r2, [r4]; strb r2, [r1]; adds r1, #1; adds r4, #1; cmp r2, #0; bne b1
        adds r0, r6, #1; pop.w {r4,r5,r6,pc}
    """ % (isen, isen, swap("r4", 0x748F, 0xFA93, 1000), swap("r5", 0x5D96, 0xFC94, 1001), out), "names: given and family name")
    # badge in battle (r8 = given name): the game cuts names of three and four characters in two halves; a name in English letters goes in one piece, like one of two characters
    b = p.far("""
        push {lr}; mov r0, r8; bl #0x%x; beq jp; movs r0, #4; pop {pc}
    jp: movs r0, #0
    l: ldrb.w r1, [r8, r0]; cmp r1, #0; beq o; adds r0, #1; b l
    o: pop {pc}
    """ % isen, "battle badge: names in English letters")
    p.org(0x81092706, "nop; bl #0x%x" % b, size=6, drop=True, note="battle badge: names in English letters")
    full = p.far("""
        @r0,0x%x
        add.w r1, r0, #8; b.w #0x%x
    """ % (FAM, both), "names: full name")
    # menus: the game copies both into a buffer of 16 bytes
    j = p.far("""
        push {r4,lr}; mov r4, r0; bl #0x%x; cbnz r0, out; mov r0, r4
        @r1,0x%x
        blx #0x81166920; mov r0, r4
        @r1,0x%x
        blx #0x81166820; mov r0, r4
    out: pop {r4,pc}
    """ % (full, FAM, GIV), "names: full name in menus")
    for at, reg in ((0x81066F28, "r6"), (0x81073CCE, "r5"), (0x81076674, "r4")): p.org(at, "bl #0x%x; mov %s, r0" % (j, reg), size=14, note="names: full name in menus")
    # event text
    h = p.far("""
        bl #0x%x; cbz r0, old; mov r1, r0; mov r0, r5; ldr.w r2, [r5, #0x210]; bl #0x810391d4; b.w #0x8103936e
    old: mov r0, r5; mov r1, r4; ldr.w r2, [r5, #0x210]; b.w #0x810397c0
    """ % full, "names: full name in event text")
    p.org(0x810397BC, "b.w #0x%x" % h, note="names: full name in event text")
    # list of saves: r1 = family name, 0, given name; the caller's frame as in "save list: default heroine"
    test = ""
    if os.environ.get("TEST_NAME"):                              # never for a build that is kept: looking at the list of saves gives the heroine this name ("Given Family")
        g, f = (name_codes.pack(x) for x in os.environ["TEST_NAME"].split()); assert len(f) <= 6 and len(g) <= 8; b = f.ljust(8, b"\0") + g.ljust(12, b"\0"); print("TEST BUILD, name", os.environ["TEST_NAME"])
        test = "\n@r2,0x%x\n" % FAM + "; ".join("movw r1, #0x%x; strh r1, [r2, #%d]" % (struct.unpack_from("<H", b, i)[0], i) for i in range(0, 18, 2)) + "\n"
    s = p.far(test + """
        movw r0, #0x2896; add.w r1, r4, r0; mov r0, r1
    e: ldrb r2, [r1]; adds r1, #1; cmp r2, #0; bne e
        bl #0x%x; cbz r0, no; mov r5, r0; mov.w r1, #%d; bl #0x%x; cbz r0, plain; subs r5, #1; strb r0, [r5]
    plain: ldrd r7, r8, [sp, #0x290]; strh.w r7, [sp, #0x20]; movs r1, #0x20; strh.w r1, [sp, #0x22]; ldr r0, [sp, #0x280]; add r1, sp, #0x20; bl #0x810ba356
        movs r1, #8; str r1, [sp]; mov r2, r5; add r0, sp, #0x20; mov.w r1, #-1; movs r3, #0; bl #0x810c4896; b.w #0x810b01fc
    no: b.w #0x%x
    """ % (both, 230, fit, p.save_name), "names: list of saves")
    p.org(0x810B011C, "b.w #0x%x" % s, note="names: list of saves")
    # text log: the given name, as for the default heroine
    log = p.far("""
        push.w {r0,r1,r2,r3,lr}; bl #0x%x; cmp.w ip, #0; bne out
        bl #0x%x; cbz r0, out
        @r0,0x%x
        ldrh r1, [r0]; movw r2, #0x5d96; cmp r1, r2; bne typed; ldrh r1, [r0, #2]; movw r2, #0xfc94; cmp r1, r2; bne typed; ldrb r1, [r0, #4]; cbnz r1, typed; movw r3, #1001; bl #0x%x; b out
    typed: mov ip, r0
    out: pop.w {r0,r1,r2,r3,pc}
    """ % (old_log, full, GIV, p.find), "names: text log")
    return log
