
import tkinter as tk
import random
import json
import math

WIDTH = 900
HEIGHT = 650
SAVE_FILE = "space_crusader_high_score.json"

root = tk.Tk()
root.title("SPACE CRUSADER")
root.resizable(False, False)

canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#070b1c", highlightthickness=0)
canvas.pack()

keys = set()
stars = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.choice([1, 1, 2])) for _ in range(100)]

WEAPONS = {
    "Standard": {"damage": 1, "speed": 12, "color": "#70f7ff"},
    "Twin": {"damage": 1, "speed": 12, "color": "#7cffb2"},
    "Spread": {"damage": 1, "speed": 11, "color": "#ffe66d"},
    "Heavy": {"damage": 3, "speed": 9, "color": "#ff9b54"},
    "Nova": {"damage": 2, "speed": 13, "color": "#dc8cff"},
}
WEAPON_NAMES = list(WEAPONS.keys())


def load_high_score():
    try:
        with open(SAVE_FILE, "r") as file:
            return json.load(file).get("high_score", 0)
    except (OSError, ValueError):
        return 0


high_score = load_high_score()


def save_high_score():
    try:
        with open(SAVE_FILE, "w") as file:
            json.dump({"high_score": high_score}, file)
    except OSError:
        pass


def new_game():
    global player, bullets, enemy_bullets, enemies, pickups
    global score, health, wave, frame, game_state, boss
    global weapon, rapid_timer, shield_timer, spawn_timer

    player = {"x": WIDTH / 2, "y": HEIGHT - 85}
    bullets = []
    enemy_bullets = []
    enemies = []
    pickups = []
    score = 0
    health = 100
    wave = 1
    frame = 0
    spawn_timer = 0
    game_state = "playing"
    boss = None
    weapon = "Standard"
    rapid_timer = 0
    shield_timer = 0


