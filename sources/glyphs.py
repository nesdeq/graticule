import math
import unicodedata

from geometry import FILL, Brush

W = 600  # advance: the 0.6 em of fixed-pitch convention, so the 1200 line makes a 1:2 cell
CAP = 700
XH = 520
ASC = 740
DESC = -200
OV = 8  # overshoot of round strokes past flat ones
AXIS = 340  # centre line of operators and brackets
SQUARENESS = 0.67  # of round corners: 0.5523 is a circle, 1 a square
CONTRAST = 0.9  # horizontal stroke thickness over vertical
JOIN = 0.6  # pen scale where a curve springs from a stem
SHOULDER = 0.42 * XH
APEX = 36  # how far a vertex sits inside its edge line; larger cuts a narrower tip
TERMINAL = 112  # from the outer edge of a hook to the vertical cut that ends its stroke
APERTURE = 34  # how far inside a bowl's inner edge its stroke is cut to open the counter
DOT = 1.3  # radius of the dot on i and j, in half stems
POINT = 1.55  # radius of the full stop, in half stems
ESS_MID = 0.515  # where the spine of an S crosses, as a share of its height
MARK = 62  # clearance between a lowercase letter and its accent or dot
CAP_MARK = 46  # the same above a capital, tighter to stay inside the ascent

GLYPHS = {}


def glyph(*chars):
    def register(fn):
        for ch in chars:
            GLYPHS[ch if isinstance(ch, int) else ord(ch)] = fn
        return fn

    return register


def far(p, q):
    """A point well past p on the line from q through p."""
    d = math.hypot(p[0] - q[0], p[1] - q[1])
    return (p[0] + (p[0] - q[0]) / d * W, p[1] + (p[1] - q[1]) / d * W)


