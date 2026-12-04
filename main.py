import pygame
import random
import math
import sys

# Inicializar o Pygame
pygame.init()

# Configurações do Ecrã
WIDTH, HEIGHT = 420, 620
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Subway Runner 3D - Desafio Python")
clock = pygame.time.Clock()

# Fontes
font_hud = pygame.font.SysFont("arial", 16, bold=True)
font_title = pygame.font.SysFont("arial", 32, bold=True)
font_sub = pygame.font.SysFont("arial", 16)
font_btn = pygame.font.SysFont("arial", 18, bold=True)

# Parâmetros de Perspetiva 3D
HORIZON_Y = 210
VANISH_X = WIDTH // 2
CAMERA_Z = 180
MAX_Z = 1400
LANE_WIDTH_3D = 120

def project(x3d, y3d, z3d):
    # Impede escala gigante perto da câmara que causava o travamento
    safe_z = max(20.0, z3d)
    scale = CAMERA_Z / (CAMERA_Z + safe_z)
    x2d = VANISH_X + x3d * scale
    y2d = HORIZON_Y + (160 - y3d) * scale
    return x2d, y2d, scale

# Variáveis do Jogo
game_state = "MENU"  # "MENU", "PLAYING", "GAMEOVER"
distance = 0.0
coins = 0
speed = 14.0
run_cycle = 0.0
world_offset = 0.0

obstacles = []
coin_list = []
particles = []
buildings = []

player = {
    "lane": 0,       # -1 (Esquerda), 0 (Centro), 1 (Direita)
    "x3d": 0.0,
    "y3d": 0.0,
    "z3d": 140.0,
    "state": "running",  # "running", "jumping", "sliding"
    "action_timer": 0
}

# Gerar edifícios de fundo
for z in range(100, MAX_Z, 180):
    buildings.append({
        "z": float(z),
        "left_h": random.uniform(140, 280),
        "right_h": random.uniform(140, 280),
        "left_color": (random.randint(35, 55), random.randint(45, 65), random.randint(70, 95)),
        "right_color": (random.randint(35, 55), random.randint(45, 65), random.randint(70, 95)),
    })

def create_dust(x3d, z3d, color=(220, 210, 190)):
    for _ in range(4):
        particles.append({
            "x": x3d + random.uniform(-10, 10),
            "y": 4.0,
            "z": z3d,
            "vx": random.uniform(-1.5, 1.5),
            "vy": random.uniform(1.0, 3.0),
            "life": 18,
            "color": color
        })

def reset_game():
    global distance, coins, speed, obstacles, coin_list, particles, game_state
    distance = 0.0
    coins = 0
    speed = 14.0
    obstacles = []
    coin_list = []
    particles = []
    player["lane"] = 0
    player["x3d"] = 0.0
    player["y3d"] = 0.0
    player["state"] = "running"
    player["action_timer"] = 0
    game_state = "PLAYING"

def draw_gradient_rect(surface, top_color, bottom_color, rect):
    x, y, w, h = rect
    for i in range(h):
        ratio = i / max(1, h)
        r = int(top_color[0] + (bottom_color[0] - top_color[0]) * ratio)
        g = int(top_color[1] + (bottom_color[1] - top_color[1]) * ratio)
        b = int(top_color[2] + (bottom_color[2] - top_color[2]) * ratio)
        pygame.draw.line(surface, (r, g, b), (x, y + i), (x + w, y + i))

