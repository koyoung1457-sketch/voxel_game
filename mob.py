import rect3
import math3
import math
import numpy as np

class Follower:
    def __init__(self, x, y, z):
        self.rect = rect3.EntityRect(x, y, z, 1, 1, 1)
        self.yaw, self.pitch = 0, 0
        self.speed = 3
        self.jump_speed = 8
        self.on_ground = False
        self.dx, self.dy, self.dz = 0, 0, 0
        self.find = False
        self.kind = "follower"

    def move(self, player):
        # 수평 거리 기준으로 추적하고, 플레이어와 겹치지 않도록 가까우면 멈춥니다.
        dx = player.x - self.rect.x
        dz = player.z - self.rect.z
        distance = math.hypot(dx, dz)
        # 너무 가까이 붙으면 시야 아래로 들어가므로 약 2블록 거리를 유지합니다.
        self.find = 2.0 < distance < 5.0
        if self.find:
            self.yaw = math.atan2(dx, dz)
            self.dx = dx / distance * self.speed
            self.dz = dz / distance * self.speed
        else:
            self.dx = self.dz = 0

    def update(self, world, dt, gravity):
        blocks = math3.get_nearby_blocks(world, self.rect)
        # ---------------- X축 ----------------
        self.rect.x += self.dx * dt

        for block in blocks:
            rect = rect3.block_rect(block)
            if self.rect.colliderect(rect):

                # 오른쪽으로 이동 중
                if self.dx > 0:
                    self.rect.x = rect.left - self.rect.width / 2
                    self.jump()

                # 왼쪽으로 이동 중
                elif self.dx < 0:
                    self.rect.x = rect.right + self.rect.width / 2
                    self.jump()

        # ---------------- Z축 ----------------
        self.rect.z += self.dz * dt

        for block in blocks:
            rect = rect3.block_rect(block)
            if self.rect.colliderect(rect):

                if self.dz > 0:
                    self.rect.z = rect.front - self.rect.depth / 2
                    self.jump()

                elif self.dz < 0:
                    self.rect.z = rect.back + self.rect.depth / 2
                    self.jump()

        # ---------------- Y축 ----------------
        self.dy -= gravity * dt

        self.rect.y += self.dy * dt


        self.on_ground = False

        for block in blocks:
            rect = rect3.block_rect(block)
            if self.rect.colliderect(rect):

                if self.dy < 0:
                    self.rect.y = rect.top
                    self.dy = 0
                    self.on_ground = True

                elif self.dy > 0:
                    self.rect.y = rect.bottom - self.rect.height
                    self.dy = 0

    def jump(self):
        if self.on_ground:
            self.dy = self.jump_speed
            self.on_ground = False

    @property
    def _local_vertical(self):
        return np.array([
            (-0.5, -0.5, -0.5),  # 0
            (+0.5, -0.5, -0.5),  # 1
            (+0.5, +0.5, -0.5),  # 2
            (-0.5, +0.5, -0.5),  # 3
            (-0.5, -0.5, +0.5),  # 4
            (+0.5, -0.5, +0.5),  # 5
            (+0.5, +0.5, +0.5),  # 6
            (-0.5, +0.5, +0.5),  # 7
        ])

    @property
    def verticals(self):
        # EntityRect.y는 발 위치이므로, 작은 모델은 몸통 중앙(y + 0.5)을 기준으로 회전합니다.
        center = self.rect.pos + np.array([0.0, self.rect.height / 2, 0.0])
        rotation = math3.rotation_matrix(self.yaw, self.pitch)
        return self._local_vertical @ rotation.T + center
    
    @property
    def faces(self):
        return [
            [(4, 5, 6, 7), "back"],  # +Z
            [(0, 1, 2, 3), "front"],  # -Z
            [(1, 5, 6, 2), "right"],  # +X
            [(0, 4, 7, 3), "left"],  # -X
            [(3, 2, 6, 7), "top"],  # +Y (윗면)
            [(0, 1, 5, 4), "bottom"]  # -Y (아랫면)
        ]
