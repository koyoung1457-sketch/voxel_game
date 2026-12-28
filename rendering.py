import math, pygame
import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import gluPerspective

from blocks import BLOCKS
import math3
import texture

# 텍스처가 전혀 준비되지 않은 극단적인 경우(예: load_all_textures()를 아직 호출하지
# 않은 상태)에만 쓰는 고정 폴백 색입니다. 정상적으로는 texture.get_texture()가
# 항상 유효한 텍스처(정상 텍스처 또는 누락 텍스처)를 돌려주므로 거의 쓰일 일이 없습니다.
FALLBACK_COLOR = (255, 0, 255)

# (x오프셋, y오프셋, z오프셋), 정점 인덱스, 텍스처 면 이름
FACE_DEFS = (
    ((0, 0, 1), (4, 5, 6, 7), "side"),    # +Z
    ((0, 0, -1), (0, 1, 2, 3), "side"),   # -Z
    ((1, 0, 0), (1, 5, 6, 2), "side"),    # +X
    ((-1, 0, 0), (0, 4, 7, 3), "side"),   # -X
    ((0, 1, 0), (3, 2, 6, 7), "top"),     # +Y (윗면)
    ((0, -1, 0), (0, 1, 5, 4), "bottom"), # -Y (아랫면)
)

# 정점 4개 순서에 맞춘 UV 좌표 (좌하단 -> 우하단 -> 우상단 -> 좌상단)
FACE_UV = ((0, 0), (1, 0), (1, 1), (0, 1))

# 와이어프레임 큐브의 모서리 12개 (정점 인덱스 쌍)
CUBE_EDGES = (
    (0, 1), (1, 2), (2, 3), (3, 0),  # 뒷면
    (4, 5), (5, 6), (6, 7), (7, 4),  # 앞면
    (0, 4), (1, 5), (2, 6), (3, 7),  # 앞뒤 연결
)


