"""English engine patch: horizontal, proportional dialogue. Program only; no files are written by this module.
Text codes: 0x8840..0x889E = ASCII 0x20..0x7E; codes listed in the chunk table = short runs of ASCII."""
import name_entry
import turn
import struct
import sys
from elfpatch import Program

# dialogue bubble layout (screen pixels, 960x544)
W, H, X, Y, Y_TOP = 744, 150, 176, 362, 44           # Y_TOP: first speaker when two bubbles are open together
LEFT, TOP, LH = 54, 29, 34                            # text origin inside the bubble, line height
PLATE_W, FACE_X = 258, 66
TEXT_W = W - 2 * LEFT - 16                                 # widest line
NX, NY, NLH, N_W = 206, 62, 38, 590                   # full-screen narration: origin, line height, widest line
CLH, C_W, C_COLS = 34, 700, 15                       # caption window: line height, widest line, cells per line
PX, PY, PSTEP, PW, PH = 160, 24, 88, 640, 78          # choice bars: position, spacing, size (with a 6 pixel shadow)
P_DOWN = 164                                         # choice bars: this much lower while the bubble stands at the top
PM, PLH, P_COLS, P_ROWS = 17, 32, 13, 2              # selection glow margin, line height, cells per line, lines
P_W = PW - 54                                        # widest choice line
LOG_X, LOG_TX = 74, 200                               # text log: left edge of names, of text (screen coordinates)
D_W = 680                                             # mini dictionary: widest line of an entry
TAB = 0x1000                                          # chunk table offset inside the palette file (its original size)
WID, OFF, = TAB + 0x100, TAB + 0x160       # lead map, widths, offsets; pool follows the offsets