def draw_environment():
    # Céu em gradiente
    draw_gradient_rect(screen, (30, 60, 114), (243, 156, 18), (0, 0, WIDTH, HORIZON_Y))

    # Sol no horizonte
    pygame.draw.circle(screen, (255, 234, 167), (VANISH_X, HORIZON_Y - 12), 36)

    # Chão de gravilha
    draw_gradient_rect(screen, (44, 62, 80), (47, 50, 55), (0, HORIZON_Y, WIDTH, HEIGHT - HORIZON_Y))

    # Edifícios laterais
    for b in sorted(buildings, key=lambda item: item["z"], reverse=True):
        px_r, py_r, sc_r = project(260, 0, b["z"])
        px_l, py_l, sc_l = project(-260, 0, b["z"])

        # Esquerdo
        lh = b["left_h"] * sc_l
        if px_l > 0:
            pygame.draw.rect(screen, b["left_color"], (0, py_l - lh, px_l, lh + 40))

        # Direito
        rh = b["right_h"] * sc_r
        if px_r < WIDTH:
            pygame.draw.rect(screen, b["right_color"], (px_r, py_r - rh, WIDTH - px_r, rh + 40))

    # Muros laterais da via
    wln_x, wln_y, _ = project(-200, 0, 20)
    wlf_x, wlf_y, _ = project(-200, 0, MAX_Z)
    wrn_x, wrn_y, _ = project(200, 0, 20)
    wrf_x, wrf_y, _ = project(200, 0, MAX_Z)

    pygame.draw.polygon(screen, (127, 140, 141), [(0, HEIGHT), (wln_x, wln_y), (wlf_x, wlf_y), (0, HORIZON_Y)])
    pygame.draw.polygon(screen, (127, 140, 141), [(WIDTH, HEIGHT), (wrn_x, wrn_y), (wrf_x, wrf_y), (WIDTH, HORIZON_Y)])

    # Travessas de madeira
    for z in range(MAX_Z, 20, -50):
        real_z = z - world_offset
        if real_z <= 20:
            continue
        for lane in (-1, 0, 1):
            lx = lane * LANE_WIDTH_3D
            p1 = project(lx - 34, 0, real_z)
            p2 = project(lx + 34, 0, real_z)
            p3 = project(lx + 34, 0, real_z + 12)
            p4 = project(lx - 34, 0, real_z + 12)
            pygame.draw.polygon(screen, (78, 52, 46), [
                (p1[0], p1[1]), (p2[0], p2[1]), (p3[0], p3[1]), (p4[0], p4[1])
            ])

    # Trilhos metálicos
    for lane in (-1, 0, 1):
        lx = lane * LANE_WIDTH_3D
        for offset in (-24, 24):
            near = project(lx + offset, 1, 20)
            far = project(lx + offset, 1, MAX_Z)
            pygame.draw.line(screen, (189, 195, 199), (near[0], near[1]), (far[0], far[1]), 3)

def draw_train_3d(o):
    # Corta o desenho antes de passar pela câmara para evitar polígonos gigantes
    z_front = max(25.0, o["z"])
    z_back = o["z"] + 240.0
    if z_back < 25.0:
        return

    w, h = 44, 95
    f_bl = project(o["x"] - w, 0, z_front)
    f_br = project(o["x"] + w, 0, z_front)
    f_tl = project(o["x"] - w, h, z_front)
    f_tr = project(o["x"] + w, h, z_front)

    b_tl = project(o["x"] - w, h, z_back)
    b_tr = project(o["x"] + w, h, z_back)
    b_bl = project(o["x"] - w, 0, z_back)
    b_br = project(o["x"] + w, 0, z_back)

    # Sombra
    pygame.draw.polygon(screen, (25, 25, 30), [
        (f_bl[0] - 6, f_bl[1]), (f_br[0] + 6, f_br[1]),
        (b_br[0] + 6, b_br[1]), (b_bl[0] - 6, b_bl[1])
    ])

    # Laterais
    if o["lane"] >= 0:
        pygame.draw.polygon(screen, (146, 43, 33), [
            (f_bl[0], f_bl[1]), (b_bl[0], b_bl[1]), (b_tl[0], b_tl[1]), (f_tl[0], f_tl[1])
        ])
    if o["lane"] <= 0:
        pygame.draw.polygon(screen, (146, 43, 33), [
            (f_br[0], f_br[1]), (b_br[0], b_br[1]), (b_tr[0], b_tr[1]), (f_tr[0], f_tr[1])
        ])

    # Tejadilho
    pygame.draw.polygon(screen, (229, 231, 233), [
        (f_tl[0], f_tl[1]), (f_tr[0], f_tr[1]), (b_tr[0], b_tr[1]), (b_tl[0], b_tl[1])
    ])

    # Frente do comboio (só desenha se ainda não passou pela câmara)
    if o["z"] > 25.0:
        pygame.draw.polygon(screen, (192, 57, 43), [
            (f_bl[0], f_bl[1]), (f_br[0], f_br[1]), (f_tr[0], f_tr[1]), (f_tl[0], f_tl[1])
        ])

        # Para-brisas
        w_tl = project(o["x"] - w + 8, h - 12, z_front)
        w_tr = project(o["x"] + w - 8, h - 12, z_front)
        w_bl = project(o["x"] - w + 8, h - 42, z_front)
        w_br = project(o["x"] + w - 8, h - 42, z_front)
        pygame.draw.polygon(screen, (27, 38, 49), [
            (w_bl[0], w_bl[1]), (w_br[0], w_br[1]), (w_tr[0], w_tr[1]), (w_tl[0], w_tl[1])
        ])

        # Faróis
        l_left = project(o["x"] - w + 14, 18, z_front)
        l_right = project(o["x"] + w - 14, 18, z_front)
        pygame.draw.circle(screen, (255, 249, 196), (int(l_left[0]), int(l_left[1])), max(2, int(6 * l_left[2])))
        pygame.draw.circle(screen, (255, 249, 196), (int(l_right[0]), int(l_right[1])), max(2, int(6 * l_right[2])))

