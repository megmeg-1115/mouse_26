# mouse_26/main.py
import math
import pygame
from pygame.locals import QUIT, KEYDOWN, K_SPACE, K_r, K_ESCAPE

# -----------------------
# 基本設定
# -----------------------
WIDTH, HEIGHT = 640, 420
FPS = 60
SURVIVE_TIME = 25.0

PLAYER_RADIUS = 12
ENEMY_RADIUS  = 18
PLAYER_SPEED = 320.0

ENEMY_SPEED_START = 100.0
ENEMY_SPEED_MAX   = 300.0
ENEMY_ACCEL       = 20.0

# カラー
BG_COLOR     = (235, 255, 235)
GRASS_LIGHT  = (210, 245, 210)
GRASS_DARK   = (190, 235, 190)
PLAYER_COLOR = (150, 200, 255)
ENEMY_COLOR  = (200, 170, 190)
EAR_COLOR    = (220, 190, 200)
TAIL_COLOR   = (180, 150, 160)
TEXT_COLOR   = (30, 35, 50)

def jp_font(size):
    path = pygame.font.match_font('meiryo,ms gothic,arial unicode ms')
    return pygame.font.Font(path, size)

def clamp(x, lo, hi):
    return max(lo, min(hi, x))

def normalize(vx, vy):
    n = math.hypot(vx, vy)
    if n == 0:
        return 0.0, 0.0
    return vx / n, vy / n

def draw_mouse_enemy(screen, x, y):
    """ネズミ風の敵（丸＋耳＋しっぽ＋目）"""
    pygame.draw.line(screen, TAIL_COLOR, (x, y + ENEMY_RADIUS - 4), (x, y + ENEMY_RADIUS + 14), 3)
    pygame.draw.circle(screen, EAR_COLOR, (int(x - 10), int(y - 14)), 7)
    pygame.draw.circle(screen, EAR_COLOR, (int(x + 10), int(y - 14)), 7)
    pygame.draw.circle(screen, ENEMY_COLOR, (int(x), int(y)), ENEMY_RADIUS)
    pygame.draw.circle(screen, (40, 40, 50), (int(x - 6), int(y - 4)), 2)
    pygame.draw.circle(screen, (40, 40, 50), (int(x + 6), int(y - 4)), 2)

