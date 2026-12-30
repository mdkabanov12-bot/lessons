import math
import pygame
import numpy as np

NEAR_PLANE = 0.1
DEFAULT_FOV = 90


def to_radians(degrees):
    return degrees * math.pi / 180.0


def project_point(x, y, z, cam_x, cam_y, cam_z, cam_yaw, cam_pitch, fov, width, height):
    """Возвращает (screen_x, screen_y, final_z) или None."""
    dx = x - cam_x
    dy = y - cam_y
    dz = z - cam_z

    cos_yaw = math.cos(cam_yaw)
    sin_yaw = math.sin(cam_yaw)
    rx = dx * cos_yaw - dz * sin_yaw
    rz = dx * sin_yaw + dz * cos_yaw

    cos_pitch = math.cos(cam_pitch)
    sin_pitch = math.sin(cam_pitch)
    ry = dy * cos_pitch - rz * sin_pitch
    final_z = dy * sin_pitch + rz * cos_pitch

    if final_z <= NEAR_PLANE:
        return None

    fov_rad = to_radians(fov)
    scale = (width / 2) / math.tan(fov_rad / 2)
    try:
        proj_x = (rx * scale) / final_z
        proj_y = (ry * scale) / final_z
    except ZeroDivisionError:
        return None

    screen_x = width // 2 + proj_x
    screen_y = height // 2 - proj_y

    return screen_x, screen_y, final_z


# ----------------------------------------------------------------------
#  Z-buffer на numpy
# ----------------------------------------------------------------------
class ZBuffer:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        # shape (width, height) — как в pygame.surfarray (x, y)
        self.buf = np.full((width, height), np.inf, dtype=np.float32)

    def reset(self):
        self.buf.fill(np.inf)


# ----------------------------------------------------------------------
#  Растеризация с z-buffer (numpy, построчно)
# ----------------------------------------------------------------------
def draw_triangle_zbuf(screen_arr, zbuf, p1, p2, p3, color):
    """
    screen_arr — numpy-массив (W, H, 3) из pygame.surfarray
    zbuf       — numpy-массив (W, H) float32
    p1, p2, p3 — (sx, sy, z), sx/sy float, z > 0
    color      — (r, g, b)
    """
    x1, y1, z1 = p1
    x2, y2, z2 = p2
    x3, y3, z3 = p3

    H, W = zbuf.shape[1], zbuf.shape[0]

    # Ограничивающий прямоугольник
    min_x = max(0, int(math.floor(min(x1, x2, x3))))
    max_x = min(W - 1, int(math.ceil(max(x1, x2, x3))))
    min_y = max(0, int(math.floor(min(y1, y2, y3))))
    max_y = min(H - 1, int(math.ceil(max(y1, y2, y3))))

    if min_x > max_x or min_y > max_y:
        return

    # Площадь
    area = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)
    if area == 0:
        return
    inv_area = 1.0 / area

    inv_z1 = 1.0 / z1
    inv_z2 = 1.0 / z2
    inv_z3 = 1.0 / z3

    # Сетка пикселей (X, Y) — broadcasting
    xs = np.arange(min_x, max_x + 1, dtype=np.float32) + 0.5
    ys = np.arange(min_y, max_y + 1, dtype=np.float32) + 0.5
    X, Y = np.meshgrid(xs, ys, indexing='ij')  # shape (nx, ny)

    # Барицентрические координаты (векторно)
    w1 = ((x2 - X) * (y3 - Y) - (x3 - X) * (y2 - Y)) * inv_area
    w2 = ((x3 - X) * (y1 - Y) - (x1 - X) * (y3 - Y)) * inv_area
    w3 = 1.0 - w1 - w2

    # Маска «внутри треугольника»
    inside = (w1 >= -1e-6) & (w2 >= -1e-6) & (w3 >= -1e-6)
    if not inside.any():
        return

    # Интерполируем обратную глубину
    inv_z = w1 * inv_z1 + w2 * inv_z2 + w3 * inv_z3
    # там, где inv_z <= 0 — отбрасываем
    valid = inside & (inv_z > 0)
    if not valid.any():
        return

    z = np.empty_like(inv_z)
    z[valid] = 1.0 / inv_z[valid]

    # Сравнение с zbuffer только для валидных пикселей
    sub_zbuf = zbuf[min_x:max_x + 1, min_y:max_y + 1]
    closer = valid & (z < sub_zbuf)

    if not closer.any():
        return

    # Обновляем zbuffer
    sub_zbuf[closer] = z[closer]

    # Обновляем экран
    sub_screen = screen_arr[min_x:max_x + 1, min_y:max_y + 1, :]
    sub_screen[closer] = color


# ----------------------------------------------------------------------
#  Подготовка и рендер
# ----------------------------------------------------------------------
def prepare_mesh_faces(vertices, indices, colors=None):
    faces_data = []
    color_count = len(colors) if colors else 0

    for i, face_idx in enumerate(indices):
        v1 = vertices[face_idx[0]]
        v2 = vertices[face_idx[1]]
        v3 = vertices[face_idx[2]]

        color = colors[i % color_count] if colors else (255, 255, 255)

        faces_data.append({
            'verts': [v1, v2, v3],
            'color': color
        })
    return faces_data


def render_mesh(screen, faces_data, camera, width, height, fov=DEFAULT_FOV, zbuffer=None, screen_arr=None):
    """
    Рисует все грани с z-buffer.
    screen_arr — numpy (W, H, 3) из pygame.surfarray (обязательно для быстрой версии)
    zbuffer    — ZBuffer
    """
    if zbuffer is None:
        zbuffer = ZBuffer(width, height)

    if screen_arr is None:
        screen_arr = pygame.surfarray.pixels3d(screen)

    cam_pos = camera.position
    cam_rot = camera.rotation

    drawn_count = 0
    for face in faces_data:
        v1, v2, v3 = face['verts']
        p1 = project_point(v1[0]/10, v1[1]/10, v1[2]/10, *cam_pos, *cam_rot, fov, width, height)
        p2 = project_point(v2[0]/10, v2[1]/10, v2[2]/10, *cam_pos, *cam_rot, fov, width, height)
        p3 = project_point(v3[0]/10, v3[1]/10, v3[2]/10, *cam_pos, *cam_rot, fov, width, height)

        if p1 and p2 and p3:
            draw_triangle_zbuf(screen_arr, zbuffer.buf, p1, p2, p3, face['color'])
            drawn_count += 1

    return drawn_count
