# Builds the CSS 491 proposal slides (.pptx) in the seniors' deck style:
# light grey background, dark headings, deep-blue label boxes, blue page-number circle.
# Usage: python build-slides.py <images dir> <out.pptx>
import sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image

IMG, OUT = Path(sys.argv[1]), sys.argv[2]
PX = 6350  # EMU per px on a 1920x1080 canvas
BG, INK, MUTED, BLUE = RGBColor(0xF5, 0xF5, 0xF5), RGBColor(0x1A, 0x1A, 0x1A), RGBColor(0x55, 0x55, 0x55), RGBColor(0x0B, 0x3F, 0xA8)
HEAD, BODY = "Kanit", "Sarabun"

prs = Presentation()
prs.slide_width, prs.slide_height = Emu(1920 * PX), Emu(1080 * PX)
blank = prs.slide_layouts[6]
n = 0


def px(*v):
    return [Emu(int(x * PX)) for x in v]


def text(s, x, y, w, h, t, size=32, font=BODY, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(*px(x, y, w, h))
    tf = tb.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    for i, line in enumerate(t if isinstance(t, list) else [t]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(size * 0.45)
        r = p.add_run()
        r.text = line
        r.font.size, r.font.name, r.font.bold, r.font.color.rgb = Pt(size), font, bold, color
    return tb


def label(s, x, y, w, t, size=30):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, *px(x, y, w, 64))
    b.fill.solid(); b.fill.fore_color.rgb = BLUE; b.line.fill.background()
    tf = b.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = t
    r.font.size, r.font.name, r.font.bold, r.font.color.rgb = Pt(size), HEAD, False, RGBColor(255, 255, 255)


def pic(s, name, x, y, w=None, h=None):
    iw, ih = Image.open(IMG / name).size
    if w and h:  # fit inside box, centered
        k = min(w / iw, h / ih); x, y, w, h = x + (w - iw * k) / 2, y + (h - ih * k) / 2, iw * k, ih * k
    elif w:
        h = w * ih / iw
    else:
        w = h * iw / ih
    s.shapes.add_picture(str(IMG / name), *px(x, y, w, h))


def slide(title=None, src=None):
    global n
    s = prs.slides.add_slide(blank)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    if n:  # page number circle, like the seniors' deck
        c = s.shapes.add_shape(MSO_SHAPE.OVAL, *px(1808, 990, 56, 56))
        c.fill.solid(); c.fill.fore_color.rgb = BLUE; c.line.fill.background()
        tf = c.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = str(n); r.font.size, r.font.name, r.font.color.rgb = Pt(18), BODY, RGBColor(255, 255, 255)
    n += 1
    if title:
        text(s, 120, 70, 1680, 110, title, 54, HEAD, True, align=PP_ALIGN.CENTER)
    if src:
        text(s, 120, 1000, 1640, 60, src, 16, color=MUTED)
    return s


def section(t):
    s = slide()
    text(s, 0, 400, 1920, 200, t, 88, HEAD, True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def bullets(title, items, src=None, size=36):
    s = slide(title, src)
    text(s, 260, 260, 1400, 700, ["•  " + i for i in items], size)
    return s


# 1 title
s = slide()
pic(s, "kmutt-logo.png", 900, 90, h=130)
text(s, 160, 250, 1600, 300, "การออกแบบการแก้ปัญหาด้วย AI ภายใต้สถานการณ์ข้อมูลไม่สมบูรณ์: กรณีศึกษา AI ผู้ไล่ล่าที่รับรู้ได้เพียงเสียงในเกมสยองขวัญแบบ Co-op บน Roblox", 44, HEAD, True, align=PP_ALIGN.CENTER)
ln = s.shapes.add_connector(1, *px(560, 610, 1360, 610)); ln.line.color.rgb = MUTED
text(s, 220, 640, 1480, 140, "Designing AI Solutions under Partial Observability: A Case Study of a Sound-Only Pursuer in a Cooperative Roblox Horror Game", 30, align=PP_ALIGN.CENTER, color=MUTED)
text(s, 220, 840, 1480, 60, "CSS 491 Project Proposal  ภาคเรียนที่ 1/2569", 28, align=PP_ALIGN.CENTER)

# 2 people
s = slide()
text(s, 200, 150, 800, 80, "ผู้จัดทำ", 48, HEAD, True)
text(s, 200, 280, 900, 500, ["นางสาวญาณิศา คล่องแคล่ว   66090500429", "นายทินภัทร ตาคะนานันท์   66090500432", "นายณัฏฐชนม์ ชัยมะณี   66090500405"], 34)
text(s, 1150, 150, 700, 80, "อาจารย์ที่ปรึกษา", 48, HEAD, True)
text(s, 1150, 280, 700, 80, "ดร.พีระศักดิ์ อินทรไพบูลย์", 34)

section("ที่มาและความสำคัญ")
bullets("การตัดสินใจภายใต้ข้อมูลไม่สมบูรณ์", [
    "ผู้ตัดสินใจมองไม่เห็นสถานะจริง ต้องอนุมานจากหลักฐานที่ได้ทีละน้อย",
    "เช่น หุ่นยนต์กู้ภัยค้นหาผู้ประสบภัย ระบบติดตามเป้าหมายจากเซนเซอร์",
    "จัดเป็นปัญหา POMDP และปัญหาการค้นหาและไล่ล่า (Pursuit-Evasion)",
    "AI ในเกมข้อมูลซ่อน เช่น โป๊กเกอร์ ตัดสินใจได้ดีแม้ไม่เห็นข้อมูลทั้งหมด"],
    "[1] Kaelbling et al., 1998   [2] Chung et al., 2011   [35] Brown & Sandholm, 2019", 32)
s = slide("ศัตรูในเกมส่วนใหญ่ “โกง”", "[3] Hladky & Bulitko, 2008   [4] T. Thompson, The AI of Alien: Isolation")
label(s, 160, 300, 460, "ศัตรูทั่วไป"); label(s, 730, 300, 460, "Alien: Isolation"); label(s, 1300, 300, 460, "โครงงานนี้")
text(s, 160, 400, 460, 400, "รู้ตำแหน่งผู้เล่นตลอดเวลา แล้วแสร้งทำเป็นไม่รู้ ผู้เล่นรับรู้ได้และรู้สึกไม่ยุติธรรม", 30, align=PP_ALIGN.CENTER)
text(s, 730, 400, 460, 400, "มี “ผู้กำกับ” ที่รู้ตำแหน่งผู้เล่นคอยชี้ทางให้ศัตรู", 30, align=PP_ALIGN.CENTER)
text(s, 1300, 400, 460, 400, "ปีศาจใช้เฉพาะข้อมูลที่รับรู้ได้จริง ความฉลาดมาจากการอนุมานและการวางแผน", 30, align=PP_ALIGN.CENTER)

s = slide("7 Nights Hunter")
pic(s, "shot-hall.jpg", 120, 210, w=820); pic(s, "shot-ballroom.jpg", 980, 210, w=820)
text(s, 160, 720, 1600, 260, ["เกม co-op 1–4 คน เอาชีวิตรอด 7 คืน ในคฤหาสน์ 3 ชั้น 25 ห้อง",
                              "“ปีศาจตาบอด” รับรู้ได้แค่ เสียงที่ผู้เล่นทำ ห้องที่ฟังแล้วเงียบ และตู้ที่เปิดแล้วว่าง"], 32, align=PP_ALIGN.CENTER)

s = slide("ช่องว่างระหว่างตัวจำลองกับผู้เล่นจริง", "[9] Zhao et al., 2020   [34] Jakobi et al., 1995")
text(s, 260, 300, 600, 200, "97%", 140, HEAD, True, BLUE, PP_ALIGN.CENTER)
text(s, 260, 540, 600, 80, "บอทรอดคืนแรก (ตัวจำลอง)", 32, align=PP_ALIGN.CENTER)
text(s, 1060, 300, 600, 200, "4%", 140, HEAD, True, BLUE, PP_ALIGN.CENTER)
text(s, 1060, 540, 600, 80, "ผู้เล่นจริงรอดคืนแรก (ข้อมูลนำร่อง)", 32, align=PP_ALIGN.CENTER)
text(s, 260, 680, 1400, 160, "ผลในตัวจำลองอาจไม่สะท้อนพฤติกรรมมนุษย์ จึงต้องวัดช่องว่างนี้อย่างเป็นระบบ", 34, align=PP_ALIGN.CENTER)

section("วัตถุประสงค์")
s = slide("วัตถุประสงค์")
cols = [("เกม", "พัฒนาเกมให้มีคุณภาพด้านภาพ แสง เสียง บรรยากาศ พอใช้ทดลองกับผู้เล่นจริง"),
        ("AI หลายระดับ", "rule, belief, POMCP และ opponent model ที่เรียนรู้จากข้อมูล"),
        ("ระบบเก็บข้อมูล", "บันทึก log ของปีศาจและผู้เล่น พร้อมเครื่องมือดูและเปรียบเทียบ"),
        ("เปรียบเทียบ", "เทียบ AI แต่ละวิธีในตัวจำลองและกับคนจริง วัด simulation-to-real gap")]
for i, (h, b) in enumerate(cols):
    x = 110 + i * 440
    label(s, x, 320, 400, h); text(s, x, 430, 400, 400, b, 30, align=PP_ALIGN.CENTER)

section("ประโยชน์ที่จะได้รับ")
bullets("ประโยชน์ที่จะได้รับ", [
    "เกมสยองขวัญ co-op บน Roblox ที่ใช้เป็นสภาพแวดล้อมทดลอง AI ได้",
    "ระบบเก็บข้อมูลการเล่นและเครื่องมือดู log สำหรับเปรียบเทียบพฤติกรรม",
    "ผลเชิงปริมาณว่าการติดตาม การวางแผน และการรู้พฤติกรรมผู้เล่นช่วยได้เท่าใด",
    "ข้อมูลเชิงประจักษ์เรื่องช่องว่างระหว่างตัวจำลองกับผู้เล่นจริง",
    "ศัตรูในเกมที่ท้าทายโดยไม่ต้องโกง"])

section("ทฤษฎีที่เกี่ยวข้อง")
bullets("POMDP", ["องค์ประกอบ: S, A, O, T(s′|s,a), Z(o|s′,a), R(s,a)",
                  "ปีศาจเก็บ “ความเชื่อ” b(s) ว่าผู้เล่นอยู่ห้องไหน",
                  "อัปเดตด้วยกฎของเบย์: b′(s′) = η · Z(o|s′,a) · Σ T(s′|s,a) · b(s)",
                  "สถานะ = ตำแหน่งผู้เล่นบนกราฟบ้าน  การกระทำ = ห้องที่จะไป  การสังเกต = เสียง ห้องเงียบ ตู้ว่าง"],
        "[1] Kaelbling et al., 1998   [26] Russell & Norvig, 2020")
bullets("Particle Filter", ["ประมาณความเชื่อด้วย “อนุภาค” แต่ละตัวคือสมมติฐานหนึ่งข้อ",
                            "ทำนาย (ย้ายตามแบบจำลองการเคลื่อนที่) → ปรับแก้ (ให้น้ำหนักตามหลักฐาน) → resampling",
                            "เหมาะกับการแจกแจงหลายยอด ใช้ 300 อนุภาคต่อผู้เล่น"],
        "[6] Thrun et al., 2005   [20] Gordon et al., 1993   [21] Arulampalam et al., 2002")
s = slide("MCTS และ POMCP", "[7] Silver & Veness, 2010   [10] Browne et al., 2012   [14] Kocsis & Szepesvári, 2006")
steps = ["Selection", "Expansion", "Simulation", "Backpropagation"]
for i, t in enumerate(steps):
    label(s, 150 + i * 420, 280, 380, t, 24)
text(s, 260, 420, 1400, 80, "UCB1:  a* = argmax [ Q(h,a) + c · √( ln N(h) / N(h,a) ) ]", 34, align=PP_ALIGN.CENTER)
text(s, 260, 560, 1400, 400, ["•  POMCP สุ่มสถานะเริ่มจากอนุภาคในความเชื่อ แล้วจำลองไปข้างหน้า",
                              "•  200 รอบต่อการตัดสินใจ ไม่เกิน 4 ms มองไปข้างหน้า 30 วินาที",
                              "•  ลึก 4 macro-action  γ = 0.97  c = 0.5"], 32)
bullets("Opponent Model", ["ทำนายการกระทำของผู้เล่นจากข้อมูลที่สังเกตได้",
                           "8 บริบท: ในห้อง/ในที่ซ่อน × ระยะห่างจากปีศาจ 0, 1, 2, 3+ ห้อง",
                           "6 การกระทำ: อยู่นิ่ง เข้าหา หนีออก เดินด้านข้าง เข้าซ่อน ออกจากที่ซ่อน",
                           "ประเมินด้วย log-likelihood เฉลี่ยบนข้อมูล holdout"],
        "[8] Albrecht & Stone, 2018   [32] Southey et al., 2005")
bullets("ตัวชี้วัดและสถิติ", ["อัตราการจับต่อคืน และเวลารอดจนถูกจับครั้งแรก",
                             "Entropy (ความไม่แน่นอน) และ truth mass (ความเชื่อถูกแค่ไหน)",
                             "เทียบกับขอบล่าง (เดินสุ่ม) และขอบบน (รู้ตำแหน่งจริง): G = (x − x_random) / (x_oracle − x_random)",
                             "McNemar’s test, Wilson CI, Kaplan–Meier"],
        "[29] McNemar, 1947   [30] Wilson, 1927   [31] Kaplan & Meier, 1958")

section("ภาพรวมระบบ")
s = slide("สถาปัตยกรรมของระบบ"); pic(s, "fig-architecture.png", 260, 200, 1400, 780)
s = slide("วงรอบการตัดสินใจของผู้ไล่ล่า"); pic(s, "fig-hunter-loop.png", 160, 260, 1600, 600)
text(s, 260, 880, 1400, 80, "ทำงานทุก 0.5 วินาที ทุกขั้นถูกบันทึกลง log เพื่อเล่นซ้ำและวิเคราะห์", 30, align=PP_ALIGN.CENTER)

section("งานวิจัยที่เกี่ยวข้อง")
rel = [("Monte-Carlo Planning in Large POMDPs", "Silver & Veness (2010)", "POMCP รวม MCTS กับอนุภาค วางแผนใน POMDP ขนาดใหญ่ได้ด้วยตัวจำลองแบบกล่องดำ เป็นพื้นฐานของวิธีวางแผนในโครงงาน", "[7]"),
       ("Predicting Opponent Positions in FPS Games", "Hladky & Bulitko (2008)", "HSMM และ particle filter ทำนายตำแหน่งคู่ต่อสู้ใน Counter-Strike จากข้อมูลที่มนุษย์รับรู้ได้ แม่นใกล้ผู้เชี่ยวชาญ", "[3]"),
       ("A Particle Model for State Estimation in RTS Games", "Weber, Mateas & Jhala (2011)", "เรียนรู้พารามิเตอร์การติดตามจากบันทึกการเล่น ใช้ในบอท StarCraft ดีขึ้นประมาณ 10%", "[5]"),
       ("Third Eye Crime: Occupancy Maps", "Isla (2013)", "ใช้การกระจายความน่าจะเป็นของตำแหน่งผู้เล่นให้ศัตรูในเกมลอบเร้นค้นหาจากข้อมูลที่รับรู้จริง", "[17]")]
for t, a, b, r in rel:
    s = slide(None, f"{r} {a}")
    text(s, 120, 90, 1680, 90, t, 44, HEAD, True)
    label(s, 120, 230, 260, "ผู้วิจัย"); text(s, 420, 236, 1300, 64, a, 32)
    label(s, 120, 340, 260, "สาระสำคัญ"); text(s, 420, 346, 1300, 400, b, 32)
s = slide("เปรียบเทียบงานวิจัยที่เกี่ยวข้อง"); pic(s, "t1.png", 160, 220, 1600, 720)

section("แผนการดำเนินงาน")
s = slide("แผนการดำเนินงาน (พ.ย. 2569 – ก.พ. 2570)"); pic(s, "gantt1.png", 160, 190, 1600, 800)
s = slide("แผนการดำเนินงาน (มี.ค. – พ.ค. 2570)"); pic(s, "gantt2.png", 160, 200, 1600, 760)

section("ความคืบหน้างานในปัจจุบัน")
s = slide("ต้นแบบที่พัฒนาแล้ว"); pic(s, "t2.png", 160, 190, 1600, 800)
s = slide("ผลในตัวจำลอง: อัตราการจับ (%)")
pic(s, "t3.png", 160, 220, 1600, 380)
text(s, 200, 640, 1520, 330, ["•  9,600 คืน บ้าน 25 ห้อง 200 คืนต่อเงื่อนไข ใช้ seed เดียวกันทุกวิธี",
                              "•  pomcp + model ดีกว่า rule อย่างมีนัยสำคัญ (McNemar p ≤ 0.0004) ปิดช่องว่างได้ 63–81%",
                              "•  belief อย่างเดียวไม่พอ ต้องมีการวางแผนร่วมด้วย"], 30)
s = slide("Closed playtest และ opponent model รุ่นแรก")
label(s, 120, 230, 820, "Closed playtest 4 ธ.ค. 2569"); pic(s, "t4.png", 120, 320, 820, 310)
text(s, 120, 650, 820, 300, ["26 คืนที่เล่นจบ จาก 19 รอบการเล่น", "รอดคืนแรก 57% (นำร่อง 4%)"], 30)
label(s, 980, 230, 820, "Opponent model v1"); pic(s, "t5.png", 980, 320, 820, 310)
text(s, 980, 650, 820, 300, ["log-likelihood ดีกว่า uniform ชัดเจน", "ทิศการเดินยังทำนายได้ใกล้ uniform"], 30)
bullets("งานถัดไป", ["ทดลองกับผู้เล่นจริงอย่างน้อย 30 คน แบบ blind",
                     "ฝึก opponent model รุ่นใหม่ เพิ่มบริบทเสียงและสถานะภารกิจ",
                     "ปรับบอทให้ใกล้พฤติกรรมคนจริง แล้วรันชุดจำลองรอบสุดท้ายด้วย seed เดิม",
                     "สรุปผลและจัดทำรายงาน"])

s = slide()
text(s, 0, 380, 1920, 200, "ขอบคุณครับ/ค่ะ", 96, HEAD, True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0, 600, 1920, 80, "Q&A", 40, align=PP_ALIGN.CENTER, color=MUTED)

prs.save(OUT)
print("wrote", OUT, len(prs.slides), "slides")
