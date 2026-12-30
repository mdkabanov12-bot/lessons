import math


class Camera:
    def __init__(self, x=0, y=7, z=-15, speed=0.01, sensitivity=0.002):
        # Цель, вокруг которой вращаемся и на которую смотрим
        self.target = (0.0, 0.0, 0.0)

        # Сохраняем позицию сразу — она нужна для _look_at_target
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

        # Сферические координаты камеры относительно target
        dx = self.x - self.target[0]
        dy = self.y - self.target[1]
        dz = self.z - self.target[2]

        self.radius = math.sqrt(dx * dx + dy * dy + dz * dz)
        self.angle_yaw = math.atan2(dx, dz)
        horiz = math.sqrt(dx * dx + dz * dz)
        self.angle_pitch = math.atan2(dy, horiz)

        self.speed = speed
        self.sensitivity = sensitivity

        # Углы ориентации камеры (радианы)
        self.yaw = 0.0
        self.pitch = 0.0

        # Сразу выставляем ориентацию на цель
        self._look_at_target()

    def _update_position_from_spherical(self):
        """Пересчитывает x, y, z из (radius, angle_yaw, angle_pitch)."""
        tx, ty, tz = self.target
        horiz = self.radius * math.cos(self.angle_pitch)
        self.x = tx + horiz * math.sin(self.angle_yaw)
        self.y = ty + self.radius * math.sin(self.angle_pitch)
        self.z = tz + horiz * math.cos(self.angle_yaw)

    def _look_at_target(self):
        """Выставляет yaw/pitch так, чтобы камера смотрела на target."""
        tx, ty, tz = self.target
        dx = tx - self.x
        dy = ty - self.y
        dz = tz - self.z

        self.yaw = math.atan2(dx, dz)
        horiz = math.sqrt(dx * dx + dz * dz)
        self.pitch = math.atan2(dy, horiz)

    def orbit_y(self, angle_rad):
        """Вращение вокруг оси OY на angle_rad (радианы)."""
        self.angle_yaw += angle_rad
        self._update_position_from_spherical()
        self._look_at_target()

    def orbit_x(self, angle_rad):
        """Наклон вверх/вниз. Ограничен ±85°."""
        limit = math.radians(85)
        self.angle_pitch += angle_rad
        if self.angle_pitch > limit:
            self.angle_pitch = limit
        elif self.angle_pitch < -limit:
            self.angle_pitch = -limit
        self._update_position_from_spherical()
        self._look_at_target()

    def set_position(self, x, y, z):
        """Задать позицию напрямую — пересчитывает сферические координаты."""
        tx, ty, tz = self.target
        dx = x - tx
        dy = y - ty
        dz = z - tz
        self.radius = math.sqrt(dx * dx + dy * dy + dz * dz)
        self.angle_yaw = math.atan2(dx, dz)
        horiz = math.sqrt(dx * dx + dz * dz)
        self.angle_pitch = math.atan2(dy, horiz)
        self._update_position_from_spherical()
        self._look_at_target()

    def look_at(self, target):
        """Сменить цель и пересчитать ориентацию."""
        self.target = (float(target[0]), float(target[1]), float(target[2]))
        self._update_position_from_spherical()
        self._look_at_target()

    @property
    def position(self):
        return (self.x, self.y, self.z)

    @property
    def rotation(self):
        return (self.yaw, self.pitch)