def draw_barrier_3d(o):
    if o["z"] < 25.0:
        return

    w = 46
    b_l = project(o["x"] - w, 0, o["z"])
    b_r = project(o["x"] + w, 0, o["z"])

    if o["type"] == "jump_barrier":
        t_l = project(o["x"] - w, 36, o["z"])
        t_r = project(o["x"] + w, 36, o["z"])
        sc = b_l[2]

        # Postes
        pygame.draw.rect(screen, (86, 101, 115), (b_l[0], t_l[1], max(2, 6 * sc), b_l[1] - t_l[1]))
        pygame.draw.rect(screen, (86, 101, 115), (b_r[0] - 6 * sc, t_r[1], max(2, 6 * sc), b_r[1] - t_r[1]))

        # Prancha vermelha e branca
        bar_w = t_r[0] - t_l[0]
        bar_h = max(3, 18 * sc)
        pygame.draw.rect(screen, (231, 76, 60), (t_l[0], t_l[1], bar_w, bar_h))
        pygame.draw.rect(screen, (255, 255, 255), (t_l[0] + bar_w * 0.2, t_l[1], bar_w * 0.2, bar_h))
        pygame.draw.rect(screen, (255, 255, 255), (t_l[0] + bar_w * 0.6, t_l[1], bar_w * 0.2, bar_h))
    else:
        t_l = project(o["x"] - w, 85, o["z"])
        t_r = project(o["x"] + w, 85, o["z"])
        mid_l = project(o["x"] - w, 46, o["z"])
        sc = b_l[2]

        # Postes altos
        pygame.draw.rect(screen, (44, 62, 80), (b_l[0], t_l[1], max(2, 7 * sc), b_l[1] - t_l[1]))
        pygame.draw.rect(screen, (44, 62, 80), (b_r[0] - 7 * sc, t_r[1], max(2, 7 * sc), b_r[1] - t_r[1]))

        # Placa amarela superior
        bar_w = t_r[0] - t_l[0]
        bar_h = max(4, mid_l[1] - t_l[1])
        pygame.draw.rect(screen, (243, 156, 18), (t_l[0], t_l[1], bar_w, bar_h))
        pygame.draw.rect(screen, (44, 62, 80), (t_l[0], t_l[1], bar_w, bar_h), 2)

def draw_coin_3d(c):
    if c["z"] < 25.0:
        return

    px, py, sc = project(c["x"], 26, c["z"])
    spin = abs(math.cos(pygame.time.get_ticks() * 0.006 + c["z"] * 0.02))
    rx = max(3, int(14 * sc * spin))
    ry = max(3, int(14 * sc))

    # Sombra
    sx, sy, ssc = project(c["x"], 0, c["z"])
    pygame.draw.ellipse(screen, (30, 30, 35), (sx - 10 * ssc, sy - 4 * ssc, max(2, 20 * ssc), max(2, 8 * ssc)))

    # Moeda
    pygame.draw.ellipse(screen, (241, 196, 15), (px - rx, py - ry, rx * 2, ry * 2))
    pygame.draw.ellipse(screen, (211, 84, 0), (px - rx, py - ry, rx * 2, ry * 2), max(1, int(2 * sc)))

