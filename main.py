import tkinter as tk
from tkinter import messagebox
import os, sys, random, math

W, H = 1280, 720
CELL = 48
BG = "#24332b"
PANEL = "#302b2a"
GOLD = "#f4c75e"
WHITE = "#fff6df"
GREEN = "#9bdc77"
RED = "#f07d70"
BLUE = "#8ec9ef"

# 사용자 표시 검은 선(오른쪽 파란 시작점 -> 굴곡을 따라 왼쪽 끝) 기준 경로 좌표
ROAD_PATH = [
    (1278, 208),
    (1245, 222),
    (1205, 250),
    (1170, 285),
    (1145, 345),
    (1090, 346),
    (1035, 344),
    (985, 340),
    (925, 326),
    (860, 312),
    (790, 298),
    (720, 289),
    (645, 286),
    (570, 285),
    (500, 287),
    (430, 296),
    (360, 306),
    (290, 315),
    (220, 323),
    (150, 329),
    (85, 335),
    (20, 342),
]

def resource_path(name):
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, name)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), name)


class Game:
    def __init__(self, root):
        self.root = root
        root.title("꼬마 수호대 - 숲의 방어선")
        root.geometry(f"{W}x{H}")
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=W, height=H, highlightthickness=0, bg=BG)
        self.canvas.pack()

        try:
            self.bg = tk.PhotoImage(file=resource_path("map_bg.png"))
        except Exception:
            self.bg = None

        self.gold = 650
        self.gems = 50
        self.lives = 20
        self.wave = 1
        self.max_wave = 15
        self.phase = "battle"
        self.speed = 1
        self.selected = "1x1"
        self.towers = []
        self.units = []
        self.enemies = []
        self.projectiles = []
        self.spawn_queue = []
        self.spawn_cooldown = 0.0
        self._hit = []

        self.buildings = {
            "병영": {"lv": 1, "cost": 180, "desc": "병사 체력 +10%, 모집 비용 -5%"},
            "대장간": {"lv": 1, "cost": 220, "desc": "모든 포탑 공격력 +12%"},
            "연구소": {"lv": 1, "cost": 250, "desc": "타일 능력 보너스 +5%"},
            "금광": {"lv": 1, "cost": 200, "desc": "전투 종료 보상 +15%"},
            "영웅의 전당": {"lv": 1, "cost": 300, "desc": "영웅 능력 +10%"},
        }
        self.tower_specs = {
            "1x1": (80, 1, 1, 26, 150, "🛡️"),
            "1x2": (120, 1, 2, 38, 175, "🏹"),
            "2x2": (200, 2, 2, 58, 200, "💣"),
            "3x3": (400, 3, 3, 92, 240, "🔥"),
        }

        self.spawn_wave()
        self.draw()
        self.root.bind("<Escape>", lambda e: self.show_menu())
        self.root.bind("<Key-1>", lambda e: self.set_speed(1))
        self.root.bind("<Key-2>", lambda e: self.set_speed(2))
        self.root.bind("<Key-4>", lambda e: self.set_speed(4))
        self.canvas.bind("<Button-1>", self.click)
        self.root.after(60, self.tick)

    def set_speed(self, spd):
        self.speed = spd
        self.draw()

    def spawn_wave(self):
        self.enemies = []
        self.projectiles = []
        total = min(14 + self.wave * 4, 40)
        kinds = ["🐺", "🐗", "🦊"]
        self.spawn_queue = []
        for i in range(total):
            kind = kinds[i % len(kinds)] if self.wave >= 2 else "🐺"
            hp = 45 + self.wave * 14 + (15 if kind == "🐗" else 0)
            spd = 1.6 + self.wave * 0.08 + (0.35 if kind == "🦊" else 0)
            self.spawn_queue.append({
                "kind": kind,
                "hp": hp,
                "max": hp,
                "speed": spd,
                "seg": 0,
                "t": 0.0,
                "x": ROAD_PATH[0][0],
                "y": ROAD_PATH[0][1],
            })
        self.spawn_cooldown = 0.0

        if not self.units:
            preset = [
                (440, 286, "cat", "🐱"),
                (620, 286, "archer", "🏹"),
                (820, 305, "cat", "🐱"),
                (1020, 344, "knight", "🛡️"),
            ]
            for x, y, kind, icon in preset:
                self.units.append({"x": x, "y": y, "hp": 120, "kind": kind, "icon": icon, "cd": 0.0})

    def draw_top(self):
        c = self.canvas
        c.create_rectangle(14, 12, 1266, 84, fill="#302b2a", outline="#d7bd91", width=3, tags="hud")
        c.create_text(38, 32, text="🐱", font=("Segoe UI Emoji", 27), fill=WHITE, tags="hud")
        c.create_text(105, 30, text="꼬마 수호대", font=("맑은 고딕", 17, "bold"), fill=WHITE, tags="hud")
        c.create_text(105, 57, text=f"수호대 Lv.{1 + self.wave // 3}", font=("맑은 고딕", 10), fill="#e9d5b3", tags="hud")
        c.create_text(335, 32, text=f"🪙 {self.gold}", font=("맑은 고딕", 19, "bold"), fill=GOLD, tags="hud")
        c.create_text(335, 59, text=f"💎 {self.gems}  |  ❤️ {self.lives}", font=("맑은 고딕", 12, "bold"), fill="#d7a8ff", tags="hud")
        c.create_text(620, 31, text=f"⚔  웨이브 {self.wave}/{self.max_wave}", font=("맑은 고딕", 18, "bold"), fill=WHITE, tags="hud")
        c.create_rectangle(520, 51, 720, 63, fill="#514643", outline="#bba68c", tags="hud")
        c.create_rectangle(522, 53, 522 + 196 * min(1.0, self.wave / self.max_wave), 61, fill="#e9b74f", outline="", tags="hud")

        bx = 765
        for spd in (1, 2, 4):
            active = (self.speed == spd)
            col = "#8b6133" if active else "#514a49"
            self.button(bx, 24, bx + 54, 68, f"{spd}x", col, lambda s=spd: self.set_speed(s), tag="hud")
            bx += 62

        self.button(965, 19, 1062, 72, "Ⅱ 정지", "#65574e", self.pause, tag="hud")
        self.button(1070, 19, 1158, 72, "⚙ 설정", "#65574e", self.show_menu, tag="hud")
        self.button(1166, 19, 1256, 72, "▶ 다음", "#6d8a55", self.start_next, tag="hud")

    def button(self, x1, y1, x2, y2, label, color, cmd, tag="hud"):
        c = self.canvas
        c.create_rectangle(x1, y1, x2, y2, fill=color, outline="#e1c9a2", width=2, tags=tag)
        c.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=label, font=("맑은 고딕", 11, "bold"), fill=WHITE, tags=tag)
        self._hit.append((x1, y1, x2, y2, cmd))

    def draw_bottom(self):
        c = self.canvas
        c.create_rectangle(12, 600, 1268, 708, fill="#302b2b", outline="#d7bd91", width=3, tags="hud")
        c.create_text(35, 615, text="배치 / 모집 (중앙 길 주변에 포탑·캐릭터 배치)", anchor="w", font=("맑은 고딕", 10, "bold"), fill="#f6d9a7", tags="hud")
        self._hit = [h for h in self._hit if h[4].__name__ != "<lambda>"]
        items = [
            ("🐱 검사", "병사_cat", 100),
            ("🏹 궁수", "병사_archer", 120),
            ("1×1 포탑", "1x1", 80),
            ("1×2 포탑", "1x2", 120),
            ("2×2 포탑", "2x2", 200),
            ("3×3 대포", "3x3", 400),
        ]
        x = 25
        for label, key, cost in items:
            active = self.selected == key
            col = "#78633e" if active else "#514a49"
            c.create_rectangle(x, 632, x + 118, 692, fill=col, outline="#e7c879" if active else "#a99a85", width=3 if active else 1, tags="hud")
            c.create_text(x + 59, 651, text=label, font=("맑은 고딕", 11, "bold"), fill=WHITE, tags="hud")
            c.create_text(x + 59, 676, text=f"🪙 {cost}", font=("맑은 고딕", 10, "bold"), fill=GOLD, tags="hud")
            self._hit.append((x, 632, x + 118, 692, lambda k=key: self.select(k)))
            x += 125
        self.button(790, 632, 930, 692, "병력 배치", "#526c54", self.place_unit, tag="hud")
        self.button(940, 632, 1080, 692, "업그레이드", "#72583e", self.open_upgrades, tag="hud")
        self.button(1090, 632, 1255, 692, "웨이브 시작", "#8b6133", self.start_next, tag="hud")

    def draw_towers(self):
        c = self.canvas
        c.delete("towers")
        for t in self.towers:
            x, y = t["x"], t["y"]
            w, h = t["w"], t["h"]
            c.create_rectangle(x, y, x + w * CELL, y + h * CELL, fill="#665344", outline="#f6d77e", width=3, tags="towers")
            c.create_text(x + w * CELL / 2, y + h * CELL / 2, text=t["icon"], font=("Segoe UI Emoji", max(18, 12 + w * 5)), tags="towers")

    def draw_units_enemies(self):
        c = self.canvas
        c.delete("actors")
        for u in self.units:
            c.create_oval(u["x"] - 19, u["y"] - 19, u["x"] + 19, u["y"] + 19, fill="#f4e2bd", outline="#72543d", width=2, tags="actors")
            c.create_text(u["x"], u["y"], text=u["icon"], font=("Segoe UI Emoji", 22), tags="actors")

        for e in self.enemies:
            c.create_oval(e["x"] - 17, e["y"] - 17, e["x"] + 17, e["y"] + 17, fill="#51404a", outline="#e2b7a0", width=2, tags="actors")
            c.create_text(e["x"], e["y"], text=e["kind"], font=("Segoe UI Emoji", 19), tags="actors")
            ratio = max(0.0, e["hp"] / e["max"])
            c.create_rectangle(e["x"] - 20, e["y"] - 27, e["x"] + 20, e["y"] - 22, fill="#4b302d", outline="", tags="actors")
            c.create_rectangle(e["x"] - 20, e["y"] - 27, e["x"] - 20 + 40 * ratio, e["y"] - 22, fill=RED, outline="", tags="actors")

        for p in self.projectiles:
            c.create_oval(p["x"] - 5, p["y"] - 5, p["x"] + 5, p["y"] + 5, fill="#fff078", outline="#e59a24", width=1, tags="actors")

    def draw(self):
        self._hit = []
        self.canvas.delete("all")
        if self.bg:
            self.canvas.create_image(0, 0, image=self.bg, anchor="nw", tags="bg")
        else:
            self.canvas.create_rectangle(0, 0, W, H, fill="#78965b", outline="", tags="bg")
        self.draw_towers()
        self.draw_units_enemies()
        self.draw_top()
        self.draw_bottom()
        if self.phase == "upgrade":
            self.draw_upgrade_panel()
        elif self.phase == "victory":
            self.draw_result()
        elif self.phase == "menu":
            self.draw_menu()
        elif self.phase == "paused":
            self.canvas.create_rectangle(400, 260, 880, 440, fill="#302b2b", outline="#f1d59a", width=3, tags="overlay")
            self.canvas.create_text(640, 315, text="일시정지", font=("맑은 고딕", 28, "bold"), fill=WHITE, tags="overlay")
            self.button(535, 360, 745, 415, "계속하기", "#6d8a55", self.resume, tag="overlay")

    def select(self, key):
        self.selected = key
        self.draw()

    def _snap_to_grid(self, px, py, w, h):
        gx = round((px - w * CELL / 2) / CELL) * CELL
        gy = round((py - h * CELL / 2) / CELL) * CELL
        gx = max(24, min(W - w * CELL - 24, gx))
        gy = max(96, min(H - 118 - h * CELL, gy))
        return gx, gy

    def click(self, event):
        for x1, y1, x2, y2, cmd in reversed(self._hit):
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                cmd()
                return
        if self.phase == "battle" and 90 < event.y < 595:
            if self.selected in self.tower_specs:
                cost, w, h, damage, range_, icon = self.tower_specs[self.selected]
                if self.gold < cost:
                    return
                x, y = self._snap_to_grid(event.x, event.y, w, h)
                forge_mult = 1.0 + 0.12 * (self.buildings["대장간"]["lv"] - 1)
                self.towers.append({
                    "x": x, "y": y, "w": w, "h": h,
                    "damage": damage * forge_mult, "range": range_, "icon": icon, "cd": 0.0
                })
                self.gold -= cost
                self.draw_towers()
            elif self.selected.startswith("병사_"):
                kind = self.selected.split("_", 1)[1]
                cost = 100 if kind == "cat" else 120
                if self.gold < cost:
                    return
                icon = "🐱" if kind == "cat" else "🏹"
                self.units.append({"x": event.x, "y": event.y, "hp": 120, "kind": kind, "icon": icon, "cd": 0.0})
                self.gold -= cost
                self.draw_units_enemies()

    def place_unit(self):
        if self.phase != "battle" or self.gold < 100:
            return
        self.gold -= 100
        idx = len(self.units)
        pt = ROAD_PATH[min(len(ROAD_PATH) - 1, 5 + (idx % 14))]
        self.units.append({
            "x": pt[0] + random.randint(-18, 18),
            "y": pt[1] + random.randint(-14, 14),
            "hp": 120, "kind": "cat", "icon": "🐱", "cd": 0.0
        })
        self.draw()

    def _move_enemy_along_road(self, e, step):
        while step > 0 and e["seg"] < len(ROAD_PATH) - 1:
            x1, y1 = ROAD_PATH[e["seg"]]
            x2, y2 = ROAD_PATH[e["seg"] + 1]
            dist = math.hypot(x2 - x1, y2 - y1) or 1.0
            rem = dist * (1.0 - e["t"])
            if step >= rem:
                step -= rem
                e["seg"] += 1
                e["t"] = 0.0
                e["x"], e["y"] = x2, y2
            else:
                e["t"] += step / dist
                e["x"] = x1 + (x2 - x1) * e["t"]
                e["y"] = y1 + (y2 - y1) * e["t"]
                step = 0

    def tick(self):
        if self.phase == "battle":
            steps = max(1, self.speed)
            for _ in range(steps):
                if self.spawn_queue:
                    self.spawn_cooldown -= 0.06
                    if self.spawn_cooldown <= 0:
                        self.enemies.append(self.spawn_queue.pop(0))
                        self.spawn_cooldown = max(0.35, 0.9 - self.wave * 0.03)

                alive = []
                for e in self.enemies:
                    self._move_enemy_along_road(e, e["speed"] * 1.4)
                    if e["seg"] >= len(ROAD_PATH) - 1:
                        self.lives -= 1
                    else:
                        alive.append(e)
                self.enemies = alive

                for t in self.towers:
                    t["cd"] = max(0.0, t["cd"] - 0.06)
                    if t["cd"] <= 0 and self.enemies:
                        cx = t["x"] + t["w"] * CELL / 2
                        cy = t["y"] + t["h"] * CELL / 2
                        target = min(self.enemies, key=lambda e: math.hypot(e["x"] - cx, e["y"] - cy))
                        if math.hypot(target["x"] - cx, target["y"] - cy) <= t["range"]:
                            self.projectiles.append({"x": cx, "y": cy, "target": target, "dmg": t["damage"] * 0.45})
                            t["cd"] = 0.55

                for u in self.units:
                    u["cd"] = max(0.0, u["cd"] - 0.06)
                    if u["cd"] <= 0 and self.enemies:
                        rng = 175 if u["kind"] == "archer" else 95
                        target = min(self.enemies, key=lambda e: math.hypot(e["x"] - u["x"], e["y"] - u["y"]))
                        if math.hypot(target["x"] - u["x"], target["y"] - u["y"]) <= rng:
                            self.projectiles.append({"x": u["x"], "y": u["y"], "target": target, "dmg": 14})
                            u["cd"] = 0.5

                next_p = []
                for p in self.projectiles:
                    tgt = p["target"]
                    if tgt not in self.enemies:
                        continue
                    dx, dy = tgt["x"] - p["x"], tgt["y"] - p["y"]
                    d = math.hypot(dx, dy)
                    if d < 18:
                        tgt["hp"] -= p["dmg"]
                        if tgt["hp"] <= 0 and tgt in self.enemies:
                            self.enemies.remove(tgt)
                            self.gold += 18
                    else:
                        p["x"] += dx / d * 18
                        p["y"] += dy / d * 18
                        next_p.append(p)
                self.projectiles = next_p

                if not self.enemies and not self.spawn_queue:
                    self.phase = "victory"
                    mine_bonus = 1.0 + 0.15 * (self.buildings["금광"]["lv"] - 1)
                    self.gold += int((180 + self.wave * 35) * mine_bonus)
                    self.draw()
                    break

            if self.phase == "battle":
                self.draw_units_enemies()
                self.canvas.delete("hud")
                self._hit = []
                self.draw_top()
                self.draw_bottom()

        self.root.after(60, self.tick)

    def start_next(self):
        if self.phase == "victory":
            self.wave += 1
            if self.wave > self.max_wave:
                self.phase = "upgrade"
            else:
                self.phase = "battle"
                self.spawn_wave()
        elif self.phase == "battle" and not self.enemies and not self.spawn_queue:
            self.wave += 1
            self.spawn_wave()
        else:
            self.phase = "battle"
        self.draw()

    def open_upgrades(self):
        self.phase = "upgrade"
        self.draw()

    def draw_upgrade_panel(self):
        c = self.canvas
        c.create_rectangle(230, 105, 1050, 590, fill="#332e2d", outline="#e9d09c", width=4, tags="overlay")
        c.create_text(640, 135, text="전투 정산 · 본부 성장", font=("맑은 고딕", 24, "bold"), fill=WHITE, tags="overlay")
        c.create_text(640, 169, text="전투 보상을 사용해 건물을 강화하고 다음 웨이브를 준비하세요.", font=("맑은 고딕", 11), fill="#e8d4b2", tags="overlay")
        self._hit = []
        y = 205
        for name, data in self.buildings.items():
            c.create_rectangle(270, y, 1010, y + 60, fill="#514542", outline="#9e896c", width=1, tags="overlay")
            c.create_text(295, y + 18, text=name, font=("맑은 고딕", 14, "bold"), fill=WHITE, anchor="w", tags="overlay")
            c.create_text(295, y + 42, text=data["desc"], font=("맑은 고딕", 9), fill="#d9c8aa", anchor="w", tags="overlay")
            c.create_text(730, y + 29, text=f"Lv.{data['lv']}", font=("맑은 고딕", 13, "bold"), fill=GOLD, tags="overlay")
            self.button(820, y + 9, 990, y + 51, f"강화 🪙 {data['cost']}", "#79613b", lambda n=name: self.upgrade(n), tag="overlay")
            y += 70
        self.button(500, 555, 780, 580, "다음 웨이브 준비", "#66824f", self.leave_upgrade, tag="overlay")

    def upgrade(self, name):
        b = self.buildings[name]
        if self.gold >= b["cost"]:
            self.gold -= b["cost"]
            b["lv"] += 1
            b["cost"] = int(b["cost"] * 1.55)
            if name == "금광":
                self.gold += b["lv"] * 25
            self.draw()
        else:
            messagebox.showinfo("골드 부족", "전투를 더 진행하거나 보상을 모아주세요.")

    def leave_upgrade(self):
        self.phase = "battle"
        if self.wave > self.max_wave:
            self.wave = 1
        self.spawn_wave()
        self.draw()

    def draw_result(self):
        c = self.canvas
        c.create_rectangle(400, 250, 880, 470, fill="#342f2e", outline="#f0d59a", width=4, tags="overlay")
        c.create_text(640, 290, text="웨이브 클리어!", font=("맑은 고딕", 27, "bold"), fill=GOLD, tags="overlay")
        c.create_text(640, 340, text=f"보상  🪙 {180 + self.wave * 35}", font=("맑은 고딕", 17, "bold"), fill=WHITE, tags="overlay")
        c.create_text(640, 375, text="병사와 포탑을 정비하고 다음 전투를 준비하세요.", font=("맑은 고딕", 11), fill="#e8d4b2", tags="overlay")
        self._hit = []
        self.button(475, 410, 640, 455, "건물 업그레이드", "#80623d", self.open_upgrades, tag="overlay")
        self.button(655, 410, 805, 455, "다음 웨이브", "#66824f", self.start_next, tag="overlay")

    def pause(self):
        self.phase = "paused"
        self.draw()

    def resume(self):
        self.phase = "battle"
        self.draw()

    def show_menu(self):
        self.phase = "menu"
        self.draw()

    def draw_menu(self):
        self.canvas.create_rectangle(400, 250, 880, 470, fill="#342f2e", outline="#f0d59a", width=4, tags="overlay")
        self.canvas.create_text(640, 300, text="설정", font=("맑은 고딕", 25, "bold"), fill=WHITE, tags="overlay")
        self._hit = []
        self.button(520, 360, 760, 420, "게임으로 돌아가기", "#66824f", self.resume, tag="overlay")


root = tk.Tk()
Game(root)
root.mainloop()
