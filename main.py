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
            self.canvas.create_image(0, 0, image=self.bg, anchor="nw")
        except Exception:
            self.bg = None
            self.canvas.create_rectangle(0,0,W,H,fill="#78965b",outline="")
        self.gold = 520
        self.gems = 50
        self.wave = 1
        self.max_wave = 15
        self.phase = "battle"
        self.speed = 1
        self.selected = "1x1"
        self.towers = []
        self.units = []
        self.enemies = []
        self.buildings = {
            "병영": {"lv":1, "cost":180, "desc":"병사 체력 +10%, 모집 비용 -5%"},
            "대장간": {"lv":1, "cost":220, "desc":"모든 포탑 공격력 +12%"},
            "연구소": {"lv":1, "cost":250, "desc":"타일 능력 보너스 +5%"},
            "금광": {"lv":1, "cost":200, "desc":"전투 종료 보상 +15%"},
            "영웅의 전당": {"lv":1, "cost":300, "desc":"영웅 능력 +10%"},
        }
        self.tower_specs = {
            "1x1": (80,1,1,26,100),
            "1x2": (120,1,2,38,120),
            "2x2": (200,2,2,58,200),
            "3x3": (400,3,3,92,400),
        }
        self.tower_buttons = []
        self.spawn_wave()
        self.draw()
        self.root.bind("<Escape>", lambda e: self.show_menu())
        self.canvas.bind("<Button-1>", self.click)
        self.root.after(250, self.tick)

    def spawn_wave(self):
        self.enemies = []
        for i in range(min(3+self.wave, 12)):
            self.enemies.append({"x": 1180+i*48, "y": 330+(i%3)*22, "hp": 50+self.wave*15, "max":50+self.wave*15, "speed":1.1+self.wave*.04})
        self.units = [{"x":300+i*90,"y":330+(i%2)*22,"hp":100,"kind":"cat"} for i in range(3)]

    def draw_top(self):
        c=self.canvas
        c.create_rectangle(14,12,1266,84,fill="#302b2acc",outline="#d7bd91",width=3)
        c.create_text(38,32,text="🐱",font=("Segoe UI Emoji",27),fill=WHITE)
        c.create_text(105,30,text="꼬마 수호대",font=("맑은 고딕",17,"bold"),fill=WHITE)
        c.create_text(105,57,text=f"수호대 Lv.{1+self.wave//3}",font=("맑은 고딕",10),fill="#e9d5b3")
        c.create_text(350,32,text=f"🪙 {self.gold}",font=("맑은 고딕",19,"bold"),fill=GOLD)
        c.create_text(350,59,text=f"💎 {self.gems}",font=("맑은 고딕",12,"bold"),fill="#d7a8ff")
        c.create_text(640,31,text=f"⚔  웨이브 {self.wave}/{self.max_wave}",font=("맑은 고딕",18,"bold"),fill=WHITE)
        c.create_rectangle(540,51,740,63,fill="#514643",outline="#bba68c")
        c.create_rectangle(542,53,542+196*self.wave/self.max_wave,61,fill="#e9b74f",outline="")
        self.button(1080,19,1165,72,"Ⅱ 일시정지", "#65574e", self.pause)
        self.button(1174,19,1255,72,"⚙ 설정", "#65574e", self.show_menu)

    def button(self,x1,y1,x2,y2,label,color,cmd):
        c=self.canvas
        c.create_rectangle(x1,y1,x2,y2,fill=color,outline="#e1c9a2",width=2)
        c.create_text((x1+x2)/2,(y1+y2)/2,text=label,font=("맑은 고딕",11,"bold"),fill=WHITE)
        self._hit.append((x1,y1,x2,y2,cmd))

    def draw_bottom(self):
        c=self.canvas
        c.create_rectangle(12,600,1268,708,fill="#302b2b",outline="#d7bd91",width=3)
        c.create_text(35,615,text="배치 / 모집",anchor="w",font=("맑은 고딕",11,"bold"),fill="#f6d9a7")
        self._hit=[]
        items=[("🐱 검사","병사",100),("🏹 궁수","병사",120),("1×1 포탑","1x1",80),("1×2 포탑","1x2",120),("2×2 포탑","2x2",200),("3×3 대포","3x3",400)]
        x=25
        for label,key,cost in items:
            active=self.selected==key
            col="#78633e" if active else "#514a49"
            c.create_rectangle(x,632,x+118,692,fill=col,outline="#e7c879" if active else "#a99a85",width=3 if active else 1)
            c.create_text(x+59,651,text=label,font=("맑은 고딕",11,"bold"),fill=WHITE)
            c.create_text(x+59,676,text=f"🪙 {cost}",font=("맑은 고딕",10,"bold"),fill=GOLD)
            self._hit.append((x,632,x+118,692,lambda k=key:self.select(k)))
            x+=125
        self.button(790,632,930,692,"병력 배치", "#526c54", self.place_unit)
        self.button(940,632,1080,692,"업그레이드", "#72583e", self.open_upgrades)
        self.button(1090,632,1255,692,"웨이브 시작", "#8b6133", self.start_next)

    def draw_towers(self):
        c=self.canvas
        for t in self.towers:
            x,y=t["x"],t["y"]
            w,h=t["w"],t["h"]
            c.create_rectangle(x,y,x+w*CELL,y+h*CELL,fill="#665344",outline="#f6d77e",width=3)
            c.create_text(x+w*CELL/2,y+h*CELL/2,text=t["icon"],font=("Segoe UI Emoji",max(18,12+w*5)))
        # placement preview
        c.create_text(1030,585,text="타일 효과는 포탑이 차지한 모든 칸의 보너스를 합산합니다.",font=("맑은 고딕",9),fill=WHITE)

    def draw_units_enemies(self):
        c=self.canvas
        for u in self.units:
            c.create_oval(u["x"]-18,u["y"]-18,u["x"]+18,u["y"]+18,fill="#f4e2bd",outline="#72543d",width=2)
            c.create_text(u["x"],u["y"],text="🐱",font=("Segoe UI Emoji",22))
        for e in self.enemies:
            c.create_oval(e["x"]-17,e["y"]-17,e["x"]+17,e["y"]+17,fill="#51404a",outline="#e2b7a0",width=2)
            c.create_text(e["x"],e["y"],text="🐺",font=("Segoe UI Emoji",19))
            c.create_rectangle(e["x"]-20,e["y"]-27,e["x"]+20,e["y"]-22,fill="#4b302d",outline="")
            c.create_rectangle(e["x"]-20,e["y"]-27,e["x"]-20+40*e["hp"]/e["max"],e["y"]-22,fill=RED,outline="")

    def draw(self):
        self.canvas.delete("all")
        if self.bg: self.canvas.create_image(0,0,image=self.bg,anchor="nw")
        else: self.canvas.create_rectangle(0,0,W,H,fill="#78965b",outline="")
        self._hit=[]
        self.draw_towers()
        self.draw_units_enemies()
        self.draw_top()
        self.draw_bottom()
        if self.phase=="upgrade": self.draw_upgrade_panel()
        elif self.phase=="victory": self.draw_result()
        elif self.phase=="menu": self.draw_menu()
        elif self.phase=="paused":
            self.canvas.create_rectangle(400,260,880,440,fill="#302b2b",outline="#f1d59a",width=3)
            self.canvas.create_text(640,315,text="일시정지",font=("맑은 고딕",28,"bold"),fill=WHITE)
            self.button(535,360,745,415,"계속하기","#6d8a55",self.resume)

    def select(self,key):
        self.selected=key
        self.draw()

    def click(self,event):
        for x1,y1,x2,y2,cmd in reversed(self._hit):
            if x1<=event.x<=x2 and y1<=event.y<=y2:
                cmd(); return
        if self.phase=="battle" and event.y>90 and event.y<590:
            if self.selected in self.tower_specs:
                cost,w,h,damage,range_=self.tower_specs[self.selected]
                if self.gold<cost: return
                x=max(20,min(1200,event.x-w*CELL/2))
                y=max(100,min(570,event.y-h*CELL/2))
                # every occupied tile contributes: demo tile bonus based on map zones
                bonus=0
                for gx in range(w):
                    for gy in range(h):
                        tx=x+gx*CELL; ty=y+gy*CELL
                        if 250<tx<360 or 480<tx<560: bonus+=10
                        if 600<ty<680: bonus+=8
                self.towers.append({"x":x,"y":y,"w":w,"h":h,"damage":damage*(1+bonus/100),"range":range_,"icon":"🛡️" if w<2 else "💣"})
                self.gold-=cost
                self.draw()

    def place_unit(self):
        if self.phase!="battle": return
        if self.gold>=100:
            self.gold-=100
            self.units.append({"x":300+len(self.units)*55,"y":330,"hp":100,"kind":"cat"})
            self.draw()

    def tick(self):
        if self.phase=="battle":
            for e in self.enemies:
                e["x"]-=e["speed"]*self.speed
                for t in self.towers:
                    if abs(e["x"]-(t["x"]+t["w"]*CELL/2))<t["range"] and random.random()<.09*self.speed:
                        e["hp"]-=t["damage"]*.05
                for u in self.units:
                    if abs(e["x"]-u["x"])<60 and random.random()<.07*self.speed:
                        e["hp"]-=7
            self.enemies=[e for e in self.enemies if e["hp"]>0 and e["x"]>90]
            if not self.enemies:
                self.phase="victory"
                self.gold+=180+self.wave*35
        self.draw()
        self.root.after(250, self.tick)

    def start_next(self):
        if self.phase=="victory":
            self.wave+=1
            if self.wave>self.max_wave:
                self.phase="upgrade"
            else:
                self.phase="battle"; self.spawn_wave()
        elif self.phase=="battle":
            self.phase="battle"
        self.draw()

    def open_upgrades(self):
        self.phase="upgrade"; self.draw()

    def draw_upgrade_panel(self):
        c=self.canvas
        c.create_rectangle(230,105,1050,590,fill="#332e2d",outline="#e9d09c",width=4)
        c.create_text(640,135,text="전투 정산 · 본부 성장",font=("맑은 고딕",24,"bold"),fill=WHITE)
        c.create_text(640,169,text="전투 보상을 사용해 건물을 강화하고 다음 웨이브를 준비하세요.",font=("맑은 고딕",11),fill="#e8d4b2")
        self._hit=[]
        y=205
        for name,data in self.buildings.items():
            c.create_rectangle(270,y,1010,y+60,fill="#514542",outline="#9e896c",width=1)
            c.create_text(295,y+18,text=name,font=("맑은 고딕",14,"bold"),fill=WHITE,anchor="w")
            c.create_text(295,y+42,text=data["desc"],font=("맑은 고딕",9),fill="#d9c8aa",anchor="w")
            c.create_text(730,y+29,text=f"Lv.{data['lv']}",font=("맑은 고딕",13,"bold"),fill=GOLD)
            self.button(820,y+9,990,y+51,f"강화 🪙 {data['cost']}", "#79613b",lambda n=name:self.upgrade(n))
            y+=70
        self.button(500,555,780,580,"다음 웨이브 준비", "#66824f", self.leave_upgrade)

    def upgrade(self,name):
        b=self.buildings[name]
        if self.gold>=b["cost"]:
            self.gold-=b["cost"]
            b["lv"]+=1
            b["cost"]=int(b["cost"]*1.55)
            if name=="금광": self.gold+=b["lv"]*25
            self.draw()
        else:
            messagebox.showinfo("골드 부족","전투를 더 진행하거나 보상을 모아주세요.")

    def leave_upgrade(self):
        self.phase="battle"
        if self.wave>self.max_wave: self.wave=1
        self.spawn_wave()
        self.draw()

    def draw_result(self):
        c=self.canvas
        c.create_rectangle(400,250,880,470,fill="#342f2e",outline="#f0d59a",width=4)
        c.create_text(640,290,text="웨이브 클리어!",font=("맑은 고딕",27,"bold"),fill=GOLD)
        c.create_text(640,340,text=f"보상  🪙 {180+self.wave*35}",font=("맑은 고딕",17,"bold"),fill=WHITE)
        c.create_text(640,375,text="병사와 포탑을 정비하고 다음 전투를 준비하세요.",font=("맑은 고딕",11),fill="#e8d4b2")
        self._hit=[]
        self.button(475,410,640,455,"건물 업그레이드","#80623d",self.open_upgrades)
        self.button(655,410,805,455,"다음 웨이브","#66824f",self.start_next)

    def pause(self): self.phase="paused"; self.draw()
    def resume(self): self.phase="battle"; self.draw()
    def show_menu(self): self.phase="menu"; self.draw()
    def draw_menu(self):
        self.canvas.create_rectangle(400,250,880,470,fill="#342f2e",outline="#f0d59a",width=4)
        self.canvas.create_text(640,300,text="설정",font=("맑은 고딕",25,"bold"),fill=WHITE)
        self._hit=[]
        self.button(520,360,760,420,"게임으로 돌아가기","#66824f",self.resume)

root=tk.Tk()
Game(root)
root.mainloop()