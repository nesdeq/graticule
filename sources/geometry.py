import math

import pathops

FILL = math.inf  # corner radius that takes whatever length its leg has left
MITER_LIMIT = 10  # PostScript default: miter length over stroke width


def _dot(u, v):
    return u.real * v.real + u.imag * v.imag


def _cross(u, v):
    return u.real * v.imag - u.imag * v.real


def _unit(v):
    return v / abs(v)


def _bez(p, t):
    m = 1 - t
    return m * m * m * p[0] + 3 * m * m * t * p[1] + 3 * m * t * t * p[2] + t * t * t * p[3]


def _bez_d(p, t):
    m = 1 - t
    return 3 * (m * m * (p[1] - p[0]) + 2 * m * t * (p[2] - p[1]) + t * t * (p[3] - p[2]))


def _bez_dd(p, t):
    return 6 * ((1 - t) * (p[2] - 2 * p[1] + p[0]) + t * (p[3] - 2 * p[2] + p[1]))


def _cut(p, t):
    ab, bc, cd = p[0] + (p[1] - p[0]) * t, p[1] + (p[2] - p[1]) * t, p[2] + (p[3] - p[2]) * t
    abc, bcd = ab + (bc - ab) * t, bc + (cd - bc) * t
    mid = abc + (bcd - abc) * t
    return (p[0], ab, abc, mid), (mid, bcd, cd, p[3])


def _line(p, q):
    return (p, p + (q - p) / 3, p + (q - p) * 2 / 3, q)


def _intersect(p, u, q, v):
    den = _cross(u, v)
    if abs(den) < 1e-9:
        return None
    return p + u * (_cross(q - p, v) / den)


def round_path(nodes, k, closed=False):
    """Segments of a polyline whose nodes (x, y[, r_in[, r_out]]) are rounded into superelliptic corners."""
    pts = [complex(n[0], n[1]) for n in nodes]
    count = len(pts)
    rin = [n[2] if len(n) > 2 else 0.0 for n in nodes]
    rout = [n[3] if len(n) > 3 else rin[i] for i, n in enumerate(nodes)]
    if not closed:
        rin[0] = rout[0] = rin[-1] = rout[-1] = 0.0
    entry, leave = list(pts), list(pts)
    for i in range(count if closed else count - 1):
        j = (i + 1) % count
        leg = pts[j] - pts[i]
        length = abs(leg)
        ro, ri = rout[i], rin[j]
        if ro == FILL and ri == FILL:
            ro = ri = length / 2
        elif ro == FILL:
            ri = min(ri, length)
            ro = length - ri
        elif ri == FILL:
            ro = min(ro, length)
            ri = length - ro
        elif ro + ri > length:
            ro, ri = ro * length / (ro + ri), ri * length / (ro + ri)
        leave[i] = pts[i] + leg / length * ro
        entry[j] = pts[j] - leg / length * ri
    segs = []
    for i in range(count):
        if entry[i] != pts[i] and leave[i] != pts[i]:
            corner = (entry[i], entry[i] + k * (pts[i] - entry[i]), leave[i] + k * (pts[i] - leave[i]), leave[i])
            segs.append((corner, False))
        if closed or i < count - 1:
            j = (i + 1) % count
            if abs(entry[j] - leave[i]) > 1e-6:
                segs.append((_line(leave[i], entry[j]), True))
    return segs


def _fit(pts, ta, tb):
    """Cubic through pts[0] and pts[-1] with end tangents ta, tb, least-squares fitted to pts."""
    p0, p3 = pts[0], pts[-1]
    u = [0.0]
    for i in range(1, len(pts)):
        u.append(u[-1] + abs(pts[i] - pts[i - 1]))
    chord = u[-1]
    u = [x / chord for x in u]
    alpha0 = alpha1 = chord / 3
    bez = (p0, p0 + alpha0 * ta, p3 - alpha1 * tb, p3)
    for _ in range(4):
        c00 = c01 = c11 = x0 = x1 = 0.0
        for t, p in zip(u, pts):
            m = 1 - t
            b1, b2 = 3 * t * m * m, 3 * t * t * m
            a0, a1 = ta * b1, -tb * b2
            rest = p - (p0 * (m * m * m + b1) + p3 * (b2 + t * t * t))
            c00 += _dot(a0, a0)
            c01 += _dot(a0, a1)
            c11 += _dot(a1, a1)
            x0 += _dot(a0, rest)
            x1 += _dot(a1, rest)
        det = c00 * c11 - c01 * c01
        if abs(det) > 1e-12:
            n0, n1 = (x0 * c11 - x1 * c01) / det, (c00 * x1 - c01 * x0) / det
            if n0 > 0 and n1 > 0:
                alpha0, alpha1 = n0, n1
        bez = (p0, p0 + alpha0 * ta, p3 - alpha1 * tb, p3)
        for i in range(1, len(pts) - 1):
            miss = _bez(bez, u[i]) - pts[i]
            d1, d2 = _bez_d(bez, u[i]), _bez_dd(bez, u[i])
            den = _dot(d1, d1) + _dot(miss, d2)
            if abs(den) > 1e-12:
                u[i] = min(1.0, max(0.0, u[i] - _dot(miss, d1) / den))
    return bez


def _pieces(segs):
    out, done = [], 0.0
    for pts, is_line in segs:
        for part in [pts] if is_line else _cut(pts, 0.5):
            length = sum(abs(_bez(part, (i + 1) / 8) - _bez(part, i / 8)) for i in range(8))
            out.append((part, is_line, done, length))
            done += length
    return out, done


