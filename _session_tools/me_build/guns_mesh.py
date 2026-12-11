"""m2mesh.Mesh that also reads groups with an EMPTY name (three DaC Gondor meshes have one: osgiliath_guards,
brv_archers, anorien_wardens -> 'helmet_helmet1' + ''). Everything else is m2mesh's own code path; round-trip exact."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
import m2mesh
from m2mesh import Mesh as _Mesh, Group, _str, _plausible, STRIDES


def _name_ok(s):
    return s == "" or _plausible(s)


class Mesh(_Mesh):
    def __init__(self, path):
        b = open(path, 'rb').read()
        self.path = path
        o = 0x30
        while True:                                   # the first group keeps m2mesh's strict test (both non-empty)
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
            if not (_plausible(c) and _name_ok(n)):
                break
            pre = b[o3:o3 + 2] if first else b''
            o3 += len(pre)
            nt = struct.unpack_from('<I', b, o3)[0]
            if nt > 200000 or o3 + 4 + nt * 6 > len(b):
                break
            idx = list(struct.unpack_from('<%dH' % (nt * 3), b, o3 + 4))
            end = o3 + 4 + nt * 6
            tl = 29 if first else 23
            self.groups.append(Group(c, n, pre, [tuple(idx[i:i + 3]) for i in range(0, len(idx), 3)], b[end:end + tl]))
            o = end + tl
            first = False
        rest = b[o:]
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
        self.count_offs = [k for k in range(0, offs[-1] + 4) if struct.unpack_from('<I', rest, k)[0] == self.N
                           and not any(a + 4 <= k < a + 4 + s * self.N for a, s in zip(offs, self.strides))]
        self.rest = rest
        self.arr_offs = offs
