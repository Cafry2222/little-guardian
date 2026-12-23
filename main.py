import os
import sys
import math
import random
import tkinter as tk

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# 논리 기준 해상도 및 그리드 (원래 비율에 가까운 아담한 칸)
BASE_W = 1080
BASE_H = 680
TOP_H = 66
BOTTOM_H = 92

GRID_COLS = 10
GRID_ROWS = 6
CELL_W = 78
CELL_H = 68
GRID_X0 = (BASE_W - GRID_COLS * CELL_W) // 2
GRID_Y0 = TOP_H + 26

# 아기자기한 파스텔 & 따뜻한 나무톤 팔레트 (Tkinter 6자리 #RRGGBB 전용)
COL_BG_FALLBACK = "#dff0d8"
COL_PANEL_TOP = "#fdf7ec"
COL_PANEL_BOT = "#fdf7ec"
COL_BORDER = "#c9b393"
COL_INK = "#4a3b32"
COL_MUTED = "#857365"
COL_MINT = "#8fd3b8"
COL_APRICOT = "#f6bd85"
COL_LAVENDER = "#b8b5ff"
COL_ROSE = "#f28b9c"
COL_GRID_OUTLINE = "#ffffff"
COL_GRID_HOVER = "#ffe680"
COL_TOWER = "#6fa8dc"
COL_TOWER_RING = "#ffffff"
COL_ENEMY = "#ef7b88"
COL_PROJ = "#fff078"


def resource_path(filename: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)


class Tower:
    def __init__(self, col: int, row: int):
        self.col = col
        self.row = row
        self.x = GRID_X0 + col * CELL_W + CELL_W // 2
        self.y = GRID_Y0 + row * CELL_H + CELL_H // 2
        self.range = 185
        self.cooldown = 0.0
        self.fire_interval = 0.65
        self.damage = 24


class Enemy:
    def __init__(self, row: int, hp: float, speed: float):
        self.row = row
        self.x = GRID_X0 + GRID_COLS * CELL_W + 24
        self.y = GRID_Y0 + row * CELL_H + CELL_H // 2
        self.hp = hp
        self.max_hp = hp
        self.speed = speed
        self.radius = 15


class Projectile:
    def __init__(self, x: float, y: float, target: Enemy, damage: float):
        self.x = x
        self.y = y
        self.target = target
        self.damage = damage
        self.speed = 460.0


