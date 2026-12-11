"""Minimal M2TW .mesh (boost binary archive) reader/patcher.
Keeps every byte it doesn't understand; edits only group contents, group strings, and vertex arrays."""
import struct

STRIDES = [8, 8, 12, 4, 4, 4, 4]  # uv, weights, pos, boneidx, normal, tangent, binormal


def _str(b, o):
    n = struct.unpack_from('<I', b, o)[0]
    return b[o + 4:o + 4 + n].decode('latin-1'), o + 4 + n


def _plausible(s):
    # part names may be non-ASCII (e.g. Russian cp1251 'ноги'), decoded as latin-1
    return 0 < len(s) < 64 and all(32 <= ord(c) < 127 or 160 <= ord(c) < 256 for c in s)


class Group:
    def __init__(self, cat, name, pre, tris, trailer):
        self.cat, self.name, self.pre, self.tris, self.trailer = cat, name, pre, tris, trailer


class Mesh:
    def __init__(self, path):
        b = open(path, 'rb').read()
        self.path = path
        # locate first group: first offset where two plausible strings follow each other
        o = 0x30
        while True:
            try:
                c, o2 = _str(b, o); n, o3 = _str(b, o2)
                if _plausible(c) and _plausible(n):
                    break
            except Exception:
                pass
            o += 1
        self.head = b[:o]
        self.groups = []
        first = True
        while True:
            try:
                c, o2 = _str(b, o); n, o3 = _str(b, o2)
            except Exception:
                break
            if not (_plausible(c) and _plausible(n)):
                break
            pre = b[o3:o3 + 2] if first else b''
            o3 += len(pre)
            nt = struct.unpack_from('<I', b, o3)[0]
            idx = list(struct.unpack_from('<%dH' % (nt * 3), b, o3 + 4))
            end = o3 + 4 + nt * 6
            tl = 29 if first else 23
            self.groups.append(Group(c, n, pre, [tuple(idx[i:i + 3]) for i in range(0, len(idx), 3)], b[end:end + tl]))
            o = end + tl
            first = False
        rest = b[o:]; self.rest = rest
        # find vertex count N: value that heads a stride chain
        cand = None
        for strides in (STRIDES, STRIDES[:5]):
            for k in range(0, 64):
                N = struct.unpack_from('<I', rest, k)[0]
                if not (8 <= N < 65536):
                    continue
                offs = self._chain(rest, N, strides)
                if offs:
                    cand = (N, offs); break
            if cand:
                break
        self.strides = strides
        assert cand, "vertex arrays not found"
        self.N, offs = cand
        # all positions of N inside the array headers (counts to patch)
        self.count_offs = [k for k in range(0, offs[-1] + 4) if struct.unpack_from('<I', rest, k)[0] == self.N
                           and not any(a + 4 <= k < a + 4 + s * self.N for a, s in zip(offs, self.strides))]
        self.rest = rest
        self.arr_offs = offs  # offset of count u32 for each array (relative to rest)

    @staticmethod
    def _chain(rest, N, strides):
        """Find the array-count offsets. Among all valid alignments pick the one whose
        first array decodes as sane floats (UVs) - the vertex-count field of the mesh
        object also equals N and sits a few bytes earlier."""
        import numpy as np
        best = None
        for k in range(0, 96):
            if k + 4 > len(rest) or struct.unpack_from('<I', rest, k)[0] != N:
                continue
            offs = [k]; ok = True
            for s in strides[:-1]:
                nxt = offs[-1] + 4 + s * N
                found = None
                for g in range(0, 64):
                    if nxt + g + 4 <= len(rest) and struct.unpack_from('<I', rest, nxt + g)[0] == N:
                        found = nxt + g; break
                if found is None:
                    ok = False; break
                offs.append(found)
            if not ok:
                continue
            uv = np.frombuffer(rest[k + 4:k + 4 + 8 * N], '<f4')
            sane = (np.isfinite(uv) & (np.abs(uv) < 16)).mean()
            if best is None or sane > best[0]:
                best = (sane, offs)
        return best[1] if best and best[0] > 0.999 else None

    @property
    def narr(self):
        return len(self.strides)

    def array(self, i):
        a = self.arr_offs[i] + 4
        return self.rest[a:a + self.strides[i] * self.N]

    def vertex_bytes(self, v):
        return [self.array(i)[self.strides[i] * v:self.strides[i] * (v + 1)] for i in range(self.narr)]

    def positions(self):
        import numpy as np
        return np.frombuffer(self.array(2), '<f4').reshape(-1, 3)

    def bone_idx(self):
        import numpy as np
        return np.frombuffer(self.array(3), 'u1').reshape(-1, 4)

    def append_vertices(self, per_array_bytes, count):
        """per_array_bytes: one bytes object per array (count*stride long). Returns first new index."""
        S = self.strides
        assert len(per_array_bytes) == len(S)
        first = self.N
        ends = [self.arr_offs[i] + 4 + S[i] * self.N for i in range(len(S))]
        rest = bytearray(self.rest)
        for i in reversed(range(len(S))):
            assert len(per_array_bytes[i]) == S[i] * count
            rest[ends[i]:ends[i]] = per_array_bytes[i]
        def shifted(k):
            return k + sum(S[i] * count for i in range(len(S)) if ends[i] <= k)
        self.arr_offs = [shifted(k) for k in self.arr_offs]
        self.count_offs = [shifted(k) for k in self.count_offs]
        self.N += count
        for k in self.count_offs:
            struct.pack_into('<I', rest, k, self.N)
        self.rest = bytes(rest)
        return first

    def tobytes(self):
        out = bytearray(self.head)
        for g in self.groups:
            for s in (g.cat, g.name):
                e = s.encode('latin-1'); out += struct.pack('<I', len(e)) + e
            out += g.pre
            out += struct.pack('<I', len(g.tris))
            for t in g.tris:
                out += struct.pack('<3H', *t)
            out += g.trailer
        out += self.rest
        return bytes(out)

    def save(self, path):
        open(path, 'wb').write(self.tobytes())
