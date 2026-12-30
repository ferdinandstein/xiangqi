"""Bildsymbole für die Figuren – ohne chinesische Schriftzeichen.

Jedes Symbol wird auf einem 100x100-Raster beschrieben, groß gezeichnet und
dann geglättet verkleinert (Kantenglättung). Ergebnisse werden zwischengespeichert.

  General  = Krone          Berater = Schild       Elefant = Elefant
  Pferd    = Pferdekopf     Wagen   = Turm         Kanone  = Kanone
  Soldat   = Bauer
"""
import math

import pygame

from rules import KING, ADVISOR, ELEPHANT, HORSE, ROOK, CANNON, PAWN

SUPERSAMPLE = 4
_cache = {}


def _crown(d, ink, hole):
    d.poly(ink, [(18, 66), (12, 30), (33, 48), (50, 20), (67, 48), (88, 30), (82, 66)])
    d.rect(ink, 18, 70, 64, 12, radius=3)
    for x, y in ((12, 28), (50, 18), (88, 28)):
        d.circle(ink, x, y, 6)
    d.circle(hole, 50, 56, 5)


def _shield(d, ink, hole):
    d.poly(ink, [(50, 12), (82, 24), (80, 52), (70, 72), (50, 88), (30, 72), (20, 52), (18, 24)])
    d.line(hole, (50, 26), (50, 74), 7)
    d.line(hole, (31, 44), (69, 44), 7)


def _elephant(d, ink, hole):
    d.ellipse(ink, 36, 30, 52, 38)                       # Körper
    d.rect(ink, 42, 58, 11, 26, radius=3)                # Beine
    d.rect(ink, 71, 58, 11, 26, radius=3)
    d.circle(ink, 32, 40, 17)                            # Kopf
    d.poly(ink, [(16, 42), (27, 46), (24, 68), (19, 80), (10, 80), (10, 74), (15, 70)])  # Rüssel
    d.line(ink, (86, 40), (93, 58), 4)                   # Schwanz
    d.ellipse(hole, 36, 30, 13, 20, width=3)             # Ohr
    d.circle(hole, 26, 36, 3)                            # Auge
    d.line(hole, (24, 52), (34, 56), 3)                  # Stoßzahn


def _horse(d, ink, hole):
    d.poly(ink, [
        (30, 78), (70, 78), (68, 60), (70, 42), (64, 26), (54, 18), (52, 8),
        (44, 16), (36, 20), (26, 32), (16, 46), (14, 54), (20, 60), (28, 58),
        (36, 52), (44, 50), (34, 64),
    ])
    d.rect(ink, 24, 76, 52, 12, radius=3)
    d.circle(hole, 42, 30, 4)
    d.line(hole, (20, 52), (25, 50), 3)


def _tower(d, ink, hole):
    d.poly(ink, [
        (22, 88), (78, 88), (78, 78), (68, 72), (66, 42), (76, 36), (76, 14),
        (64, 14), (64, 24), (56, 24), (56, 14), (44, 14), (44, 24), (36, 24),
        (36, 14), (24, 14), (24, 36), (34, 42), (32, 72), (22, 78),
    ])
    d.rect(hole, 45, 50, 10, 14, radius=4)


def _cannon(d, ink, hole):
    # Rohr schräg nach rechts oben
    (x1, y1), (x2, y2), w = (24, 64), (86, 30), 8
    ang = math.atan2(y2 - y1, x2 - x1)
    nx, ny = -math.sin(ang), math.cos(ang)
    d.poly(ink, [(x1 + nx * (w + 3), y1 + ny * (w + 3)), (x2 + nx * w, y2 + ny * w),
                 (x2 - nx * w, y2 - ny * w), (x1 - nx * (w + 3), y1 - ny * (w + 3))])
    d.circle(ink, x1, y1, w + 4)
    d.circle(ink, x2, y2, w + 1)                         # Mündung
    d.circle(hole, x2, y2, 4)
    d.circle(ink, 46, 66, 20)                            # Rad
    d.circle(hole, 46, 66, 14)
    for a in range(0, 180, 45):
        r = math.radians(a)
        d.line(ink, (46 - 14 * math.cos(r), 66 - 14 * math.sin(r)),
               (46 + 14 * math.cos(r), 66 + 14 * math.sin(r)), 4)
    d.circle(ink, 46, 66, 5)
    d.rect(ink, 14, 86, 72, 6, radius=3)                 # Boden


def _pawn(d, ink, hole):
    d.circle(ink, 50, 28, 14)
    d.rect(ink, 38, 42, 24, 8, radius=3)
    d.poly(ink, [(40, 48), (60, 48), (70, 76), (30, 76)])
    d.rect(ink, 22, 74, 56, 13, radius=4)


SHAPES = {KING: _crown, ADVISOR: _shield, ELEPHANT: _elephant, HORSE: _horse,
          ROOK: _tower, CANNON: _cannon, PAWN: _pawn}


class _Draw:
    """Zeichnet in 100er-Rasterkoordinaten auf eine vergrößerte Fläche."""

    def __init__(self, surf, scale):
        self.s, self.k = surf, scale

    def _p(self, x, y):
        return x * self.k, y * self.k

    def poly(self, col, pts):
        pygame.draw.polygon(self.s, col, [self._p(*p) for p in pts])

    def rect(self, col, x, y, w, h, radius=0):
        k = self.k
        pygame.draw.rect(self.s, col, (x * k, y * k, w * k, h * k), border_radius=int(radius * k))

    def circle(self, col, x, y, r):
        pygame.draw.circle(self.s, col, self._p(x, y), r * self.k)

    def ellipse(self, col, x, y, w, h, width=0):
        k = self.k
        pygame.draw.ellipse(self.s, col, (x * k, y * k, w * k, h * k), int(width * k))

    def line(self, col, a, b, width):
        pygame.draw.line(self.s, col, self._p(*a), self._p(*b), int(width * self.k))
        for p in (a, b):  # runde Enden
            pygame.draw.circle(self.s, col, self._p(*p), width * self.k / 2)


def icon(kind, size, ink, face):
    """Liefert eine size x size große Fläche mit dem Symbol (transparenter Hintergrund)."""
    key = (kind, size, ink, face)
    if key not in _cache:
        big = size * SUPERSAMPLE
        surf = pygame.Surface((big, big), pygame.SRCALPHA)
        SHAPES[kind](_Draw(surf, big / 100), (*ink, 255), (*face, 255))
        _cache[key] = pygame.transform.smoothscale(surf, (size, size))
    return _cache[key]
