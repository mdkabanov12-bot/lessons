from engine import pygame
from engine.models import Camera
import engine.functions as Func

import time
import math

font = pygame.font.SysFont("Arial", 32)
WIDTH, HEIGHT = 800, 600
FPS = 60
WHITE = (200, 200, 200)
BLACK = (0, 0, 0)
BROWN = (77, 55, 11)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
pygame.display.set_caption("Engine Demo")

cam = Camera(x=0, y=7, z=-15)

board_end_faces = [
    (-70, -10, -70), (70, -10, -70), (70, 0, -70), (-70, 0, -70),
    (-70, -10, 70), (70, -10, 70), (70, 0, 70), (-70, 0, 70)
]
board_end_faces_indices = [
    [0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7],
    [3, 2, 6], [3, 6, 7], [0, 1, 5], [0, 5, 4],
    [0, 3, 7], [0, 7, 4], [1, 2, 6], [1, 6, 5]
]
board_end_color_pol = [BROWN]
cube_end_data = Func.prepare_mesh_faces(board_end_faces, board_end_faces_indices, board_end_color_pol)

white_faces = []
white_faces_indices = []
white_color_pol = [WHITE]
black_faces = []
black_faces_indices=[]
black_color_pol = [BLACK]

for i in range(8):
    for j in range(8):
        if (i + j) % 2 == 0:
            black_faces.append((-65+i*(130/8), 0.1, -65+j*(130/8)))
            black_faces.append((-65+(i+1)*(130/8), 0.1, -65+j*(130/8)))
            black_faces.append((-65+(i+1)*(130/8), 0.1, -65+(j+1)*(130/8)))
            black_faces.append((-65+i*(130/8), 0.1, -65+(j+1)*(130/8)))
            sz = len(black_faces)
            black_faces_indices.append((sz-4, sz-3, sz-2))
            black_faces_indices.append((sz-4, sz-1, sz-2))
        else:
            white_faces.append((-65+i*(130/8), 0.1, -65+j*(130/8)))
            white_faces.append((-65+(i+1)*(130/8), 0.1, -65+j*(130/8)))
            white_faces.append((-65+(i+1)*(130/8), 0.1, -65+(j+1)*(130/8)))
            white_faces.append((-65+i*(130/8), 0.1, -65+(j+1)*(130/8)))
            sz = len(white_faces)
            white_faces_indices.append((sz-4, sz-3, sz-2))
            white_faces_indices.append((sz-4, sz-1, sz-2))

white_data = Func.prepare_mesh_faces(white_faces, white_faces_indices, white_color_pol)
black_data = Func.prepare_mesh_faces(black_faces, black_faces_indices, black_color_pol)

zbuffer = Func.ZBuffer(WIDTH, HEIGHT)

running = True
last_time_fps = time.time() - 0.5
FPS_text = font.render("0", True, (0, 0, 0))

yaw_speed = math.radians(80)
pitch_speed = math.radians(50)

while running:
    dt = clock.tick(FPS)
    dt_sec = dt / 1000.0

    current_time = time.time()
    if current_time - last_time_fps >= 0.5:
        fps_val = 1000.0 / dt if dt > 0 else 0.0
        FPS_text = font.render(str(round(fps_val, 1)), True, (0, 0, 0))
        last_time_fps = current_time

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()

    if keys[pygame.K_RIGHT]:
        cam.orbit_y(-yaw_speed * dt_sec)
    if keys[pygame.K_LEFT]:
        cam.orbit_y(yaw_speed * dt_sec)
    if keys[pygame.K_UP]:
        cam.orbit_x(pitch_speed * dt_sec)
    if keys[pygame.K_DOWN]:
        cam.orbit_x(-pitch_speed * dt_sec)

    # 1) Заливаем фон штатным способом (без surfarray)
    screen.fill((255, 255, 255))
    zbuffer.reset()

    # 2) Блокируем поверхность и рендерим через numpy
    screen_arr = pygame.surfarray.pixels3d(screen)
    Func.render_mesh(screen, cube_end_data, cam, WIDTH, HEIGHT, fov=90,
                     zbuffer=zbuffer, screen_arr=screen_arr)
    Func.render_mesh(screen, white_data, cam, WIDTH, HEIGHT, fov=90,
                         zbuffer=zbuffer, screen_arr=screen_arr)
    Func.render_mesh(screen, black_data, cam, WIDTH, HEIGHT, fov=90,
                             zbuffer=zbuffer, screen_arr=screen_arr)
    del screen_arr   # <-- ОСВОБОЖДАЕМ БЛОКИРОВКУ

    # 3) Теперь можно блитить текст и флипать
    screen.blit(FPS_text, (10, 10))
    pygame.display.flip()

pygame.quit()