def _split_at(pieces, where):
    """Pieces with a break at distance `where` along the path, unless one is within a unit of it."""
    out = []
    for pts, is_line, start, length in pieces:
        if 1 < where - start < length - 1:
            first, second = _cut(pts, (where - start) / length)
            out += [(first, is_line, start, where - start), (second, is_line, where, start + length - where)]
        else:
            out.append((pts, is_line, start, length))
    return out


def _side(pieces, side, a, b, scale, closed):
    """Offset of the skeleton by an elliptical pen (half axes a, b) on one side, with joins."""
    segs = []
    for pts, is_line, start, length in pieces:

        def off(t):
            n = _unit(_bez_d(pts, t)) * 1j
            reach = complex(a * a * n.real, b * b * n.imag) / math.hypot(a * n.real, b * n.imag)
            return _bez(pts, t) + side * scale(start + t * length) * reach

        steady = scale(start) == scale(start + length / 2) == scale(start + length)
        if is_line and steady:
            segs.append((off(0), off(1)))
            continue
        samples = [off(i / 8) for i in range(9)]
        if steady:
            ta, tb = _unit(_bez_d(pts, 0)), _unit(_bez_d(pts, 1))
        else:
            ta, tb = _unit(off(1e-4) - samples[0]), _unit(samples[-1] - off(1 - 1e-4))
        segs.append(_fit(samples, ta, tb))
    joins = {}
    for i in range(0 if closed else 1, len(segs)):
        end, begin = segs[i - 1][-1], segs[i][0]
        if abs(end - begin) <= 0.01:
            continue
        tp, tc = _unit(_bez_d(pieces[i - 1][0], 1)), _unit(_bez_d(pieces[i][0], 0))
        pivot = pieces[i][0][0]
        if _cross(tp, tc) * side >= 0:
            joins[i] = [(end, pivot), (pivot, begin)]
            continue
        tip = _intersect(end, tp, begin, tc)
        if tip is None or abs(tip - pivot) >= MITER_LIMIT * max(a, b):
            joins[i] = [(end, begin)]
        elif len(segs[i - 1]) == 2 and len(segs[i]) == 2:
            segs[i - 1], segs[i] = (segs[i - 1][0], tip), (tip, segs[i][1])
        else:
            joins[i] = [(end, tip), (tip, begin)]
    out = []
    for i, seg in enumerate(segs):
        out += joins.get(i, [])
        out.append(seg)
    return out


def _contour(path, segs):
    path.moveTo(segs[0][0].real, segs[0][0].imag)
    for s in segs:
        if len(s) == 2:
            path.lineTo(s[1].real, s[1].imag)
        else:
            path.cubicTo(s[1].real, s[1].imag, s[2].real, s[2].imag, s[3].real, s[3].imag)
    path.close()


def _reversed(segs):
    return [tuple(reversed(s)) for s in reversed(segs)]


def _ramp(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class Shape:
    def __init__(self, path):
        self.path = path

    def __or__(self, other):
        return Shape(pathops.op(self.path, other.path, pathops.PathOp.UNION))

    def __and__(self, other):
        return Shape(pathops.op(self.path, other.path, pathops.PathOp.INTERSECTION))

    def __sub__(self, other):
        return Shape(pathops.op(self.path, other.path, pathops.PathOp.DIFFERENCE))

    def placed(self, scale, dx, dy):
        """Scaled about the origin, then shifted; a scale of -1 is a half turn."""
        return Shape(self.path.transform(scale, 0, 0, scale, dx, dy))


class Brush:
    """An elliptical pen (half axes a, b) drawing rounded polylines, slanted by `slant` about y = pivot."""

    def __init__(self, a, b, k, slant, pivot):
        self.a, self.b, self.k, self.slant, self.pivot = a, b, k, slant, pivot

    def _segs(self, nodes, k, closed):
        def skew(p):
            return complex(p.real + self.slant * (p.imag - self.pivot), p.imag)

        return [(tuple(skew(p) for p in pts), line) for pts, line in round_path(nodes, k or self.k, closed)]

    def stroke(self, nodes, sc=1.0, t0=None, t1=None, closed=False, k=None):
        """Stroke the nodes; t0 and t1 are (pen scale, length) tapers at the start and the end."""
        pieces, total = _pieces(self._segs(nodes, k, closed))
        if t0:
            pieces = _split_at(pieces, t0[1])
        if t1:
            pieces = _split_at(pieces, total - t1[1])

        def scale(d):
            s = 1.0
            if t0:
                s *= t0[0] + (1 - t0[0]) * _ramp(d / t0[1])
            if t1:
                s *= t1[0] + (1 - t1[0]) * _ramp((total - d) / t1[1])
            return s

        left = _side(pieces, 1, self.a * sc, self.b * sc, scale, closed)
        right = _reversed(_side(pieces, -1, self.a * sc, self.b * sc, scale, closed))
        path = pathops.Path()
        if closed:
            _contour(path, left)
            _contour(path, right)
        else:
            _contour(path, left + [(left[-1][-1], right[0][0])] + right)
        return Shape(pathops.simplify(path))

    def fill(self, nodes, k=None):
        """Filled closed outline through the rounded nodes."""
        path = pathops.Path()
        _contour(path, [s[0] if not s[1] else (s[0][0], s[0][3]) for s in self._segs(nodes, k, True)])
        return Shape(pathops.simplify(path))

    def rect(self, x0, y0, x1, y1):
        return self.fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

    def blob(self, cx, cy, rx, ry):
        return self.fill([(cx - rx, cy - ry, FILL), (cx + rx, cy - ry, FILL), (cx + rx, cy + ry, FILL), (cx - rx, cy + ry, FILL)])