def build_grass_surface():
    """静止画の草背景を一度だけ作って返す"""
    surf = pygame.Surface((WIDTH, HEIGHT))
    surf.fill(BG_COLOR)
    ground_y = HEIGHT - 60
    pygame.draw.rect(surf, GRASS_LIGHT, (0, ground_y, WIDTH, 60))
    # 規則的なパターンで固定の草を描く（乱数は使わない）
    for i in range(0, WIDTH, 28):
        # 3パターンの高さを繰り返す
        h = [10, 16, 20][(i // 28) % 3]
        x = i + [0, 4, -3][(i // 28) % 3]
        pygame.draw.line(surf, GRASS_DARK, (x, ground_y), (x, ground_y - h), 2)
        pygame.draw.polygon(surf, GRASS_DARK, [
            (x, ground_y - h),
            (x - 3, ground_y - h - 5),
            (x + 3, ground_y - h - 5)
        ])
    return surf

def main():
    pygame.init()
    pygame.display.set_caption("ネズミから逃げろ！")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    font_s = jp_font(15)
    font_m = jp_font(20)
    font_l = jp_font(28)

    # 静止背景を生成して保持
    grass_bg = build_grass_surface()

    # 状態
    STATE_TITLE = 0
    STATE_PLAY  = 1
    STATE_CLEAR = 2
    STATE_OVER  = 3
    state = STATE_TITLE

    # 可変データ
    px, py = WIDTH/2, HEIGHT/2
    # 初期位置は離して配置
    enemy1_x, enemy1_y = WIDTH * 0.15, HEIGHT * 0.25  # 直追跡タイプ
    enemy2_x, enemy2_y = WIDTH * 0.85, HEIGHT * 0.75  # 先回り＋横移動タイプ
    e1_speed = ENEMY_SPEED_START
    e2_speed = ENEMY_SPEED_START
    time_left = SURVIVE_TIME

    # プレイヤー前フレーム位置（速度推定用）
    prev_px, prev_py = px, py
    t_total = 0.0  # 経過時間（横移動の周期に使用）

    def reset():
        nonlocal px, py, prev_px, prev_py
        nonlocal enemy1_x, enemy1_y, enemy2_x, enemy2_y
        nonlocal e1_speed, e2_speed, time_left, t_total
        px, py = WIDTH/2, HEIGHT/2
        prev_px, prev_py = px, py
        enemy1_x, enemy1_y = WIDTH * 0.15, HEIGHT * 0.25
        enemy2_x, enemy2_y = WIDTH * 0.85, HEIGHT * 0.75
        e1_speed = ENEMY_SPEED_START
        e2_speed = ENEMY_SPEED_START
        time_left = SURVIVE_TIME
        t_total = 0.0

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        t_total += dt

        for e in pygame.event.get():
            if e.type == QUIT:
                running = False
            elif e.type == KEYDOWN:
                if e.key == K_ESCAPE:
                    running = False
                if state == STATE_TITLE and e.key == K_SPACE:
                    reset()
                    state = STATE_PLAY
                elif state in (STATE_CLEAR, STATE_OVER):
                    if e.key == K_r:
                        reset()
                        state = STATE_TITLE
                    elif e.key == K_SPACE:
                        reset()
                        state = STATE_PLAY

        if state == STATE_PLAY:
            # 入力
            keys = pygame.key.get_pressed()
            mvx = (1 if keys[pygame.K_RIGHT] else 0) - (1 if keys[pygame.K_LEFT] else 0)
            mvy = (1 if keys[pygame.K_DOWN] else 0) - (1 if keys[pygame.K_UP] else 0)
            vx, vy = normalize(mvx, mvy)

            # プレイヤー移動
            px += vx * PLAYER_SPEED * dt
            py += vy * PLAYER_SPEED * dt
            px = clamp(px, PLAYER_RADIUS, WIDTH - PLAYER_RADIUS)
            py = clamp(py, PLAYER_RADIUS, HEIGHT - PLAYER_RADIUS)

            # 推定プレイヤー速度（ピクセル/秒）
            est_vx = (px - prev_px) / dt if dt > 0 else 0.0
            est_vy = (py - prev_py) / dt if dt > 0 else 0.0
            prev_px, prev_py = px, py

            # 敵1：一直線追跡（ベーシック）
            dx1, dy1 = px - enemy1_x, py - enemy1_y
            d1 = math.hypot(dx1, dy1)
            e1_speed = min(ENEMY_SPEED_MAX, e1_speed + ENEMY_ACCEL * dt)
            if d1 > 1e-5:
                ex1, ey1 = dx1 / d1, dy1 / d1
                enemy1_x += ex1 * e1_speed * dt
                enemy1_y += ey1 * e1_speed * dt

            # 敵2：先回り＋横移動（動きに個性）
            # 先回り（リード）目標
            lead_time = 0.28  # 少し先を見る
            target_x = px + est_vx * lead_time
            target_y = py + est_vy * lead_time

            dx2, dy2 = target_x - enemy2_x, target_y - enemy2_y
            d2 = math.hypot(dx2, dy2)
            e2_speed = min(ENEMY_SPEED_MAX, e2_speed + (ENEMY_ACCEL * 0.9) * dt)

            # 目標方向の単位ベクトル
            if d2 > 1e-5:
                dir_x, dir_y = dx2 / d2, dy2 / d2
            else:
                dir_x, dir_y = 0.0, 0.0

            # 横方向（垂直方向）成分で左右にスイング
            # dirの法線ベクトルを使い、時間でサイン揺れ
            perp_x, perp_y = -dir_y, dir_x
            sway = 0.6 * math.sin(2.6 * t_total)  # 揺れの強さと周期
            steer_x = dir_x + perp_x * sway
            steer_y = dir_y + perp_y * sway
            steer_x, steer_y = normalize(steer_x, steer_y)

            enemy2_x += steer_x * e2_speed * dt
            enemy2_y += steer_y * e2_speed * dt

            # 時間
            time_left = max(0.0, time_left - dt)

            # 当たり判定（どちらか当たれば終了）
            if math.hypot(px - enemy1_x, py - enemy1_y) <= (PLAYER_RADIUS + ENEMY_RADIUS) \
               or math.hypot(px - enemy2_x, py - enemy2_y) <= (PLAYER_RADIUS + ENEMY_RADIUS):
                state = STATE_OVER

            if time_left <= 0.0 and state == STATE_PLAY:
                state = STATE_CLEAR

        # --- 描画 ---
        # 静止背景をそのまま貼る
        screen.blit(grass_bg, (0, 0))

        # プレイヤー
        pygame.draw.circle(screen, PLAYER_COLOR, (int(px), int(py)), PLAYER_RADIUS)
        # ネズミ2体（動きは明確に異なる）
        draw_mouse_enemy(screen, enemy1_x, enemy1_y)
        draw_mouse_enemy(screen, enemy2_x, enemy2_y)

        # テキスト
        if state == STATE_TITLE:
            title = font_l.render("ネズミから逃げろ！", True, TEXT_COLOR)
            tip1  = font_m.render("スペースで開始", True, TEXT_COLOR)
            tip2  = font_s.render(f"{int(SURVIVE_TIME)}秒 逃げ切れば勝ち（敵2体）", True, TEXT_COLOR)
            tip3  = font_s.render("操作：↑↓←→／Escで終了／Rでタイトル", True, TEXT_COLOR)
            screen.blit(title, title.get_rect(center=(WIDTH/2, HEIGHT/2 - 44)))
            screen.blit(tip1,  tip1.get_rect(center=(WIDTH/2, HEIGHT/2 - 6)))
            screen.blit(tip2,  tip2.get_rect(center=(WIDTH/2, HEIGHT/2 + 22)))
            screen.blit(tip3,  tip3.get_rect(center=(WIDTH/2, HEIGHT/2 + 46)))
        elif state == STATE_PLAY:
            t = font_m.render(f"のこり {time_left:04.1f} 秒", True, TEXT_COLOR)
            screen.blit(t, (12, 8))
        elif state == STATE_CLEAR:
            msg  = font_l.render("クリア！", True, TEXT_COLOR)
            sub1 = font_m.render(f"{int(SURVIVE_TIME)}秒 逃げ切りました", True, TEXT_COLOR)
            sub2 = font_s.render("スペースで再挑戦／Rでタイトル", True, TEXT_COLOR)
            screen.blit(msg,  msg.get_rect(center=(WIDTH/2, HEIGHT/2 - 26)))
            screen.blit(sub1, sub1.get_rect(center=(WIDTH/2, HEIGHT/2 + 8)))
            screen.blit(sub2, sub2.get_rect(center=(WIDTH/2, HEIGHT/2 + 36)))
        elif state == STATE_OVER:
            msg  = font_l.render("ゲームオーバー", True, TEXT_COLOR)
            sub1 = font_m.render("ネズミにつかまりました", True, TEXT_COLOR)
            sub2 = font_s.render("スペースで再挑戦／Rでタイトル", True, TEXT_COLOR)
            screen.blit(msg,  msg.get_rect(center=(WIDTH/2, HEIGHT/2 - 26)))
            screen.blit(sub1, sub1.get_rect(center=(WIDTH/2, HEIGHT/2 + 8)))
            screen.blit(sub2, sub2.get_rect(center=(WIDTH/2, HEIGHT/2 + 36)))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
