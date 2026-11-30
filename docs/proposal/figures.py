# Draws the proposal's figures (python docs/proposal/figures.py). Thai text needs Leelawadee UI (Windows).
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

plt.rcParams["font.family"] = ["Leelawadee UI", "Tahoma"]
OUT = Path(__file__).parent


def box(ax, x, y, w, h, title, lines, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=color, ec="#333333", lw=1.2))
    ax.text(x + w / 2, y + h - 0.22, title, ha="center", va="top", fontsize=11, weight="bold")
    for i, t in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.62 - i * 0.32, t, ha="center", va="top", fontsize=8.5)


def arrow(ax, x1, y1, x2, y2, label=""):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", lw=1.4, color="#333333"))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, label, ha="center", fontsize=8, color="#444444")


def architecture():
    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax.set_xlim(0, 12); ax.set_ylim(0, 7); ax.axis("off")
    box(ax, 0.2, 4.0, 3.4, 2.6, "เกมบน Roblox", ["ผู้เล่นจริง 1–4 คน", "ปีศาจ: rule / belief / pomcp", "บันทึก log ทุกครั้งที่ปีศาจคิด", "ผู้เล่นทุก 0.1 วินาที"], "#dbe8f5")
    box(ax, 0.2, 0.4, 3.4, 2.6, "ตัวจำลอง (Lune)", ["ผู้เล่นบอท 4 แบบ", "โค้ดปีศาจชุดเดียวกับเกม", "+ baseline สุ่ม / รู้ตำแหน่ง", "แผนที่ 2 แบบ × 200 คืน"], "#e4f1dc")
    box(ax, 4.6, 2.2, 3.0, 2.8, "ระบบหลังบ้าน", ["FastAPI + PostgreSQL", "เก็บ log รูปแบบ v2", "คำนวณความแม่นของความเชื่อ", "ฝึก opponent model", "โมดูลสถิติ"], "#fbe7c6")
    box(ax, 8.6, 4.9, 3.2, 1.7, "หน้าเล่นซ้ำ", ["แผนผังบ้าน + ความเชื่อ", "ของปีศาจตามเวลา"], "#f3dede")
    box(ax, 8.6, 2.75, 3.2, 1.7, "หน้าเปรียบเทียบ", ["วิธี × บอท × คนจริง", "อัตราจับ, เวลารอด"], "#f3dede")
    box(ax, 8.6, 0.6, 3.2, 1.7, "หน้ารายงาน", ["สถิติ + กราฟ", "สำหรับรูปเล่ม"], "#f3dede")
    arrow(ax, 3.6, 5.3, 4.6, 4.4)
    ax.text(4.25, 5.05, "log ต่อคืน", fontsize=8, color="#444444")
    arrow(ax, 3.6, 1.7, 4.6, 2.8)
    ax.text(4.2, 1.75, "สรุป + log\nตัวอย่าง", fontsize=8, color="#444444")
    arrow(ax, 4.6, 3.6, 3.6, 4.6, "")
    ax.text(3.7, 3.55, "โมเดล\nผู้เล่น", fontsize=8, color="#444444")
    for y in (5.75, 3.6, 1.45):
        arrow(ax, 7.6, 3.6, 8.6, y)
    fig.tight_layout()
    fig.savefig(OUT / "fig-architecture.png", dpi=200)


def loop():
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.set_xlim(0, 12); ax.set_ylim(-0.9, 3.4); ax.axis("off")
    steps = [
        ("1. รับรู้", ["เสียงจากห้อง", "ห้องที่เงียบ", "ตู้ที่ว่าง"], "#dbe8f5"),
        ("2. ปรับความเชื่อ", ["particle filter", "300 อนุภาค/ผู้เล่น"], "#e4f1dc"),
        ("3. วางแผน", ["POMCP 200 รอบ", "+ opponent model"], "#fbe7c6"),
        ("4. ตัดสินใจ", ["เดินไปห้องเป้าหมาย", "เปิดตู้ / พุ่งใส่"], "#f3dede"),
    ]
    for i, (t, ls, c) in enumerate(steps):
        x = 0.2 + i * 3.0
        box(ax, x, 0.6, 2.5, 2.4, t, ls, c)
        if i < 3:
            arrow(ax, x + 2.5, 1.8, x + 3.0, 1.8)
    ax.annotate("", xy=(1.45, 0.6), xytext=(10.45, 0.6),
                arrowprops=dict(arrowstyle="->", lw=1.2, color="#777777", connectionstyle="arc3,rad=-0.12"))
    ax.text(6, -0.75, "ทำซ้ำทุก 0.5 วินาที และบันทึกทุกขั้นลง log", ha="center", fontsize=9, color="#444444")
    fig.tight_layout()
    fig.savefig(OUT / "fig-hunter-loop.png", dpi=200)


architecture()
loop()
print("ok")