def draw_player_3d():
    target_x = player["lane"] * LANE_WIDTH_3D
    player["x3d"] += (target_x - player["x3d"]) * 0.24

    if player["state"] == "jumping":
        progress = 1.0 - (player["action_timer"] / 34.0)
        player["y3d"] = math.sin(progress * math.pi) * 75.0
    else:
        player["y3d"] = 0.0

    # Sombra no chão
    sx, sy, ssc = project(player["x3d"], 0, player["z3d"])
    shadow_scale = max(0.4, 1.0 - player["y3d"] / 120.0)
    sw = max(4, 48 * ssc * shadow_scale)
    sh = max(2, 18 * ssc * shadow_scale)
    pygame.draw.ellipse(screen, (20, 20, 25), (sx - sw / 2, sy - sh / 2, sw, sh))

    bx, by, s = project(player["x3d"], player["y3d"], player["z3d"])
    swing = math.sin(run_cycle) * 10 * s

    if player["state"] == "sliding":
        pygame.draw.rect(screen, (44, 62, 80), (bx - 16 * s, by - 16 * s, 32 * s, 14 * s))
        pygame.draw.rect(screen, (41, 128, 185), (bx - 14 * s, by - 30 * s, 28 * s, 16 * s))
        pygame.draw.circle(screen, (245, 203, 167), (int(bx), int(by - 36 * s)), max(3, int(9 * s)))
        pygame.draw.rect(screen, (231, 76, 60), (bx - 10 * s, by - 44 * s, 20 * s, 6 * s))
    else:
        # Pernas
        pygame.draw.rect(screen, (31, 45, 61), (bx - 11 * s, by - 28 * s + swing * 0.5, 9 * s, 24 * s - swing * 0.5))
        pygame.draw.rect(screen, (31, 45, 61), (bx + 2 * s, by - 28 * s - swing * 0.5, 9 * s, 24 * s + swing * 0.5))

        # Ténis
        pygame.draw.rect(screen, (236, 240, 241), (bx - 12 * s, by - 6 * s + swing * 0.5, 11 * s, 6 * s))
        pygame.draw.rect(screen, (236, 240, 241), (bx + 1 * s, by - 6 * s - swing * 0.5, 11 * s, 6 * s))

        # Casaco
        pygame.draw.rect(screen, (41, 128, 185), (bx - 15 * s, by - 58 * s, 30 * s, 32 * s), border_radius=5)

        # Mochila
        pygame.draw.rect(screen, (230, 126, 34), (bx - 11 * s, by - 54 * s, 22 * s, 22 * s), border_radius=4)

        # Braços
        pygame.draw.rect(screen, (52, 152, 219), (bx - 20 * s, by - 54 * s - swing * 0.6, 6 * s, 20 * s))
        pygame.draw.rect(screen, (52, 152, 219), (bx + 14 * s, by - 54 * s + swing * 0.6, 6 * s, 20 * s))

        # Cabeça e Boné
        pygame.draw.circle(screen, (245, 203, 167), (int(bx), int(by - 68 * s)), max(3, int(10 * s)))
        pygame.draw.rect(screen, (231, 76, 60), (bx - 10 * s, by - 78 * s, 20 * s, 8 * s), border_radius=3)

def spawn_objects():
    if random.random() < 0.04:
        lane = random.choice([-1, 0, 1])
        too_close = any(o["lane"] == lane and o["z"] > MAX_Z - 360 for o in obstacles)
        if not too_close:
            obs_type = random.choice(["train", "jump_barrier", "slide_barrier"])
            obstacles.append({"lane": lane, "x": lane * LANE_WIDTH_3D, "z": float(MAX_Z), "type": obs_type})

    if random.random() < 0.055:
        lane = random.choice([-1, 0, 1])
        busy = any(o["lane"] == lane and o["z"] > MAX_Z - 260 for o in obstacles)
        if not busy:
            coin_list.append({"lane": lane, "x": lane * LANE_WIDTH_3D, "z": float(MAX_Z)})

