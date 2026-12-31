import pygame, math, random, os, subprocess
from array import array

pygame.init(); pygame.mixer.init()
screen = pygame.display.set_mode((960, 540), pygame.SCALED)
pygame.display.set_caption("Ninja Zone X")
clock = pygame.time.Clock()
big_font = pygame.font.SysFont(None, 84)
font = pygame.font.SysFont(None, 34)
small_font = pygame.font.SysFont(None, 25)
BLACK = (5, 8, 10); WHITE = (245, 248, 245)
CHAPTER_LEVELS = {1: 15, 2: 20, 3: 30}
unlocked_level = {1: 1, 2: 1, 3: 1}
keys_owned = set(); golden_stars = set()
sound_on = True; music_on = True; hud_scale = 1.0; hud_alpha = 1.0

def find_file(name):
    for ext in [".png", ".jpg", ".jpeg"]:
        if os.path.exists(name + ext): return name + ext

def load_sprite(name, w, h):
    path = find_file(name)
    if not path: return None
    img = pygame.image.load(path).convert_alpha()
    s = min(500 / img.get_width(), 500 / img.get_height(), 1)
    img = pygame.transform.smoothscale(img, (int(img.get_width() * s), int(img.get_height() * s)))
    px = pygame.PixelArray(img)
    for a in range(img.get_width()):
        for b in range(img.get_height()):
            r, g, bl, al = img.unmap_rgb(px[a, b])
            if min(r, g, bl) > 140 and max(r, g, bl) - min(r, g, bl) < 35:
                px[a, b] = (255, 255, 255, 0)
    del px
    rect = img.get_bounding_rect()
    if rect.width and rect.height: img = img.subsurface(rect).copy()
    return pygame.transform.smoothscale(img, (w, h))

img_logo = pygame.image.load(find_file("jatoi")).convert_alpha() if find_file("jatoi") else None
img_pran = pygame.image.load(find_file("pran")).convert_alpha() if find_file("pran") else None
bg_img = pygame.transform.scale(pygame.image.load(find_file("bg")).convert_alpha(), (1440, 540)) if find_file("bg") else None
img_idle = load_sprite("ninja_idle", 88, 88)
img_run = load_sprite("ninja_run", 110, 78)
run_frames = [p for p in [img_run, load_sprite("ninja_run2", 110, 78), load_sprite("ninja_run3", 110, 78), load_sprite("ninja_run4", 110, 78)] if p]
img_jump = load_sprite("ninja_jump", 95, 80)
img_spear = load_sprite("enemy_spear", 85, 88)
img_archer = load_sprite("enemy_archer", 80, 92)
spear_frames = [p for p in [img_spear, load_sprite("enemy_spear2", 85, 88), load_sprite("enemy_spear3", 85, 88)] if p]
archer_frames = [p for p in [img_archer, load_sprite("enemy_archer2", 80, 92)] if p]
img_archer_shoot = load_sprite("enemy_archer3", 105, 92)
img_gun = load_sprite("enemy_gun", 110, 92)
img_tree = load_sprite("tree", 250, 430)
img_spikes = load_sprite("spikes", 85, 58)
img_blade = load_sprite("blade", 140, 360)
img_torii = load_sprite("torii", 200, 190)
img_coin = load_sprite("coin", 30, 30)
scarf_frames = [p for p in [load_sprite("scarf1", 125, 58), load_sprite("scarf2", 125, 58)] if p]

def make_sound(length, f1, f2, vol=9000):
    s = array("h"); phase = 0
    for i in range(length):
        phase += (f1 + (f2 - f1) * i / length) / 44100
        v = int(vol * math.sin(math.pi * i / length) * math.sin(2 * math.pi * phase))
        s.append(v); s.append(v)
    return pygame.mixer.Sound(buffer=s)

def make_wind(seed, vol):
    s = array("h"); v = 0; rnd = random.Random(seed)
    for i in range(44100 * 3):
        v += (rnd.randint(-3000, 3000) - v) * 0.02
        out = int(v * vol * (0.5 + 0.5 * math.sin(2 * math.pi * i / (44100 * 3))))
        s.append(out); s.append(out)
    return pygame.mixer.Sound(buffer=s)

def make_music(notes, vol=5000):
    s = array("h")
    for n in notes:
        for i in range(11025):
            v = int(vol * math.sin(math.pi * i / 11025) * math.sin(2 * math.pi * n * i / 44100))
            s.append(v); s.append(v)
    return pygame.mixer.Sound(buffer=s)

jump_sound = make_sound(9000, 300, 900); double_sound = make_sound(7000, 600, 1300)
shuriken_sound = make_sound(6000, 1400, 500); sword_sound = make_sound(5000, 1800, 700)
hurt_sound = make_sound(6000, 500, 150, 11000); gun_sound = make_sound(2500, 900, 200, 12000)
coin_sound = make_sound(6000, 1200, 1800); key_sound = make_sound(14000, 800, 1600)
win_sound = make_music([523, 659, 784, 1046], 7000); fire_sound = make_wind(7, 0.5)
winds = {1: make_wind(3, 0.35), 2: make_wind(9, 0.8), 3: make_wind(5, 0.55)}
menu_music = make_music([392, 494, 587, 494, 440, 587, 659, 587], 4500)
ambient_channel = pygame.mixer.Channel(0); music_channel = pygame.mixer.Channel(1)
all_sounds = [jump_sound, double_sound, shuriken_sound, sword_sound, hurt_sound, gun_sound, coin_sound, key_sound, win_sound]

