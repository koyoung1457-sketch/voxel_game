class World:
    def __init__(self):
        self.chunks = {}
        self.render_distance=5
        self.dirty_chunks = set()

    def add(self, pos, kind):
        cpos, bpos = self.get_chunk(pos)
        if not self.has_chunk(cpos):
            self.chunks[cpos] = Chunk(cpos)
        self.chunks[cpos].add(bpos, kind)
        self._mark_chunk_and_edges_dirty(cpos, bpos)

    def remove(self, pos):
        cpos, bpos = self.get_chunk(pos)
        if self.has_chunk(cpos):
            self.chunks[cpos].remove(bpos)
            self._mark_chunk_and_edges_dirty(cpos, bpos)

    def _mark_chunk_and_edges_dirty(self, cpos, bpos):
        self.dirty_chunks.add(cpos)
        for axis, coord in enumerate(bpos):
            if coord in (0, 15):
                neighbor = list(cpos)
                neighbor[axis] += -1 if coord == 0 else 1
                neighbor = tuple(neighbor)
                if neighbor in self.chunks:
                    self.dirty_chunks.add(neighbor)

    def has(self, pos):
        cpos, bpos = self.get_chunk(pos)
        return self.has_chunk(cpos) and self.chunks[cpos].has(bpos)

    def has_chunk(self, pos):
        return pos in self.chunks

    def get_kind(self, pos):
        cpos, bpos = self.get_chunk(pos)
        if not self.has_chunk(cpos):
            return None
        return self.chunks[cpos].get_kind(bpos)
    def get_chunk(self, pos):
        return (pos[0] // 16, pos[1] // 16, pos[2] // 16), (pos[0] % 16, pos[1] % 16, pos[2] % 16)

    @property
    def blocks(self):
        blocks = set()
        for cpos, chunk in self.chunks.items():
            for bpos in chunk.blocks:
                blocks.add((cpos[0] * 16 + bpos[0],
                            cpos[1] * 16 + bpos[1],
                            cpos[2] * 16 + bpos[2]))
        return blocks

    def get_visible_chunks(self, player_pos):
        cpos, _ = self.get_chunk(player_pos)

        visible = []

        for x in range(-self.render_distance, self.render_distance + 1):
            for y in range(-self.render_distance, self.render_distance + 1):
                for z in range(-self.render_distance, self.render_distance + 1):
                    if x*x+z*z+y*y <= self.render_distance**2:
                        pos = (cpos[0] + x, cpos[1] + y, cpos[2] + z)

                        if self.has_chunk(pos):
                            visible.append(self.chunks[pos])

        return visible

class Chunk:
    def __init__(self, pos):
        self.pos = pos
        self.blocks = set()
        self.blocks2 = {}

    def add(self, pos, kind):
        self.blocks.add(pos)
        self.blocks2[pos] = kind

    def remove(self, pos):
        self.blocks.discard(pos)
        self.blocks2.pop(pos, None)

    def has(self, pos):
        return pos in self.blocks

    def get_kind(self, pos):
        if self.has(pos):
            return self.blocks2[pos]
        return None