def update_game():
    global distance, speed, run_cycle, world_offset, coins, game_state

    distance += speed * 0.08
    speed = 14.0 + int(distance // 120) * 1.2
    run_cycle += 0.28
    world_offset = (world_offset + speed) % 50

    if player["state"] == "running" and random.random() < 0.35:
        create_dust(player["x3d"], player["z3d"])

    for b in buildings:
        b["z"] -= speed
        if b["z"] < 25:
            b["z"] += MAX_Z

    if player["action_timer"] > 0:
        player["action_timer"] -= 1
        if player["action_timer"] == 0:
            if player["state"] == "jumping":
                create_dust(player["x3d"], player["z3d"])
            player["state"] = "running"

    spawn_objects()

    # Atualizar obstáculos
    for i in range(len(obstacles) - 1, -1, -1):
        o = obstacles[i]
        o["z"] -= speed
        z_depth = 220 if o["type"] == "train" else 25

        if o["lane"] == player["lane"] and o["z"] < player["z3d"] + 20 and o["z"] + z_depth > player["z3d"] - 10:
            hit = False
            if o["type"] == "train" and player["y3d"] < 70:
                hit = True
            elif o["type"] == "jump_barrier" and player["y3d"] < 30:
                hit = True
            elif o["type"] == "slide_barrier" and player["state"] != "sliding":
                hit = True

            if hit:
                game_state = "GAMEOVER"
                return

        if o["z"] + z_depth < 20:
            obstacles.pop(i)

    # Atualizar moedas
    for i in range(len(coin_list) - 1, -1, -1):
        c = coin_list[i]
        c["z"] -= speed

        if c["lane"] == player["lane"] and abs(c["z"] - player["z3d"]) < 35:
            coins += 1
            create_dust(c["x"], c["z"], (241, 196, 15))
            coin_list.pop(i)
            continue

        if c["z"] < 20:
            coin_list.pop(i)

    # Atualizar partículas
    for i in range(len(particles) - 1, -1, -1):
        pt = particles[i]
        pt["x"] += pt["vx"]
        pt["y"] += pt["vy"]
        pt["z"] -= speed * 0.5
        pt["life"] -= 1
        if pt["life"] <= 0 or pt["z"] < 20:
            particles.pop(i)

def draw_hud():
    # Caixa de Distância
    pygame.draw.rect(screen, (15, 23, 42), (14, 14, 185, 38), border_radius=10)
    dist_text = font_hud.render(f"DISTÂNCIA: {int(distance):04d}m", True, (250, 204, 21))
    screen.blit(dist_text, (24, 24))

    # Caixa de Moedas
    pygame.draw.rect(screen, (15, 23, 42), (WIDTH - 155, 14, 141, 38), border_radius=10)
    coin_text = font_hud.render(f"MOEDAS: {coins}", True, (250, 204, 21))
    screen.blit(coin_text, (WIDTH - 143, 24))

def draw_overlay(title, subtitle, btn_text):
    overlay_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay_surf.fill((15, 23, 42, 215))
    screen.blit(overlay_surf, (0, 0))

    t_surf = font_title.render(title, True, (250, 204, 21))
    screen.blit(t_surf, (WIDTH // 2 - t_surf.get_width() // 2, 200))

    lines = subtitle.split("\n")
    for idx, line in enumerate(lines):
        s_surf = font_sub.render(line, True, (226, 232, 240))
        screen.blit(s_surf, (WIDTH // 2 - s_surf.get_width() // 2, 260 + idx * 28))

    btn_rect = pygame.Rect(WIDTH // 2 - 110, 380, 220, 50)
    pygame.draw.rect(screen, (16, 185, 129), btn_rect, border_radius=25)
    b_surf = font_btn.render(btn_text, True, (255, 255, 255))
    screen.blit(b_surf, (btn_rect.centerx - b_surf.get_width() // 2, btn_rect.centery - b_surf.get_height() // 2))
    return btn_rect

# Loop Principal
btn_rect = pygame.Rect(WIDTH // 2 - 110, 380, 220, 50)

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if game_state in ("MENU", "GAMEOVER") and btn_rect.collidepoint(event.pos):
                reset_game()

        if event.type == pygame.KEYDOWN:
            if game_state in ("MENU", "GAMEOVER") and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                reset_game()
            elif game_state == "PLAYING":
                if event.key in (pygame.K_LEFT, pygame.K_a) and player["lane"] > -1:
                    player["lane"] -= 1
                elif event.key in (pygame.K_RIGHT, pygame.K_d) and player["lane"] < 1:
                    player["lane"] += 1
                elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_SPACE) and player["state"] == "running":
                    player["state"] = "jumping"
                    player["action_timer"] = 34
                elif event.key in (pygame.K_DOWN, pygame.K_s) and player["state"] != "sliding":
                    player["state"] = "sliding"
                    player["action_timer"] = 32

    if game_state == "PLAYING":
        update_game()

    draw_environment()

    # Ordenar objetos por profundidade Z
    render_queue = []
    for o in obstacles:
        render_queue.append((o["z"], "obs", o))
    for c in coin_list:
        render_queue.append((c["z"], "coin", c))
    render_queue.append((player["z3d"], "player", None))

    render_queue.sort(key=lambda item: item[0], reverse=True)

    for _, kind, data in render_queue:
        if kind == "obs":
            if data["type"] == "train":
                draw_train_3d(data)
            else:
                draw_barrier_3d(data)
        elif kind == "coin":
            draw_coin_3d(data)
        elif kind == "player":
            draw_player_3d()

    for pt in particles:
        px, py, sc = project(pt["x"], pt["y"], pt["z"])
        pygame.draw.circle(screen, pt["color"], (int(px), int(py)), max(1, int(4 * sc)))

    draw_hud()

    if game_state == "MENU":
        btn_rect = draw_overlay(
            "SUBWAY RUNNER 3D",
            "Setas Esquerda/Direita: Mudar linha\nSeta Cima / Espaço: Saltar\nSeta Baixo: Deslizar",
            "CORRER AGORA"
        )
    elif game_state == "GAMEOVER":
        btn_rect = draw_overlay(
            "FIM DA CORRIDA",
            f"Distância: {int(distance)}m\nMoedas recolhidas: {coins}",
            "JOGAR NOVAMENTE"
        )

    pygame.display.flip()
    clock.tick(60)