def draw_bg(cam, chapter):
    if bg_img:
        off = -(cam // 3) % 1440
        for i in (-1440, 0, 1440): screen.blit(bg_img, (off + i, 0))
    else: screen.fill((52, 150, 158))
    tint = {1: None, 2: (170, 215, 255, 110), 3: (255, 140, 50, 100)}[chapter]
    if tint:
        sh = pygame.Surface((960, 540), pygame.SRCALPHA); sh.fill(tint); screen.blit(sh, (0, 0))

def blit_bottom(img, cx, bottom, flip=False):
    if img:
        pic = pygame.transform.flip(img, True, False) if flip else img
        screen.blit(pic, (cx - pic.get_width() // 2, bottom - pic.get_height()))

def draw_key(cx, cy, scale=1, color=(245, 205, 80)):
    pygame.draw.circle(screen, color, (cx - int(14 * scale), cy), int(11 * scale), max(2, int(5 * scale)))
    pygame.draw.line(screen, color, (cx - int(4 * scale), cy), (cx + int(24 * scale), cy), max(2, int(5 * scale)))
    pygame.draw.line(screen, color, (cx + int(15 * scale), cy), (cx + int(15 * scale), cy + int(10 * scale)), max(2, int(5 * scale)))
    pygame.draw.line(screen, color, (cx + int(24 * scale), cy), (cx + int(24 * scale), cy + int(13 * scale)), max(2, int(5 * scale)))

def draw_lock(cx, cy, scale=1):
    pygame.draw.arc(screen, (210, 215, 215), (cx - int(16 * scale), cy - int(30 * scale), int(32 * scale), int(36 * scale)), 0, math.pi, max(2, int(6 * scale)))
    pygame.draw.rect(screen, (210, 215, 215), (cx - int(22 * scale), cy - int(12 * scale), int(44 * scale), int(36 * scale)), border_radius=5)
    pygame.draw.circle(screen, BLACK, (cx, cy + int(3 * scale)), int(6 * scale))

def draw_snowflake(cx, cy, r):
    for a in range(6):
        ang = a * math.pi / 3
        pygame.draw.line(screen, (200, 235, 255), (cx, cy), (cx + math.cos(ang) * r, cy + math.sin(ang) * r), 3)

def draw_sun(cx, cy, r, frame):
    for a in range(8):
        ang = frame * 0.01 + a * math.pi / 4
        pygame.draw.line(screen, (255, 170, 40), (cx + math.cos(ang) * r, cy + math.sin(ang) * r), (cx + math.cos(ang) * r * 1.5, cy + math.sin(ang) * r * 1.5), 4)
    pygame.draw.circle(screen, (255, 190, 50), (cx, cy), r)

def button(rect, text, color=(190, 30, 40)):
    pygame.draw.rect(screen, color, rect, border_radius=12)
    pygame.draw.rect(screen, WHITE, rect, 2, border_radius=12)
    t = font.render(text, True, WHITE)
    screen.blit(t, (rect.centerx - t.get_width() // 2, rect.centery - t.get_height() // 2))

def quit_check(event):
    if event.type == pygame.QUIT: pygame.quit(); quit()

def logo_screen():
    if not img_logo: return
    start = pygame.time.get_ticks()
    while pygame.time.get_ticks() - start < 3000:
        for e in pygame.event.get(): quit_check(e)
        screen.fill((0, 0, 0))
        screen.blit(pygame.transform.smoothscale(img_logo, (700, 400)), (130, 70))
        pygame.display.flip(); clock.tick(60)

def pran_screen():
    if os.path.exists("pran_seen.txt"): return
    start = pygame.time.get_ticks(); total = 3 * 1000
    while pygame.time.get_ticks() - start < total:
        for e in pygame.event.get(): quit_check(e)
        done = pygame.time.get_ticks() - start
        y = int(540 - min(1, done / 800) * 540)
        screen.fill((0, 0, 0))
        if img_pran: screen.blit(pygame.transform.smoothscale(img_pran, (960, 540)), (0, y))
        pygame.display.flip(); clock.tick(60)
    open("pran_seen.txt", "w").write("seen")

def loading_screen():
    for progress in range(101):
        for e in pygame.event.get(): quit_check(e)
        draw_bg(0, 1); pygame.draw.rect(screen, BLACK, (0, 430, 960, 110))
        blit_bottom(img_tree, 150, 450); blit_bottom(img_tree, 820, 450, True)
        blit_bottom(img_idle or img_run, 480, 438)
        t = big_font.render("NINJA ZONE X", True, WHITE); screen.blit(t, (480 - t.get_width() // 2, 110))
        pygame.draw.rect(screen, (20, 60, 62), (280, 240, 400, 22))
        pygame.draw.rect(screen, (190, 30, 40), (280, 240, progress * 4, 22))
        t = font.render("LOADING " + str(progress) + "%", True, WHITE); screen.blit(t, (480 - t.get_width() // 2, 275))
        pygame.display.flip(); clock.tick(30)
def video_screen_ff(number, MediaPlayer):
    video = None
    for ext in [".mp4", ".mov", ".avi", ".mkv"]:
        if os.path.exists("gift" + str(number) + ext):
            video = os.path.abspath("gift" + str(number) + ext)
    if not video:
        return "gift" + str(number) + ".mp4 not found in folder"
    player = MediaPlayer(video)
    try:
        player.set_volume(1.0)
    except Exception:
        pass
    paused = False
    close_rect = pygame.Rect(880, 25, 55, 55)
    pause_rect = pygame.Rect(440, 470, 80, 50)
    while True:
        for e in pygame.event.get():
            quit_check(e)
            if e.type == pygame.MOUSEBUTTONDOWN:
                if close_rect.collidepoint(e.pos):
                    player.close_player(); return ""
                if pause_rect.collidepoint(e.pos):
                    paused = not paused
                    player.set_pause(paused)
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                player.close_player(); return ""
        screen.fill((0, 0, 0))
        pygame.draw.rect(screen, (15, 35, 38), (25, 15, 910, 510), border_radius=16)
        pygame.draw.rect(screen, WHITE, (25, 15, 910, 510), 2, border_radius=16)
        frame, val = player.get_frame()
        if val == "eof":
            player.close_player(); return ""
        if frame:
            img, t = frame
            w, h = img.get_size()
            surf = pygame.image.frombuffer(img.to_bytearray()[0], (w, h), "RGB")
            screen.blit(pygame.transform.scale(surf, (800, 390)), (80, 45))
        pygame.draw.rect(screen, (190, 30, 40), close_rect, border_radius=10)
        pygame.draw.line(screen, WHITE, (892, 37), (923, 68), 5)
        pygame.draw.line(screen, WHITE, (923, 37), (892, 68), 5)
        button(pause_rect, "II" if not paused else ">", (10, 60, 65))
        pygame.display.flip(); clock.tick(60)

def video_screen(number):
    try:
        from ffpyplayer.player import MediaPlayer
        return video_screen_ff(number, MediaPlayer)
    except Exception:
        pass
    import ctypes
    video = None
    for ext in [".mp4", ".mov", ".avi", ".mkv"]:
        if os.path.exists("gift" + str(number) + ext):
            video = os.path.abspath("gift" + str(number) + ext)
    if not video:
        return "gift" + str(number) + ".mp4 not found in folder"
    mci = ctypes.windll.winmm.mciSendStringW
    def cmd(text):
        return mci(text, None, 0, None)
    cmd("close giftvideo")
    opened = False
    for attempt in ['open "' + video + '" alias giftvideo',
                    'open "' + video + '" type MPEGVideo alias giftvideo',
                    'open "' + video + '" type avivideo alias giftvideo']:
        if cmd(attempt) == 0:
            opened = True
            break
        cmd("close giftvideo")
    if not opened:
        os.startfile(video)
        return "Video opened in media player"
    hwnd = pygame.display.get_wm_info()["window"]
    cmd("window giftvideo handle " + str(hwnd))
    cmd("put giftvideo destination at 80 45 800 390")
    cmd("setaudio giftvideo volume to 1000")
    cmd("play giftvideo")
    paused = False
    close_rect = pygame.Rect(880, 25, 55, 55)
    pause_rect = pygame.Rect(440, 470, 80, 50)
    while True:
        for e in pygame.event.get():
            quit_check(e)
            if e.type == pygame.MOUSEBUTTONDOWN:
                if close_rect.collidepoint(e.pos):
                    cmd("close giftvideo"); return ""
                if pause_rect.collidepoint(e.pos):
                    paused = not paused
                    cmd("pause giftvideo" if paused else "resume giftvideo")
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                cmd("close giftvideo"); return ""
        screen.fill((0, 0, 0))
        pygame.draw.rect(screen, (15, 35, 38), (25, 15, 910, 510), border_radius=16)
        pygame.draw.rect(screen, WHITE, (25, 15, 910, 510), 2, border_radius=16)
        pygame.draw.rect(screen, (190, 30, 40), close_rect, border_radius=10)
        pygame.draw.line(screen, WHITE, (892, 37), (923, 68), 5)
        pygame.draw.line(screen, WHITE, (923, 37), (892, 68), 5)
        button(pause_rect, "II" if not paused else ">", (10, 60, 65))
        pygame.display.flip(); clock.tick(60)

def gifts_screen():
    rects = [pygame.Rect(330, 170 + i * 85, 300, 64) for i in range(3)]
    back = pygame.Rect(30, 30, 120, 48); message = ""
    while True:
        for e in pygame.event.get():
            quit_check(e)
            if e.type == pygame.MOUSEBUTTONDOWN:
                if back.collidepoint(e.pos): return
                for i, rect in enumerate(rects):
                    if rect.collidepoint(e.pos):
                        
                        message = video_screen(i + 1)
        draw_bg(0, 1)
        t = big_font.render("GIFTS", True, WHITE); screen.blit(t, (480 - t.get_width() // 2, 60))
        button(back, "BACK", (10, 60, 65))
        for i, rect in enumerate(rects):
            button(rect, "GIFT " + str(i + 1), (150, 30, 90))
            draw_key(rect.x + 45, rect.centery, 0.8, (255, 210, 80))
        if message:
            t = small_font.render(message, True, (255, 150, 150)); screen.blit(t, (480 - t.get_width() // 2, 450))
        pygame.display.flip(); clock.tick(60)

def settings_screen():
    global sound_on, music_on, hud_scale, hud_alpha
    back = pygame.Rect(30, 30, 120, 48)
    rows = [pygame.Rect(280, 140 + i * 72, 400, 56) for i in range(5)]
    while True:
        for e in pygame.event.get():
            quit_check(e)
            if e.type == pygame.MOUSEBUTTONDOWN:
                if back.collidepoint(e.pos): return
                if rows[0].collidepoint(e.pos):
                    sound_on = not sound_on
                    for s in all_sounds: s.set_volume(1 if sound_on else 0)
                if rows[1].collidepoint(e.pos):
                    music_on = not music_on
                    music_channel.set_volume(1 if music_on else 0)
                    ambient_channel.set_volume(1 if music_on else 0)
                if rows[2].collidepoint(e.pos): hud_scale = 0.8 if hud_scale >= 1.3 else round(hud_scale + 0.25, 2)
                if rows[3].collidepoint(e.pos): hud_alpha = 0.4 if hud_alpha >= 1 else round(hud_alpha + 0.3, 2)
                if rows[4].collidepoint(e.pos):
                    unlocked_level.update({1: 1, 2: 1, 3: 1}); keys_owned.clear(); golden_stars.clear()
        draw_bg(0, 1)
        t = big_font.render("SETTINGS", True, WHITE); screen.blit(t, (480 - t.get_width() // 2, 45))
        button(back, "BACK", (10, 60, 65))
        labels = ["SOUND: " + ("ON" if sound_on else "OFF"), "MUSIC: " + ("ON" if music_on else "OFF"),
                  "CUSTOM HUD SIZE: " + str(int(hud_scale * 100)) + "%",
                  "HUD TRANSPARENCY: " + str(int(hud_alpha * 100)) + "%", "RESET PROGRESS"]
        for rect, label in zip(rows, labels): button(rect, label, (10, 60, 65))
        pygame.display.flip(); clock.tick(60)

def chapter_screen():
    message = ""; frame = 0
    cards = [pygame.Rect(60 + i * 290, 150, 260, 300) for i in range(3)]
    music_channel.play(menu_music, loops=-1); ambient_channel.stop()
    while True:
        frame += 1
        for e in pygame.event.get():
            quit_check(e)
            if e.type == pygame.MOUSEBUTTONDOWN:
                if pygame.Rect(800, 25, 135, 52).collidepoint(e.pos): gifts_screen(); continue
                if pygame.Rect(25, 25, 150, 52).collidepoint(e.pos): settings_screen(); continue
                for i, card in enumerate(cards):
                    if card.collidepoint(e.pos):
                        ch = i + 1
                        if ch == 1 or (ch - 1) in keys_owned: music_channel.stop(); return ch
                        message = "Get the key from the Chapter " + str(ch - 1) + " boss first"
        draw_bg(0, 1); pygame.draw.rect(screen, BLACK, (0, 470, 960, 70))
        button(pygame.Rect(25, 25, 150, 52), "SETTINGS", (10, 60, 65))
        button(pygame.Rect(800, 25, 135, 52), "GIFTS", (150, 30, 90))
        t = font.render("SELECT CHAPTER", True, WHITE); screen.blit(t, (480 - t.get_width() // 2, 60))
        names = [("CHAPTER 1", "Teal Forest - 15 Levels"), ("CHAPTER 2", "Frozen Land - 20 Levels"), ("CHAPTER 3", "Burning Land - 30 Levels")]
        for i, card in enumerate(cards):
            ch = i + 1; locked = not (ch == 1 or (ch - 1) in keys_owned)
            pygame.draw.rect(screen, (10, 35, 38), card, border_radius=14)
            if not locked: pygame.draw.rect(screen, (190, 30, 40), card, 4, border_radius=14)
            pygame.draw.rect(screen, BLACK, (card.x, card.y + 190, card.width, 110))
            if img_tree:
                small = pygame.transform.smoothscale(img_tree, (120, 205))
                screen.blit(small, (card.x + 5, card.y - 5))
                screen.blit(pygame.transform.flip(small, True, False), (card.x + 135, card.y - 18))
            if ch == 2: draw_snowflake(card.centerx, card.y + 80, 42)
            if ch == 3: draw_sun(card.centerx, card.y + 80, 34, frame)
            if locked: draw_lock(card.centerx, card.y + 150, 1.4)
            elif ch == 1: blit_bottom(img_idle or img_run, card.centerx, card.y + 195)
            t = font.render(names[i][0], True, WHITE); screen.blit(t, (card.centerx - t.get_width() // 2, card.y + 225))
            t = small_font.render(names[i][1], True, (200, 220, 218)); screen.blit(t, (card.centerx - t.get_width() // 2, card.y + 262))
        for ch in sorted(keys_owned): draw_key(880, 110 + ch * 34, 0.8)
        if message:
            t = small_font.render(message, True, (255, 150, 150)); screen.blit(t, (480 - t.get_width() // 2, 495))
        pygame.display.flip(); clock.tick(60)

def level_screen(chapter):
    total = CHAPTER_LEVELS[chapter]
    rects = [pygame.Rect(120 + (i % 6) * 125, 130 + (i // 6) * 82, 95, 62) for i in range(total)]
    back = pygame.Rect(30, 30, 120, 48); frame = 0
    while True:
        frame += 1
        for e in pygame.event.get():
            quit_check(e)
            if e.type == pygame.MOUSEBUTTONDOWN:
                if back.collidepoint(e.pos): return None
                for i, rect in enumerate(rects):
                    if rect.collidepoint(e.pos) and i + 1 <= unlocked_level[chapter]: return i + 1
        draw_bg(0, chapter); pygame.draw.rect(screen, BLACK, (0, 470, 960, 70))
        t = font.render("CHAPTER " + str(chapter) + " - SELECT LEVEL", True, WHITE); screen.blit(t, (480 - t.get_width() // 2, 55))
        if chapter == 2: draw_snowflake(870, 70, 30)
        if chapter == 3: draw_sun(870, 70, 24, frame)
        button(back, "BACK", (10, 60, 65))
        for i, rect in enumerate(rects):
            lvl = i + 1; open_lvl = lvl <= unlocked_level[chapter]; is_boss = lvl == total
            color = (120, 20, 90) if is_boss and open_lvl else (190, 30, 40) if open_lvl else (35, 45, 48)
            pygame.draw.rect(screen, color, rect, border_radius=12)
            pygame.draw.rect(screen, WHITE, rect, 2, border_radius=12)
            if open_lvl:
                t = font.render(str(lvl), True, WHITE); screen.blit(t, (rect.centerx - t.get_width() // 2, rect.y + 4))
                star = (255, 205, 50) if (chapter, lvl) in golden_stars else (0, 0, 0)
                pts = []
                for j in range(10):
                    ang = -math.pi / 2 + j * math.pi / 5; r = 13 if j % 2 == 0 else 6
                    pts.append((rect.centerx + math.cos(ang) * r, rect.y + 48 + math.sin(ang) * r))
                pygame.draw.polygon(screen, star, pts); pygame.draw.polygon(screen, WHITE, pts, 1)
                if is_boss:
                    t = small_font.render("BOSS", True, (255, 210, 80)); screen.blit(t, (rect.x + 4, rect.y + 2))
            else: draw_lock(rect.centerx, rect.centery, 0.7)
        pygame.display.flip(); clock.tick(60)

def run_level(chapter, level):
    total = CHAPTER_LEVELS[chapter]; is_boss_level = level == total
    WORLD = 2600 + level * 260 + chapter * 500; FINISH_X = WORLD - 350
    rnd = random.Random(chapter * 1000 + level)
    plats = []; px = 0
    while px < WORLD:
        pw = rnd.randint(420, 700); py = 450 if rnd.random() < 0.65 else rnd.choice([300, 350, 400, 405])
        plats.append((px, py, pw)); px += pw + rnd.randint(80, 130)
    plats[0] = (0, 450, 700); plats.append((FINISH_X - 100, 450, 600))
    walls = [(1672, 300, 28, 150)] if level == 1 and chapter == 1 else []
    spikes = [p[0] + rnd.randint(120, max(130, p[2] - 120)) for p in plats[1:-1] if rnd.random() < 0.55]
    pendulums = [(p[0] - 45, 20) for p in plats[2:-1] if rnd.random() < 0.4]
    saws = [(p[0] + p[2] // 2, p[1] - 12) for p in plats[1:-1] if rnd.random() < 0.35]
    safe_zones = list(range(500, WORLD - 300, 850)) if chapter > 1 else []
    leaves = [[rnd.randint(0, 960), rnd.randint(0, 540), rnd.uniform(0.5, 1.6)] for _ in range(45)]
    coin_list = [(WORLD // 4, 330), (WORLD // 2, 300), (WORLD * 3 // 4, 330)]
    kinds = ["spear", "archer", "gun"] + (["mage", "shield"] if chapter >= 2 else []) + (["firemage", "jumper"] if chapter >= 3 else [])
    enemies = []; count = 4 + level // 2 + chapter * 2
    for i in range(count):
        ex = 600 + i * (WORLD - 1200) // max(1, count)
        ground = [p for p in plats if p[0] < ex < p[0] + p[2]]
        kind = kinds[i % len(kinds)]
        enemies.append({"x": ex, "home": ex, "y": ground[0][1] - 52 if ground else 398, "type": kind,
                        "dir": 1, "facing": -1, "timer": rnd.randint(40, 140), "attack": 0,
                        "hp": 3 if kind == "shield" else 1, "vy": 0})
    if is_boss_level:
        hp = {1: 12, 2: 22, 3: 35}[chapter]
        enemies.append({"x": FINISH_X - 260, "home": FINISH_X - 260, "y": 360, "type": "boss", "dir": -1,
                        "facing": -1, "timer": 60, "attack": 0, "hp": hp, "maxhp": hp, "vy": 0})
    x = safe_x = 80; y = safe_y = 398; speed_y = 0
    jumps = coyote = jump_buffer = flip = 0; facing = 1; score = coins = 0; hearts = 3; frame = 0
    throw_t = sword_t = hurt_t = dash_t = dash_cd = slow_t = dead_t = 0; meter = 0
    won = game_over = got_key = False
    shurikens, arrows, bullets, magic, dust, bursts = [], [], [], [], [], []
    buttons = {"left": (55, 470), "right": (140, 470), "jump": (885, 455), "sword": (885, 375), "shuriken": (800, 420)}
    ambient_channel.stop(); ambient_channel.play(winds[chapter], loops=-1)

    def hurt():
        nonlocal hearts, hurt_t
        if hurt_t == 0 and dash_t == 0 and dead_t == 0 and not game_over:
            hearts -= 1; hurt_t = 80; hurt_sound.play()
    def damage(e):
        nonlocal score, got_key
        e["hp"] -= 1
        if e["hp"] <= 0 and e in enemies:
            enemies.remove(e); score += 500 if e["type"] == "boss" else 100
            if e["type"] == "boss": got_key = True; keys_owned.add(chapter); key_sound.play()
            for _ in range(18): bursts.append([e["x"] + 14, e["y"] + 26, rnd.uniform(-4, 4), rnd.uniform(-5, 1), 26, (20, 20, 20)])
    def do_sword():
        nonlocal sword_t, dash_t, dash_cd
        if dash_cd: return
        sword_t = dash_t = 16; dash_cd = 15 * 60; sword_sound.play()
    def do_shuriken():
        nonlocal throw_t
        throw_t = 12; shuriken_sound.play()
        shurikens.append([x + 42 if facing > 0 else x - 14, y + 18, facing * 12, 0])
    paused = False
    while True:
        moving = False; mouse = pygame.mouse.get_pressed()[0]; mpos = pygame.mouse.get_pos()
        touch = {k: mouse and math.hypot(mpos[0] - v[0], mpos[1] - v[1]) < 38 * hud_scale for k, v in buttons.items()}
        for e in pygame.event.get():
            quit_check(e)
            if e.type == pygame.KEYDOWN and not won and not game_over:
                if e.key == pygame.K_x: do_shuriken()
                if e.key == pygame.K_z: do_sword()
                if e.key == pygame.K_SPACE: jump_buffer = 10
            if e.type == pygame.MOUSEBUTTONDOWN:
                if paused:
                    if pygame.Rect(380, 210, 200, 56).collidepoint(e.pos) or math.hypot(e.pos[0] - 920, e.pos[1] - 45) < 26:
                        paused = False
                    elif pygame.Rect(380, 285, 200, 56).collidepoint(e.pos):
                        return "restart"
                    elif pygame.Rect(380, 360, 200, 56).collidepoint(e.pos):
                        return "levels"
                elif not won and not game_over and math.hypot(e.pos[0] - 920, e.pos[1] - 45) < 26:
                    paused = True                
                if game_over:
                    if pygame.Rect(300, 330, 160, 56).collidepoint(e.pos): return "levels"
                    if pygame.Rect(500, 330, 180, 56).collidepoint(e.pos): return "restart"
                elif won:
                    if pygame.Rect(300, 380, 160, 56).collidepoint(e.pos): return "next"
                    if pygame.Rect(500, 380, 180, 56).collidepoint(e.pos): return "restart"
                    if pygame.Rect(30, 30, 120, 48).collidepoint(e.pos): return "back"
                elif dead_t == 0:
                    if touch["jump"]: jump_buffer = 10
                    if touch["sword"]: do_sword()
                    if touch["shuriken"]: do_shuriken()
        if paused:
            pygame.draw.rect(screen, (30, 30, 50), (340, 140, 280, 310), border_radius=18)
            pygame.draw.rect(screen, (255, 200, 60), (340, 140, 280, 310), 3, border_radius=18)
            t = pygame.font.SysFont(None, 34).render("SETTINGS", True, (255, 200, 60)); screen.blit(t, t.get_rect(center=(480, 175)))
            for label, yy in [("RESUME", 210), ("RESTART", 285), ("LEVELS", 360)]:
                pygame.draw.rect(screen, (70, 70, 110), (380, yy, 200, 56), border_radius=14)
                t = pygame.font.SysFont(None, 26).render(label, True, WHITE); screen.blit(t, t.get_rect(center=(480, yy + 28)))
            pygame.display.flip()
            clock.tick(60)
            continue        
        prev_x = x
        keys = pygame.key.get_pressed(); speed = 3.2 if slow_t else 5.5
        if not won and not game_over and dead_t == 0:
            if keys[pygame.K_LEFT] or touch["left"]: x -= speed; facing = -1; moving = True
            if keys[pygame.K_RIGHT] or touch["right"]: x += speed; facing = 1; moving = True
            if dash_t:
                dash_t -= 1; x += facing * 17; moving = True; speed_y = min(speed_y, 0)
                for _ in range(3): dust.append([x + 14 - facing * 20, y + rnd.randint(5, 48), -facing * rnd.uniform(1, 3), 0, 12])
                for en in enemies[:]:
                    if abs(en["x"] - x) < (110 if en["type"] == "boss" else 75) and abs(en["y"] - y) < 110:
                        damage(en); dash_t = min(dash_t, 2)
        x = max(0, min(WORLD - 30, x))
        for px, py, pw in plats:
            if x + 28 > px and x < px + pw and y + 52 > py + 18 and y < py + 60:
                if prev_x + 28 <= px:
                    x = px - 28
                elif prev_x >= px + pw:
                    x = px + pw
        on_wall = False
        for wx, wy, ww, wh in walls:
            if wx - 34 < x + 28 and x < wx + ww and wy < y + 52 and y < wy + wh and (keys[pygame.K_RIGHT] or touch["right"]):
                on_wall = True; x = wx - 28
        if jump_buffer and dead_t == 0 and not game_over:
            jump_buffer -= 1
            if on_wall: speed_y = -14.5; x -= 6; jumps = 1; jump_buffer = 0; jump_sound.play()
            elif coyote: speed_y = -15; jumps = 1; coyote = 0; jump_buffer = 0; jump_sound.play()
            elif jumps == 1: speed_y = -13.5; jumps = 2; flip = 18; jump_buffer = 0; double_sound.play()
        old_bottom = y + 52; speed_y += 0.8
        if dash_t and speed_y > 0: speed_y = 0
        if on_wall and speed_y > 2: speed_y = 2
        y += speed_y; landed = False
        if speed_y >= 0:
            for px, py, pw in plats:
                if px - 8 < x + 14 < px + pw + 8 and old_bottom <= py + 10 and y + 52 >= py: y = py - 52; landed = True
        if landed: speed_y = 0; jumps = 0; coyote = 9; flip = 0; safe_x, safe_y = x, y
        elif coyote:
            coyote -= 1
            if jumps == 0: jumps = 1
        if y > 580 and dead_t == 0: hurt(); x, y = safe_x, safe_y; speed_y = 0; jumps = 0
        for sx in spikes:
            if sx - 5 < x + 24 and x + 4 < sx + 60 and any(px <= sx <= px + pw and abs(y + 52 - py) < 8 for px, py, pw in plats):
                hurt(); speed_y = -9
        for px, py in pendulums:
            ang = math.sin(frame * 0.035 + px) * 0.8
            if math.hypot(x + 14 - (px + math.sin(ang) * 345), y + 26 - (py + math.cos(ang) * 345)) < 48: hurt()
        for sx, sy in saws:
            if math.hypot(x + 14 - sx, y + 26 - sy) < 40: hurt()
        if x >= FINISH_X and (not is_boss_level or got_key) and not won:
            won = True; win_sound.play()
            if level < total: unlocked_level[chapter] = max(unlocked_level[chapter], level + 1)
            if coins: golden_stars.add((chapter, level))
        if chapter > 1 and not won and not game_over and dead_t == 0:
            if any(abs(x - zx) < 95 for zx in safe_zones):
                meter = max(0, meter - 1.6)
                if frame % 50 == 0: fire_sound.play()
            else: meter += 100 / (26 * 60)
            if meter >= 100:
                dead_t = 70; hearts -= 1
                color = (240, 250, 255) if chapter == 2 else (255, 120, 30)
                for _ in range(40): bursts.append([x + 14, y + 26, rnd.uniform(-6, 6), rnd.uniform(-7, 3), 45, color])
                hurt_sound.play()
        if dead_t:
            dead_t -= 1
            if dead_t == 0: meter = 0; x, y = safe_x, safe_y; speed_y = 0
        for s in shurikens: s[0] += s[2]; s[3] += 30
        shurikens = [s for s in shurikens if 0 < s[0] < WORLD]
        for a in arrows: a[0] += a[2]
        arrows = [a for a in arrows if 0 < a[0] < WORLD]
        for b in bullets: b[0] += b[2]
        bullets = [b for b in bullets if 0 < b[0] < WORLD]
        for m in magic: m[0] += m[2]; m[1] += m[3]
        magic = [m for m in magic if 0 < m[0] < WORLD and m[1] < 560]
        for d in dust: d[0] += d[2]; d[1] += d[3]; d[4] -= 1
        dust = [d for d in dust if d[4] > 0]
        for b in bursts: b[0] += b[2]; b[1] += b[3]; b[3] += 0.25; b[4] -= 1
        bursts = [b for b in bursts if b[4] > 0]
        throw_t = max(0, throw_t - 1); sword_t = max(0, sword_t - 1); flip = max(0, flip - 1)
        hurt_t = max(0, hurt_t - 1); dash_cd = max(0, dash_cd - 1); slow_t = max(0, slow_t - 1)

        for en in enemies:
            en["facing"] = 1 if x > en["x"] else -1
            en["attack"] = max(0, en["attack"] - 1); en["timer"] -= 1
            if en["type"] == "jumper":
                en["vy"] += 0.7; en["y"] += en["vy"]
                ground = [p for p in plats if p[0] < en["x"] < p[0] + p[2]]
                gy = ground[0][1] - 52 if ground else 398
                if en["y"] >= gy:
                    en["y"] = gy
                    if en["timer"] <= 0 and abs(x - en["x"]) < 420: en["vy"] = -11; en["timer"] = 55
                if en["vy"] < 0: en["x"] += en["facing"] * 3.4
            elif en["type"] == "boss":
                if abs(x - en["x"]) < 700:
                    en["x"] += en["facing"] * (1.1 + chapter * 0.35)
                    en["x"] = max(en["home"] - 420, min(en["home"] + 220, en["x"]))
                if en["timer"] <= 0 and abs(x - en["x"]) < 650:
                    for spread in (-2.2, 0, 2.2):
                        magic.append([en["x"] + 14 + en["facing"] * 60, en["y"] + 30, en["facing"] * 7, spread, "boss"])
                    gun_sound.play(); en["timer"] = max(45, 110 - chapter * 18)
            elif en["type"] not in ("gun", "mage", "firemage"):
                en["x"] += en["dir"]
                if en["x"] < en["home"] - 55 or en["x"] > en["home"] + 55: en["dir"] = -en["dir"]
            if en["type"] == "archer" and en["timer"] <= 0 and abs(x - en["x"]) < 480 and abs(y - en["y"]) < 160:
                arrows.append([en["x"] + 14 + en["facing"] * 30, en["y"] + 18, en["facing"] * 8]); en["timer"] = 150
            if en["type"] == "gun" and en["timer"] <= 0 and abs(x - en["x"]) < 560 and abs(y - en["y"]) < 160:
                bullets.append([en["x"] + 14 + en["facing"] * 48, en["y"] + 14, en["facing"] * 14])
                gun_sound.play(); en["attack"] = 6; en["timer"] = 55
            if en["type"] in ("mage", "firemage") and en["timer"] <= 0 and abs(x - en["x"]) < 520:
                magic.append([en["x"] + 14 + en["facing"] * 35, en["y"] + 16, en["facing"] * 6.5,
                              (y - en["y"]) / 90, "ice" if en["type"] == "mage" else "fire"])
                en["attack"] = 12; en["timer"] = 130
            if en["type"] == "spear" and abs(x - en["x"]) < 72 and abs(y - en["y"]) < 60 and en["timer"] <= 0:
                en["attack"] = 15; en["timer"] = 90
        for s in shurikens[:]:
            for en in enemies[:]:
                big = 55 if en["type"] == "boss" else 15
                if en["x"] - big < s[0] < en["x"] + 43 + big and en["y"] - 30 < s[1] < en["y"] + 70:
                    if en["type"] != "shield" or (s[2] > 0) != (en["facing"] > 0): damage(en)
                    if s in shurikens: shurikens.remove(s)
                    break
        for a in arrows[:]:
            if x < a[0] < x + 28 and y < a[1] < y + 52: arrows.remove(a); hurt()
        for b in bullets[:]:
            if x < b[0] < x + 28 and y < b[1] < y + 52: bullets.remove(b); hurt()
        for m in magic[:]:
            if x - 6 < m[0] < x + 34 and y - 6 < m[1] < y + 58:
                magic.remove(m)
                if m[4] == "ice":
                    slow_t = 180
                    if chapter == 2: meter = min(99, meter + 18)
                hurt()
        for c in coin_list[:]:
            if math.hypot(x + 14 - c[0], y + 26 - c[1]) < 38:
                coin_list.remove(c); coins += 1; score += 50; coin_sound.play()
        if hearts <= 0: game_over = True

        cam = max(0, min(WORLD - 960, int(x - 360)))
        draw_bg(cam, chapter); pygame.draw.rect(screen, (6, 28, 30), (0, 455, 960, 85))
        for px, py, pw in plats:
            sx = px - cam
            if sx + pw < -50 or sx > 1010: continue
            pygame.draw.rect(screen, BLACK, (sx, py, pw, 540 - py))
            if chapter == 2: pygame.draw.rect(screen, (235, 248, 255), (sx, py, pw, 9))
            if chapter == 3: pygame.draw.rect(screen, (120, 45, 20), (sx, py, pw, 7))
        for n in range(0, WORLD, 900):
            tx = n + 300
            for px, py, pw in plats:
                if px < tx < px + pw: blit_bottom(img_tree, tx - cam, py + 6, n % 1800 == 900)
        for sx in spikes:
            for px, py, pw in plats:
                if px <= sx <= px + pw: blit_bottom(img_spikes, sx + 28 - cam, py + 4)
        for px, py in pendulums:
            if img_blade:
                ang = math.degrees(math.sin(frame * 0.035 + px) * 0.8)
                rot = pygame.transform.rotate(img_blade, ang)
                center = pygame.Vector2(px - cam, py) + pygame.Vector2(0, 180).rotate(-ang)
                screen.blit(rot, rot.get_rect(center=center))
        for sx, sy in saws:
            cx = sx - cam
            for i in range(12):
                a = frame * 0.12 + i * math.pi / 6
                pygame.draw.polygon(screen, BLACK, [(cx + math.cos(a) * 24, sy + math.sin(a) * 24),
                    (cx + math.cos(a + 0.25) * 36, sy + math.sin(a + 0.25) * 36),
                    (cx + math.cos(a + 0.5) * 24, sy + math.sin(a + 0.5) * 24)])
            pygame.draw.circle(screen, (90, 20, 28), (cx, sy), 17)
        for zx in safe_zones:
            ground = [p for p in plats if p[0] < zx < p[0] + p[2]]
            gy = ground[0][1] if ground else 450; cx = zx - cam
            if -150 < cx < 1110:
                if chapter == 2:
                    pygame.draw.line(screen, (90, 55, 30), (cx - 34, gy - 2), (cx + 34, gy - 10), 7)
                    pygame.draw.line(screen, (70, 40, 22), (cx + 34, gy - 2), (cx - 34, gy - 10), 7)
                    for i in range(4):
                        fh = 34 + math.sin(frame * 0.35 + i * 1.7) * 12; fw = 26 - i * 5
                        pygame.draw.polygon(screen, [(230, 80, 20), (245, 140, 30), (255, 200, 60), (255, 240, 160)][i],
                            [(cx - fw, gy - 6), (cx + math.sin(frame * 0.3 + i) * 7, gy - 6 - fh), (cx + fw, gy - 6)])
                else:
                    pygame.draw.polygon(screen, (45, 40, 48), [(cx - 85, gy), (cx - 55, gy - 105), (cx + 55, gy - 105), (cx + 85, gy)])
                    pygame.draw.ellipse(screen, (15, 25, 35), (cx - 42, gy - 82, 84, 82))
                    for i in range(5):
                        ix = cx - 32 + i * 16
                        pygame.draw.polygon(screen, (190, 235, 255), [(ix, gy - 78), (ix + 7, gy - 78), (ix + 3, gy - 56 - (i % 3) * 9)])
                    pygame.draw.ellipse(screen, (200, 240, 255), (cx - 38, gy - 14, 76, 16))
        for cx, cy in coin_list:
            bob = math.sin(frame * 0.08 + cx) * 4
            if img_coin: screen.blit(img_coin, (cx - cam - 15, cy + bob - 15))
        blit_bottom(img_torii, FINISH_X + 60 - cam, 452)
        if got_key and not won: draw_key(FINISH_X + 60 - cam, 300 + math.sin(frame * 0.08) * 6, 1.3)
        for d in dust: pygame.draw.circle(screen, (40, 70, 70), (d[0] - cam, d[1]), max(2, d[4] // 4))
        for b in bursts: pygame.draw.circle(screen, b[5], (b[0] - cam, b[1]), 5)

        for en in enemies:
            if not -160 < en["x"] - cam < 1120: continue
            if en["type"] == "boss":
                if img_spear:
                    big = pygame.transform.smoothscale(img_spear, (190, 200))
                    if en["facing"] > 0: big = pygame.transform.flip(big, True, False)
                    screen.blit(big, (en["x"] + 14 - cam - 95, en["y"] - 110))
                pygame.draw.rect(screen, (40, 10, 15), (en["x"] - 55 - cam, en["y"] - 125, 140, 14))
                pygame.draw.rect(screen, (220, 40, 60), (en["x"] - 55 - cam, en["y"] - 125, 140 * max(0, en["hp"]) / en["maxhp"], 14))
                continue
            if en["type"] == "spear":
                pic = spear_frames[((frame + en["home"]) // 14) % len(spear_frames)] if spear_frames else img_spear
                if en["attack"] and pic: pic = pygame.transform.rotate(pic, -8 * en["facing"])
            elif en["type"] == "gun":
                pic = pygame.transform.rotate(img_gun, 2) if en["attack"] and img_gun else img_gun
            elif en["type"] in ("mage", "firemage", "shield", "jumper"):
                pic = img_archer_shoot if en["attack"] else img_archer
            elif en["timer"] > 125 and img_archer_shoot: pic = img_archer_shoot
            else: pic = archer_frames[((frame + en["home"]) // 16) % len(archer_frames)] if archer_frames else img_archer
            bob = abs(math.sin(frame * 0.18 + en["x"])) * 4 if en["type"] not in ("gun", "jumper") else 0
            blit_bottom(pic, en["x"] + 14 - cam, en["y"] + 48 - bob, en["facing"] > 0)
            if en["type"] == "shield":
                sx = en["x"] + 14 - cam + en["facing"] * 34
                pygame.draw.ellipse(screen, (150, 160, 170), (sx - 12, en["y"] - 28, 24, 72))
            if en["type"] in ("mage", "firemage"):
                color = (160, 225, 255) if en["type"] == "mage" else (255, 140, 40)
                pygame.draw.circle(screen, color, (en["x"] + 14 - cam + en["facing"] * 34, en["y"] + 12), 8)
            if en["type"] == "gun" and en["attack"] > 3:
                pygame.draw.circle(screen, (255, 190, 60), (en["x"] + 14 - cam + en["facing"] * 52, en["y"] + 14), 7)

        if dead_t == 0 and not game_over and hurt_t % 10 < 7:
            if jumps or dash_t: pic = img_jump if jumps else (run_frames[0] if run_frames else img_run); bob = 0
            elif moving and run_frames: pic = run_frames[(frame // 6) % len(run_frames)]; bob = abs(math.sin(frame * 0.45)) * 5
            else: pic = img_idle or img_run; bob = math.sin(frame * 0.06) * 2
            if scarf_frames:
                scarf = scarf_frames[(frame // (7 if moving or jumps else 16)) % len(scarf_frames)]
                scarf = pygame.transform.rotate(scarf, math.sin(frame * 0.18) * 6)
                if facing > 0: screen.blit(scarf, (x + 18 - cam - scarf.get_width(), y - 40 - bob))
                else: screen.blit(pygame.transform.flip(scarf, True, False), (x + 10 - cam, y - 40 - bob))
            if pic and flip: pic = pygame.transform.rotate(pic, (18 - flip) / 18 * 360 * facing)
            if pic:
                draw_pic = pygame.transform.flip(pic, True, False) if facing < 0 else pic
                screen.blit(draw_pic, (x + 14 - cam - draw_pic.get_width() // 2, y + 48 - bob - draw_pic.get_height()))
            if sword_t:
                hand = (x + 14 - cam + facing * 30, y + 14); tip = (hand[0] + facing * 70, hand[1] - 10)
                pygame.draw.line(screen, (240, 245, 245), hand, tip, 5)
                pygame.draw.line(screen, BLACK, hand, tip, 2)

        for s in shurikens:
            for a in range(4):
                ang = math.radians(s[3] + a * 90)
                pygame.draw.line(screen, BLACK, (s[0] - cam, s[1]), (s[0] - cam + math.cos(ang) * 9, s[1] + math.sin(ang) * 9), 3)
        for a in arrows: pygame.draw.line(screen, BLACK, (a[0] - cam, a[1]), (a[0] - cam - (18 if a[2] > 0 else -18), a[1]), 3)
        for b in bullets: pygame.draw.line(screen, (255, 210, 80), (b[0] - cam, b[1]), (b[0] - cam - (16 if b[2] > 0 else -16), b[1]), 3)
        for m in magic:
            color = {"ice": (170, 230, 255), "fire": (255, 130, 35), "boss": (200, 80, 255)}[m[4]]
            pygame.draw.circle(screen, color, (m[0] - cam, m[1]), 9); pygame.draw.circle(screen, WHITE, (m[0] - cam, m[1]), 4)
        for leaf in leaves:
            leaf[1] += leaf[2]; leaf[0] += math.sin(frame * 0.05 + leaf[1] * 0.05)
            if leaf[1] > 545: leaf[1] = -5; leaf[0] = rnd.randint(0, 960)
            if chapter == 2: pygame.draw.circle(screen, WHITE, (leaf[0], leaf[1]), 3)
            elif chapter == 3: pygame.draw.circle(screen, (255, 150, 60), (leaf[0], leaf[1]), 2)
            else: pygame.draw.ellipse(screen, (70, 130, 125), (leaf[0], leaf[1], 8, 4))

        pygame.draw.rect(screen, (10, 35, 38), (12, 12, 220, 74), border_radius=8)
        for i in range(3):
            hx = 28 + i * 26; color = (230, 45, 65) if i < hearts else (70, 70, 70)
            pygame.draw.circle(screen, color, (hx - 5, 30), 6); pygame.draw.circle(screen, color, (hx + 5, 30), 6)
            pygame.draw.polygon(screen, color, [(hx - 10, 33), (hx + 10, 33), (hx, 47)])
        t = small_font.render("CHAPTER " + str(chapter) + "  LEVEL " + str(level), True, WHITE); screen.blit(t, (100, 20))
        if img_coin: screen.blit(pygame.transform.smoothscale(img_coin, (20, 20)), (26, 50))
        t = small_font.render(str(coins) + "    " + str(score), True, WHITE); screen.blit(t, (54, 48))
        pygame.draw.circle(screen, (10, 35, 38), (920, 45), 26)
        pygame.draw.circle(screen, WHITE, (920, 45), 26, 2)
        for a in range(8):
            ang = a * math.pi / 4
            pygame.draw.line(screen, WHITE, (920 + math.cos(ang) * 10, 45 + math.sin(ang) * 10), (920 + math.cos(ang) * 17, 45 + math.sin(ang) * 17), 5)
        pygame.draw.circle(screen, WHITE, (920, 45), 7)
        if chapter > 1:
            t = small_font.render("COLD" if chapter == 2 else "HEAT", True, WHITE)
            screen.blit(t, (480 - t.get_width() // 2, 486))
            pygame.draw.rect(screen, (15, 25, 30), (280, 512, 400, 16), border_radius=8)
            pygame.draw.rect(screen, (150, 220, 255) if chapter == 2 else (255, 130, 40), (280, 512, meter * 4, 16), border_radius=8)
            pygame.draw.rect(screen, WHITE, (280, 512, 400, 16), 2, border_radius=8)
        for name, (bx, by) in buttons.items():
            r = int((40 if name == "jump" else 32) * hud_scale)
            sh = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(sh, (10, 30, 32, int(110 * hud_alpha)), (r, r), r)
            pygame.draw.circle(sh, (255, 255, 255, 150), (r, r), r, 2); screen.blit(sh, (bx - r, by - r))
            if name == "left": pygame.draw.polygon(screen, WHITE, [(bx + 10, by - 13), (bx - 13, by), (bx + 10, by + 13)])
            elif name == "right": pygame.draw.polygon(screen, WHITE, [(bx - 10, by - 13), (bx + 13, by), (bx - 10, by + 13)])
            elif name == "jump" and img_jump: screen.blit(pygame.transform.smoothscale(img_jump, (52, 44)), (bx - 26, by - 22))
            elif name == "sword": pygame.draw.line(screen, WHITE, (bx - 13, by + 13), (bx + 14, by - 14), 5)
            elif name == "shuriken":
                for a in range(4):
                    ang = a * math.pi / 2
                    pygame.draw.line(screen, WHITE, (bx, by), (bx + math.cos(ang) * 15, by + math.sin(ang) * 15), 4)
        if dash_cd:
            bx, by = buttons["sword"]
            sh = pygame.Surface((64, 64), pygame.SRCALPHA)
            pygame.draw.circle(sh, (0, 0, 0, 150), (32, 32), 32); screen.blit(sh, (bx - 32, by - 32))
            t = font.render(str(dash_cd // 60 + 1), True, (255, 210, 80))
            screen.blit(t, (bx - t.get_width() // 2, by - t.get_height() // 2))
        if game_over:
            sh = pygame.Surface((960, 540), pygame.SRCALPHA); sh.fill((30, 0, 0, 160)); screen.blit(sh, (0, 0))
            t = big_font.render("GAME OVER", True, (255, 90, 90)); screen.blit(t, (480 - t.get_width() // 2, 200))
            button(pygame.Rect(300, 330, 160, 56), "BACK", (10, 60, 65))
            button(pygame.Rect(500, 330, 180, 56), "RESTART")
        if won:
            sh = pygame.Surface((960, 540), pygame.SRCALPHA); sh.fill((0, 20, 22, 150)); screen.blit(sh, (0, 0))
            blit_bottom(img_idle or img_run, 480, 200)
            if got_key:
                draw_key(480, 235, 1.6)
                t = font.render("YOU GOT THE KEY", True, (255, 210, 80)); screen.blit(t, (480 - t.get_width() // 2, 255))
            t = big_font.render("LEVEL COMPLETE", True, WHITE); screen.blit(t, (480 - t.get_width() // 2, 285))
            t = font.render("Score: " + str(score) + "   Coins: " + str(coins) + "   Hearts: " + str(hearts), True, (245, 205, 80))
            screen.blit(t, (480 - t.get_width() // 2, 360))
            button(pygame.Rect(300, 380, 160, 56), "NEXT")
            button(pygame.Rect(500, 380, 180, 56), "RESTART", (10, 60, 65))
            button(pygame.Rect(30, 30, 120, 48), "BACK", (10, 60, 65))
        pygame.display.flip(); frame += 1; clock.tick(60)

logo_screen(); loading_screen(); pran_screen()
while True:
    chapter = chapter_screen()
    while True:
        level = level_screen(chapter)
        if level is None: break
        result = None
        while True:
            result = run_level(chapter, level)
            if result == "restart": continue
            if result == "next" and level < CHAPTER_LEVELS[chapter]: level += 1; continue
            break
        if result == "levels": continue
        if result in ("back", "next"): break