def distance(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def make_enemy():
    kind = random.choices(["normal", "fast", "tank"], weights=[60, 25, 15])[0]
    stats = {
        "normal": (2, 2.0, 15, "#ff5577"),
        "fast": (1, 3.5, 10, "#ffb347"),
        "tank": (5, 1.1, 23, "#bd70ff"),
    }
    hp, speed, size, color = stats[kind]
    enemies.append({
        "x": random.randint(30, WIDTH - 30), "y": -30,
        "hp": hp + wave // 4, "max_hp": hp + wave // 4,
        "speed": speed + wave * 0.08, "size": size,
        "color": color, "kind": kind,
        "shoot_timer": random.randint(50, 120),
    })


def make_boss():
    global boss
    boss = {
        "x": WIDTH / 2, "y": 95,
        "hp": 50 + wave * 8, "max_hp": 50 + wave * 8,
        "direction": 1, "shoot_timer": 50,
    }


def fire():
    x = player["x"]
    y = player["y"] - 20
    stats = WEAPONS[weapon]
    color = stats["color"]

    if weapon == "Standard":
        bullets.append({"x": x, "y": y, "vx": 0, "vy": -stats["speed"], "damage": 1, "color": color})
    elif weapon == "Twin":
        for offset in [-10, 10]:
            bullets.append({"x": x + offset, "y": y, "vx": 0, "vy": -stats["speed"], "damage": 1, "color": color})
    elif weapon == "Spread":
        for angle in [-0.22, 0, 0.22]:
            bullets.append({"x": x, "y": y, "vx": math.sin(angle) * 4, "vy": -stats["speed"], "damage": 1, "color": color})
    elif weapon == "Heavy":
        bullets.append({"x": x, "y": y, "vx": 0, "vy": -stats["speed"], "damage": 3, "color": color})
    elif weapon == "Nova":
        for angle in [-0.3, -0.15, 0, 0.15, 0.3]:
            bullets.append({"x": x, "y": y, "vx": math.sin(angle) * 5, "vy": -stats["speed"], "damage": 2, "color": color})


def drop_pickup(x, y):
    chance = random.random()
    if chance < 0.55:
        kind = random.choice(WEAPON_NAMES[1:])
    elif chance < 0.72:
        kind = "Repair"
    elif chance < 0.88:
        kind = "Rapid"
    else:
        kind = "Shield"
    pickups.append({"x": x, "y": y, "kind": kind, "speed": 2})


def destroy_enemy(enemy):
    global score
    score += 10
    if random.random() < 0.24:
        drop_pickup(enemy["x"], enemy["y"])


def update():
    global frame, score, health, wave, spawn_timer
    global rapid_timer, shield_timer, game_state, boss, high_score

    if game_state not in ("playing", "paused"):
        draw()
        root.after(16, update)
        return
    if game_state == "paused":
        draw()
        root.after(16, update)
        return

    frame += 1
    if rapid_timer > 0:
        rapid_timer -= 1
    if shield_timer > 0:
        shield_timer -= 1

    speed = 5
    if "left" in keys or "a" in keys:
        player["x"] -= speed
    if "right" in keys or "d" in keys:
        player["x"] += speed
    if "up" in keys or "w" in keys:
        player["y"] -= speed
    if "down" in keys or "s" in keys:
        player["y"] += speed

    player["x"] = max(22, min(WIDTH - 22, player["x"]))
    player["y"] = max(35, min(HEIGHT - 30, player["y"]))

    fire_delay = 5 if rapid_timer > 0 else 12
    if ("space" in keys or "j" in keys) and frame % fire_delay == 0:
        fire()

    spawn_timer += 1
    if wave % 5 == 0 and boss is None and not enemies:
        make_boss()
    if boss is None and spawn_timer > max(18, 55 - wave * 2):
        make_enemy()
        spawn_timer = 0

    for bullet in bullets[:]:
        bullet["x"] += bullet["vx"]
        bullet["y"] += bullet["vy"]
        if bullet["y"] < -20 or bullet["x"] < 0 or bullet["x"] > WIDTH:
            bullets.remove(bullet)

    for enemy in enemies[:]:
        enemy["y"] += enemy["speed"]
        enemy["shoot_timer"] -= 1
        if enemy["shoot_timer"] <= 0:
            enemy_bullets.append({
                "x": enemy["x"], "y": enemy["y"],
                "vx": (player["x"] - enemy["x"]) / 100,
                "vy": 4 + wave * 0.1,
            })
            enemy["shoot_timer"] = random.randint(70, 140)

        if enemy["y"] > HEIGHT + 30:
            enemies.remove(enemy)
            health -= 5
            continue

        if distance(enemy, player) < enemy["size"] + 15:
            enemies.remove(enemy)
            if shield_timer <= 0:
                health -= 15
            continue

        for bullet in bullets[:]:
            if distance(enemy, bullet) < enemy["size"] + 5:
                enemy["hp"] -= bullet["damage"]
                if bullet in bullets:
                    bullets.remove(bullet)
                if enemy["hp"] <= 0 and enemy in enemies:
                    enemies.remove(enemy)
                    destroy_enemy(enemy)
                break

    if boss is not None:
        boss["x"] += boss["direction"] * 2.5
        if boss["x"] > WIDTH - 90 or boss["x"] < 90:
            boss["direction"] *= -1
        boss["shoot_timer"] -= 1
        if boss["shoot_timer"] <= 0:
            for offset in [-35, 0, 35]:
                enemy_bullets.append({
                    "x": boss["x"] + offset, "y": boss["y"] + 25,
                    "vx": offset / 35 * 1.8, "vy": 4.5,
                })
            boss["shoot_timer"] = 35
        for bullet in bullets[:]:
            if distance(boss, bullet) < 55:
                boss["hp"] -= bullet["damage"]
                if bullet in bullets:
                    bullets.remove(bullet)
        if boss["hp"] <= 0:
            score += 500
            drop_pickup(boss["x"], boss["y"])
            boss = None
            wave += 1

    for bullet in enemy_bullets[:]:
        bullet["x"] += bullet["vx"]
        bullet["y"] += bullet["vy"]
        if bullet["y"] > HEIGHT + 20:
            enemy_bullets.remove(bullet)
            continue
        if distance(player, bullet) < 18:
            enemy_bullets.remove(bullet)
            if shield_timer <= 0:
                health -= 8

    for pickup in pickups[:]:
        pickup["y"] += pickup["speed"]
        if pickup["y"] > HEIGHT + 20:
            pickups.remove(pickup)
            continue
        if distance(player, pickup) < 27:
            kind = pickup["kind"]
            if kind in WEAPONS:
                weapon = kind
            elif kind == "Repair":
                health = min(100, health + 25)
            elif kind == "Rapid":
                rapid_timer = 600
            elif kind == "Shield":
                shield_timer = 400
            pickups.remove(pickup)

    health = min(100, health)
    if score > high_score:
        high_score = score
        save_high_score()
    if health <= 0:
        health = 0
        game_state = "gameover"

    draw()
    root.after(16, update)


def draw_ship(x, y):
    canvas.create_polygon(x, y - 22, x - 17, y + 17, x, y + 10, x + 17, y + 17,
                         fill="#70f7ff", outline="white", width=2)


def draw():
    canvas.delete("all")
    for x, y, size in stars:
        star_y = (y + frame * 1.5) % HEIGHT
        canvas.create_oval(x, star_y, x + size, star_y + size, fill="#6478a8", outline="")

    if game_state == "menu":
        canvas.create_text(WIDTH / 2, 190, text="SPACE CRUSADER", fill="#70f7ff", font=("Arial", 34, "bold"))
        canvas.create_text(WIDTH / 2, 255, text="Survive the waves. Defeat the bosses.", fill="white", font=("Arial", 15))
        canvas.create_text(WIDTH / 2, 325, text="Press ENTER to begin", fill="#ffe66d", font=("Arial", 19, "bold"))
        canvas.create_text(WIDTH / 2, 390, text="Move: WASD / Arrow Keys    Shoot: SPACE or J", fill="#b8c5e8", font=("Arial", 12))
        canvas.create_text(WIDTH / 2, 420, text="Pause: P    Restart after game over: ENTER", fill="#b8c5e8", font=("Arial", 12))
        canvas.create_text(WIDTH / 2, 475, text=f"Best score: {high_score}", fill="#7cffb2", font=("Arial", 14))
        return

    draw_ship(player["x"], player["y"])
    if shield_timer > 0:
        canvas.create_oval(player["x"] - 25, player["y"] - 25, player["x"] + 25, player["y"] + 25,
                           outline="#65aaff", width=3)

    for bullet in bullets:
        canvas.create_line(bullet["x"], bullet["y"], bullet["x"], bullet["y"] + 12,
                           fill=bullet["color"], width=3)

    for enemy in enemies:
        size = enemy["size"]
        canvas.create_oval(enemy["x"] - size, enemy["y"] - size, enemy["x"] + size, enemy["y"] + size,
                           fill=enemy["color"], outline="white")
        canvas.create_rectangle(enemy["x"] - size, enemy["y"] - size - 7,
                                enemy["x"] - size + (size * 2) * max(0, enemy["hp"]) / enemy["max_hp"],
                                enemy["y"] - size - 4, fill="#ff5577", outline="")

    if boss is not None:
        canvas.create_rectangle(boss["x"] - 55, boss["y"] - 30, boss["x"] + 55, boss["y"] + 30,
                                fill="#a52b77", outline="#ff9be5", width=3)
        canvas.create_text(boss["x"], boss["y"], text="BOSS", fill="white", font=("Arial", 13, "bold"))
        canvas.create_rectangle(WIDTH / 2 - 180, 48, WIDTH / 2 + 180, 60, outline="white")
        canvas.create_rectangle(WIDTH / 2 - 178, 50,
                                WIDTH / 2 - 178 + 356 * max(0, boss["hp"]) / boss["max_hp"], 58,
                                fill="#ff4d9d", outline="")

    for bullet in enemy_bullets:
        canvas.create_oval(bullet["x"] - 5, bullet["y"] - 5, bullet["x"] + 5, bullet["y"] + 5,
                           fill="#ff6688", outline="")

    pickup_colors = {
        "Twin": "#7cffb2", "Spread": "#ffe66d", "Heavy": "#ff9b54",
        "Nova": "#dc8cff", "Repair": "#ff5577", "Rapid": "#70f7ff", "Shield": "#659dff",
    }
    labels = {"Twin": "T", "Spread": "S", "Heavy": "H", "Nova": "N", "Repair": "+", "Rapid": "R", "Shield": "D"}
    for pickup in pickups:
        color = pickup_colors.get(pickup["kind"], "white")
        canvas.create_rectangle(pickup["x"] - 12, pickup["y"] - 12, pickup["x"] + 12, pickup["y"] + 12,
                                fill=color, outline="white", width=2)
        canvas.create_text(pickup["x"], pickup["y"], text=labels.get(pickup["kind"], "?"),
                           fill="#071020", font=("Arial", 10, "bold"))

    canvas.create_text(15, 15, anchor="nw", text=f"SCORE  {score}     BEST  {high_score}",
                       fill="white", font=("Arial", 13, "bold"))
    canvas.create_text(15, 42, anchor="nw", text=f"WAVE  {wave}     WEAPON  {weapon.upper()}",
                       fill=WEAPONS[weapon]["color"], font=("Arial", 12, "bold"))
    canvas.create_rectangle(15, 68, 165, 83, outline="white")
    canvas.create_rectangle(17, 70, 17 + 146 * health / 100, 81,
                            fill="#7cffb2" if health > 30 else "#ff5577", outline="")
    if rapid_timer > 0:
        canvas.create_text(180, 75, anchor="w", text="RAPID FIRE", fill="#70f7ff", font=("Arial", 10, "bold"))
    if shield_timer > 0:
        canvas.create_text(280, 75, anchor="w", text="SHIELD", fill="#659dff", font=("Arial", 10, "bold"))
    canvas.create_text(WIDTH - 15, 15, anchor="ne", text="P = PAUSE", fill="#b8c5e8", font=("Arial", 10))

    if game_state == "paused":
        canvas.create_rectangle(230, 250, 670, 390, fill="#101a35", outline="#70f7ff", width=2)
        canvas.create_text(WIDTH / 2, 290, text="PAUSED", fill="#70f7ff", font=("Arial", 28, "bold"))
        canvas.create_text(WIDTH / 2, 340, text="Press P to resume", fill="white", font=("Arial", 15))
    elif game_state == "gameover":
        canvas.create_rectangle(200, 210, 700, 445, fill="#101a35", outline="#ff5577", width=3)
        canvas.create_text(WIDTH / 2, 260, text="SHIP DESTROYED", fill="#ff5577", font=("Arial", 30, "bold"))
        canvas.create_text(WIDTH / 2, 315, text=f"Final score: {score}    Best: {high_score}", fill="white", font=("Arial", 16))
        canvas.create_text(WIDTH / 2, 365, text="Press ENTER to play again", fill="#ffe66d", font=("Arial", 16, "bold"))


def key_down(event):
    global game_state
    key = event.keysym.lower()
    if key in ("return", "enter"):
        if game_state in ("menu", "gameover"):
            new_game()
        return
    if key == "p":
        if game_state == "playing":
            game_state = "paused"
        elif game_state == "paused":
            game_state = "playing"
        return
    keys.add(key)


def key_up(event):
    keys.discard(event.keysym.lower())


root.bind("<KeyPress>", key_down)
root.bind("<KeyRelease>", key_up)
new_game()
game_state = "menu"
update()
root.mainloop()