def apply(p, nlead):
    pool = OFF + nlead * 512
    pen = p.bss(4)
    # hstr(r0 x, r1 y, r2 string, r3 colour, [sp] palette, [sp+4] draw flag) -> end x
    # Japanese punctuation is drawn for vertical writing in the font; in horizontal text use the English marks instead
    marks = p.rodata(b"".join(struct.pack("<2H", a, ord(c)) for a, c in ((0x8141, ","), (0x8142, "."), (0x8163, "}"), (0x815C, "{"), (0x8169, "("), (0x816A, ")"),
                     (0x8175, '"'), (0x8176, '"'), (0x8177, "'"), (0x8178, "'"), (0x8160, "~"))) + bytes(4), "horizontal punctuation")
    name_entry.codes(p); turn.state(p); printing(p); V, draw = sideways(p)
    hstr = p.code("""
        push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; sub sp, #12
        mov r5, r0; mov r6, r1; mov r4, r2; mov r7, r3; ldr r8, [sp, #48]; ldr sb, [sp, #52]
        @r0,0x811c4ca0
        ldr.w sl, [r0]; add.w sl, sl, #0x1000
    next: ldrb r0, [r4], #1; cmp r0, #0; beq.w done; cmp r0, #10; beq.w done; cmp r0, #0x20; blt ctl; cmp r0, #0x81; bge two
        mov r3, r0; bl glyph; b next
    two: ldrb r1, [r4]; cmp r1, #0; beq.w done; adds r4, #1; orr.w r2, r1, r0, lsl #8
        movw r3, #0x8840; subs r3, r2, r3; cmp r3, #0x5F; bhs n1; adds r3, #0x20; bl glyph; b next
    n1: movw r3, #0x8260; subs r3, r2, r3; cmp r3, #26; bhs n2; adds r3, #0x41; bl glyph; b next
    n2: movw r3, #0x8281; subs r3, r2, r3; cmp r3, #26; bhs n3; adds r3, #0x61; bl glyph; b next
    n3: movw r3, #0x824F; subs r3, r2, r3; cmp r3, #10; bhs n4; adds r3, #0x30; bl glyph; b next
    n4: movw r3, #0x8140; cmp r2, r3; bne n5; movs r3, #0x20; bl glyph; b next
    n5: add.w r3, sl, r0; ldrb.w r3, [r3, #%d]; cmp r3, #0; beq.w nm; subs r3, #1; add.w r3, r1, r3, lsl #8
        add.w r3, sl, r3, lsl #1; ldrh.w r3, [r3, #%d]; cbz r3, full
        movw fp, #%d; add fp, sl; add fp, r3
    ch: ldrb r3, [fp], #1; cmp r3, #0; beq next; cmp r3, #8; bls sq; bl glyph; b ch
    ctl: cmp r0, #8; bhi next; bl set; b next
    sq: cmp r5, #0; bne ch; mov r0, r3; bl set; b ch
    set: rsb r0, r0, #16
        @r3,0x%x
        ldr r1, [r3, #0x30]; cbz r1, st; muls r0, r1, r0; lsrs r0, r0, #8; cmp r0, #16; it gt; movgt r0, #16
    st: str r0, [r3, #0x14]; bx lr
    full: movs r1, #23
        @r3,0x%x
    p1: ldrh fp, [r3], #4; cmp.w fp, #0; beq p2; cmp fp, r2; bne p1; ldrh r3, [r3, #-2]; bl glyph; b next
    p2: ldrb r1, [r4, #-1]; orr.w r2, r0, r1, lsl #8; movs r1, #23
        @r3,0x8119855a
    s1: ldrh fp, [r3], #4; cmp fp, r2; beq s2; subs r1, #1; bne s1; b s3
    s2: ldrh r2, [r3, #-2]
    s3: movs r3, #28; bl put; b next
    glyph: add.w r2, sl, r3; ldrb.w r1, [r2, #%d]; adds r3, #0x20; lsls r2, r3, #8; orr r2, r2, #0x88; mov r3, r1
    put: push {r3, lr}; cmp.w sb, #0; beq skip
        strh.w r5, [sp, #8]; strh.w r6, [sp, #10]; add.w r1, r5, #28; strh.w r1, [sp, #12]; add.w r1, r6, #28; strh.w r1, [sp, #14]
        add r0, sp, #8; mov r1, r7; mov r3, r8; bl #0x%x
    skip: pop {r3, lr}; add r5, r3; bx lr
    nm: cmp r1, #0x40; bhs.w full; bl #0x%x; b ch
    done: mov r0, r5; mov r1, r4; add sp, #12; pop.w {r4,r5,r6,r7,r8,sb,sl,fp,pc}
    """ % (0, OFF - TAB, pool - TAB, V, marks, WID - TAB - 0x20, draw, p.names), "horizontal proportional text")      # r1 = character after the end mark or line break
    finder(p); vertical(p, hstr, V)

    horizontal(p, pool)
    titles(p, name_entry.screen(p, hstr, V))

    # one cell of a text grid: called in place of the vertical text call; caller's frame starts at sp+0x18
    # (column, line and origin are read from the caller's registers and frame)
    def cell(x, y, line, text, lh, note):
        """x, y: assembly that puts the line origin in r0 / r1; line, text: offsets in the caller's frame."""
        F = 0x18
        return p.code("""
            push {r4,r5,r6,lr}; sub sp, #8
            ldr r4, [sp, #0x20]; @r5,0x%x
            cmp.w sb, #0; bne same; %s; b go
        same: ldr r0, [r5]
        go: %s; ldr r2, [sp, #%d]; movs r6, #%d; mla r1, r2, r6, r1
            str r4, [sp]; movs r2, #1; str r2, [sp, #4]; add.w r2, sp, #%d; bl #0x%x
            str r0, [r5]; add sp, #8; pop {r4,r5,r6,pc}
        """ % (pen, x, y, F + line, lh, F + text, hstr), note)

    c = cell("ldr r0, [sp, #%d]; add.w r0, r0, #%d" % (0x18 + 0x148, LEFT), "ldr r1, [sp, #%d]; adds r1, #%d" % (0x18 + 0x144, TOP), 0x12C, 0x108, LH, "bubble cell")
    p.org(0x810A753C, "bl #0x%x" % c, note="bubble: draw text horizontally")
    # A line of 14 cells fills its row of the grid, and the line break after it then made an empty row: skip that break.
    c = p.code("cmp.w r8, #14; bge ful; b.w #0x810a52e0\nful: ldrb r0, [r6]; cmp r0, #10; it eq; addeq r4, #1; b.w #0x810a5370", "bubble: line break after a full row")
    p.org(0x810A536A, "b.w #0x%x; nop" % c, size=6, note="bubble: end of a row")
    p.org(0x810A1398, "b #0x810a147a", note="other windows: no furigana"); p.org(0x810A759C, "nop.w", note="bubble: no furigana"); p.org(0x810A9B08, "nop.w", note="narration: no furigana")
    # full-screen narration: 11 lines of 16 cells in the 656x476 window at (166,32)
    c = cell("movs r0, #%d" % NX, "movs r1, #%d" % NY, 0xA0, 0x78, NLH, "narration cell")
    p.org(0x810A9A98, "bl #0x%x" % c, note="narration: draw text horizontally")
    p.org(0x810A9CA6, "movw r4, #%d" % (762 - 0x2A0), note="narration: next-page icon at the lower right")        # it moved 44 pixels left with every column

    # all bubble position cases end here: use one wide bubble near the bottom of the screen
    p.updown = p.bss(8)                                                                   # +0 shift of the choice bars, +4 bubbles drawn since the last look: 1 = at the top, 2 = at the bottom
    pos = p.code("""
        ldr.w r1, [r6, #0x2d0]; movw r4, #%d; cbz r1, low; ldrb.w r2, [r1, #0x221]; cbz r2, low; ldrb.w r2, [r1, #0x222]; cbnz r2, low; movs r4, #%d
    low: movw r7, #%d; movw ip, #%d; add.w r0, r4, #%d
        @r1,0x%x
        ldr r2, [r1]; cmp r4, #%d; ite eq; orreq r2, r2, #1; orrne r2, r2, #2; str r2, [r1]
        cmp.w sl, #-1; beq nop1; movw sl, #%d; sub.w fp, r4, #36
    nop1: cmp.w r8, #-1; beq nop2; movw r8, #%d; add.w r2, r4, #22; str.w r2, [sp, #0x158]
    nop2: ldr.w lr, [r6, #0x38]; b.w #0x810a7198
    """ % (Y, Y_TOP, X, X + W - 64, H - 58, p.updown + 4, Y_TOP, X + 26, FACE_X), "bubble position")
    p.org(0x810A7194, "b.w #0x%x" % pos, note="bubble: position")

    # opening animation: widen from the centre in 8 frames
    anim = p.code("""
        strd r4, r7, [sp, #0x144]; strd r0, ip, [sp, #0x15c]; str r6, [sp, #0x128]
        add.w r1, lr, #1; cmp r1, #8; it ge; movge r1, #0; str.w r1, [r6, #0x2b0]
        cmp.w lr, #8; it gt; movgt lr, #8
        movs r2, #%d; mul r2, lr, r2; add.w r1, r7, #%d; subs r3, r1, r2; add.w ip, r1, r2
        lsl.w r2, lr, #5; cmp r2, #255; it gt; movgt r2, #255; mvn r6, #0xff000000; bfi r6, r2, #24, #8
        mov r5, r4; add.w lr, r4, #%d
        @r0,0x81308900
        ldr.w r4, [r0, sb, lsl #2]; b.w #0x810a7744
    """ % (W // 16, W // 2, H), "bubble opening")
    p.org(0x810A767A, "b.w #0x%x" % anim, note="bubble: opening animation")

    # speaker name on the blank name plate: centred, horizontal; the reading beside it is dropped
    name = p.code("""
        push {r3,r4,r6,r7,lr}; sub sp, #12; mov r7, r3; ldr r6, [sp, #0x24]
        movs r0, #0; movs r1, #0; mov r2, r6; str r0, [sp]; str r0, [sp, #4]; bl #0x%x
        rsb.w r0, r0, #%d; asrs r0, r0, #1; add r0, sl; add.w r1, r5, #9; mov r2, r6; mov r3, r7
        movs r4, #0; str r4, [sp]; movs r4, #1; str r4, [sp, #4]; bl #0x%x
        add sp, #12; pop {r3,r4,r6,r7,pc}
    """ % (hstr, PLATE_W, hstr), "name plate")
    p.org(0x810A81AA, "bl #0x%x" % name, note="name plate: horizontal")
    p.org(0x810A81E0, "nop.w", note="name plate: no reading")

    # caption window (dates, notices): frame is 41*L+31 by 28*C+31 pixels; size it to the measured English text.
    # Windows end after their last line with text (some ask for nine lines), with a page icon (+0x468) one line later. Not the older prompts (+0x498 = 0): their answers are on the last line
    p.low = p.bss(4)
    cap = p.far("""
        str r0, [sp, #0x50]; movs r6, #0; movs r7, #0; mov.w r8, #0; addw r5, sl, #0x2f6; ldr.w r4, [sl, #0x460]
    m1: cmp r7, r4; bge m2; movs r0, #0; movs r1, #0; mov r2, r5; strd r0, r0, [sp]; bl #0x%(h)x
        cmp r0, r6; it gt; movgt r6, r0; adds r7, #1; cmp r0, #0; it gt; movgt r8, r7; adds r5, #0x20; b m1
    m2: cmp.w r8, #0; ble m3; ldrb.w r0, [sl, #0x468]; cmp r0, #0; beq m4; add.w r0, r8, #1; cmp r0, r4; it lt; movlt r4, r0; b m3
    m4: ldr.w r0, [sl, #0x498]; cmp r0, #0; beq m3; mov r4, r8
    m3: adds r6, #9; mov.w r8, #0
    v1: add.w r8, r8, #1; subs r6, #41; cmp r6, #0; bgt v1
        movs r0, #%(lh)d; mul r1, r4, r0; adds r1, #3; mov.w sb, #0
    v2: add.w sb, sb, #1; subs r1, #28; cmp r1, #0; bgt v2
        movs r3, #41; mul r2, r8, r3; adds r2, #31; rsb.w r0, r2, #960; asrs r6, r0, #1; add.w fp, r6, r2
        movs r3, #28; mul r2, sb, r3; adds r2, #31; rsb.w r0, r2, #544; asrs r7, r0, #1; adds r2, r7, r2; str r2, [sp, #0x4c]
        @r0,0x%(low)x
        str r2, [r0]
        mov r0, sl; mov r1, r6; mov r2, r7; mov r3, r8; str.w sb, [sp]; ldr.w r5, [sl]; ldr r5, [r5, #0x34]; blx r5
        adds r6, #22; adds r7, #17; addw r5, sl, #0x2f6; ldr.w r4, [sl, #0x460]
    d1: cmp r4, #0; ble d2; movs r0, #0; movs r1, #1; strd r0, r1, [sp]; mov r0, r6; mov r1, r7; mov r2, r5; mov.w r3, #-1; bl #0x%(h)x
        adds r5, #0x20; adds r7, #%(lh)d; subs r4, #1; b d1
    d2: sub.w r1, r7, #%(lh)d; str.w r6, [sl, #0x458]; str.w r1, [sl, #0x45c]; ldrb.w r0, [sl, #0x468]; cmp r0, #0; bne d3; b.w #0x810ac280
    d3: ldr r4, [sp, #0x4c]; subs r4, #40; sub.w sl, fp, #40; b.w #0x810ac0b6
    """ % dict(h=hstr, lh=CLH, low=p.low), "caption window")
    p.org(0x810ABF64, "movs r0, #0; b.w #0x%x" % cap, note="caption: horizontal window")     # the CPU has no divide instruction, hence the loops
    p.cave(0x810ABF6A, 0x810AC096, "caption: old vertical drawing")
    prompts(p, hstr)
    p.cave(0x810ACEBC, 0x810AD372, "text log: old drawing")
    fill, frame = boxes(p)
    log(p, hstr, fill, frame)
    dictionary(p, hstr, pen, fill, frame)
    choices(p, hstr)
    p.org(0x8104E84C, "nop; nop", note="Download: the help text's 25th byte is no longer a space")
    if "--tracedraw" not in sys.argv: turn.add(p)                                        # the draw log shows the original layout
    return dict(hstr=hstr, pen=pen)


# state of the sideways text routine (bss): +0 active, +4 x, +8 y, +0xC column width, +0x10 letter pitch, +0x14 squeeze (16 = none),
# +0x18 outline colour, +0x1C outline palette (0x40 = no outline), +0x20 turn the next glyph, +0x24 x, +0x28 y and +0x2C end of the text before
def sideways(p):
    """English in the game's vertical text columns: the letters are turned 90 degrees clockwise and run down the column.
    hstr() lays the text out from (0, 0); while the state is active, its draw call goes through here and x becomes y."""
    V = p.bss(0x38)
    p.org(0x810C4DC0, "bx lr", note="furigana beside vertical text: not drawn")
    p.cave(0x810C4DC4, 0x810C4F06, "furigana: old drawing")
    # last step of the glyph routine: r2 = texture corners (u, v) of the top left, top right, bottom left and bottom right corner
    quad = p.code("""
        @ip,0x%x
        ldr.w ip, [ip, #0x20]; cmp.w ip, #0; beq go
        push {r0,r1,r4,r5,r6,r7}; ldrd r4, r5, [r2, #16]; ldrd r6, r7, [r2]; ldrd r0, r1, [r2, #8]; strd r4, r5, [r2]; strd r6, r7, [r2, #8]
        ldrd r4, r5, [r2, #24]; strd r4, r5, [r2, #16]; strd r0, r1, [r2, #24]; pop {r0,r1,r4,r5,r6,r7}
    go: b.w #0x81160cf0
    """ % V, "sideways: turn the glyph")
    p.org(0x810C4386, "bl #0x%x" % quad, note="glyph: may be turned")
    draw = p.code("""
        @ip,0x%x
        ldr.w ip, [ip]; cmp.w ip, #0; bne turn; b.w #0x810c40b8
    turn: push.w {r4,r5,r6,r7,r8,sb,lr}; sub sp, #20; mov r4, r1; mov r5, r2; mov r6, r3
        @r7,0x%x
        ldrsh.w r0, [r0]; ldr r1, [r7, #0x10]; muls r0, r1, r0; ldr r2, [r7, #0x14]; muls r0, r2, r0; mov.w r1, #448; bl #0x81157d10
        ldr r1, [r7]; cmp r1, #2; beq flat; ldr r1, [r7, #8]; adds r0, r0, r1; ldr r1, [r7, #0x10]; ldr r2, [r7, #0x14]; muls r1, r2, r1; add.w r1, r0, r1, lsr #4
        ldr r2, [r7, #4]; ldr r3, [r7, #0xc]; add r3, r2; strh.w r2, [sp]; strh.w r0, [sp, #2]; strh.w r3, [sp, #4]; strh.w r1, [sp, #6]
        uxtb r0, r5; cmp r0, #0x88; bne up; lsrs r0, r5, #8; cmp r0, #0x9f; bhs up; movs r0, #1; b set
    flat: ldr r2, [r7, #4]; adds r0, r0, r2; ldr r1, [r7, #0x10]; ldr r2, [r7, #0x14]; muls r1, r2, r1; add.w r1, r0, r1, lsr #4; ldr r2, [r7, #8]; ldr r3, [r7, #0xc]; add r3, r2
        strh.w r0, [sp]; strh.w r2, [sp, #2]; strh.w r1, [sp, #4]; strh.w r3, [sp, #6]
    up: movs r0, #0
    set: str r0, [r7, #0x20]; ldr.w sb, [r7, #0x1c]; cmp.w sb, #0x40; beq main; mov.w r8, #0
    edge: and r2, r8, #2; subs r2, #1; lsls r3, r8, #1; and r3, r3, #2; subs r3, #1
        ldrh.w r0, [sp]; add r0, r3; strh.w r0, [sp, #8]; ldrh.w r0, [sp, #4]; add r0, r3; strh.w r0, [sp, #12]
        ldrh.w r0, [sp, #2]; add r0, r2; strh.w r0, [sp, #10]; ldrh.w r0, [sp, #6]; add r0, r2; strh.w r0, [sp, #14]
        add r0, sp, #8; ldr r1, [r7, #0x18]; mov r2, r5; mov r3, sb; bl #0x810c40b8; add.w r8, r8, #1; cmp.w r8, #4; blt edge
    main: mov r0, sp; mov r1, r4; mov r2, r5; mov r3, r6; bl #0x810c40b8; movs r0, #0; str r0, [r7, #0x20]; add sp, #20; pop.w {r4,r5,r6,r7,r8,sb,pc}
    """ % (V, V), "sideways: draw a glyph")
    return V, draw


def printing(p):
    """The game's formatted print turns format and values into UTF-8 and the result back into Shift-JIS, and stops at anything else, such as the English
    cells. Print directly instead: r0 = target, r1 = size, r2 = format, then the values. The system reads a format as UTF-8, so a format with values must
    be plain ASCII (program.json, "raw"); one without values is only copied. The two conversions have no other users: they become copies."""
    copy = """
     l: ldrb r3, [r1], #1; cmp r3, #0; beq end; cmp r3, #0x81; blt one; cmp r3, #0xa0; blt two; cmp r3, #0xe0; blt one
     two: subs r2, #2; cmp r2, #1; blt end; strb r3, [r0], #1; ldrb r3, [r1], #1; strb r3, [r0], #1; b l
     one: subs r2, #1; cmp r2, #1; blt end; strb r3, [r0], #1; b l
     end: movs r3, #0; strb r3, [r0]; bx lr
    """
    n = p.org(0x810D9778, copy, drop=True, note="text conversion: bounded copy"); p.cave(0x810D9778 + n, 0x810D97E2, "text conversion: old code")
    n = p.org(0x810D97E2, "b #0x810d9778", drop=True, note="text conversion back: bounded copy"); p.cave(0x810D97E2 + n, 0x810D984C, "text conversion back: old code")
    n = p.org(0x811583B8, """
        push {r0,r1,r2,r3}; push {r4,lr}
     s: ldrb r3, [r2], #1; cmp r3, #0; beq plain; cmp r3, #0x25; bne s
        ldrd r0, r1, [sp, #8]; ldr r2, [sp, #16]; add r3, sp, #20; blx #0x81166a10; b out
     plain: ldrd r0, r2, [sp, #8]; ldr r1, [sp, #16]; bl #0x810d9778
     out: pop.w {r4,lr}; add sp, #16; bx lr
    """, drop=True, note="formatted print")
    p.cave(0x811583B8 + n, 0x81158448, "formatted print: old conversion")


def vertical(p, hstr, V):
    """The two vertical text routines: text with English cells goes to the sideways routine, anything else (numbers, blanks) is drawn as before.
    A byte of 1 to 8 at the start of a line (also inside a chunk) squeezes that line by that many sixteenths. A text placed further down in the same
    column as the one drawn before it moves past that text's end, because the game leaves room for the Japanese length only."""
    lines = p.code("""
    line: ldr r0, [r4, #4]; ldr r1, [r4, #8]; ldr r2, [r4, #0x24]; ldr r3, [r4, #0x28]; strd r0, r1, [r4, #0x24]; cmp r0, r2; bne go; cmp r1, r3; ble go
        ldr r2, [r4, #0x2c]; adds r2, #10; cmp r1, r2; it lt; strlt r2, [r4, #8]
    go: movs r0, #16; str r0, [r4, #0x14]; movs r0, #1; str r0, [r4]; str r7, [sp]; str r0, [sp, #4]; movs r0, #0; movs r1, #0; mov r2, r5; mov r3, r8; bl #0x%x
        mov r5, r1; ldr r1, [r4, #0x10]; muls r0, r1, r0; ldr r1, [r4, #0x14]; muls r0, r1, r0; mov.w r1, #448; bl #0x81157d10; ldr r1, [r4, #8]; add r0, r1; str r0, [r4, #0x2c]
        ldr r0, [r4, #0x28]; str r0, [r4, #8]; ldrb r0, [r5, #-1]; cmp r0, #10; bne end; ldr r0, [r4, #4]; sub.w r0, r0, sb; str r0, [r4, #4]; b line
    end: movs r0, #0; str r0, [r4]; add sp, #12; pop.w {r4,r5,r6,r7,r8,sb,pc}
    """ % hstr, "sideways: lines")
    row = turn.text(p, V, hstr, lines)
    eng = p.code("""
        cbz r0, no
        @r3,0x%x
        ldr r3, [r3]; cbnz r3, yes
        @r3,0x811c4ca0
        ldr r3, [r3]; add.w r3, r3, #0x1000
    a: ldrb r1, [r0], #1; cmp r1, #0; beq no; cmp r1, #0x81; blt a; cmp r1, #0xa0; blt b2; cmp r1, #0xe0; blt a
    b2: ldrb r2, [r0], #1; cmp r2, #0; beq no; cmp r2, #0x40; blt yes; cmp r1, #0x88; bne c; cmp r2, #0x9f; blt yes
    c: ldrb r1, [r3, r1]; cmp r1, #0; beq a
    yes: movs r1, #1; bx lr
    no: movs r1, #0; bx lr
    """ % p.turn, "sideways: English in the text?")                               # answers in the zero flag
    side = p.code("""
        push.w {r4,r5,r6,r7,r8,sb,lr}; sub sp, #12
        @r4,0x%x
        mov r5, r0; mov r6, r1; mov r7, r2; mov r8, r3; ldrsh.w r0, [r5]; str r0, [r4, #4]; ldrsh.w r0, [r5, #2]; str r0, [r4, #8]
        ldrsh.w r0, [r7]; mov sb, r0; movs r1, #28; muls r0, r1, r0; ldrsh.w r1, [r6]; bl #0x81157d10; str r0, [r4, #0xc]
        ldrsh.w r0, [r7, #2]; movs r1, #28; muls r0, r1, r0; ldrsh.w r1, [r6, #2]; bl #0x81157d10; str r0, [r4, #0x10]
        ldr r0, [sp, #40]; str r0, [r4, #0x18]; ldr r0, [sp, #52]; str r0, [r4, #0x1c]; ldr r5, [sp, #44]; ldr r7, [sp, #48]
        @r0,0x%x
        ldr r0, [r0]; cmp r0, #0; bne menu; b.w #0x%x
    menu: b.w #0x%x
    """ % (V, p.turn, lines, row), "sideways: text")
    # the help bar scrolls a text of more than 16 characters: r0 = text -> twice its length in characters of 28 pixels, as drawn
    n = p.code("""
        push {r4,lr}; sub sp, #8
        @r4,0x%x
        movs r1, #16; str r1, [r4, #0x14]; mov r2, r0; movs r0, #0; movs r1, #0; mov r3, r0; str r0, [sp]; str r0, [sp, #4]; bl #0x%x
        ldr r1, [r4, #0x14]; muls r0, r1, r0; mov.w r1, #448; add r0, r1; subs r0, #1; bl #0x81157d10; movw r1, #%d; muls r0, r1, r0; lsrs r0, r0, #12; lsls r0, r0, #1; add sp, #8; pop {r4,pc}
    """ % (V, hstr, turn.HELP_BAR), "help bar: length of a text")
    for x in (0x8104E852, 0x8104E98A): p.org(x, "bl #0x%x" % n, drop=True, note="help bar: length of a text")
    # chapter chooser: the strips move together to 75% of their distance in the chapter list, not 60%, so that they do not cover each other's titles (r0 = 0 to 40)
    n = p.far("add.w r0, r0, r0, lsl #2; lsrs r0, r0, #3; rsb.w r0, r0, #100; bx lr", "chapter chooser: distance of the strips")
    p.org(0x81059D8C, "bl #0x%x" % n, note="chapter chooser: distance of the strips")
    # key bar: its length in tiles of 28 pixels comes from the width of the text (the game counted bytes: ornament over the last word). r0 = text
    n = p.far("""
        push {r4,lr}; sub sp, #8
        @r4,0x%x
        movs r1, #16; str r1, [r4, #0x14]; mov r2, r0; movs r0, #0; movs r1, #0; mov r3, r0; str r0, [sp]; str r0, [sp, #4]; bl #0x%x
        cbz r0, z; adds r0, #55; movs r1, #28; bl #0x81157d10
     z: add sp, #8; pop {r4,pc}
    """ % (V, hstr), "key bar: length from the width")
    p.org(0x8104DF7A, "bl #0x%x; nop" % n, drop=True, note="key bar: length from the width")
    # Spells: the text of the upper label sat 6 pixels off the middle of its plate, to leave room for furigana
    # items: five in a row from the top left (the original goes down the columns, from the right); number / 5 = number * 13 >> 6 below 19
    p.org(0x8106E62A, "movs r0, #13; mul r1, r6, r0; lsrs r1, r1, #6; add.w r0, r1, r1, lsl #2; subs r0, r6, r0; movs r2, #0x74; muls r0, r2, r0; adds r0, #0x1a; movs r2, #0x6c; muls r1, r2, r1; adds r1, #0x28; "
          "ldr r3, [r5, #0x74]; orr r3, r3, #0x2000; strh.w r0, [r5, #0x7c]; strh.w r1, [r5, #0x7e]; adds.w r1, r5, #0x68; str.w r8, [r5, #0x80]; movs r2, #0; str.w r7, [r5, #0x84]; mov r0, sb; str r3, [r5, #0x74]", size=0x8106E670 - 0x8106E62A, note="items: order")
    p.org(0x81052AA0, "adds r0, r7, #7", size=2, note="spells: upper label in the middle of its plate")
    # Extras, "you can see" box: the name and "Total" start at the top of the box, so that a long name ends before the count
    for x, r in ((0x81085D58, 1), (0x81085D6C, 0), (0x81086794, 1), (0x810867A8, 0), (0x81088FBE, 1), (0x81088FD2, 0)):
        assert bytes(p.seg[0][x - p.base[0]:][:2]) == bytes((0xB8, 0x20 | r)), hex(x); p.org(x, "movs r%d, #0x34" % r, note="Extras: name above the count")
    # tags (the coloured labels on the People page) are as long as their text: r0 = text -> pixels. least: smallest length for the next tag (0 = none)
    least = p.bss(4, 4)
    n = p.code("""
        push {r4,r5,lr}; sub sp, #12; mov r5, r0; bl #0x%x; beq old
        @r4,0x%x
        movs r1, #16; str r1, [r4, #0x14]; mov r2, r5; movs r0, #0; movs r1, #0; mov r3, r0; str r0, [sp]; str r0, [sp, #4]; bl #0x%x
        ldr r1, [r4, #0x14]; muls r0, r1, r0; lsrs r0, r0, #4; cmp r0, #28; it lt; movlt r0, #28; b out
    old: mov r0, r5; blx #0x81166930; lsrs r0, r0, #1; movs r1, #28; muls r0, r1, r0
    out:
        @r4,0x%x
        ldr r1, [r4]; cmp r0, r1; it lt; movlt r0, r1; movs r1, #0; str r1, [r4]; add sp, #12; pop {r4,r5,pc}
    """ % (eng, V, hstr, least), "tag: length of its text")
    # role, age and birthday: three plates of the same length (that of the longest)
    same = p.far("""
        @ip,0x%x
        push {r0}; movs r0, #83; str.w r0, [ip]; pop {r0}; b.w #0x810528bc
    """ % least, "person page: plates of one length")
    for x in (0x8106B54A, 0x8106B5C8, 0x8106B6B4): p.org(x, "bl #0x%x" % same, note="person page: plates of one length")
    for x in (0x810527C4, 0x810528E0, 0x81052A44): p.org(x, "bl #0x%x; mov r3, r0" % n, drop=True, size=16, note="tag: length of its text")
    # the default heroine's name: r0 = text -> the same, or the English name when the text is just that name
    own = p.code("""
        push {r4,lr}; mov r4, r0; mov.w ip, #0; movw r2, #0x748f; movt r2, #0xfa93; movw r1, #0x5d96; movt r1, #0xfc94; movw r3, #1001
        ldr r0, [r4]; cmp r0, r1; beq end; cmp r0, r2; bne out; subs r3, #1; ldrb r0, [r4, #4]; cbz r0, go; adds r4, #4; ldr r0, [r4]; cmp r0, r1; bne back; movw r3, #1090
    end: ldrb r0, [r4, #4]; cbz r0, go; movw r1, #1090; cmp r3, r1; bne out
    back: subs r4, #4; b out
    go: bl #0x%x
    out: mov r0, r4; cmp.w ip, #0; it ne; movne r0, ip; pop {r4,pc}
    """ % p.find, "sideways: default heroine")
    a = p.code("""
        push.w {r0,r1,r2,r3,lr}; ldr r0, [sp, #24]; bl #0x%x; str r0, [sp, #24]; bl #0x%x; pop.w {r0,r1,r2,r3,lr}; beq old; b.w #0x%x
    old: push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; b.w #0x810c46be
    """ % (own, eng, side), "vertical text: English or not")
    p.org(0x810C46BA, "b.w #0x%x" % a, note="vertical text")
    # save and load screens draw the saved name letter by letter (family name, 0, given name); the default one becomes one English text
    c = p.code("""
        movw r0, #0x2896; add.w r1, r4, r0; ldr r2, [r1]; movw r3, #0x748f; movt r3, #0xfa93; cmp r2, r3; bne no; ldrb r2, [r1, #4]; cmp r2, #0; bne no
        ldr.w r2, [r1, #5]; movw r3, #0x5d96; movt r3, #0xfc94; cmp r2, r3; bne no; ldrb r2, [r1, #9]; cmp r2, #0; bne no
        ldrd r7, r8, [sp, #0x290]; strh.w r7, [sp, #0x20]; movs r1, #0x20; strh.w r1, [sp, #0x22]; ldr r0, [sp, #0x280]; add r1, sp, #0x20; bl #0x810ba356
        movs r1, #8; str r1, [sp]; movw r3, #1090; bl #0x%x; mov r2, ip; add r0, sp, #0x20; mov.w r1, #-1; movs r3, #0; bl #0x810c4896; b.w #0x810b01fc
    no: b.w #0x810b0120
    """ % p.find, "save list: default heroine"); p.save_name = c
    # battle: the heroine's name on her badge starts where a name of two characters does; "Nozomi" and names in English letters start 14 pixels higher
    q = p.bss(4)
    b = p.code("""
        push {r1,r3,r4,lr}; mov r0, r8; bl #0x%x; cmp r0, r8; mov r0, r6; bne up; ldrh.w r1, [r8]; lsrs r3, r1, #8; cmp r3, #0x40; blt up; uxtb r1, r1; cmp r1, #0x88; bne out; cmp r3, #0x9f; bge out
    up:
        @r0,0x%x
        ldrh r1, [r6]; strh r1, [r0]; ldrh r1, [r6, #2]; subs r1, #14; strh r1, [r0, #2]
    out: mov r2, r7; pop {r1,r3,r4,pc}
    """ % (own, q), "battle badge: default heroine")
    p.org(0x81092962, "bl #0x%x" % b, drop=True, size=4, note="battle badge: default heroine")
    p.org(0x810AEC5A, bytes.fromhex("5af8042c"), note="save list: minutes with two digits")                 # ldr r2, [sl, #-4]: "%02d%s" instead of "%d%s", the next format in the game's table
    one = p.rodata(struct.pack("<2h", 28, 28), "sideways: full size")
    b = p.code("""
        push.w {r0,r1,r2,r3,lr}; mov r0, r2; bl #0x%x; str r0, [sp, #8]; bl #0x%x; pop.w {r0,r1,r2,r3,lr}; beq old
        push {lr}; sub sp, #20; str r1, [sp]; str r2, [sp, #4]; str r3, [sp, #8]; mov r3, r1; movs r1, #0x40; str r1, [sp, #12]
        @r1,0x%x
        mov r2, r1; bl #0x%x; add sp, #20; pop {pc}
    old: push.w {r4,r5,r7,r8,sb,sl,fp,lr}; b.w #0x810c489a
    """ % (own, eng, one, side), "vertical text with digits: English or not")
    p.org(0x810C4896, "b.w #0x%x" % b, note="vertical text with digits")


def boxes(p):
    """The game's own rectangle routines, entered after their vertical size sums; r0 = box (x0, y0, x1, y1 as halfwords)."""
    fill = p.code("""
        push {r4,r5,r6,r7,lr}; sub sp, #0x24
        @r7,0x811687f4
        ldr r3, [r7]; str r3, [sp, #0x20]
        @r4,0x8347839c
        ldrsh.w r5, [r4]; ldrsh.w r4, [r4, #2]
        ldrsh.w r1, [r0]; subs r1, #2; add r1, r5; str r1, [sp]; ldrsh.w r1, [r0, #2]; add r1, r4; str r1, [sp, #4]
        ldrsh.w r1, [r0, #4]; adds r1, #2; add r1, r5; str r1, [sp, #8]; ldrsh.w r1, [r0, #6]; add r1, r4; str r1, [sp, #12]; b.w #0x8105053e
    """, "highlight box")
    frame = p.code("""
        push {r4,r5,r6,r7,lr}; sub sp, #12; ldrsh.w r5, [r0]; subs r5, #3; ldrsh.w r4, [r0, #2]; subs r4, #1
        ldrsh.w r6, [r0, #4]; adds r6, #2; ldrsh.w r7, [r0, #6]; adds r7, #1; b.w #0x810506a8
    """, "outline box")
    return fill, frame


def dictionary(p, hstr, pen, fill, frame):
    """Mini dictionary: highlight, touch areas and pop-up for words drawn horizontally. Bubble and full-screen narration have a copy each.
    links[] keeps the screen box of every linked word on show (x0, y0, x1, y1), in the game's own link order (at most 10)."""
    links = p.bss(80)
    # both pop-ups end in their function's exit, so their old code can be reused
    p.cave(0x810A7978, 0x810A7A3E, "dictionary: old bubble pop-up"); p.cave(0x810A9BBC, 0x810A9C86, "dictionary: old narration pop-up")
    def link(idx, obj, text, line, x, y, lh, rect, note):
        F = 64
        return p.code("""
            push {r4,r5,r6,r7,lr}; sub sp, #44; mov ip, %s; str %s, [sp, #40]; %s
            cmp r3, #13; it gt; movgt r3, #13; cmp r3, #0; it lt; movlt r3, #0; lsls r3, r3, #1; adds r3, r3, r2; add r1, sp, #8
        cp: cmp r2, r3; bhs ce; ldrh r0, [r2], #2; strh r0, [r1], #2; b cp
        ce: movs r0, #0; strh r0, [r1]; str.w ip, [sp, #36]
            @r6,0x%x
            ldr r6, [r6]; cmp.w sb, #0; bne go; %s
        go: %s; ldr r0, [sp, #%d]; movs r1, #%d; mla r7, r0, r1, r7
            mov r0, r6; movs r1, #0; strd r1, r1, [sp]; add r2, sp, #8; movs r3, #0; bl #0x%x
            add.w r1, r7, #30; ldr.w ip, [sp, #36]; cmp.w ip, #10; bhs big
            @r2,0x%x
            add.w r2, r2, ip, lsl #3; strh r6, [r2]; strh r7, [r2, #2]; strh r0, [r2, #4]; strh r1, [r2, #6]
        big: add.w r2, sp, #%d; strh r6, [r2]; strh r7, [r2, #2]; strh r0, [r2, #4]; strh r1, [r2, #6]
            ldr r0, [sp, #40]; mov r1, r2; bl #0x810ba37a; add sp, #44; pop {r4,r5,r6,r7,pc}
        """ % (idx, obj, text, pen, x, y, F + line, lh, hstr, links, F + rect), note)

    a = link("r4", "r5", "ldr.w r3, [sp, #%d]; sub.w r3, r3, sb; add.w r2, r8, #0x166" % (64 + 0x110), 0x12C,
             "ldr r6, [sp, #%d]; adds r6, #%d" % (64 + 0x148, LEFT), "ldr r7, [sp, #%d]; adds r7, #%d" % (64 + 0x144, TOP), LH, 0xF0, "dictionary: bubble link")
    p.org(0x810A7608, "bl #0x%x; nop.w" % a, note="bubble: link area")
    a = link("r5", "r4", "sub.w r3, r8, sb; ldr r2, [sp, #%d]; addw r2, r2, #0x2f6" % (64 + 0xB4), 0xA0, "movs r6, #%d" % NX, "movs r7, #%d" % NY, NLH, 0x60, "dictionary: narration link")
    p.org(0x810A99FA, "bl #0x%x; nop.w" % a, note="narration: link area")

    mark = "ldr.w r0, [r0, #0x20c]\n@r1,0x%x\nadd.w r0, r1, r0, lsl #3; bl #0x%x" % (links, fill)
    p.org(0x810A73CC, "ldr.w r0, [r6, #0x2d0]; " + mark, size=0x810A73FE - 0x810A73CC, note="bubble: highlight")
    p.org(0x810A98EC, "ldr r0, [sp, #0x98]; ldr.w r0, [r0, #0x480]; " + mark, size=0x810A991C - 0x810A98EC, note="narration: highlight")

    # pop-up: 728 x 262 box above the word (below it when the word is in the upper half); title, then the lines of the entry
    pop = p.code("""
        push.w {r4,r5,r6,r7,r8,sb,sl,lr}; sub sp, #80; mov r4, r0; mov r5, r1; mov r6, r2; mov r7, r3; ldr.w r0, [r5, #0x20c]
        @r8,0x%(links)x
        add.w r8, r8, r0, lsl #3; ldrsh.w r0, [r8, #2]; mov.w sb, #20; cmp r0, #250; bge up; mov.w sb, #236
    up: movs r3, #8; str r3, [sp]; mov r0, r4; movs r1, #%(x)d; mov r2, sb; movs r3, #17; ldr.w ip, [r4]; ldr.w ip, [ip, #0x34]; blx ip
        movs r0, #%(x)d; strh.w r0, [sp, #8]; strh.w sb, [sp, #10]; mov r0, r4; add r1, sp, #8; bl #0x810ba37a; ldr r0, [sp, #8]; str r0, [r7]
        movw r0, #%(x)d + 728; strh.w r0, [sp, #8]; add.w r0, sb, #262; strh.w r0, [sp, #10]; mov r0, r4; add r1, sp, #8; bl #0x810ba37a; ldr r0, [sp, #8]; str r0, [r7, #4]
        @r0,0x812ed470
        mov r1, r6; bl #0x%(title)x; mov r2, r0; movs r0, #1; strd r0, r0, [sp]; movs r0, #%(x)d + 22; add.w r1, sb, #17; mov.w r3, #-1; bl #0x%(h)x
        add.w r5, r5, #0x3e0; add.w sl, sb, #51
    ln: movs r6, #0; add r7, sp, #12
    ch: ldrb r0, [r5]; cmp r0, #0; beq out; cmp r0, #10; beq out; cmp r0, #0x81; blt one; ldrb r1, [r5, #1]; strb r0, [r7], #1; strb r1, [r7], #1; adds r5, #2; b lim
    one: strb r0, [r7], #1; adds r5, #1
    lim: adds r6, #1; cmp r6, #30; blt ch
    out: movs r0, #0; strb r0, [r7]; movs r1, #1; strd r0, r1, [sp]; movs r0, #%(x)d + 22; mov r1, sl; add r2, sp, #12; mov.w r3, #-1; bl #0x%(h)x
        add.w sl, sl, #32; ldrb r0, [r5]; cmp r0, #0; beq fin; cmp r0, #10; bne ln; adds r5, #2; b ln
    fin: mov r0, r8; bl #0x%(frame)x; add sp, #80; pop.w {r4,r5,r6,r7,r8,sb,sl,pc}
    """.replace("#%(x)d + 728", "#912").replace("#%(x)d + 22", "#206") % dict(links=links, h=hstr, x=184, frame=frame, title=p.word_title), "dictionary: pop-up")
    p.org(0x810A795E, "mov r0, r6; ldr.w r1, [r6, #0x2d0]; ldrsh.w r2, [sp, #0x10]; add.w r3, r6, #0x3d0; bl #0x%x; b.w #0x810a7a3e" % pop, drop=True, note="bubble: dictionary pop-up")
    p.org(0x810A9BA6, "ldr r0, [sp, #0x98]; ldr.w r1, [r0, #0x480]; ldrsh.w r2, [sp, #0x10]; addw r3, r0, #0x574; bl #0x%x; b.w #0x810a9eac" % pop, drop=True, note="narration: dictionary pop-up")


def log(p, hstr, fill, frame):
    """Text log. The original gives an entry one 44 pixel column for the name and one for each line, and pages scroll sideways.
    Paging and selection are unchanged; only the drawing turns the column of the name into a row (44 pixels across = 24 down).
    Name at the left, lines beside it 28 pixels apart, so an entry is never taller than its columns.
    Entry record (0x2EC bytes at 0x81308AC0): name +0, voice +0x5C, lines +0x60 / text +0x104, second part +0x1A4 / +0x248; 32 bytes a line."""
    p.org(0x810ACEB8, "b.w #0x810acebc", note="text log")                 # target set below, once the code has a place
    row = p.code("mov.w r1, #792; subs r0, r1, r0; movw r1, #35747; muls r0, r1, r0; asrs r0, r0, #16; adds r0, #46; bx lr", "log: column to row")     # an entry scrolled into view stops at x = 854, which is y = 12
    # r0 x, r1 y, r2 width. The game's glow sprite only stretches downwards, so use the dictionary's highlight: soft fill, pulsing outline
    pill = p.code("""
        push {r4,lr}; sub sp, #8; strh.w r0, [sp]; strh.w r1, [sp, #2]; add r0, r2; strh.w r0, [sp, #4]; adds r1, #33; strh.w r1, [sp, #6]
        mov r0, sp; bl #0x%x; mov r0, sp; bl #0x%x; add sp, #8; pop {r4,pc}
    """ % (fill, frame), "log: selected name")
    area = p.rodata(struct.pack("<4h", 44, 10, 916, 476), "log: visible area")      # screen coordinates; the container clips to the old column
    draw = p.code("""
        push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; sub sp, #44; mov fp, r0
        @r4,0x%(area)x
        mov r0, r4; bl #0x810c1b2a; bl #0x810c20e4; mov r0, r4; bl #0x810c1b7c; mov r0, fp; add r1, sp, #8; bl #0x810b817a
        ldr.w r0, [fp, #0x20]; movw r2, #0x2ec; mul r0, r2, r0
        @r4,0x81308ac0
        add r4, r0; ldrsh.w r0, [sp, #8]; ldr r1, [r4, #0x60]; ldr.w r2, [r4, #0x1a4]; add r1, r2; movs r2, #44; mla r0, r1, r2, r0; bl #0x%(row)x
        mov r6, r0; movs r0, #1; movs r1, #0; strd r0, r1, [sp]; movs r0, #%(nx)d; mov r1, r6; mov r2, r4; mov.w r3, #-1; bl #0x%(h)x
        mov r7, r0; add.w r0, r6, #28; cmp.w r0, #%(vis)d; bhs text
        ldr.w r1, [fp, #0xc]; tst.w r1, #0x100; beq name; ldr.w r0, [fp, #4]; ldr r1, [r0]; ldr r1, [r1, #0x14]; blx r1; cmp r0, #0; beq name
        movs r0, #%(nx)d - 10; subs r1, r6, #3; mvn r2, #%(pw)d; add r2, r7; bl #0x%(pill)x
    name: movs r0, #1; strd r0, r0, [sp]; movs r0, #%(nx)d; mov r1, r6; mov r2, r4; mov.w r3, #-1; bl #0x%(h)x
    text: add.w sl, r7, #14; cmp.w sl, #%(tx)d; bge t1; mov.w sl, #%(tx)d
    t1: ldr r0, [r4, #0x5c]; adds r1, r0, #2; beq t2; movw r1, #50000; cmp r0, r1; blt t3
    t2: add.w sl, sl, #28
    t3: movs r5, #0; ldr r7, [r4, #0x60]; add.w r8, r4, #0x104
    line: cmp r7, #0; ble part; add.w r0, r6, #28; cmp.w r0, #%(vis)d; bhs skip
        add r0, sp, #8; mov r1, r8; movs r2, #32; blx #0x811668c0; movs r0, #0; strb.w r0, [sp, #40]
        movs r1, #1; strd r0, r1, [sp]
        @r3,0x811c4864
        ldr r3, [r3, #8]; mov r0, sl; mov r1, r6; add r2, sp, #8; bl #0x%(h)x
    skip: adds r6, #28; add.w r8, r8, #32; subs r7, #1; b line
    part: cmp r5, #0; bne end; movs r5, #1; ldr.w r7, [r4, #0x1a4]; add.w r8, r4, #0x248; b line
    end: add sp, #44; pop.w {r4,r5,r6,r7,r8,sb,sl,fp,pc}
    """ .replace("#%(nx)d - 10", "#%d" % (LOG_X - 10)) % dict(row=row, h=hstr, pill=pill, nx=LOG_X, tx=LOG_TX, vis=506, area=area, pw=LOG_X - 21), "log: entry")
    p.org(0x810ACEB8, "b.w #0x%x" % draw, note="text log")
    # input, for this window only: up / down do the same as right / left (older / newer), and a tap is tested against the row that was drawn
    keys = p.code("""
        mov r8, r7; ldr r0, [r8, #-0x38]
        @r1,0x811b89c0
        cmp r0, r1; bne kx; orr r5, r5, #0x40; orr r6, r6, #0x10
    kx: bx lr
    """, "log: up and down")
    p.org(0x81157F68, "bl #0x%x; nop" % keys, note="log: up and down select")
    keys = p.code("""
        ldr r0, [r4, #-0x38]
        @r1,0x811b89c0
        cmp r0, r1; beq ky; ldr r0, [r4, #0xc]; ands r0, r0, #0x2000; bx lr
    ky: movs r0, #1; bx lr
    """, "log: no vertical movement")
    p.org(0x81157FAA, "bl #0x%x; nop" % keys, note="log: up and down are used for selection")
    # points outside the log are refused first: with nothing touching the screen the game seems to ask with (0,0), which a half-hidden top row would take
    hit = p.code("""
        ldr r2, [r0]
        @r3,0x811b8994
        cmp r2, r3; beq mine; push {r4,r5,r6,lr}; sub sp, #0x20; b.w #0x810b82a8
    mine: push {r4,r5,r6,lr}; sub sp, #8; mov r4, r0; mov r5, r1; mov r1, sp; bl #0x810b817a
        ldr r0, [r4, #0x20]; movw r2, #0x2ec; mul r0, r2, r0
        @r1,0x81308ac0
        add r1, r0; ldr r6, [r1, #0x60]; ldr.w r2, [r1, #0x1a4]; add r6, r2; movs r2, #44; ldrsh.w r0, [sp]; mla r0, r6, r2, r0; bl #0x%x
        cmp r6, #1; it lt; movlt r6, #1; rsb r6, r6, r6, lsl #3; lsls r6, r6, #2; add r6, r0; adds r6, #10; subs r0, #10
        ldrsh.w r1, [r5]; subs r1, #44; cmp.w r1, #872; bhs miss
        ldrsh.w r1, [r5, #2]; sub.w r2, r1, #10; cmp.w r2, #466; bhs miss
        cmp r1, r0; blt miss; cmp r1, r6; bge miss; movs r0, #1; b hx
    miss: movs r0, #0
    hx: add sp, #8; pop {r4,r5,r6,pc}
    """ % row, "log: touch test")
    p.org(0x810B82A4, "b.w #0x%x" % hit, note="log: touch follows the rows")
    # the two glints at the ends of the glow
    glint = p.code("push {lr}; bl #0x%x; add.w r1, r0, #12; movs r0, #%d; strh.w r1, [fp, #0xe]; strh.w r0, [fp, #0xc]; pop {pc}" % (row, LOG_X - 8), "log: glint position")
    p.org(0x810A44D6, "bl #0x%x; rsbs.w r8, r2, #0" % glint, size=20, note="log: first glint")
    p.org(0x810A456E, """
        mov r2, r0; sub sp, #8; movs r0, #1; movs r1, #0; strd r0, r1, [sp]; movs r0, #%d; movs r1, #0; mov.w r3, #-1; bl #0x%x; add sp, #8
        lsls r0, r0, #1; movw r1, #0x5556; movt r1, #0x5555; smull r1, r0, r1, r0; ldrh.w r1, [fp, #2]; orr.w r0, r0, r1, lsl #16; mov r1, sl
    """ % (LOG_X + 8, hstr), size=0x810A45AA - 0x810A456E, note="log: second glint")


def prompts(p, hstr):
    """'Circle: yes, cross: no' prompts: the narrow card becomes the normal box, the answers go on the last (empty) line of the text.
    The caption routine has just stored the place of that line in +0x458 / +0x45c."""
    p.org(0x810ACD0A, "b.w #0x810a4fec", note="prompt: normal box instead of the card")
    p.org(0x810AC504, "movs r2, #18", note="prompt: answers of up to 17 cells instead of 8 (room for 20; the second text at +0x482 is only used by the other kind of prompt)")
    p.org(0x810ACA5E, """
        ldr.w r5, [r4, #0x458]; ldr.w r6, [r4, #0x45c]; uxth r0, r5; orr.w r0, r0, r6, lsl #16
        str.w r0, [r4, #0x4c8]; add.w r1, r0, #0x220000; adds r1, #100; str.w r1, [r4, #0x4cc]
        add.w r1, r0, #110; str.w r1, [r4, #0x4d0]; add.w r1, r1, #0x220000; adds r1, #110; str.w r1, [r4, #0x4d4]
        movs r0, #0; movs r1, #1; strd r0, r1, [sp]; mov r0, r5; mov r1, r6; add.w r2, r4, #0x470; mov.w r3, #-1; bl #0x%x
    """ % hstr, drop=True, size=0x70, note="prompt: answers on one line")


    # the "return to title" prompt has its own fixed touch areas at +0x4dc / +0x4e4; its two users now read the ones computed above
    for at, reg, off in ((0x810544CC, "r6", 0xBA8), (0x810544D0, "r5", 0xBA0), (0x8105617A, "r0", 0x4CC), (0x810561A2, "r0", 0x4D4)):
        p.org(at, "addw %s, sp, #0x%x" % (reg, off), note="title prompt: touch areas")


def horizontal(p, pool):
    """Rewrite of the game's horizontal text routine 0x810c4ac4(position, divisor, factor, colour, [text], [palette]):
    English is proportional; Japanese, icons and half-width digits are drawn as before (28 or 14 units, scaled by factor / divisor)."""
    n = p.org(0x810C4AC4, """
        ENTRY
        push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; sub sp, #28
        ldr r6, [sp, #64]; str r3, [sp, #8]; mov r7, r0; mov sb, r1; mov r8, r2; movs r4, #0; movs r5, #0
        @r0,0x811c4ca0
        ldr.w sl, [r0]; add.w sl, sl, #0x1000
    next: ldrb r0, [r6], #1; cmp r0, #0; beq.w done; cmp r0, #10; bne a1; adds r5, #28; movs r4, #0; b next
    a1: cmp r0, #0x20; blt next; cmp r0, #0x81; blt.w half; cmp r0, #0xA0; blt two; cmp r0, #0xE0; blt.w half
    two: ldrb r1, [r6]; cmp r1, #0; beq.w done; adds r6, #1; orr.w r2, r1, r0, lsl #8
        movw r3, #0x8840; subs r3, r2, r3; cmp r3, #0x5F; bhs n5; adds r3, #0x20; bl glyph; b next
    n5: add.w r3, sl, r0; ldrb.w r3, [r3]; cbz r3, nm; subs r3, #1; add.w r3, r1, r3, lsl #8
        add.w r3, sl, r3, lsl #1; ldrh.w r3, [r3, #OFFS]; cbz r3, full
        movw fp, #POOL; add fp, sl; add fp, r3
    ch: ldrb r3, [fp], #1; cmp r3, #0; beq next; bl glyph; b ch
    nm: cmp r1, #0x40; bhs full; bl #NAMES; b ch
    full: orr.w r2, r0, r1, lsl #8; bl subst; movs r3, #28; bl put; b next
    half: str r0, [sp, #16]; movs r1, #14; bl rect; mov r0, sp; ldr r1, [sp, #8]; ldr r2, [sp, #16]; sxtb r2, r2; ldr r3, [sp, #68]; bl #0x810c3e84
        cbnz r0, h1; ldr r0, [sp, #16]; sxtb r0, r0; bl #0x810bac58; ldrh r2, [r0]; bl subst; mov r0, sp; ldr r1, [sp, #8]; ldr r3, [sp, #68]; bl #0x810c40b8
    h1: adds r4, #14; b next
    subst: movs r1, #23
        @r3,0x8119855a
    s1: ldrh r0, [r3], #4; cmp r0, r2; beq s2; subs r1, #1; bne s1; bx lr
    s2: ldrh r2, [r3, #-2]; bx lr
    glyph: add.w r2, sl, r3; ldrb.w r1, [r2, #WIDS]; adds r3, #0x20; lsls r2, r3, #8; orr r2, r2, #0x88; mov r3, r1
    put: str.w lr, [sp, #20]; str r2, [sp, #16]; str r3, [sp, #12]; movs r1, #28; bl rect
        mov r0, sp; ldr r1, [sp, #8]; ldr r2, [sp, #16]; ldr r3, [sp, #68]; bl #0x810c40b8
        ldr r3, [sp, #12]; add r4, r3; ldr.w lr, [sp, #20]; bx lr
    rect: push {r1, lr}; mov r0, r4; movs r1, #0; bl scale; strh.w r0, [sp, #8]; ldr r0, [sp]; add r0, r4; movs r1, #0; bl scale; strh.w r0, [sp, #12]
        mov r0, r5; movs r1, #2; bl scale; strh.w r0, [sp, #10]; add.w r0, r5, #28; movs r1, #2; bl scale; strh.w r0, [sp, #14]; pop {r1, pc}
    scale: push {r1, lr}; ldrsh.w r2, [r8, r1]; mul r0, r2, r0; ldrsh.w r1, [sb, r1]; bl #0x81157d10
        pop.w {r1, lr}; ldrsh.w r2, [r7, r1]; add r0, r2; bx lr
    done: add sp, #28; pop.w {r4,r5,r6,r7,r8,sb,sl,fp,pc}
    """.replace("ENTRY", "" if "--tracedraw" in sys.argv else "b.w #0x%x" % turn.digits(p, 0x810C4AC8)).replace("NAMES", "0x%x" % p.names).replace("OFFS", str(OFF - TAB)).replace("POOL", str(pool - TAB)).replace("WIDS", str(WID - TAB - 0x20)), drop=True, note="horizontal text: proportional English")
    end = 0x810C4AC4 + n; assert end <= 0x810C4DBE; p.cave(end, 0x810C4DBE, "horizontal text: rest of the old routine")


def choices(p, hstr):
    """Choices: a list of horizontal bars instead of vertical cards. In the drawing function [sp+0x14c] is the choice number."""
    N = 0x14C; shift = lambda a: "@%s,0x%x\n ldr %s, [%s]" % (a, p.updown, a, a)
    # once per frame: below the bubble if that stands at the top; the touch areas follow
    look = p.far("""
        ldr r0, [sp, #0x12c]; push.w {r0,r1,r2,r4,r5,r6,r7,lr}
        @r1,0x%x
        ldr r2, [r1, #4]; movs r4, #0; str r4, [r1, #4]; cbz r2, same; cmp r2, #1; it eq; moveq r4, #%d; str r4, [r1]
    same: ldr r4, [r1]; addw r4, r4, #%d; ldr.w r5, [r0, #0x218]; cmp r5, #8; bgt end; addw r6, r0, #0x24c
    next: cmp r5, #0; ble end; lsls r1, r4, #16; adds r1, #%d; str r1, [r6]; add.w r2, r1, #0x%x; addw r2, r2, #%d; str r2, [r6, #4]; adds r6, #8; adds r4, #%d; subs r5, #1; b next
    end: pop.w {r0,r1,r2,r4,r5,r6,r7,lr}; ldr.w r3, [r0, #0x220]; b.w #0x810ab094
    """ % (p.updown, P_DOWN, PY, PX, PH - 6 << 16, PW - 6, PSTEP), "choice: above or below")
    p.org(0x810AB08E, "b.w #0x%x" % look, size=6, note="choice: above or below")
    # selection by up / down (left / right follow the same order), touch areas
    for va in (0x810AA5EE, 0x810AA9B8, 0x810AAE44): p.org(va, "movs r1, #0x90", note="choice: up or left = previous")
    for va in (0x810AA702, 0x810AA9CC, 0x810AAE56): p.org(va, "movs r1, #0x60", note="choice: down or right = next")
    p.org(0x810AA296, "movw r2, #%d" % PY, note="choice: touch areas"); p.org(0x810AA2D2, "adds r2, #%d" % PSTEP)
    p.org(0x810AA2AE, "lsls r1, r2, #16; adds r1, #%d; str.w r1, [lr]; add.w r0, r1, #0x%x; addw r0, r0, #%d; str.w r0, [lr, #4]" % (PX, PH - 6 << 16, PW - 6), size=30, note="choice: touch areas")

    # text: two rows of up to 13 cells; a single row is centred
    p.org(0x810AB286, "b.w #0x810aba24", note="choice: text")
    p.cave(0x810AB28A, 0x810AB3B8, "choice: old vertical text")
    draw = p.code("""
        ldr r4, [sp, #0x14c]; ldr r5, [sp, #0x12c]; ldr r6, [sp, #0x13c]; add r5, r6
        movs r0, #%d; mul r7, r4, r0
        %s
        add r7, r0; adds r7, #%d; ldrb.w r0, [r5, #0x132]; cbnz r0, two; adds r7, #%d
    two: add.w r5, r5, #0x116; movs r6, #2
    row: ldr r0, [sp, #0x128]; movs r1, #1; strd r0, r1, [sp]; movs r0, #%d; mov r1, r7; mov r2, r5; mov r3, r8; bl #0x%x
        adds r5, #28; adds r7, #%d; subs r6, #1; bne row; b.w #0x810ab3b8
    """ % (PSTEP, shift("r0"), PY + 6, PLH // 2, PX + 24, hstr, PLH), "choice text")
    p.org(0x810ABA20, "mov r8, r6; b go; mov.w r8, #-1; go: b.w #0x%x" % draw, drop=True, note="choice: text")     # fading in / ready
    p.cave(0x810ABA2C, 0x810ABACE, "choice: old vertical text")

    # bar and selection glow: replace the rectangle (x0 y0 x1 y1 at r1) before the quad is drawn
    def quad(x, y, w, h, note):
        return p.code("""
            push {r4,r5,r6,lr}; ldr r4, [sp, #%d]; movs r5, #%d; mul r4, r5, r4
            %s
            add r4, r5
            @r5,0x8347839c
            ldrsh.w r6, [r5, #2]; add r4, r6; adds r4, #%d; ldrsh.w r5, [r5]; adds r5, #%d
            strd r5, r4, [r1]; addw r5, r5, #%d; adds r4, #%d; strd r5, r4, [r1, #8]
            pop.w {r4,r5,r6,lr}; b.w #0x811584d4
        """ % (N + 16, PSTEP, shift("r5"), y, x, w, h), note)
    bar = quad(PX, PY, PW, PH, "choice bar"); glow = quad(PX - PM, PY - PM, PW + 2 * PM - 6, PH + 2 * PM - 6, "choice glow")
    for va in (0x810AB282, 0x810AB6AA, 0x810ABA1C): p.org(va, "bl #0x%x" % bar, note="choice: bar")
    p.org(0x810AB59A, "bl #0x%x" % glow, note="choice: glow")

    # the two thin outlines of the selected bar (rectangle of 16-bit values at r0)
    line = p.code("""
        push {r4,r5,r6,lr}; ldr r4, [sp, #%d]; movs r5, #%d; mul r4, r5, r4; adds r4, #%d
        %s
        add r4, r6; ldrh r6, [r0, #2]; subs r6, #28; add r4, r6
        add.w r5, r6, #%d; strh r5, [r0]; strh r4, [r0, #2]; movw r5, #%d; subs r5, r5, r6; strh r5, [r0, #4]; lsls r6, r6, #1; subs r4, r4, r6; adds r4, #%d; strh r4, [r0, #6]
        pop.w {r4,r5,r6,lr}; b.w #0x8115f958
    """ % (N + 16, PSTEP, PY, shift("r6"), PX - 1, PX + PW - 7, PH - 7), "choice outline")
    for va in (0x810AB6D2, 0x810AB6F6): p.org(va, "bl #0x%x" % line, note="choice: outline")

    # sparkles: upper left and lower right corner of the bar (3D units: 2/3 of a pixel from the screen centre, y up)
    fx = p.code("""
        push {r1,r2,r3,lr}; ldr r1, [sp, #%d]; movs r2, #%d; mul r1, r2, r1
        %s
        add r1, r2
        rsb.w r2, r1, #%d; vmov s17, r2; sub.w r2, r2, #%d; vmov s21, r2; mvn r2, #%d; vmov s16, r2; movw r2, #%d; vmov s20, r2
        movw r2, #0xaaab; movt r2, #0x3f2a; vmov s1, r2
        vcvt.f32.s32 s16, s16; vcvt.f32.s32 s17, s17; vcvt.f32.s32 s20, s20; vcvt.f32.s32 s21, s21
        vmul.f32 s16, s16, s1; vmul.f32 s17, s17, s1; vmul.f32 s20, s20, s1; vmul.f32 s21, s21, s1
        pop.w {r1,r2,r3,lr}; vstmia r0, {d10, d11}; bx lr
    """ % (N + 16, PSTEP, shift("r2"), 272 - PY, PH - 6, 480 - PX - 70 - 1, PX + PW - 76 - 480), "choice sparkles")
    p.org(0x810AB746, "bl #0x%x" % fx, note="choice: sparkle positions"); p.org(0x810AB770, "nop.w")


def finder(p):
    """The look-up of English titles, used by several parts."""
    # r3 = title number -> ip = English string, or 0; changes nothing else
    find = p.code("""
        push {r0,r1,r2,lr}; mov.w ip, #0; movw r0, #1091; cmp r3, r0; bhs none
        @r0,0x811c4ca0
        ldr r0, [r0]; add.w r0, r0, #0x1000; ldr r1, [r0]; cbz r1, none; add r0, r1; ldrh.w r1, [r0, r3, lsl #1]; cbz r1, none; add.w ip, r0, r1
    none: pop {r0,r1,r2,pc}
    """, "titles: look up")
    p.find = find


def titles(p, fit):
    """English titles of linked words, items and skills, and the default heroine name, in event text only.
    The table (titles.py) follows the chunk pool; its offset is the first word of the lead map (lead bytes start at 0x81, so that part is free)."""
    find = p.find
    # title of a word (r1 = number) for the pop-up
    t = p.code("""
        cmp r1, #0; blt orig; cmp.w r1, #1000; bge orig
        push {r3,lr}; mov r3, r1; bl #0x%x; pop.w {r3,lr}; cmp.w ip, #0; beq orig; mov r0, ip; bx lr
    orig: b.w #0x81049bd0
    """ % find, "titles: pop-up title")
    p.word_title = t                                                       # the dictionary pop-up below calls this
    # Only English records get English words, because text that is still Japanese is often drawn vertically. The build writes their words as
    # MARK (0x2000) + number. The token reader (r1 = number) returns the English title for those, and an empty string for the own-name mark.
    empty = p.rodata(bytes(4), "titles: empty string"); eng = p.bss(4)
    w = p.code("""
        cmp.w r1, #0x2000; bge en
    orig: b.w #0x81049866
    en: sub.w r1, r1, #0x2000; movw r3, #1999; cmp r1, r3; beq mark
        push {r3,lr}; mov r3, r1; bl #0x%x; pop.w {r3,lr}; cmp.w ip, #0; beq orig; mov r0, ip; bx lr
    mark:
        @r0,0x%x
        bx lr
    """ % (find, empty), "titles: word in an English record")
    p.org(0x810386B8, "bl #0x%x" % w, note="titles: word in an English record")
    # The game copies words and written name plates with its formatted print, which stops at English codes (invalid as Shift-JIS). Plain bounded copy:
    # r0 = target, r1 = size, r2 = string
    cp = p.code("""
        push {r4,lr}; subs r1, #1; movs r3, #0
    next: ldrb r4, [r2, r3]; cmp r3, r1; it hs; movhs r4, #0; strb r4, [r0, r3]; adds r3, #1; cmp r4, #0; bne next
        pop {r4,pc}
    """, "copy text")
    for x in (0x810386C4, 0x81039AA8, 0x81039AC0): p.org(x, "bl #0x%x" % cp, note="copy text: word, name plate")
    # append to the message (r1 = string, r2 = cell id): the ids of those words arrive as 9000 + 0x2000 + number and become 30000 + length * 1000 + number;
    # after the own-name mark the default heroine name is replaced once
    a = p.code("""
        push.w {r3,lr}; movw r3, #17192; subs r3, r2, r3; blt name; cmp.w r3, #1000; blt word; movw ip, #1999; cmp r3, ip; bne name
        @r3,0x%x
        movs r2, #1; str r2, [r3]; pop {r3,pc}
    word: mov.w ip, #0
    len: ldrb.w r2, [r1, ip]; cbz r2, got; add.w ip, ip, #2; b len
    got: movs r2, #0; mov.w r2, #500; mul r2, r2, ip; add r2, r3; movw r3, #30000; add r2, r3; b go
    name:
        @ip,0x812eb016
        movw r3, #0x748f; movt r3, #0xfa93; cmp r1, ip; beq own; add.w ip, ip, #8; cmp r1, ip; bne go; movw r3, #0x5d96; movt r3, #0xfc94
    own: push {r0,r2}
        @r0,0x%x
        ldr r2, [r0]; cbz r2, no; movs r2, #0; str r2, [r0]; ldrh r0, [r1]; ldrh r2, [r1, #2]; orr.w r0, r0, r2, lsl #16; cmp r0, r3; bne no; ldrb r2, [r1, #4]; cbnz r2, no
        uxth r3, r3; movw r0, #0x748f; subs r0, r3, r0; it ne; movne r0, #1; add.w r3, r0, #1000; bl #0x%x; cmp.w ip, #0; it ne; movne r1, ip
    no: pop {r0,r2}
    go: pop.w {r3,lr}; push.w {r4,r5,r6,r7,r8,sb,sl,fp,lr}; b.w #0x810391d8
    """ % (eng, eng, find), "titles: append")
    p.org(0x810391D4, "b.w #0x%x" % a, note="titles: append to message")
    # speaker names for the text log and text name plates: table entry 1002 + speaker number; a default heroine is "Nozomi", other names stay as typed
    for orig, last, sites in ((0x81049866, 12, (0x810A3C6E, 0x810A3FC8)), (0x81049D7C, 87, (0x810A3CA8, 0x810A400A, 0x810A55C2, 0x810A6CD8, 0x810A8AA4)), (0x8104A1D2, 87, (0x810A55F6, 0x810A8AD4))):
        g = p.code("""
            push {r3,lr}; mov.w ip, #0; cmp r1, #%d; bhi old; addw r3, r1, #1002; bl #0x%x; cmp.w ip, #0; beq old; mov r0, ip; pop {r3,pc}
        old: pop.w {r3,lr}; b.w #0x%x
        """ % (last, find, orig), "log: speaker name")
        for x in sites: p.org(x, "bl #0x%x" % g, note="log: speaker name")
    h = p.code("""
        push.w {r2,r3,r4,lr}
        @r2,0x812eb016
        ldr r3, [r2]; movw r4, #0x748f; movt r4, #0xfa93; mov.w ip, #0; cmp r3, r4; bne out; ldrb r3, [r2, #4]; cmp r3, #0; bne out; ldr r3, [r2, #8]
        movw r4, #0x5d96; movt r4, #0xfc94; cmp r3, r4; bne out; ldrb r3, [r2, #12]; cmp r3, #0; bne out; movw r3, #1001; bl #0x%x
    out: pop.w {r2,r3,r4,pc}
    """ % find, "log: default heroine?"); h = name_entry.joined(p, fit, h)                                # ip = "Nozomi" or 0
    c = p.code("""
        push {r3,lr}; bl #0x%x; cmp.w ip, #0; beq cat
        @r3,0x812eb016
        cmp r1, r3; beq out; mov r1, ip
    cat: blx #0x81166820
    out: pop {r3,pc}
    """ % h, "log: heroine as second speaker")
    f = p.code("""
        push {r3,lr}; bl #0x%x; cmp.w ip, #0; beq fmt; mov r1, ip; blx #0x81166920; pop {r3,pc}
    fmt: blx #0x811668d0; pop {r3,pc}
    """ % h, "log: heroine")
    for x in (0x810A38A0, 0x810A38AE, 0x810A3DC4, 0x810A3DD2): p.org(x, "bl #0x%x" % c, note="log: heroine as second speaker")
    for x in (0x810A3B94, 0x810A3EE4): p.org(x, "bl #0x%x" % f, note="log: heroine")


if __name__ == "__main__":
    p = Program(); r = apply(p, 20); print({k: hex(v) for k, v in r.items()}, "code left", p.code_limit - p.tail)