class Rendering:
    """
    카메라 회전/이동 수식(math3.world_to_screen)은 기존 그대로 재사용하고,
    "투영 + 폴리곤 채우기 + 깊이 정렬 + 텍스처 입히기"를 OpenGL(GPU)에게 맡깁니다.
    """

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.chunk_lists = {}
        self.ui_texture = None
        self.ui_texture_size = None

        glEnable(GL_DEPTH_TEST)
        glClearColor(94 / 255, 194 / 255, 209 / 255, 1.0)

    def set_projection(self, fov, near=0.05, far=200.0):
        # 기존 math3.project()는 "가로" 화면 기준 focal length를 썼으므로
        # (수평 FOV 기준), gluPerspective가 요구하는 수직 FOV로 변환해줍니다.
        aspect = self.width / self.height
        horizontal_fov_rad = math.radians(fov)
        vertical_fov_rad = 2 * math.atan(math.tan(horizontal_fov_rad / 2) / aspect)
        vertical_fov_deg = math.degrees(vertical_fov_rad)

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(vertical_fov_deg, aspect, near, far)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

    def begin_frame(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    def clear_world(self):
        """월드가 바뀌면 같은 청크 좌표에서도 이전 지형을 재사용하지 않는다."""
        for list_id in self.chunk_lists.values():
            glDeleteLists(list_id, 1)
        self.chunk_lists.clear()
        self._active_world = None

    def prepare_spawn(self, world, chunks, on_progress):
        self._active_world = world
        chunks = list(chunks)
        for i, chunk in enumerate(chunks, 1):
            self.chunk_lists[chunk.pos] = self._compile_chunk(chunk)
            world.dirty_chunks.discard(chunk.pos)
            on_progress(i / len(chunks))

    def painters_algorithm(self, cx, cy, cz, yaw, pitch, world, chunks, entities, mobs):
        self._active_world = world
        dirty = world.dirty_chunks
        visible_positions = {chunk.pos for chunk in chunks}
        for pos in dirty.intersection(visible_positions):
            old = self.chunk_lists.pop(pos, None)
            if old is not None:
                glDeleteLists(old, 1)

        for chunk in chunks:
            if chunk.pos not in self.chunk_lists:
                self.chunk_lists[chunk.pos] = self._compile_chunk(chunk)

        # 기존 좌표 변환(R @ (position - camera))을 OpenGL 행렬로 적용합니다.
        rotation = math3.rotation_matrix(yaw, pitch)
        transform = np.eye(4, dtype=np.float32)
        transform[:3, :3] = np.diag((1.0, 1.0, -1.0)) @ rotation
        transform[:3, 3] = -transform[:3, :3] @ np.array((cx, cy, cz), dtype=np.float32)
        glMatrixMode(GL_MODELVIEW)
        glLoadMatrixf(transform.T.copy())

        for chunk in chunks:
            glCallList(self.chunk_lists[chunk.pos])
        world.dirty_chunks.difference_update(visible_positions)

        for entity in entities:
            if entity.kind not in BLOCKS:
                self._draw_item_icon(entity, rotation)
                continue
            for face, face_name in entity.faces:
                tex_id = texture.get_texture(entity.kind, face_name)
                self._draw_entity_face(face, entity.verticals, tex_id)

        for mob in mobs:
            for face, face_name in mob.faces:
                tex_id = texture.get_texture(mob.kind, face_name, mob=True)
                self._draw_mob_face(cx, cy, cz, yaw, pitch, face, mob.verticals, tex_id)

        # 블록·엔티티·몹 모두 같은 카메라 행렬로 그렸으므로 다음 프레임을 위해 초기화합니다.
        glLoadIdentity()

    def _compile_chunk(self, chunk):
        list_id = glGenLists(1)
        glNewList(list_id, GL_COMPILE)
        for x, y, z in chunk.blocks:
            kind = chunk.get_kind((x, y, z))
            wx, wy, wz = chunk.pos[0] * 16 + x, chunk.pos[1] * 16 + y, chunk.pos[2] * 16 + z
            for (dx, dy, dz), idx, face_name in FACE_DEFS:
                neighbor = (wx + dx, wy + dy, wz + dz)
                other = self._active_world.get_kind(neighbor)
                if other is not None and (other == kind or not BLOCKS[other].transparent):
                    continue
                tex_id = texture.get_texture(kind, face_name)
                # 청크를 만들 때만 면 방향과 잎 아래 그늘을 계산한다.
                if dy > 0:
                    shade = 0.70 if self._active_world.under_canopy(wx, wy, wz) else 1.0
                elif dy < 0:
                    shade = 0.58
                else:
                    shade = 0.79 if dx else 0.92
                self._draw_face(wx, wy, wz, idx, tex_id, shade)
        glEndList()
        return list_id

    def _draw_item_icon(self, item, rotation):
        """재료의 투명한 여백을 제외하고 카메라를 향하는 한 면에 아이콘을 그린다."""
        center = np.array([item.x, item.y, item.z])
        right = rotation[0] * (item.rect.width / 2)
        up = rotation[1] * (item.rect.height / 2)
        corners = (center - right - up, center + right - up,
                   center + right + up, center - right + up)
        glEnable(GL_ALPHA_TEST)
        glAlphaFunc(GL_GREATER, 0.5)
        self._draw_entity_face((0, 1, 2, 3), corners, texture.get_texture(item.kind, "all"))
        glDisable(GL_ALPHA_TEST)

    def _draw_entity_face(self, face, verticals, tex_id):
        if tex_id is not None:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, tex_id)
            glColor3f(1.0, 1.0, 1.0)  # 텍스처 원래 색 그대로 나오게
        else:
            glDisable(GL_TEXTURE_2D)
            r, g, b = FALLBACK_COLOR
            glColor3f(r / 255, g / 255, b / 255)

        glBegin(GL_QUADS)
        for (u, vv), i in zip(FACE_UV, face):
            vx, vy, vz = verticals[i]

            if tex_id is not None:
                glTexCoord2f(u, vv)

            glVertex3f(vx, vy, vz)
        glEnd()

    def _draw_mob_face(self, cx, cy, cz, yaw, pitch, face, verticals, tex_id):
        if tex_id is not None:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, tex_id)
            glColor3f(1.0, 1.0, 1.0)  # 텍스처 원래 색 그대로 나오게
        else:
            glDisable(GL_TEXTURE_2D)
            r, g, b = FALLBACK_COLOR
            glColor3f(r / 255, g / 255, b / 255)

        glBegin(GL_QUADS)
        for (u, vv), i in zip(FACE_UV, face):
            vx, vy, vz = verticals[i]

            if tex_id is not None:
                glTexCoord2f(u, vv)

            glVertex3f(vx, vy, vz)
        glEnd()

    def _draw_face(self, x, y, z, idx, tex_id, shade):
        v = [
            (x - 0.5, y - 0.5, z - 0.5),  # 0
            (x + 0.5, y - 0.5, z - 0.5),  # 1
            (x + 0.5, y + 0.5, z - 0.5),  # 2
            (x - 0.5, y + 0.5, z - 0.5),  # 3
            (x - 0.5, y - 0.5, z + 0.5),  # 4
            (x + 0.5, y - 0.5, z + 0.5),  # 5
            (x + 0.5, y + 0.5, z + 0.5),  # 6
            (x - 0.5, y + 0.5, z + 0.5),  # 7
        ]

        if tex_id is not None:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, tex_id)
            glColor3f(shade, shade, shade)
        else:
            glDisable(GL_TEXTURE_2D)
            r, g, b = FALLBACK_COLOR
            glColor3f(r / 255, g / 255, b / 255)

        glBegin(GL_QUADS)
        for (u, vv), i in zip(FACE_UV, idx):
            vx, vy, vz = v[i]
            cxs, cys, czs = vx, vy, vz

            if tex_id is not None:
                glTexCoord2f(u, vv)

            # math3의 카메라 좌표계는 "카메라 앞 = +z" 인데
            # OpenGL 기본 카메라는 "카메라 앞 = -z" 이므로 z 부호만 뒤집어줍니다.
            glVertex3f(cxs, cys, czs)
        glEnd()

    def draw_block_wireframe(self, cx, cy, cz, yaw, pitch, block_pos, color=(0, 0, 0)):
        """block_pos(그 블록의 (x, y, z))에 검은 테두리 큐브를 그려서
        '지금 보고 있는 블록'을 표시합니다. raycast.py의 hit 결과를 그대로 넣어주면 됩니다."""
        x, y, z = block_pos
        # 블록 표면(0.5)보다 살짝 크게(0.501) 그려야 선이 표면과 딱 겹쳐서
        # 깜빡이는 현상(Z-fighting)이 생기지 않습니다.
        s = 0.501
        v = [
            (x - s, y - s, z - s),  # 0
            (x + s, y - s, z - s),  # 1
            (x + s, y + s, z - s),  # 2
            (x - s, y + s, z - s),  # 3
            (x - s, y - s, z + s),  # 4
            (x + s, y - s, z + s),  # 5
            (x + s, y + s, z + s),  # 6
            (x - s, y + s, z + s),  # 7
        ]

        glDisable(GL_TEXTURE_2D)
        r, g, b = color
        glColor3f(r / 255, g / 255, b / 255)
        glLineWidth(2.0)

        glBegin(GL_LINES)
        for a, b_idx in CUBE_EDGES:
            for i in (a, b_idx):
                vx, vy, vz = v[i]
                cxs, cys, czs = math3.world_to_screen(cx, cy, cz, vx, vy, vz, yaw, pitch)
                glVertex3f(cxs, cys, -czs)
        glEnd()


    def draw_surface(self, surface):
        # Surface를 OpenGL 텍스처로 변환
        width, height = surface.get_size()
        image_data = pygame.image.tostring(surface, "RGBA", True)

        if self.ui_texture is None:
            self.ui_texture = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, self.ui_texture)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
            self.ui_texture_size = (width, height)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0,
                         GL_RGBA, GL_UNSIGNED_BYTE, image_data)
        else:
            glBindTexture(GL_TEXTURE_2D, self.ui_texture)
            if self.ui_texture_size != (width, height):
                glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0,
                             GL_RGBA, GL_UNSIGNED_BYTE, image_data)
                self.ui_texture_size = (width, height)
            else:
                glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, width, height,
                                GL_RGBA, GL_UNSIGNED_BYTE, image_data)

        # 2D 좌표계로 전환
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, self.width, self.height, 0, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        # 투명도 적용
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDisable(GL_DEPTH_TEST)

        glColor4f(1, 1, 1, 1)

        # 화면 전체에 UI 출력
        glBegin(GL_QUADS)

        glTexCoord2f(0, 1)
        glVertex2f(0, 0)

        glTexCoord2f(1, 1)
        glVertex2f(width, 0)

        glTexCoord2f(1, 0)
        glVertex2f(width, height)

        glTexCoord2f(0, 0)
        glVertex2f(0, height)

        glEnd()

        # OpenGL 상태 복구
        glDisable(GL_BLEND)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_DEPTH_TEST)

        glPopMatrix()

        glMatrixMode(GL_PROJECTION)
        glPopMatrix()

        glMatrixMode(GL_MODELVIEW)

        # 임시 텍스처 삭제
        glBindTexture(GL_TEXTURE_2D, 0)