class LittleGuardianGame:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("꼬마수호대")
        self.root.geometry(f"{BASE_W}x{BASE_H}")
        self.root.minsize(760, 480)
        self.root.resizable(True, True)

        self.canvas = tk.Canvas(
            root,
            width=BASE_W,
            height=BASE_H,
            bg=COL_BG_FALLBACK,
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.speed_mult = 1
        self.paused = False
        self.fullscreen = False
        self.gold = 150
        self.lives = 10
        self.score = 0
        self.wave = 1
        self.spawn_timer = 0.8
        self.enemies_to_spawn = 6
        self.hover_cell = None
        self.base_tick_ms = 33

        self.towers = {}
        self.enemies = []
        self.projectiles = []

        self.view_w = BASE_W
        self.view_h = BASE_H
        self.scale = 1.0
        self.offset_x = 0.0
        self.offset_y = 0.0
        self._resize_job = None

        self.pil_bg = None
        self.tk_bg_orig = None
        self.bg_photo = None
        self._init_background()

        self.speed_buttons = {}
        self.pause_rect_coords = (0, 0, 0, 0)
        self._rebuild_static_layout()
        self._bind_events()

        self._after_id = None
        self.tick()

    def _init_background(self):
        bg_path = resource_path("map_bg.png")
        if not os.path.exists(bg_path):
            return
        if HAS_PIL:
            try:
                self.pil_bg = Image.open(bg_path).convert("RGB")
                return
            except Exception:
                self.pil_bg = None
        try:
            self.tk_bg_orig = tk.PhotoImage(file=bg_path)
        except tk.TclError:
            self.tk_bg_orig = None

    def _update_bg_for_viewport(self, target_w: int, target_h: int):
        w = max(1, int(target_w))
        h = max(1, int(target_h))
        if self.pil_bg is not None:
            resample = getattr(Image, "Resampling", Image).BILINEAR
            resized = self.pil_bg.resize((w, h), resample)
            self.bg_photo = ImageTk.PhotoImage(resized)
            return
        if self.tk_bg_orig is not None:
            ow, oh = self.tk_bg_orig.width(), self.tk_bg_orig.height()
            img = self.tk_bg_orig
            s = min(max(1, ow // w), max(1, oh // h))
            if s > 1:
                img = img.subsample(s, s)
            self.bg_photo = img
            return
        self.bg_photo = None

    def _compute_transform(self, w: int, h: int):
        self.view_w = max(1, w)
        self.view_h = max(1, h)
        self.scale = min(self.view_w / BASE_W, self.view_h / BASE_H)
        self.offset_x = (self.view_w - BASE_W * self.scale) / 2.0
        self.offset_y = (self.view_h - BASE_H * self.scale) / 2.0

    def to_screen(self, lx: float, ly: float):
        return self.offset_x + lx * self.scale, self.offset_y + ly * self.scale

    def to_logical(self, sx: float, sy: float):
        if self.scale <= 0:
            return 0.0, 0.0
        return (sx - self.offset_x) / self.scale, (sy - self.offset_y) / self.scale

    def _rebuild_static_layout(self):
        self.canvas.delete("all")

        # 배경 이미지가 전장을 가득 채우도록 (격자 채우기 없음)
        bx1, by1 = self.to_screen(0, 0)
        bx2, by2 = self.to_screen(BASE_W, BASE_H)
        board_w = max(1, int(bx2 - bx1))
        board_h = max(1, int(by2 - by1))

        self.canvas.create_rectangle(0, 0, self.view_w, self.view_h, fill=COL_BG_FALLBACK, outline="", tags="bg")
        self._update_bg_for_viewport(board_w, board_h)
        if self.bg_photo is not None:
            self.canvas.create_image(bx1, by1, anchor="nw", image=self.bg_photo, tags="bg")

        # 얇고 은은한 점선 격자만 표시
        dash_pat = (4, 4)
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                x1, y1 = self.to_screen(GRID_X0 + c * CELL_W, GRID_Y0 + r * CELL_H)
                x2, y2 = self.to_screen(GRID_X0 + (c + 1) * CELL_W, GRID_Y0 + (r + 1) * CELL_H)
                self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill="",
                    outline=COL_GRID_OUTLINE,
                    dash=dash_pat,
                    width=1,
                    tags="grid",
                )

        # 상단 파스텔 크림 HUD
        top_h_px = max(44, TOP_H * self.scale)
        self.canvas.create_rectangle(0, 0, self.view_w, top_h_px, fill=COL_PANEL_TOP, outline=COL_BORDER, width=2)
        self.hud_text_id = self.canvas.create_text(
            18, top_h_px / 2.0, anchor="w", fill=COL_INK,
            font=("Malgun Gothic", max(9, int(12 * self.scale)), "bold"), text=""
        )

        # 배속 & 일시정지 버튼
        btn_h = max(26, (TOP_H - 26) * self.scale)
        btn_y1 = (top_h_px - btn_h) / 2.0
        btn_y2 = btn_y1 + btn_h
        btn_w = max(42, 52 * self.scale)
        gap = max(7, 10 * self.scale)
        pause_w = max(68, 92 * self.scale)

        px2 = self.view_w - 16
        px1 = px2 - pause_w
        self.pause_rect_coords = (px1, btn_y1, px2, btn_y2)
        self.pause_rect = self.canvas.create_rectangle(px1, btn_y1, px2, btn_y2, fill="#efe6d5", outline=COL_BORDER, width=1)
        self.pause_label = self.canvas.create_text(
            (px1 + px2) / 2.0, (btn_y1 + btn_y2) / 2.0,
            fill=COL_INK, font=("Malgun Gothic", max(8, int(10 * self.scale)), "bold"), text="일시정지"
        )

        self.speed_buttons = {}
        cursor_x = px1 - gap
        for mult, text in [(4, "4x"), (2, "2x"), (1, "1x")]:
            x2 = cursor_x
            x1 = x2 - btn_w
            rect = self.canvas.create_rectangle(x1, btn_y1, x2, btn_y2, fill="#efe6d5", outline=COL_BORDER, width=1)
            label = self.canvas.create_text(
                (x1 + x2) / 2.0, (btn_y1 + btn_y2) / 2.0,
                fill=COL_INK, font=("Malgun Gothic", max(8, int(10 * self.scale)), "bold"), text=text
            )
            self.speed_buttons[mult] = (rect, label)
            cursor_x = x1 - gap

        # 하단 파스텔 패널
        bot_h_px = max(54, BOTTOM_H * self.scale)
        bot_y1 = self.view_h - bot_h_px
        self.canvas.create_rectangle(0, bot_y1, self.view_w, self.view_h, fill=COL_PANEL_BOT, outline=COL_BORDER, width=2)
        self.canvas.create_text(
            18, bot_y1 + bot_h_px * 0.34, anchor="w", fill=COL_INK,
            font=("Malgun Gothic", max(8, int(11 * self.scale)), "bold"),
            text="좌클릭: 수호탑 건설 (50G)  |  우클릭: 철거 (+30G)  |  1,2,4: 배속  |  Space: 정지  |  F11: 전체화면  |  R: 초기화"
        )
        self.status_text_id = self.canvas.create_text(
            18, bot_y1 + bot_h_px * 0.72, anchor="w", fill=COL_MUTED,
            font=("Malgun Gothic", max(8, int(10 * self.scale))), text="숲을 지켜주세요!"
        )

        self.hover_rect = self.canvas.create_rectangle(
            0, 0, 0, 0, outline=COL_GRID_HOVER, width=max(2, int(3 * self.scale)), state="hidden"
        )
        self._refresh_hover_rect()
        self.render_dynamic()

    def _bind_events(self):
        self.canvas.bind("<Configure>", self.on_resize)
        self.canvas.bind("<Motion>", self.on_motion)
        self.canvas.bind("<Button-1>", self.on_left_click)
        self.canvas.bind("<Button-3>", self.on_right_click)
        self.root.bind("<Key-1>", lambda e: self.set_speed(1))
        self.root.bind("<Key-2>", lambda e: self.set_speed(2))
        self.root.bind("<Key-4>", lambda e: self.set_speed(4))
        self.root.bind("<space>", lambda e: self.toggle_pause())
        self.root.bind("<F11>", lambda e: self.toggle_fullscreen())
        self.root.bind("<Escape>", lambda e: self._exit_fullscreen())
        self.root.bind("<Key-r>", lambda e: self.reset_window_size())
        self.root.bind("<Key-R>", lambda e: self.reset_window_size())

    def on_resize(self, event):
        if event.width == self.view_w and event.height == self.view_h:
            return
        self._compute_transform(event.width, event.height)
        if self._resize_job is not None:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(45, self._apply_resize)

    def _apply_resize(self):
        self._resize_job = None
        self._rebuild_static_layout()

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def _exit_fullscreen(self):
        if self.fullscreen:
            self.fullscreen = False
            self.root.attributes("-fullscreen", False)

    def reset_window_size(self):
        self.fullscreen = False
        self.root.attributes("-fullscreen", False)
        self.root.geometry(f"{BASE_W}x{BASE_H}")

    def cell_at_logical(self, lx: float, ly: float):
        col = int((lx - GRID_X0) // CELL_W)
        row = int((ly - GRID_Y0) // CELL_H)
        if 0 <= col < GRID_COLS and 0 <= row < GRID_ROWS:
            return col, row
        return None

    def set_speed(self, mult: int):
        self.speed_mult = mult
        self.set_status(f"배속 {mult}x")

    def toggle_pause(self):
        self.paused = not self.paused
        self.set_status("일시정지" if self.paused else "진행 중")

    def set_status(self, msg: str):
        if hasattr(self, "status_text_id"):
            self.canvas.itemconfig(self.status_text_id, text=msg)

    def _refresh_hover_rect(self):
        if self.hover_cell:
            col, row = self.hover_cell
            x1, y1 = self.to_screen(GRID_X0 + col * CELL_W + 2, GRID_Y0 + row * CELL_H + 2)
            x2, y2 = self.to_screen(GRID_X0 + (col + 1) * CELL_W - 2, GRID_Y0 + (row + 1) * CELL_H - 2)
            self.canvas.coords(self.hover_rect, x1, y1, x2, y2)
            self.canvas.itemconfig(self.hover_rect, state="normal")
        else:
            self.canvas.itemconfig(self.hover_rect, state="hidden")

    def on_motion(self, event):
        lx, ly = self.to_logical(event.x, event.y)
        self.hover_cell = self.cell_at_logical(lx, ly)
        self._refresh_hover_rect()

    def on_left_click(self, event):
        top_h_px = max(44, TOP_H * self.scale)
        if event.y <= top_h_px:
            for mult, (rect, _) in self.speed_buttons.items():
                x1, y1, x2, y2 = self.canvas.coords(rect)
                if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                    self.set_speed(mult)
                    return
            px1, py1, px2, py2 = self.pause_rect_coords
            if px1 <= event.x <= px2 and py1 <= event.y <= py2:
                self.toggle_pause()
            return

        lx, ly = self.to_logical(event.x, event.y)
        cell = self.cell_at_logical(lx, ly)
        if not cell or cell in self.towers:
            return
        if self.gold < 50:
            self.set_status("골드가 부족해요 (50G 필요)")
            return

        self.gold -= 50
        col, row = cell
        self.towers[cell] = Tower(col, row)
        self.set_status(f"({col + 1}, {row + 1}) 칸에 수호탑 설치!")

    def on_right_click(self, event):
        lx, ly = self.to_logical(event.x, event.y)
        cell = self.cell_at_logical(lx, ly)
        if cell and cell in self.towers:
            del self.towers[cell]
            self.gold += 30
            self.set_status("수호탑 철거 (+30G)")

    def update_game(self, dt: float):
        if self.lives <= 0:
            return

        if self.enemies_to_spawn > 0:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                row = random.randrange(GRID_ROWS)
                hp = 55 + (self.wave - 1) * 18
                speed = 52 + min(45, (self.wave - 1) * 5)
                self.enemies.append(Enemy(row, hp, speed))
                self.enemies_to_spawn -= 1
                self.spawn_timer = max(0.35, 1.15 - self.wave * 0.05)
        elif not self.enemies:
            self.wave += 1
            self.gold += 40
            self.enemies_to_spawn = 6 + self.wave * 2
            self.set_status(f"웨이브 {self.wave} 시작! (+40G)")

        remaining = []
        for enemy in self.enemies:
            enemy.x -= enemy.speed * dt
            if enemy.x < GRID_X0 - 10:
                self.lives -= 1
                self.set_status("적이 지나갔어요!")
            else:
                remaining.append(enemy)
        self.enemies = remaining

        for tower in self.towers.values():
            tower.cooldown = max(0.0, tower.cooldown - dt)
            if tower.cooldown > 0:
                continue
            target = None
            best_dist = tower.range
            for enemy in self.enemies:
                d = math.hypot(enemy.x - tower.x, enemy.y - tower.y)
                if d <= best_dist:
                    best_dist = d
                    target = enemy
            if target is not None:
                self.projectiles.append(Projectile(tower.x, tower.y, target, tower.damage))
                tower.cooldown = tower.fire_interval

        alive = set(self.enemies)
        next_projs = []
        for proj in self.projectiles:
            if proj.target not in alive:
                continue
            dx = proj.target.x - proj.x
            dy = proj.target.y - proj.y
            dist = math.hypot(dx, dy)
            step = proj.speed * dt
            if dist <= step or dist == 0:
                proj.target.hp -= proj.damage
                if proj.target.hp <= 0 and proj.target in alive:
                    alive.remove(proj.target)
                    self.gold += 15
                    self.score += 100
            else:
                proj.x += (dx / dist) * step
                proj.y += (dy / dist) * step
                next_projs.append(proj)

        self.enemies = list(alive)
        self.projectiles = next_projs

    def render_dynamic(self):
        state_str = " · PAUSED" if self.paused else (" · GAME OVER" if self.lives <= 0 else "")
        self.canvas.itemconfig(
            self.hud_text_id,
            text=f"웨이브 {self.wave}   골드 {self.gold}G   생명 {self.lives}   점수 {self.score}{state_str}",
        )
        for mult, (rect, label) in self.speed_buttons.items():
            active = (mult == self.speed_mult)
            self.canvas.itemconfig(rect, fill=COL_MINT if active else "#efe6d5")
            self.canvas.itemconfig(label, fill=COL_INK)
        self.canvas.itemconfig(self.pause_rect, fill=COL_APRICOT if self.paused else "#efe6d5")

        self.canvas.delete("dynamic")

        r_tower = max(9, (min(CELL_W, CELL_H) / 2.0 - 9) * self.scale)
        for tower in self.towers.values():
            sx, sy = self.to_screen(tower.x, tower.y)
            self.canvas.create_oval(
                sx - r_tower, sy - r_tower, sx + r_tower, sy + r_tower,
                fill=COL_TOWER, outline=COL_TOWER_RING, width=max(2, int(2.5 * self.scale)), tags="dynamic"
            )
            self.canvas.create_text(
                sx, sy, fill="#ffffff", font=("Malgun Gothic", max(8, int(10 * self.scale)), "bold"),
                text="★", tags="dynamic"
            )

        for enemy in self.enemies:
            sx, sy = self.to_screen(enemy.x, enemy.y)
            r = max(7, enemy.radius * self.scale)
            self.canvas.create_oval(
                sx - r, sy - r, sx + r, sy + r,
                fill=COL_ENEMY, outline="#ffffff", width=max(1.5, 2 * self.scale), tags="dynamic"
            )
            hp_ratio = max(0.0, enemy.hp / enemy.max_hp)
            bar_w = max(16, 32 * self.scale)
            bar_h = max(3, 5 * self.scale)
            bar_y = sy - r - max(6, 8 * self.scale)
            self.canvas.create_rectangle(
                sx - bar_w / 2.0, bar_y, sx + bar_w / 2.0, bar_y + bar_h,
                fill="#fff7ec", outline=COL_BORDER, tags="dynamic"
            )
            self.canvas.create_rectangle(
                sx - bar_w / 2.0, bar_y, sx - bar_w / 2.0 + bar_w * hp_ratio, bar_y + bar_h,
                fill=COL_MINT, outline="", tags="dynamic"
            )

        r_proj = max(3, 5.5 * self.scale)
        for proj in self.projectiles:
            sx, sy = self.to_screen(proj.x, proj.y)
            self.canvas.create_oval(
                sx - r_proj, sy - r_proj, sx + r_proj, sy + r_proj,
                fill=COL_PROJ, outline="#f5b841", width=1, tags="dynamic"
            )

    def tick(self):
        if not self.paused and self.lives > 0:
            dt = (self.base_tick_ms / 1000.0) * self.speed_mult
            self.update_game(dt)
        self.render_dynamic()

        delay = max(10, int(self.base_tick_ms / max(1, self.speed_mult)))
        self._after_id = self.root.after(delay, self.tick)


def main():
    root = tk.Tk()
    LittleGuardianGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()
