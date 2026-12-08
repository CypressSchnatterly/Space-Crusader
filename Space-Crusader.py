"""
Space Crusader
A complete, single file arcade survival game built with Python's standard library.
Run in Python IDLE: open this file, then press F5.
No installs, assets, or API keys required.
"""

import tkinter as tk
import random
import math
import json
import os
import time

W, H = 960, 640
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "orbital_last_light_save.json")

BG = "#070b18"
CYAN = "#65f5ff"
PINK = "#ff4fa3"
GOLD = "#ffd166"
WHITE = "#eef8ff"
MUTED = "#8191b8"
PURPLE = "#9d7bff"
GREEN = "#75ffb1"


class SpaceCrusaderGame:
    def __init__(self, root):
        self.root = root
        root.title("Space Crusader")
        root.resizable(False, False)
        root.configure(bg=BG)
        self.canvas = tk.Canvas(root, width=W, height=H, bg=BG, highlightthickness=0)
        self.canvas.pack()
        self.keys = set()
        self.canvas.bind("<KeyPress>", self.key_down)
        self.canvas.bind("<KeyRelease>", self.key_up)
        self.canvas.bind("<Motion>", self.mouse_move)
        self.canvas.bind("<Button-1>", self.mouse_click)
        self.canvas.focus_set()
        self.mouse = (W / 2, H / 2)
        self.state = "menu"
        self.last_time = time.time()
        self.stars = []
        for _ in range(110):
            self.stars.append([random.randrange(W), random.randrange(H),
                               random.uniform(0.35, 2.1), random.choice([1, 1, 2])])
        self.high_score = self.load_high_score()
        self.reset_run()
        self.draw_menu()
        self.loop()

    def load_high_score(self):
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                return int(json.load(f).get("high_score", 0))
        except (OSError, ValueError, TypeError):
            return 0

    def save_high_score(self):
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump({"high_score": self.high_score}, f)
        except OSError:
            pass

    def reset_run(self):
        self.player = {"x": W / 2, "y": H - 110, "hp": 100, "shield": 0,
                       "cooldown": 0, "invuln": 0, "speed": 5.2}
        self.bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.pickups = []
        self.particles = []
        self.score = 0
        self.kills = 0
        self.wave = 1
        self.energy = 0
        self.spawn_clock = 0
        self.wave_clock = 0
        self.boss = None
        self.boss_clock = 0
        self.flash = 0
        self.shake = 0
        self.combo = 0
        self.combo_timer = 0
        self.rapid_timer = 0
        self.double_timer = 0
        self.weapon_level = 0
        self.weapon_name = "PULSE"
        self.weapon_color = CYAN
        self.message = ""
        self.message_timer = 0
        self.paused_from = None

    def key_down(self, e):
        key = e.keysym.lower()
        self.keys.add(key)
        if key in ("return", "space") and self.state in ("menu", "gameover"):
            self.start_game()
        elif key == "p" and self.state == "playing":
            self.state = "paused"
        elif key == "p" and self.state == "paused":
            self.state = "playing"
            self.last_time = time.time()
        elif key == "escape":
            if self.state == "playing":
                self.state = "paused"
            elif self.state == "paused":
                self.state = "menu"
                self.draw_menu()

    def key_up(self, e):
        self.keys.discard(e.keysym.lower())

    def mouse_move(self, e):
        self.mouse = (e.x, e.y)

    def mouse_click(self, e):
        if self.state in ("menu", "gameover"):
            self.start_game()
        elif self.state == "paused":
            self.state = "playing"
            self.last_time = time.time()

    def start_game(self):
        self.reset_run()
        self.state = "playing"
        self.last_time = time.time()
        self.canvas.focus_set()

    def add_burst(self, x, y, color, count=12, power=3.5):
        # Deliberately no particle clouds: enemies vanish cleanly when destroyed.
        return

    def spawn_enemy(self):
        x = random.randint(45, W - 45)
        kind_roll = random.random()
        if self.wave >= 4 and kind_roll < .22:
            kind = "hunter"
        elif kind_roll < .48:
            kind = "scout"
        else:
            kind = "drone"
        if kind == "scout":
            hp, speed, radius, color, points = 1, random.uniform(2.6, 3.7) + self.wave*.12, 13, PINK, 90
        elif kind == "hunter":
            hp, speed, radius, color, points = 3, random.uniform(1.15, 1.7) + self.wave*.07, 19, PURPLE, 220
        else:
            hp, speed, radius, color, points = 2, random.uniform(1.25, 2.1) + self.wave*.09, 17, GOLD, 140
        self.enemies.append({"x": x, "y": -35, "hp": hp, "maxhp": hp, "speed": speed,
                             "r": radius, "kind": kind, "color": color, "points": points,
                             "phase": random.random()*math.tau, "shot": random.uniform(1.0, 2.8)})

    def spawn_boss(self):
        self.boss = {"x": W/2, "y": 100, "hp": 30 + self.wave*5, "maxhp": 30+self.wave*5,
                     "phase": 0, "shot": .8, "dir": 1}
        self.message = "WARNING // CAPITAL SHIP INBOUND"
        self.message_timer = 2.5
        self.flash = 0.25
        self.add_burst(W/2, 100, PURPLE, 35, 5)

    def fire(self):
        p = self.player
        if p["cooldown"] > 0:
            return
        p["cooldown"] = .105 if self.rapid_timer > 0 else .22
        x, y = p["x"], p["y"] - 20
        level = self.weapon_level
        if level == 0:
            shots = [(0, -10.5, 0)]
        elif level == 1:  # Twin Bolts
            shots = [(-10, -10.0, -.25), (10, -10.0, .25)]
        elif level == 2:  # Tri-Spread
            shots = [(-12, -9.2, -1.15), (0, -11.0, 0), (12, -9.2, 1.15)]
        elif level == 3:  # Heavy Beam
            shots = [(0, -14.0, 0)]
        else:  # Nova Burst
            shots = [(-16, -9.2, -1.8), (-8, -10.5, -.9), (0, -11.5, 0),
                     (8, -10.5, .9), (16, -9.2, 1.8)]
        for off, vy, vx in shots:
            self.bullets.append({"x": x + off, "y": y, "vx": vx, "vy": vy,
                                 "r": 5 if level == 3 else 4, "color": self.weapon_color,
                                 "damage": 2 if level == 3 else 1})

    def update(self, dt):
        dt = min(dt, .035)
        # Starfield drifts even on the title screen.
        for s in self.stars:
            s[1] += s[2] * (1.0 if self.state != "playing" else 2.8) * dt * 30
            if s[1] > H:
                s[0], s[1] = random.randrange(W), -3
        if self.state != "playing":
            return

        p = self.player
        dx = (("right" in self.keys or "d" in self.keys) - ("left" in self.keys or "a" in self.keys))
        dy = (("down" in self.keys or "s" in self.keys) - ("up" in self.keys or "w" in self.keys))
        length = math.hypot(dx, dy) or 1
        p["x"] += dx / length * p["speed"] * 60 * dt
        p["y"] += dy / length * p["speed"] * 60 * dt
        p["x"] = max(24, min(W-24, p["x"]))
        p["y"] = max(90, min(H-32, p["y"]))
        p["cooldown"] = max(0, p["cooldown"] - dt)
        p["invuln"] = max(0, p["invuln"] - dt)
        p["shield"] = max(0, p["shield"] - dt)
        self.rapid_timer = max(0, self.rapid_timer-dt)
        self.double_timer = max(0, self.double_timer-dt)
        self.combo_timer -= dt
        if self.combo_timer <= 0:
            self.combo = 0
        self.spawn_clock += dt
        self.wave_clock += dt
        self.boss_clock += dt
        self.flash = max(0, self.flash-dt)
        self.shake = max(0, self.shake-dt*20)
        self.message_timer = max(0, self.message_timer-dt)

        if self.wave_clock > 22 + self.wave*1.8 and self.boss is None:
            self.wave += 1
            self.wave_clock = 0
            self.message = f"WAVE {self.wave:02d} // THREAT LEVEL RISING"
            self.message_timer = 2
            self.player["hp"] = min(100, self.player["hp"] + 12)
            self.add_burst(p["x"], p["y"], GREEN, 20, 3.2)
        if self.boss is None and self.boss_clock > 35:
            self.spawn_boss()
            self.boss_clock = 0
        if self.boss is None:
            interval = max(.28, 1.05 - self.wave*.065)
            if self.spawn_clock > interval:
                self.spawn_clock = 0
                self.spawn_enemy()

        if "space" in self.keys or "j" in self.keys:
            self.fire()

        for b in self.bullets:
            b["x"] += b["vx"]*60*dt
            b["y"] += b["vy"]*60*dt
        self.bullets = [b for b in self.bullets if -30 < b["y"] < H+30]

        for e in self.enemies:
            e["phase"] += dt*2.5
            if e["kind"] == "scout":
                e["x"] += math.sin(e["phase"]*1.7)*1.7*60*dt
            else:
                e["x"] += math.sin(e["phase"])*.65*60*dt
            e["y"] += e["speed"]*60*dt
            e["shot"] -= dt
            if e["shot"] <= 0 and e["y"] > 15 and e["y"] < H*.65 and random.random() < .8:
                vx = (p["x"]-e["x"])*.012
                self.enemy_bullets.append({"x":e["x"],"y":e["y"]+e["r"],"vx":vx,"vy":3.4+self.wave*.12,"r":4,"color":PINK})
                e["shot"] = random.uniform(1.3, 3.1)
        self.enemies = [e for e in self.enemies if e["y"] < H+40]

        for b in self.enemy_bullets:
            b["x"] += b["vx"]*60*dt
            b["y"] += b["vy"]*60*dt
        self.enemy_bullets = [b for b in self.enemy_bullets if -20 < b["y"] < H+20]

        # Player shots versus regular enemies.
        for b in self.bullets[:]:
            hit = None
            for e in self.enemies:
                if math.hypot(b["x"]-e["x"], b["y"]-e["y"]) < e["r"]+b["r"]:
                    hit = e
                    break
            if hit:
                if b in self.bullets:
                    self.bullets.remove(b)
                hit["hp"] -= b.get("damage", 1)
                self.add_burst(b["x"], b["y"], hit["color"], 4, 2)
                if hit["hp"] <= 0:
                    self.enemies.remove(hit)
                    self.enemy_destroyed(hit)
        # Player shots versus boss.
        if self.boss:
            boss = self.boss
            boss["phase"] += dt*1.7
            boss["x"] += math.sin(boss["phase"])*2.0*60*dt
            boss["x"] = max(110, min(W-110, boss["x"]))
            boss["shot"] -= dt
            if boss["shot"] <= 0:
                for off in (-42, 0, 42):
                    self.enemy_bullets.append({"x":boss["x"]+off,"y":boss["y"]+28,
                                               "vx":off*.025,"vy":4.2+self.wave*.1,"r":5,"color":PURPLE})
                boss["shot"] = .72
            for b in self.bullets[:]:
                if abs(b["x"]-boss["x"]) < 85 and abs(b["y"]-boss["y"]) < 40:
                    self.bullets.remove(b)
                    boss["hp"] -= b.get("damage", 1)
                    self.add_burst(b["x"], b["y"], PURPLE, 3, 2)
                    if boss["hp"] <= 0:
                        self.score += 2500 + self.wave*100
                        self.kills += 1
                        self.add_burst(boss["x"], boss["y"], GOLD, 65, 7)
                        self.boss = None
                        self.player["hp"] = min(100, self.player["hp"]+25)
                        self.message = "CAPITAL SHIP DESTROYED // BONUS +2500"
                        self.message_timer = 3
                        self.boss_clock = 0
                        self.wave_clock = 0
                        break

        # Enemy collisions and incoming fire.
        for e in self.enemies[:]:
            if math.hypot(p["x"]-e["x"], p["y"]-e["y"]) < e["r"]+15:
                self.enemies.remove(e)
                self.damage_player(20)
                self.add_burst(e["x"], e["y"], e["color"], 15, 3.5)
        for b in self.enemy_bullets[:]:
            if math.hypot(p["x"]-b["x"], p["y"]-b["y"]) < 17+b["r"]:
                self.enemy_bullets.remove(b)
                self.damage_player(12)
                self.add_burst(p["x"], p["y"], PINK, 8, 2.6)

        # Pickups.
        for item in self.pickups[:]:
            item["y"] += 2.3*60*dt
            if math.hypot(p["x"]-item["x"], p["y"]-item["y"]) < 25:
                self.pickups.remove(item)
                if item["kind"] == "repair":
                    p["hp"] = min(100, p["hp"]+28)
                    self.message = "HULL REPAIRED +28"
                elif item["kind"] == "rapid":
                    self.rapid_timer = 7
                    self.message = "OVERDRIVE // RAPID FIRE"
                elif item["kind"] == "double":
                    self.double_timer = 8
                    self.message = "FIRE RATE BOOST"
                elif item["kind"] == "shield":
                    p["shield"] = 6
                    self.message = "PHASE SHIELD ACTIVE"
                else:
                    weapons = {
                        "twin": (1, "TWIN BOLTS", CYAN),
                        "spread": (2, "TRI-SPREAD", GOLD),
                        "heavy": (3, "HEAVY BEAM", PINK),
                        "nova": (4, "NOVA BURST", PURPLE),
                    }
                    self.weapon_level, self.weapon_name, self.weapon_color = weapons[item["kind"]]
                    self.message = f"BLASTER UPGRADED // {self.weapon_name}"
                self.message_timer = 1.8
                self.score += 50
        self.pickups = [i for i in self.pickups if i["y"] < H+20]

        # Particles use small physics and fade out.
        for pt in self.particles:
            pt[0] += pt[2]*60*dt
            pt[1] += pt[3]*60*dt
            pt[2] *= .985
            pt[3] *= .985
            pt[4] -= dt
        self.particles = [pt for pt in self.particles if pt[4] > 0]

        if p["hp"] <= 0:
            self.state = "gameover"
            if self.score > self.high_score:
                self.high_score = self.score
                self.save_high_score()

    def damage_player(self, amount):
        p = self.player
        if p["invuln"] > 0:
            return
        if p["shield"] > 0:
            self.add_burst(p["x"], p["y"], CYAN, 8, 2.5)
            return
        p["hp"] -= amount
        p["invuln"] = .65
        self.flash = .14
        self.shake = 7
        self.combo = 0
        self.combo_timer = 0

    def enemy_destroyed(self, e):
        self.kills += 1
        self.combo += 1
        self.combo_timer = 2.6
        multiplier = min(5, 1 + self.combo//5)
        self.score += e["points"]*multiplier
        self.energy = min(100, self.energy+7)
        self.add_burst(e["x"], e["y"], e["color"], 15, 4)
        if random.random() < .14:
            kind = random.choice(["repair", "rapid", "double", "shield", "twin", "spread", "heavy", "nova"])
            color = {"repair":GREEN, "rapid":GOLD, "double":CYAN, "shield":PURPLE,
                     "twin":CYAN, "spread":GOLD, "heavy":PINK, "nova":PURPLE}[kind]
            self.pickups.append({"x":e["x"],"y":e["y"],"kind":kind,"color":color})

    def draw_ship(self, x, y, scale=1, color=CYAN):
        c = self.canvas
        pts = [x, y-23*scale, x-17*scale, y+17*scale, x, y+9*scale, x+17*scale, y+17*scale]
        c.create_polygon(pts, fill="#0d253b", outline=color, width=2)
        c.create_polygon(x, y-13*scale, x-6*scale, y+8*scale, x+6*scale, y+8*scale,
                         fill=color, outline="")
        c.create_line(x-7*scale,y+17*scale,x,y+25*scale,x+7*scale,y+17*scale,
                      fill=PINK, width=2)

    def draw_enemy(self, e):
        c = self.canvas
        x,y,r = e["x"],e["y"],e["r"]
        if e["kind"] == "scout":
            c.create_polygon(x,y-r,x-r,y+r*.65,x,y+r*.2,x+r,y+r*.65,
                             fill="#25112b", outline=e["color"], width=2)
            c.create_oval(x-3,y-2,x+3,y+4,fill=WHITE,outline="")
        elif e["kind"] == "hunter":
            c.create_polygon(x,y-r,x+r,y-r*.25,x+r*.65,y+r,x-r*.65,y+r,x-r,y-r*.25,
                             fill="#1a1737", outline=e["color"], width=2)
            c.create_oval(x-5,y-4,x+5,y+6,fill=e["color"],outline="")
        else:
            c.create_oval(x-r,y-r,x+r,y+r,fill="#2a211b",outline=e["color"],width=2)
            c.create_line(x-r*.7,y,x+r*.7,y,fill=e["color"],width=2)
            c.create_oval(x-4,y-4,x+4,y+4,fill=WHITE,outline="")
        if e["hp"] < e["maxhp"]:
            c.create_rectangle(x-r,y-r-7,x+r,y-r-4,fill="#382b48",outline="")
            c.create_rectangle(x-r,y-r-7,x-r+2*r*e["hp"]/e["maxhp"],y-r-4,fill=e["color"],outline="")

    def draw_boss(self):
        if not self.boss: return
        c=self.canvas; b=self.boss; x,y=b["x"],b["y"]
        c.create_polygon(x-90,y-10,x-68,y-34,x-25,y-27,x,y-44,
                         x+25,y-27,x+68,y-34,x+90,y-10,x+65,y+30,
                         x+25,y+40,x,y+28,x-25,y+40,x-65,y+30,
                         fill="#211538",outline=PURPLE,width=3)
        c.create_oval(x-20,y-13,x+20,y+13,fill="#4a1b55",outline=PINK,width=2)
        c.create_oval(x-7,y-7,x+7,y+7,fill=PINK,outline="")
        c.create_rectangle(x-150,y+52,x+150,y+60,fill="#261a3c",outline=PURPLE)
        c.create_rectangle(x-150,y+52,x-150+300*b["hp"]/b["maxhp"],y+60,fill=PINK,outline="")

    def draw_hud(self):
        c=self.canvas; p=self.player
        c.create_rectangle(0,0,W,66,fill="#0b1226",outline="")
        c.create_line(0,65,W,65,fill="#25385c",width=1)
        c.create_text(24,18,text="ORBITAL",anchor="w",fill=CYAN,font=("Consolas",13,"bold"))
        c.create_text(24,42,text="LAST LIGHT",anchor="w",fill=MUTED,font=("Consolas",9,"bold"))
        c.create_text(220,18,text="SCORE",fill=MUTED,font=("Consolas",8,"bold"))
        c.create_text(220,42,text=f"{self.score:,}",fill=WHITE,font=("Consolas",15,"bold"))
        c.create_text(350,18,text="WAVE",fill=MUTED,font=("Consolas",8,"bold"))
        c.create_text(350,42,text=f"{self.wave:02d}",fill=GOLD,font=("Consolas",15,"bold"))
        c.create_text(435,18,text="COMBO",fill=MUTED,font=("Consolas",8,"bold"))
        c.create_text(435,42,text=f"x{min(5,1+self.combo//5)}  /  {self.combo}",fill=PINK if self.combo else MUTED,font=("Consolas",13,"bold"))
        # Hull meter
        c.create_text(560,17,text="HULL INTEGRITY",anchor="w",fill=MUTED,font=("Consolas",8,"bold"))
        c.create_rectangle(560,29,760,43,fill="#1a2340",outline="#33466c")
        c.create_rectangle(560,29,560+200*max(0,p["hp"])/100,43,fill=GREEN if p["hp"]>45 else PINK,outline="")
        c.create_text(772,36,text=f"{max(0,p['hp']):03d}%",fill=WHITE,font=("Consolas",10,"bold"))
        c.create_text(930,18,text="BEST",anchor="e",fill=MUTED,font=("Consolas",8,"bold"))
        c.create_text(930,42,text=f"{max(self.high_score,self.score):,}",anchor="e",fill=GOLD,font=("Consolas",13,"bold"))
        status=[]
        status.append(f"BLASTER: {self.weapon_name}")
        if self.rapid_timer>0: status.append(f"OVERDRIVE {self.rapid_timer:.0f}s")
        if self.double_timer>0: status.append(f"FIRE BOOST {self.double_timer:.0f}s")
        if p["shield"]>0: status.append(f"SHIELD {p['shield']:.0f}s")
        if status:
            c.create_text(W/2,83,text="   //   ".join(status),fill=CYAN,font=("Consolas",10,"bold"))

    def draw(self):
        c=self.canvas
        c.delete("all")
        # Space dust and subtle grid
        for x in range(0,W,80):
            c.create_line(x,66,x,H,fill="#0b1328")
        for s in self.stars:
            r=s[3]
            c.create_oval(s[0],s[1],s[0]+r,s[1]+r,fill="#345077" if r==1 else "#7893c4",outline="")
        if self.state == "menu":
            self.draw_menu()
            return
        if self.state == "playing" or self.state == "paused" or self.state == "gameover":
            # faint targeting rings
            for radius in (34, 48):
                c.create_oval(self.player["x"]-radius,self.player["y"]-radius,
                              self.player["x"]+radius,self.player["y"]+radius,
                              outline="#102b42" if radius==34 else "#0d2036")
            for b in self.bullets:
                c.create_line(b["x"],b["y"]+12,b["x"],b["y"]-8,fill=b.get("color", CYAN),width=3)
                c.create_oval(b["x"]-2,b["y"]-4,b["x"]+2,b["y"]+4,fill=WHITE,outline="")
            for b in self.enemy_bullets:
                c.create_oval(b["x"]-b["r"],b["y"]-b["r"],b["x"]+b["r"],b["y"]+b["r"],
                              fill=b["color"],outline=WHITE,width=1)
            for e in self.enemies:
                self.draw_enemy(e)
            for item in self.pickups:
                x,y=item["x"],item["y"]
                c.create_polygon(x,y-12,x+12,y,x,y+12,x-12,y,fill="#10273b",outline=item["color"],width=2)
                icon = {"repair":"+","rapid":"R","double":"F","shield":"◇",
                        "twin":"II","spread":"3","heavy":"H","nova":"N"}[item["kind"]]
                c.create_text(x,y,text=icon,fill=item["color"],font=("Consolas",10,"bold"))
            self.draw_boss()
            if self.player["invuln"] <= 0 or int(time.time()*16)%2 == 0:
                self.draw_ship(self.player["x"],self.player["y"],1.0,
                               PINK if self.player["invuln"]>0 else CYAN)
            if self.player["shield"] > 0:
                x,y=self.player["x"],self.player["y"]
                c.create_oval(x-29,y-29,x+29,y+29,outline=CYAN,width=2)
            self.draw_hud()
            if self.message_timer>0:
                c.create_text(W/2,118,text=self.message,fill=GOLD,font=("Consolas",12,"bold"))
            if self.state == "paused":
                self.overlay("SYSTEM PAUSED", "Press P or click to resume")
            elif self.state == "gameover":
                self.overlay("SIGNAL LOST", f"FINAL SCORE  {self.score:,}     //     SHIPS DESTROYED  {self.kills}",
                             "Press ENTER or click to launch again")
        if self.flash>0:
            c.create_rectangle(0,0,W,H,outline=PINK,width=4)

    def overlay(self, title, subtitle, footer=""):
        c=self.canvas
        c.create_rectangle(0,0,W,H,fill="#050817",stipple="gray50",outline="")
        c.create_text(W/2,H/2-42,text=title,fill=PINK if "LOST" in title else CYAN,
                      font=("Consolas",30,"bold"))
        c.create_text(W/2,H/2+8,text=subtitle,fill=WHITE,font=("Consolas",12,"bold"))
        if footer:
            c.create_text(W/2,H/2+49,text=footer,fill=MUTED,font=("Consolas",10))

    def draw_menu(self):
        c=self.canvas
        c.delete("all")
        for x in range(0,W,80):
            c.create_line(x,0,x,H,fill="#0b1328")
        for y in range(0,H,80):
            c.create_line(0,y,W,y,fill="#0b1328")
        for s in self.stars:
            r=s[3]
            c.create_oval(s[0],s[1],s[0]+r,s[1]+r,fill="#345077" if r==1 else "#7893c4",outline="")
        # Hero ship with orbital rings
        cx,cy=W/2,190
        c.create_oval(cx-100,cy-70,cx+100,cy+70,outline="#17304c",width=2)
        c.create_oval(cx-75,cy-105,cx+75,cy+105,outline="#142641")
        self.draw_ship(cx,cy,2.0)
        for a in range(0,360,45):
            rad=math.radians(a)
            x=cx+130*math.cos(rad); y=cy+90*math.sin(rad)
            c.create_oval(x-3,y-3,x+3,y+3,fill=PURPLE,outline="")
        c.create_text(W/2,330,text="ORBITAL",fill=CYAN,font=("Consolas",42,"bold"))
        c.create_text(W/2,373,text="L A S T   L I G H T",fill=PINK,font=("Consolas",15,"bold"))
        c.create_line(310,399,650,399,fill="#263e62",width=2)
        c.create_text(W/2,430,text="THE FLEET IS GONE. YOU ARE THE LAST SIGNAL.",fill=WHITE,font=("Consolas",10,"bold"))
        c.create_text(W/2,462,text="SURVIVE THE WAVES. BREAK THE CAPITAL SHIPS.",fill=MUTED,font=("Consolas",10))
        c.create_rectangle(350,497,610,544,fill="#0e2639",outline=CYAN,width=2)
        c.create_text(W/2,520,text="▶  LAUNCH MISSION",fill=CYAN,font=("Consolas",13,"bold"))
        c.create_text(W/2,570,text="MOVE  WASD / ARROWS     •     FIRE  SPACE / J     •     PAUSE  P",fill=MUTED,font=("Consolas",9))
        c.create_text(W/2,600,text=f"PERSONAL BEST  {self.high_score:,}     //     NO INSTALLS REQUIRED",fill="#50678e",font=("Consolas",9))

    def loop(self):
        now=time.time()
        dt=now-self.last_time
        self.last_time=now
        self.update(dt)
        # tiny screen-shake offset is deliberately limited to a subtle border flash
        self.draw()
        self.root.after(16, self.loop)


def main():
    root = tk.Tk()
    SpaceCrusaderGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()