def lerp(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


class Face(Brush):
    def __init__(self, stem, slant=0.0):
        a = stem / 2
        super().__init__(a, a * CONTRAST, SQUARENESS, slant, AXIS)
        bearing = 82 - 0.6 * (a - 36)
        self.L, self.R = bearing + a, W - bearing - a
        self.l, self.r = bearing - 22 + a, W - bearing + 22 - a
        self.Lm, self.Rm = bearing - 34 + a, W - bearing + 34 - a
        self.c = W / 2
        self.bl, self.bo = self.b, self.b - OV
        self.xt, self.xo = XH - self.b, XH - self.b + OV
        self.ct, self.co = CAP - self.b, CAP - self.b + OV
        self.at, self.dt = ASC - self.b, DESC + self.b

    def v(self, x, y0, y1, **kw):
        return self.stroke([(x, y0), (x, y1)], **kw)

    def h(self, y, x0, x1, **kw):
        return self.stroke([(x0, y), (x1, y)], **kw)

    def ring(self, x0, x1, y0, y1, **kw):
        return self.stroke([(x0, y0, FILL), (x1, y0, FILL), (x1, y1, FILL), (x0, y1, FILL)], closed=True, **kw)

    def band(self, y0, y1):
        return self.rect(-W, y0, 2 * W, y1)

    def zig(self, pts, y0, y1, **kw):
        """Polyline run past both ends, then cut level at y0 and y1."""
        return self.stroke([far(pts[0], pts[1]), *pts[1:-1], far(pts[-1], pts[-2])], **kw) & self.band(y0, y1)

    def thin(self, half):
        """Pen scale that keeps the half stem within `half` units, for crowded glyphs."""
        return min(1.0, half / self.a)

    def dense(self):
        """Half stem for letters that carry three stems or bars side by side."""
        return 16 + 0.5 * self.a

    def turned(self, shape, sum_x, sum_y):
        """Half turn taking the upright point (x, y) to (sum_x - x, sum_y - y)."""
        return shape.placed(-1, sum_x + self.slant * (sum_y - 2 * self.pivot), sum_y)

    def moved(self, shape, dx, dy):
        return shape.placed(1, dx + self.slant * dy, dy)

    def small(self, draw, scale, dx, dy, half):
        """draw(face) at `scale` with its origin at (dx, dy), its pen `half` wide at most after scaling."""
        face = Face(2 * min(self.a, half) / scale, self.slant)
        return draw(face).placed(scale, dx + self.slant * (dy - self.pivot * (1 - scale)), dy)

    def dot(self, x, y, size=DOT):
        return self.blob(x, y, size * self.a, size * self.a)

    def arch(self, x0, x1, top, foot, drop):
        """Arch springing from a stem at x0, over `top`, down a stem at x1 to `foot`."""
        return self.stroke([(x0, top - drop), (x0, top, FILL), (x1, top, FILL, abs(drop)), (x1, foot)], t0=(JOIN, abs(drop)))

    def bowl(self, xs, xf, y0, y1):
        """Round bowl springing from a stem at xs and swelling out to xf."""
        cy, ramp = (y0 + y1) / 2, (y1 - y0) / 2
        nodes = [(xs, cy), (xs, y1, FILL), (xf, y1, FILL), (xf, y0, FILL), (xs, y0, FILL), (xs, cy)]
        return self.stroke(nodes, t0=(JOIN, ramp), t1=(JOIN, ramp))

    def lobe(self, xs, xf, y0, y1):
        """Bowl with level arms, as on B D P R."""
        r = 0.62 * abs(xf - xs)
        return self.stroke([(xs, y1), (xf, y1, r, FILL), (xf, y0, FILL, r), (xs, y0)])

    def ess(self, x0, x1, y0, y1):
        height = y1 - y0
        mid, tilt, hook, inset = y0 + ESS_MID * height, 0.035 * height, 0.22 * height, 0.03 * (x1 - x0)
        body = self.stroke(
            [
                (x1 - inset, y1 - hook),
                (x1 - inset, y1, FILL),
                (x0 + inset, y1, FILL),
                (x0 + inset, mid + tilt, FILL),
                (x1, mid - tilt, FILL),
                (x1, y0, FILL),
                (x0, y0, FILL),
                (x0, y0 + hook),
            ]
        )
        upper = self.rect(x1 - inset - self.a - APERTURE - 10, mid + self.b + 2, 2 * W, 2 * W)
        lower = self.rect(-W, -W, x0 + self.a + APERTURE + 10, mid - self.b - 2)
        return body - upper - lower

    def cee(self, top):
        return self.ring(self.l, self.r, self.bo, top) - self.rect(self.r - self.a - APERTURE, -W, 2 * W, 2 * W)

    def vee(self, top):
        return self.zig([(self.L - 16, top), (self.c, APEX), (self.R + 16, top)], 0, top)

    def double_vee(self, top):
        x = self.Lm - 22
        pts = [(x, top), (self.c - 118, APEX), (self.c, 0.74 * top), (self.c + 118, APEX), (W - x, top)]
        return self.zig(pts, 0, top, sc=0.9)

    def ex(self, top):
        x0, x1 = self.L - 14, self.R + 14
        return self.zig([(x0, 0), (x1, top)], 0, top) | self.zig([(x0, top), (x1, 0)], 0, top)

    def zed(self, top):
        x0, x1 = self.L - 6, self.R + 6
        nodes = [(x0 - self.a, top - self.b), (x1, top - self.b), (x0, self.bl), (x1 + self.a, self.bl)]
        return self.stroke(nodes) & self.rect(x0 - self.a, 0, x1 + self.a, top)

    def kay(self, stem_top, top):
        p0, p1 = (self.L, 0.37 * top), (self.R + 22, top)
        pm = lerp(p0, p1, 0.3)
        limbs = self.stroke([p0, far(p1, p0)]) | self.stroke([pm, far((self.R + 30, 0), pm)])
        return self.v(self.L, 0, stem_top) | (limbs & self.band(0, top))

    def paren(self, flip):
        xo, xi = self.c + flip * 100, self.c - flip * 95
        nodes = [(xo, ASC + 90), (xi, ASC + 90, FILL), (xi, DESC - 10, FILL), (xo, DESC - 10)]
        return self.stroke(nodes) & self.band(DESC + 50, ASC + 30)

    def bracket(self, flip):
        xo, xi = self.c + flip * 120, self.c - flip * 70
        top, bottom = ASC + 30 - self.b, DESC + 50 + self.b
        return self.stroke([(xo, top), (xi, top), (xi, bottom), (xo, bottom)])

    def brace(self, flip):
        xo, xs, xn = self.c + flip * 130, self.c, self.c - flip * 130
        halves = [
            self.stroke([(xo, y), (xs, y, 110), (xs, AXIS, 110), (xn, AXIS)])
            for y in (ASC + 30 - self.b, DESC + 50 + self.b)
        ]
        return halves[0] | halves[1]

    def angle(self, flip, half=215, y=AXIS):
        point, back, reach = self.c - flip * (self.c - 56), self.c + flip * 190, 0.0
        for _ in range(4):  # the mitre reaches `point` once the vertex sits this far inside it
            reach = self.a / math.sin(math.atan2(half, abs(back - point) - reach))
        tip = (point + flip * reach, y)
        nodes = [far((back, y + half), tip), tip, far((back, y - half), tip)]
        edge = back + flip * self.a
        return self.stroke(nodes) & self.rect(min(edge, -flip * 2 * W), -W, max(edge, -flip * 2 * W), 2 * W)

    def chevron(self, tip_x, flip):
        tip, back, half = (tip_x, XH / 2), tip_x + flip * 120, 150
        nodes = [far((back, tip[1] + half), tip), tip, far((back, tip[1] - half), tip)]
        return self.stroke(nodes) & self.band(tip[1] - half, tip[1] + half)

    def arrow(self, up):
        """Arrow pointing right, or up."""
        if up:
            tip = (self.c, AXIS + 250 - 1.5 * self.a)
            head = self.stroke([far((self.c - 170, tip[1] - 170), tip), tip, far((self.c + 170, tip[1] - 170), tip)])
            return self.v(self.c, AXIS - 250, tip[1]) | (head & self.rect(self.c - 170, -W, self.c + 170, 2 * W))
        tip = (W - 60 - 1.5 * self.a, AXIS)
        head = self.stroke([far((tip[0] - 170, AXIS + 170), tip), tip, far((tip[0] - 170, AXIS - 170), tip)])
        return self.h(AXIS, 60, tip[0]) | (head & self.band(AXIS - 170, AXIS + 170))


def notdef(f):
    return f.stroke([(f.L, f.bl), (f.R, f.bl), (f.R, f.ct), (f.L, f.ct)], closed=True)


@glyph(" ", 0xA0)
def space(f):
    return None


@glyph("a")
def a(f):
    x0 = f.l + 16
    top = f.stroke([(f.R, 0), (f.R, f.xo, 200, FILL), (x0, f.xo, FILL, 96), (x0, f.xo - 96)])
    return top | f.lobe(f.R, f.l, f.bl, 0.57 * XH)


@glyph("b")
def b(f):
    return f.v(f.L, 0, ASC) | f.bowl(f.L, f.r, f.bo, f.xo)


@glyph("c")
def c(f):
    return f.cee(f.xo)


@glyph("d")
def d(f):
    return f.v(f.R, 0, ASC) | f.bowl(f.R, f.l, f.bo, f.xo)


@glyph("e")
def e(f):
    bar = 0.51 * XH
    return (f.ring(f.l, f.r, f.bo, f.xo) - f.rect(f.r - f.a - APERTURE - 10, -W, 2 * W, bar - f.b)) | f.h(bar, f.l, f.r)


@glyph("f")
def f(f):
    x = f.c - 44
    return f.stroke([(f.r + 10, f.at), (x, f.at, FILL, 170), (x, 0)]) | f.h(f.xt, f.l - f.a + 36, f.r - 34)


@glyph("g")
def g(f):
    return f.bowl(f.R, f.l, f.bo, f.xo) | f.stroke([(f.R, XH), (f.R, f.dt, 210, FILL), (f.l + 30, f.dt)])


@glyph("h")
def h(f):
    return f.v(f.L, 0, ASC) | f.arch(f.L, f.R, f.xo, 0, SHOULDER)


@glyph(0x131)
def dotlessi(f):
    x = f.c + 14
    return f.stroke([(148, f.xt), (x, f.xt), (x, 0)]) | f.h(f.bl, 112, 500)


@glyph("i")
def i(f):
    return dotlessi(f) | f.dot(f.c + 14, XH + MARK + DOT * f.a)


@glyph("j")
def j(f):
    x = f.c + 72
    hook = f.stroke([(190, f.xt), (x, f.xt), (x, f.dt, 170, FILL), (130, f.dt)])
    return hook | f.dot(x, XH + MARK + DOT * f.a)


@glyph("k")
def k(f):
    return f.kay(ASC, XH)


@glyph("l")
def l(f):
    x = f.c - 14
    return f.stroke([(140, f.at), (x, f.at), (x, f.bl, 150, FILL), (506, f.bl)])


@glyph("m")
def m(f):
    drop = 0.3 * XH
    return f.v(f.Lm, 0, XH) | f.arch(f.Lm, f.c, f.xo, 0, drop) | f.arch(f.c, f.Rm, f.xo, 0, drop)


@glyph("n")
def n(f):
    return f.v(f.L, 0, XH) | f.arch(f.L, f.R, f.xo, 0, SHOULDER)


@glyph("o")
def o(f):
    return f.ring(f.l, f.r, f.bo, f.xo)


@glyph("p")
def p(f):
    return f.v(f.L, DESC, XH) | f.bowl(f.L, f.r, f.bo, f.xo)


@glyph("q")
def q(f):
    return f.v(f.R, DESC, XH) | f.bowl(f.R, f.l, f.bo, f.xo)


@glyph("r")
def r(f):
    x, end = f.L + 36, f.R + f.a
    arm = f.stroke([(x, f.xt - SHOULDER), (x, f.xt, FILL, 0.62 * (end - x)), (end, f.xt)], t0=(JOIN, SHOULDER))
    return f.v(x, 0, XH) | arm


@glyph("s")
def s(f):
    return f.ess(f.l + 14, f.r - 14, f.bo, f.xo)


@glyph("t")
def t(f):
    x = f.c - 56
    return f.stroke([(x, ASC - 50), (x, f.bl, 170, FILL), (f.r + 10, f.bl)]) | f.h(f.xt, f.l - f.a + 24, f.r - 34)


@glyph("u")
def u(f):
    return f.v(f.R, 0, XH) | f.arch(f.R, f.L, f.bo, XH, -SHOULDER)


@glyph("v")
def v(f):
    return f.vee(XH)


@glyph("w")
def w(f):
    return f.double_vee(XH)


@glyph("x")
def x(f):
    return f.ex(XH)


@glyph("y")
def y(f):
    left, right, foot = (f.L - 16, XH), (f.R + 16, XH), (f.c, APEX)
    tail = (f.c - (right[0] - f.c) * (foot[1] - DESC) / (XH - foot[1]), DESC)
    return (f.stroke([far(left, foot), foot]) | f.stroke([far(right, foot), far(tail, foot)])) & f.band(DESC, XH)


@glyph("z")
def z(f):
    return f.zed(XH)


@glyph("0")
def zero(f):
    x0, x1 = f.l + 6, f.r - 6
    inside = f.blob(f.c, CAP / 2, (x1 - x0) / 2, (f.co - f.bo) / 2)
    slash = f.stroke([(x0 + 40, 0.2 * CAP), (x1 - 40, 0.8 * CAP)], sc=0.85) & inside
    return f.ring(x0, x1, f.bo, f.co) | slash


@glyph("1")
def one(f):
    x = f.c + 18
    flag = f.stroke([far((150, CAP - 185), (x, CAP)), (x, CAP), (x, 0)]) & f.rect(150, 0, W, CAP)
    return flag | f.h(f.bl, 120, 512)


@glyph("2")
def two(f):
    x0, x1 = f.l + 10, f.r - 10
    nodes = [(x0, f.co - 150), (x0, f.co, FILL), (x1, f.co, FILL), (x1, 0.5 * CAP, FILL, 190), (x0, f.bl), (x1 + f.a, f.bl)]
    return (f.stroke(nodes) & f.rect(x0 - f.a, 0, 2 * W, 2 * W)) - f.rect(-W, 0.5 * CAP, x0 - f.a + TERMINAL, 2 * W)


@glyph("3")
def three(f):
    x0, x1, mid = f.l + 16, f.r - 10, 0.53 * CAP
    top = f.stroke(
        [(x0 + 12, f.co - 140), (x0 + 12, f.co, FILL), (x1 - 14, f.co, FILL), (x1 - 14, mid, FILL), (f.c - 50, mid)]
    )
    low = f.stroke([(f.c - 50, mid), (x1, mid, FILL), (x1, f.bo, FILL), (x0, f.bo, FILL), (x0, f.bo + 150)])
    cut = x0 - f.a + TERMINAL
    return (top | low) - f.rect(-W, mid + f.b + 2, cut, 2 * W) - f.rect(-W, -W, cut, mid - f.b - 2)


@glyph("4")
def four(f):
    x, x0, bar = f.R - 34, f.l - 14, 0.27 * CAP
    crook = f.stroke([far((x, CAP), (x0, bar)), (x0, bar), (f.r + f.a + 6, bar)]) & f.rect(x0 - f.a, 0, 2 * W, CAP)
    return f.v(x, 0, CAP) | crook


@glyph("5")
def five(f):
    x0, x1, top = f.l + 30, f.r - 8, 0.615 * CAP
    flag = f.stroke([(x1 - 8, f.ct), (x0, f.ct), (x0, top - 130)])
    nodes = [(x0, top - 130), (x0, top, FILL), (x1, top, FILL), (x1, f.bo, FILL), (f.l + 6, f.bo, FILL), (f.l + 6, f.bo + 150)]
    return flag | (f.stroke(nodes, t0=(JOIN, 130)) - f.rect(-W, -W, f.l + 6 - f.a + TERMINAL, top - 140))


@glyph("6")
def six(f):
    x0, x1, top = f.l + 8, f.r - 8, 0.6 * CAP
    stalk = f.stroke([(x0, (f.bo + top) / 2), (x0, f.co, FILL), (x1 - 16, f.co, FILL, 130), (x1 - 16, f.co - 130)])
    return f.ring(x0, x1, f.bo, top) | (stalk - f.rect(x1 - 16 + f.a - TERMINAL, top + f.b + 20, 2 * W, 2 * W))


@glyph("7")
def seven(f):
    x1 = f.r - 4
    nodes = [(f.l - f.a + 6, f.ct), (x1, f.ct), far((f.c - 60, 0), (x1, f.ct))]
    return f.stroke(nodes) & f.rect(0, 0, x1 + f.a, CAP)


@glyph("8")
def eight(f):
    mid = 0.535 * CAP
    return f.ring(f.l + 26, f.r - 26, mid, f.co) | f.ring(f.l + 4, f.r - 4, f.bo, mid)


@glyph("9")
def nine(f):
    return f.turned(six(f), W, CAP)


@glyph("A")
def A(f):
    x, apex, bar = f.l - 18, CAP - APEX, 0.3 * CAP
    reach = (f.c - x) * bar / apex
    return f.zig([(x, 0), (f.c, apex), (W - x, 0)], 0, CAP) | f.h(bar, x + reach, W - x - reach)


@glyph("B")
def B(f):
    mid = 0.53 * CAP
    return f.v(f.L, 0, CAP) | f.lobe(f.L, f.r - 40, mid, f.ct) | f.lobe(f.L, f.r - 6, f.bl, mid)


@glyph("C")
def C(f):
    return f.cee(f.co)


@glyph("D")
def D(f):
    return f.v(f.L, 0, CAP) | f.lobe(f.L, f.r, f.bl, f.ct)


@glyph("E")
def E(f):
    end = f.R + f.a - 6
    return f.stroke([(end, f.ct), (f.L, f.ct), (f.L, f.bl), (end, f.bl)]) | f.h(0.52 * CAP, f.L, end - 34)


@glyph("F")
def F(f):
    end = f.R + f.a - 6
    return f.stroke([(end, f.ct), (f.L, f.ct), (f.L, 0)]) | f.h(0.5 * CAP, f.L, end - 44)


@glyph("G")
def G(f):
    bar = 0.44 * CAP
    body = f.ring(f.l, f.r, f.bo, f.co) - f.rect(f.r - f.a - APERTURE, bar + f.b, 2 * W, 2 * W)
    return body | f.h(bar, f.c + 20, f.r)


@glyph("H")
def H(f):
    return f.v(f.L, 0, CAP) | f.v(f.R, 0, CAP) | f.h(0.52 * CAP, f.L, f.R)


@glyph("I")
def I(f):
    return f.v(f.c, 0, CAP) | f.h(f.ct, 140, 460) | f.h(f.bl, 140, 460)


@glyph("J")
def J(f):
    x, x0 = f.R - 26, f.l + 4
    hook = f.stroke([(x, CAP), (x, f.bo, 230, FILL), (x0, f.bo, FILL, 130), (x0, f.bo + 130)])
    return (hook - f.rect(-W, -W, x0 - f.a + TERMINAL, CAP / 2)) | f.h(f.ct, 200, x)


@glyph("K")
def K(f):
    return f.kay(CAP, CAP)


@glyph("L")
def L(f):
    x = f.L + 14
    return f.stroke([(x, CAP), (x, f.bl), (f.R + f.a, f.bl)])


@glyph("M")
def M(f):
    vee = f.zig([(f.Lm, CAP), (f.c, 0.3 * CAP), (f.Rm, CAP)], 0, CAP, sc=0.9)
    return f.v(f.Lm, 0, CAP) | f.v(f.Rm, 0, CAP) | (vee & f.rect(f.Lm - f.a, 0, f.Rm + f.a, CAP))


@glyph("N")
def N(f):
    diagonal = f.zig([(f.L, CAP), (f.R, 0)], 0, CAP) & f.rect(f.L - f.a, 0, f.R + f.a, CAP)
    return f.v(f.L, 0, CAP) | f.v(f.R, 0, CAP) | diagonal


@glyph("O")
def O(f):
    return f.ring(f.l, f.r, f.bo, f.co)


@glyph("P")
def P(f):
    return f.v(f.L, 0, CAP) | f.lobe(f.L, f.r - 10, 0.44 * CAP, f.ct)


@glyph("Q")
def Q(f):
    start = (f.c + 16, 0.2 * CAP)
    return O(f) | (f.stroke([start, far((f.r - 6, -70), start)]) & f.band(-76, CAP))


@glyph("R")
def R(f):
    mid, knee = 0.46 * CAP, (f.c + 6, 0.46 * CAP)
    leg = f.stroke([knee, far((f.R + 26, 0), knee)]) & f.band(0, CAP)
    return f.v(f.L, 0, CAP) | f.lobe(f.L, f.r - 22, mid, f.ct) | leg


@glyph("S")
def S(f):
    return f.ess(f.l + 6, f.r - 6, f.bo, f.co)


@glyph("T")
def T(f):
    return f.h(f.ct, f.l - f.a + 6, f.r + f.a - 6) | f.v(f.c, 0, CAP)


@glyph("U")
def U(f):
    return f.stroke([(f.L, CAP), (f.L, f.bo, 230, FILL), (f.R, f.bo, FILL, 230), (f.R, CAP)])


@glyph("V")
def V(f):
    return f.vee(CAP)


@glyph("W")
def W_(f):
    return f.double_vee(CAP)


@glyph("X")
def X(f):
    return f.ex(CAP)


@glyph("Y")
def Y(f):
    fork = 0.42 * CAP
    return f.zig([(f.l - 20, CAP), (f.c, fork), (f.r + 20, CAP)], 0, CAP) | f.v(f.c, 0, fork)


@glyph("Z")
def Z(f):
    return f.zed(CAP)


@glyph(".")
def period(f):
    return f.dot(f.c, POINT * f.a, POINT)


@glyph(",", 0x201A)
def comma(f):
    top, bottom = (f.c + 30, 2 * POINT * f.a), (f.c - 52, -130)
    return f.stroke([far(top, bottom), bottom], sc=1.5, t1=(0.4, 300)) & f.band(-W, 2 * POINT * f.a)


@glyph(":")
def colon(f):
    return period(f) | f.dot(f.c, XH - POINT * f.a, POINT)


@glyph(";")
def semicolon(f):
    return comma(f) | f.dot(f.c, XH - POINT * f.a, POINT)


@glyph("!")
def exclam(f):
    return period(f) | f.v(f.c, 2 * POINT * f.a + 96, CAP)


@glyph("?")
def question(f):
    x0, x1, turn = f.l + 30, f.r - 30, 0.5 * CAP
    nodes = [(x0, f.co - 140), (x0, f.co, FILL), (x1, f.co, FILL), (x1, turn, FILL), (f.c, turn, FILL), (f.c, 0.28 * CAP)]
    return (f.stroke(nodes) - f.rect(-W, turn, x0 - f.a + TERMINAL, 2 * W)) | period(f)


@glyph("'")
def quotesingle(f):
    return f.v(f.c, ASC - 230, ASC, sc=1.1)


@glyph('"')
def quotedbl(f):
    return f.v(f.c - 88, ASC - 230, ASC, sc=1.1) | f.v(f.c + 88, ASC - 230, ASC, sc=1.1)


@glyph("`")
def grave(f):
    return f.zig([(f.c - 72, ASC), (f.c + 44, ASC - 170)], ASC - 170, ASC)


@glyph("^")
def asciicircum(f):
    return f.zig([(f.c - 170, 0.5 * CAP), (f.c, CAP - APEX), (f.c + 170, 0.5 * CAP)], 0.5 * CAP, CAP)


@glyph("~")
def asciitilde(f):
    nodes = [(30, AXIS - 70), (215, AXIS + 78, FILL), (385, AXIS - 78, FILL), (570, AXIS + 70)]
    return f.stroke(nodes) & f.rect(84, -W, 516, 2 * W)


@glyph("-", 0xAD, 0x2010)
def hyphen(f):
    return f.h(AXIS, 128, 472)


@glyph("_")
def underscore(f):
    return f.h(DESC / 2 - f.b, 34, 566)


@glyph("+")
def plus(f):
    return f.h(AXIS, 96, 504) | f.v(f.c, AXIS - 204, AXIS + 204)


@glyph("=")
def equal(f):
    return f.h(AXIS + 86, 96, 504) | f.h(AXIS - 86, 96, 504)


@glyph("/")
def slash(f):
    return f.zig([(f.l + 10, DESC / 2), (f.r - 10, ASC)], DESC / 2, ASC)


@glyph("\\")
def backslash(f):
    return f.zig([(f.l + 10, ASC), (f.r - 10, DESC / 2)], DESC / 2, ASC)


@glyph("|")
def bar(f):
    return f.v(f.c, DESC + 50, ASC + 30)


@glyph("(")
def parenleft(f):
    return f.paren(1)


@glyph(")")
def parenright(f):
    return f.paren(-1)


@glyph("[")
def bracketleft(f):
    return f.bracket(1)


@glyph("]")
def bracketright(f):
    return f.bracket(-1)


@glyph("{")
def braceleft(f):
    return f.brace(1)


@glyph("}")
def braceright(f):
    return f.brace(-1)


@glyph("<")
def less(f):
    return f.angle(1)


@glyph(">")
def greater(f):
    return f.angle(-1)


@glyph("*")
def asterisk(f):
    y, dx, dy = AXIS + 30, 185 * math.sin(math.pi / 3), 185 * math.cos(math.pi / 3)
    arms = f.v(f.c, y - 185, y + 185, sc=0.9)
    for sign in (1, -1):
        arms |= f.stroke([(f.c - dx, y - sign * dy), (f.c + dx, y + sign * dy)], sc=0.9)
    return arms


@glyph("#")
def numbersign(f):
    posts = f.v(f.c - 88, AXIS - 250, AXIS + 250, sc=0.92) | f.v(f.c + 88, AXIS - 250, AXIS + 250, sc=0.92)
    return posts | f.h(AXIS + 92, 82, 518, sc=0.92) | f.h(AXIS - 92, 82, 518, sc=0.92)


@glyph("$")
def dollar(f):
    y0, y1 = f.bo + 40, f.co - 40
    return f.ess(f.l + 8, f.r - 8, y0, y1) | f.v(f.c, y1, CAP + 76) | f.v(f.c, -76, y0)


@glyph("%")
def percent(f):
    sc, w, h = f.thin(f.dense()), 172, 262
    x, y = 54 + sc * f.a, sc * f.b
    rings = f.ring(x, x + w, CAP - y - h, CAP - y, sc=sc) | f.ring(W - x - w, W - x, y, y + h, sc=sc)
    return rings | f.zig([(f.l + 14, 0), (f.r - 14, CAP)], 0, CAP, sc=sc)


@glyph("&")
def ampersand(f):
    x0, x1, xa, xb, waist = f.l + 4, f.r - 30, f.l + 60, f.r - 80, 0.62 * CAP
    foot = (f.r + 16, 0)
    nodes = [
        far(foot, (xa, waist)),
        (xa, waist, 90),
        (xa, f.co, FILL),
        (xb, f.co, FILL),
        (xb, waist, FILL, 90),
        (x0, 0.3 * CAP, 110, FILL),
        (x0, f.bo, FILL),
        (x1, f.bo, FILL, 160),
        (x1, 0.4 * CAP),
    ]
    return f.stroke(nodes, sc=0.95) & f.band(-OV, 2 * W)


@glyph("@")
def at(f):
    sc = 0.86
    x0, x1, y0, y1 = f.l - 26, f.r + 26, -70 + sc * f.b, CAP - sc * f.b + OV
    xi, yi0, yi1 = f.c - 30, 0.22 * CAP, 0.68 * CAP
    nodes = [
        (x1 - 30, y0),
        (x0, y0, FILL),
        (x0, y1, FILL),
        (x1, y1, FILL),
        (x1, yi0, 105),
        (xi, yi0, FILL),
        (xi, yi1, FILL),
        (x1, yi1),
    ]
    return f.stroke(nodes, sc=sc, t1=(JOIN, 120))


def grave_mark(f, y):
    return f.zig([(f.c + 34, y), (f.c - 62, y + 150)], y, y + 150)


def acute_mark(f, y):
    return f.zig([(f.c - 34, y), (f.c + 62, y + 150)], y, y + 150)


def circumflex_mark(f, y):
    return f.zig([(f.c - 124, y), (f.c, y + 150 - APEX), (f.c + 124, y)], y, y + 150)


def caron_mark(f, y):
    return f.zig([(f.c - 124, y + 150), (f.c, y + APEX), (f.c + 124, y + 150)], y, y + 150)


def tilde_mark(f, y):
    mid = y + 75
    nodes = [(f.c - 210, mid - 55), (f.c - 66, mid + 61, FILL), (f.c + 66, mid - 61, FILL), (f.c + 210, mid + 55)]
    return f.stroke(nodes, sc=0.9) & f.rect(f.c - 168, -W, f.c + 168, 2 * W)


def dieresis_mark(f, y):
    return f.dot(f.c - 100, y + DOT * f.a) | f.dot(f.c + 100, y + DOT * f.a)


def ring_mark(f, y):
    sc = f.thin(25)
    return f.ring(f.c - 66, f.c + 66, y + sc * f.b, y + 150 - sc * f.b, sc=sc)


def macron_mark(f, y):
    return f.h(y + 75, f.c - 150, f.c + 150)


def cedilla_mark(f, y):
    return f.stroke([(f.c + 14, 6), (f.c + 14, DESC + 40, 80, FILL), (f.c - 84, DESC + 40)], sc=f.thin(27))


MARKS = {
    0x300: grave_mark,
    0x301: acute_mark,
    0x302: circumflex_mark,
    0x303: tilde_mark,
    0x308: dieresis_mark,
    0x30A: ring_mark,
    0x30C: caron_mark,
    0x327: cedilla_mark,
}


def accented(base, mark, y):
    return lambda f: base(f) | mark(f, y)


for _cp in (*range(0xC0, 0x100), 0x160, 0x161, 0x178, 0x17D, 0x17E):
    _parts = unicodedata.decomposition(chr(_cp)).split()
    if len(_parts) == 2 and int(_parts[1], 16) in MARKS:
        _base = chr(int(_parts[0], 16))
        _y = CAP + CAP_MARK if _base.isupper() else XH + MARK
        GLYPHS[_cp] = accented(dotlessi if _base == "i" else GLYPHS[ord(_base)], MARKS[int(_parts[1], 16)], _y)

for _cp, _mark in (
    (0xA8, dieresis_mark),
    (0xAF, macron_mark),
    (0xB4, acute_mark),
    (0xB8, cedilla_mark),
    (0x2C6, circumflex_mark),
    (0x2DC, tilde_mark),
):
    GLYPHS[_cp] = lambda f, mark=_mark: mark(f, XH + MARK)


@glyph(0xA1)
def exclamdown(f):
    return f.turned(exclam(f), W, XH)


@glyph(0xBF)
def questiondown(f):
    return f.turned(question(f), W, XH)


@glyph(0xA2)
def cent(f):
    return f.cee(f.xo) | f.v(f.c, f.xo, XH + 84) | f.v(f.c, -84, f.bo)


@glyph(0xA3)
def sterling(f):
    x, x1 = f.l + 84, f.r - 10
    hook = f.stroke([(x1, f.co - 130), (x1, f.co, FILL), (x, f.co, FILL, 190), (x, f.bl)])
    hook -= f.rect(x1 + f.a - TERMINAL, 0.6 * CAP, 2 * W, 2 * W)
    return hook | f.h(f.bl, f.l - f.a, f.r + f.a) | f.h(0.46 * CAP, f.l - f.a, f.c + 70)


@glyph(0xA4)
def currency(f):
    sc, rad = f.thin(30), 112
    ticks = f.stroke([(f.c - 200, AXIS - 200), (f.c + 200, AXIS + 200)], sc=sc)
    ticks |= f.stroke([(f.c - 200, AXIS + 200), (f.c + 200, AXIS - 200)], sc=sc)
    return (ticks - f.blob(f.c, AXIS, rad, rad)) | f.ring(f.c - rad, f.c + rad, AXIS - rad, AXIS + rad, sc=sc)


@glyph(0xA5)
def yen(f):
    return Y(f) | f.h(0.36 * CAP, f.c - 150, f.c + 150) | f.h(0.18 * CAP, f.c - 150, f.c + 150)


@glyph(0xA6)
def brokenbar(f):
    return f.v(f.c, DESC + 50, AXIS - 70) | f.v(f.c, AXIS + 70, ASC + 30)


@glyph(0xA7)
def section(f):
    centre = (CAP - 90) / 2

    def upper(g):
        top = CAP - g.b
        return g.ess(g.c - 124, g.c + 124, (2 * centre - ESS_MID * top) / (2 - ESS_MID), top)

    half = f.small(upper, 1, 0, 0, f.dense())
    return half | f.turned(half, W, 2 * centre)


@glyph(0xA9)
def copyright_sign(f):
    return f.ring(f.l - 34, f.r + 34, AXIS - 262, AXIS + 262, sc=f.thin(22)) | f.small(C, 0.5, W / 4, AXIS - CAP / 4, 22)


@glyph(0xAE)
def registered_sign(f):
    return f.ring(f.l - 34, f.r + 34, AXIS - 262, AXIS + 262, sc=f.thin(22)) | f.small(R, 0.5, W / 4, AXIS - CAP / 4, 22)


@glyph(0x2122)
def trademark(f):
    return f.small(T, 0.44, 18, 0.56 * CAP, 20) | f.small(M, 0.44, 318, 0.56 * CAP, 20)


@glyph(0xAA)
def ordfeminine(f):
    return f.small(a, 0.62, 0.19 * W, CAP - 0.62 * XH, 0.8 * f.a)


@glyph(0xBA)
def ordmasculine(f):
    return f.small(o, 0.62, 0.19 * W, CAP - 0.62 * XH, 0.8 * f.a)


def superior(figure):
    return lambda f: f.small(figure, 0.6, 0.2 * W, 0.4 * CAP, 0.76 * f.a)


def fraction(over, under):
    def draw(f):
        half = 0.66 * f.a
        stroke = f.zig([(f.l + 24, 0), (f.r - 24, CAP)], 0, CAP, sc=f.thin(24))
        return f.small(over, 0.5, -10, CAP / 2, half) | f.small(under, 0.5, W / 2 + 10, 0, half) | stroke

    return draw


GLYPHS[0xB9], GLYPHS[0xB2], GLYPHS[0xB3] = superior(one), superior(two), superior(three)
GLYPHS[0xBC], GLYPHS[0xBD], GLYPHS[0xBE] = fraction(one, four), fraction(one, two), fraction(three, four)


@glyph(0xAB)
def guillemotleft(f):
    return f.chevron(110, 1) | f.chevron(300, 1)


@glyph(0xBB)
def guillemotright(f):
    return f.chevron(W - 110, -1) | f.chevron(W - 300, -1)


@glyph(0x2039)
def guilsinglleft(f):
    return f.chevron(210, 1)


@glyph(0x203A)
def guilsinglright(f):
    return f.chevron(W - 210, -1)


@glyph(0xAC)
def logicalnot(f):
    return f.stroke([(96, AXIS), (504 - f.a, AXIS), (504 - f.a, AXIS - 170)])


@glyph(0xB0)
def degree(f):
    sc = f.thin(26)
    return f.ring(f.c - 80, f.c + 80, CAP - sc * f.b - 160, CAP - sc * f.b, sc=sc)


@glyph(0xB1)
def plusminus(f):
    return f.h(AXIS + 70, 96, 504) | f.v(f.c, AXIS - 104, AXIS + 244) | f.h(AXIS - 200, 96, 504)


@glyph(0xB5)
def mu(f):
    return u(f) | f.v(f.L, DESC, f.bl)


@glyph(0xB6)
def paragraph(f):
    sc, x0, x1 = f.thin(f.dense()), f.c + 24, f.c + 176
    bowl = f.fill([(x0, CAP), (f.l - f.a, CAP, FILL), (f.l - f.a, 0.42 * CAP, FILL), (x0, 0.42 * CAP)])
    posts = f.v(x0, DESC / 2, CAP, sc=sc) | f.v(x1, DESC / 2, CAP, sc=sc)
    return bowl | posts | f.h(CAP - sc * f.b, x0, x1 + sc * f.a, sc=sc)


@glyph(0xB7)
def periodcentered(f):
    return f.dot(f.c, AXIS, POINT)


@glyph(0xD7)
def multiply(f):
    x0, x1, y0, y1 = f.c - 170, f.c + 170, AXIS - 170, AXIS + 170
    return f.zig([(x0, y0), (x1, y1)], y0, y1) | f.zig([(x0, y1), (x1, y0)], y0, y1)


@glyph(0xF7)
def divide(f):
    return f.h(AXIS, 96, 504) | f.dot(f.c, AXIS + 176, 1.2) | f.dot(f.c, AXIS - 176, 1.2)


@glyph(0xD0)
def Eth(f):
    return D(f) | f.h(0.52 * CAP, f.L - f.a - 34, f.c - 10)


@glyph(0xDE)
def Thorn(f):
    return f.v(f.L, 0, CAP) | f.lobe(f.L, f.r - 16, 0.2 * CAP, 0.76 * CAP)


@glyph(0xFE)
def thorn(f):
    return f.v(f.L, DESC, ASC) | f.bowl(f.L, f.r, f.bo, f.xo)


@glyph(0xF0)
def eth(f):
    top = f.xo - 24
    stalk = f.stroke([(f.r, top / 2), (f.r, f.at, FILL), (f.c - 96, f.at)])
    cross = f.stroke([(f.c - 36, ASC - 196), (f.c + 204, ASC - 84)], sc=0.8)
    return f.ring(f.l, f.r, f.bo, top) | stalk | cross


@glyph(0xDF)
def germandbls(f):
    x1, x2, mid = f.r - 56, f.r - 4, 0.56 * ASC
    upper = f.stroke([(f.L, 0), (f.L, f.at + OV, 190, FILL), (x1, f.at + OV, FILL), (x1, mid, FILL), (f.c - 30, mid)])
    lower = f.stroke([(f.c - 30, mid), (x2, mid, FILL), (x2, f.bo, FILL), (f.c - 70, f.bo)])
    return upper | lower


def capital_arms(g):
    """The E that closes the AE and OE ligatures, on a stem just right of centre."""
    x, end = g.c + 4, g.Rm + g.a + 12
    return g.stroke([(end, g.ct), (x, g.ct), (x, g.bl), (end, g.bl)]) | g.h(0.52 * CAP, x, end - 30)


def small_eye(g):
    """The e that closes the ae and oe ligatures, sprung from the centre."""
    x1, bar = g.Rm + 12, 0.51 * XH
    return (g.ring(g.c, x1, g.bo, g.xo) - g.rect(x1 - g.a - APERTURE, -W, 2 * W, bar - g.b)) | g.h(bar, g.c, x1)


@glyph(0xC6)
def AE(f):
    def draw(g):
        x, foot = g.c + 4, g.Lm - 26
        slope = g.zig([(foot, 0), (x, CAP)], 0, CAP) & g.rect(-W, 0, x + g.a, CAP)
        return slope | capital_arms(g) | g.h(0.3 * CAP, foot + 0.3 * (x - foot), x)

    return f.small(draw, 1, 0, 0, f.dense())


@glyph(0x152)
def OE(f):
    def draw(g):
        x, x0 = g.c + 4, g.Lm - 12
        return g.stroke([(x, g.ct), (x0, g.ct, FILL), (x0, g.bl, FILL), (x, g.bl)]) | capital_arms(g)

    return f.small(draw, 1, 0, 0, f.dense())


@glyph(0xE6)
def ae(f):
    def draw(g):
        x0 = g.Lm - 12
        hook = g.stroke([(g.c, 0), (g.c, g.xo, 150, FILL), (x0 + 10, g.xo, FILL, 84), (x0 + 10, g.xo - 84)])
        return hook | g.lobe(g.c, x0, g.bl, 0.57 * XH) | small_eye(g)

    return f.small(draw, 1, 0, 0, f.dense())


@glyph(0x153)
def oe(f):
    return f.small(lambda g: g.ring(g.Lm - 12, g.c, g.bo, g.xo) | small_eye(g), 1, 0, 0, f.dense())


@glyph(0xD8)
def Oslash(f):
    return O(f) | f.zig([(f.l - 4, -36), (f.r + 4, CAP + 36)], -36, CAP + 36, sc=0.85)


@glyph(0xF8)
def oslash(f):
    return o(f) | f.zig([(f.l - 4, -36), (f.r + 4, XH + 36)], -36, XH + 36, sc=0.85)


@glyph(0x192)
def florin(f):
    x = f.c + 6
    stem = f.stroke([(f.r + 10, f.at), (x, f.at, FILL, 170), (x, f.dt, 170, FILL), (f.l - 10, f.dt)])
    return stem | f.h(f.xt, f.l - f.a + 46, f.r - 24)


@glyph(0x20AC)
def Euro(f):
    sc, x0, x1 = f.thin(30), f.l - f.a - 16, f.c + 50
    return f.cee(f.co) | f.h(CAP / 2 + 64, x0, x1, sc=sc) | f.h(CAP / 2 - 64, x0, x1, sc=sc)


@glyph(0x2026)
def ellipsis(f):
    r = min(POINT * f.a, 72)
    return f.blob(100, r, r, r) | f.blob(300, r, r, r) | f.blob(500, r, r, r)


@glyph(0x2020)
def dagger(f):
    return f.v(f.c, DESC / 2, CAP) | f.h(0.68 * CAP, f.c - 160, f.c + 160)


@glyph(0x2021)
def daggerdbl(f):
    return dagger(f) | f.h(0.14 * CAP, f.c - 160, f.c + 160)


@glyph(0x2030)
def perthousand(f):
    def draw(g):
        w, h = 122, 230
        x2 = W - 30 - g.a
        x1 = x2 - w - 2 * g.a - 24
        rings = g.ring(30 + g.a, 30 + g.a + w, CAP - g.b - h, CAP - g.b)
        rings |= g.ring(x1 - w, x1, g.b, g.b + h) | g.ring(x2 - w, x2, g.b, g.b + h)
        return rings | g.zig([(70, 0), (W / 2, CAP)], 0, CAP)

    return f.small(draw, 1, 0, 0, 22)


@glyph(0x2019)
def quoteright(f):
    return f.moved(comma(f), 0, ASC - 2 * POINT * f.a)


@glyph(0x2018)
def quoteleft(f):
    return f.turned(quoteright(f), W, 2 * ASC - 2 * POINT * f.a - 130)


def twice(draw):
    return lambda f: f.moved(draw(f), -92, 0) | f.moved(draw(f), 92, 0)


GLYPHS[0x201C], GLYPHS[0x201D], GLYPHS[0x201E] = twice(quoteleft), twice(quoteright), twice(comma)


@glyph(0x2022)
def bullet(f):
    return f.blob(f.c, AXIS, 112, 112)


@glyph(0x2013)
def endash(f):
    return f.h(AXIS, 60, 540)


@glyph(0x2014)
def emdash(f):
    return f.h(AXIS, 0, W)


@glyph(0x2212)
def minus(f):
    return f.h(AXIS, 96, 504)


@glyph(0x2192)
def arrowright(f):
    return f.arrow(False)


@glyph(0x2190)
def arrowleft(f):
    return f.turned(f.arrow(False), W, 2 * AXIS)


@glyph(0x2191)
def arrowup(f):
    return f.arrow(True)


@glyph(0x2193)
def arrowdown(f):
    return f.turned(f.arrow(True), W, 2 * AXIS)


@glyph(0x2260)
def notequal(f):
    return equal(f) | f.zig([(f.c - 96, AXIS - 210), (f.c + 96, AXIS + 210)], AXIS - 210, AXIS + 210, sc=0.85)


@glyph(0x2264)
def lessequal(f):
    return f.angle(1, 165, AXIS + 76) | f.h(AXIS - 200, f.c - 190, f.c + 190 + f.a)


@glyph(0x2265)
def greaterequal(f):
    return f.angle(-1, 165, AXIS + 76) | f.h(AXIS - 200, f.c - 190 - f.a, f.c + 190)
