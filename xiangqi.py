#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pygame-ce>=2.5"]
# ///
"""Xiangqi (Chinesisches Schach) für zwei Spieler an einem Gerät.

Bedienung:
  Klick auf eigene Figur, dann Klick auf Zielfeld.
  N = Neues Spiel   U / Backspace = Zug zurück   F = Brett drehen
  A = Brett nach jedem Zug automatisch drehen   H = Figuren-Erklärung
  Esc = Auswahl aufheben / Erklärung schließen
"""
import os
import sys

import pygame

from icons import icon
from rules import (ROWS, COLS, RED, BLACK, KING, ADVISOR, ELEPHANT, HORSE, ROOK,
                   CANNON, PAWN, Board)

CELL = 64
MARGIN = 66
BOARD_W = 2 * MARGIN + (COLS - 1) * CELL
BOARD_H = 2 * MARGIN + (ROWS - 1) * CELL
PANEL_W = 270
WIDTH, HEIGHT = BOARD_W + PANEL_W, BOARD_H
RADIUS = int(CELL * 0.44)

WOOD = (222, 184, 120)
LINE = (70, 40, 20)
PANEL_BG = (46, 38, 32)
PANEL_TEXT = (235, 225, 210)
PANEL_DIM = (160, 150, 135)
PIECE_FACE = (247, 228, 190)
PIECE_EDGE = (120, 80, 40)
RED_INK = (185, 30, 30)
BLACK_INK = (25, 25, 25)
SELECT = (40, 140, 220)
LAST_MOVE = (60, 170, 90)
CHECK = (230, 40, 40)

NAMES_DE = {KING: "General", ADVISOR: "Berater", ELEPHANT: "Elefant", HORSE: "Pferd",
            ROOK: "Wagen", CANNON: "Kanone", PAWN: "Soldat"}
HELP = [
    (KING, "General (Krone)", "Ein Schritt waagerecht oder senkrecht, darf den Palast nicht verlassen. "
     "Die beiden Generäle dürfen sich nie ohne Figur dazwischen auf einer Linie gegenüberstehen."),
    (ADVISOR, "Berater (Schild)", "Ein Schritt diagonal, nur innerhalb des Palasts."),
    (ELEPHANT, "Elefant", "Genau zwei Felder diagonal, kann den Fluss nicht überqueren. "
     "Blockiert, wenn das Feld dazwischen besetzt ist."),
    (HORSE, "Pferd", "Ein Schritt gerade, dann einer schräg nach außen (ähnlich dem Springer). "
     "Blockiert, wenn das erste Feld besetzt ist."),
    (ROOK, "Wagen (Turm)", "Beliebig weit waagerecht oder senkrecht – wie der Turm im Schach."),
    (CANNON, "Kanone", "Zieht wie der Wagen. Schlagen kann sie nur, indem sie über genau "
     "eine Figur (egal welcher Farbe) springt."),
    (PAWN, "Soldat (Bauer)", "Ein Schritt vorwärts. Nach Überqueren des Flusses auch seitwärts. "
     "Nie rückwärts."),
]
COLOR_DE = {RED: "Rot", BLACK: "Schwarz"}

UI_FONTS = [
    "/System/Library/Fonts/Avenir Next.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(size):
    for p in UI_FONTS:
        if os.path.exists(p):
            try:
                return pygame.font.Font(p, size)
            except (OSError, pygame.error):
                pass
    return pygame.font.Font(None, size)


def wrap(font, text, width):
    """Bricht Text in Zeilen um, die nicht breiter als width sind."""
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if font.size(test)[0] <= width or not line:
            line = test
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def square_name(r, c):
    """Koordinate aus Sicht von Rot: Linien a–i, Reihen 0–9."""
    return f"{'abcdefghi'[c]}{9 - r}"


class Button:
    def __init__(self, rect, label, action):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action

    def draw(self, surf, font, mouse):
        hover = self.rect.collidepoint(mouse)
        pygame.draw.rect(surf, (95, 78, 62) if hover else (72, 60, 50), self.rect, border_radius=8)
        pygame.draw.rect(surf, (130, 110, 90), self.rect, 1, border_radius=8)
        txt = font.render(self.label, True, PANEL_TEXT)
        surf.blit(txt, txt.get_rect(center=self.rect.center))


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Xiangqi – Chinesisches Schach")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()

        self.ui_font = load_font(17)
        self.ui_small = load_font(14)
        self.ui_big = load_font(26)
        self.river_font = load_font(30)
        self.show_help = True  # Erklärung beim Start anzeigen

        self.board = Board()
        self.flipped = False
        self.auto_flip = False
        self.new_game()

        x = BOARD_W + 20
        w = PANEL_W - 40
        self.buttons = [
            Button((x, 150, w, 34), "Neues Spiel  (N)", self.new_game),
            Button((x, 192, w, 34), "Zug zurück  (U)", self.undo),
            Button((x, 234, w, 34), "Brett drehen  (F)", self.flip),
            Button((x, 276, w, 34), "", self.toggle_auto_flip),
            Button((x, 318, w, 34), "Figuren-Erklärung  (H)", self.toggle_help),
        ]

    # ------------------------------------------------------------ Aktionen
    def new_game(self):
        self.board.reset()
        self.selected = None
        self.targets = []
        self.result = None
        self.confirm_new = False
        if self.auto_flip:
            self.flipped = False

    def undo(self):
        if self.board.undo() is not None:
            self.selected, self.targets, self.result = None, [], None
            if self.auto_flip:
                self.flipped = self.board.turn == BLACK

    def flip(self):
        self.flipped = not self.flipped

    def toggle_auto_flip(self):
        self.auto_flip = not self.auto_flip
        if self.auto_flip:
            self.flipped = self.board.turn == BLACK

    def toggle_help(self):
        self.show_help = not self.show_help

    # ------------------------------------------------------------ Koordinaten
    def to_screen(self, r, c):
        if self.flipped:
            r, c = ROWS - 1 - r, COLS - 1 - c
        return MARGIN + c * CELL, MARGIN + r * CELL

    def from_screen(self, x, y):
        c = round((x - MARGIN) / CELL)
        r = round((y - MARGIN) / CELL)
        if not (0 <= r < ROWS and 0 <= c < COLS):
            return None
        cx, cy = MARGIN + c * CELL, MARGIN + r * CELL
        if (x - cx) ** 2 + (y - cy) ** 2 > (CELL * 0.48) ** 2:
            return None
        if self.flipped:
            r, c = ROWS - 1 - r, COLS - 1 - c
        return r, c

    # ------------------------------------------------------------ Eingabe
    def click(self, pos):
        for b in self.buttons:
            if b.rect.collidepoint(pos):
                b.action()
                return
        if self.show_help:  # Klick aufs Brett schließt die Erklärung
            self.show_help = False
            return
        if self.result is not None:
            return
        sq = self.from_screen(*pos)
        if sq is None:
            self.selected, self.targets = None, []
            return
        r, c = sq
        piece = self.board.grid[r][c]
        if self.selected and sq in self.targets:
            self.board.make((*self.selected, r, c))
            self.selected, self.targets = None, []
            self.result = self.board.status()
            if self.auto_flip and self.result is None:
                self.flipped = self.board.turn == BLACK
        elif piece is not None and piece[0] == self.board.turn:
            if self.selected == sq:
                self.selected, self.targets = None, []
            else:
                self.selected, self.targets = sq, self.board.legal_moves(r, c)
        else:
            self.selected, self.targets = None, []

    def key(self, k):
        if k == pygame.K_n:
            self.new_game()
        elif k in (pygame.K_u, pygame.K_BACKSPACE):
            self.undo()
        elif k == pygame.K_f:
            self.flip()
        elif k == pygame.K_a:
            self.toggle_auto_flip()
        elif k == pygame.K_h:
            self.toggle_help()
        elif k == pygame.K_ESCAPE:
            self.selected, self.targets, self.show_help = None, [], False

    # ------------------------------------------------------------ Zeichnen
    def draw_board(self):
        s = self.screen
        s.fill(WOOD, (0, 0, BOARD_W, BOARD_H))
        left, top = MARGIN, MARGIN
        right, bottom = MARGIN + (COLS - 1) * CELL, MARGIN + (ROWS - 1) * CELL
        pygame.draw.rect(s, LINE, (left - 8, top - 8, right - left + 16, bottom - top + 16), 3)

        for r in range(ROWS):
            y = top + r * CELL
            pygame.draw.line(s, LINE, (left, y), (right, y), 2)
        for c in range(COLS):
            x = left + c * CELL
            if c in (0, COLS - 1):
                pygame.draw.line(s, LINE, (x, top), (x, bottom), 2)
            else:
                pygame.draw.line(s, LINE, (x, top), (x, top + 4 * CELL), 2)
                pygame.draw.line(s, LINE, (x, top + 5 * CELL), (x, bottom), 2)

        for r0 in (0, 7):  # Paläste
            pygame.draw.line(s, LINE, (left + 3 * CELL, top + r0 * CELL),
                             (left + 5 * CELL, top + (r0 + 2) * CELL), 2)
            pygame.draw.line(s, LINE, (left + 5 * CELL, top + r0 * CELL),
                             (left + 3 * CELL, top + (r0 + 2) * CELL), 2)

        for r, c in [(2, 1), (2, 7), (7, 1), (7, 7)] + [(r, c) for r in (3, 6) for c in (0, 2, 4, 6, 8)]:
            self.draw_marker(left + c * CELL, top + r * CELL, c)

        ry = top + 4.5 * CELL
        t = self.river_font.render("~   F L U S S   ~", True, LINE)
        s.blit(t, t.get_rect(center=(left + 4 * CELL, ry)))

        # Koordinaten am Rand (aus Sicht von Rot)
        for c in range(COLS):
            col = c if not self.flipped else COLS - 1 - c
            t = self.ui_small.render("abcdefghi"[col], True, LINE)
            s.blit(t, t.get_rect(center=(left + c * CELL, bottom + 46)))
        for r in range(ROWS):
            row = r if not self.flipped else ROWS - 1 - r
            t = self.ui_small.render(str(9 - row), True, LINE)
            s.blit(t, t.get_rect(center=(left - 46, top + r * CELL)))

    def draw_marker(self, x, y, c):
        g, l = 5, 10
        for sx in (-1, 1):
            if (c == 0 and sx == -1) or (c == COLS - 1 and sx == 1):
                continue
            for sy in (-1, 1):
                px, py = x + sx * g, y + sy * g
                pygame.draw.line(self.screen, LINE, (px, py), (px + sx * l, py), 2)
                pygame.draw.line(self.screen, LINE, (px, py), (px, py + sy * l), 2)

    def draw_piece(self, surf, x, y, piece, radius):
        color, kind = piece
        ink = RED_INK if color == RED else BLACK_INK
        pygame.draw.circle(surf, (90, 60, 30), (x + 2, y + 3), radius)
        pygame.draw.circle(surf, PIECE_FACE, (x, y), radius)
        pygame.draw.circle(surf, PIECE_EDGE, (x, y), radius, 2)
        pygame.draw.circle(surf, ink, (x, y), int(radius * 0.82), 2)
        size = int(radius * 1.3)
        surf.blit(icon(kind, size, ink, PIECE_FACE), (x - size // 2, y - size // 2))

    def draw_square_frame(self, r, c, color):
        x, y = self.to_screen(r, c)
        h, l = RADIUS + 4, 10
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = x + sx * h, y + sy * h
                pygame.draw.line(self.screen, color, (cx, cy), (cx - sx * l, cy), 3)
                pygame.draw.line(self.screen, color, (cx, cy), (cx, cy - sy * l), 3)

    def draw_pieces(self):
        b = self.board
        if b.history:
            (fr, fc, tr, tc), _, _ = b.history[-1]
            self.draw_square_frame(fr, fc, LAST_MOVE)
            self.draw_square_frame(tr, tc, LAST_MOVE)

        if b.in_check(b.turn):
            k = b.find_king(b.turn)
            if k:
                x, y = self.to_screen(*k)
                glow = pygame.Surface((CELL * 2, CELL * 2), pygame.SRCALPHA)
                for i in range(6, 0, -1):
                    pygame.draw.circle(glow, (*CHECK, 22 * (7 - i)), (CELL, CELL), RADIUS + i * 3)
                self.screen.blit(glow, (x - CELL, y - CELL))

        for r in range(ROWS):
            for c in range(COLS):
                p = b.grid[r][c]
                if p is not None:
                    x, y = self.to_screen(r, c)
                    self.draw_piece(self.screen, x, y, p, RADIUS)

        if self.selected:
            x, y = self.to_screen(*self.selected)
            pygame.draw.circle(self.screen, SELECT, (x, y), RADIUS + 3, 4)
        for r, c in self.targets:
            x, y = self.to_screen(r, c)
            if b.grid[r][c] is None:
                pygame.draw.circle(self.screen, SELECT, (x, y), 8)
            else:
                pygame.draw.circle(self.screen, CHECK, (x, y), RADIUS + 3, 4)

    def draw_panel(self, mouse):
        s = self.screen
        x0 = BOARD_W
        s.fill(PANEL_BG, (x0, 0, PANEL_W, HEIGHT))
        x = x0 + 20
        b = self.board

        s.blit(self.ui_big.render("Xiangqi", True, PANEL_TEXT), (x, 20))

        shown = b.turn if self.result is None else self.result[0]
        turn_color = RED_INK if shown == RED else BLACK_INK
        pygame.draw.circle(s, PIECE_FACE, (x + 12, 80), 13)
        pygame.draw.circle(s, turn_color, (x + 12, 80), 10)
        if self.result is None:
            s.blit(self.ui_font.render(f"{COLOR_DE[b.turn]} ist am Zug", True, PANEL_TEXT), (x + 34, 70))
            if b.in_check(b.turn):
                s.blit(self.ui_font.render("Schach!", True, (255, 110, 100)), (x + 34, 98))
        else:
            winner, reason = self.result
            s.blit(self.ui_font.render(f"{COLOR_DE[winner]} gewinnt", True, PANEL_TEXT), (x + 34, 70))
            s.blit(self.ui_small.render(reason, True, PANEL_DIM), (x + 34, 98))

        self.buttons[3].label = f"Auto-Drehen: {'an' if self.auto_flip else 'aus'}  (A)"
        for btn in self.buttons:
            btn.draw(s, self.ui_font, mouse)

        # Geschlagene Figuren
        y = 372
        for color in (RED, BLACK):
            caps = [cap for (_, cap, _) in b.history if cap is not None and cap[0] != color]
            s.blit(self.ui_small.render(f"Von {COLOR_DE[color]} geschlagen:", True, PANEL_DIM), (x, y))
            y += 22
            for i, p in enumerate(caps):
                cx = x + 15 + (i % 7) * 33
                cy = y + 15 + (i // 7) * 33
                self.draw_piece(s, cx, cy, p, 15)
            y += 33 * max(1, (len(caps) + 6) // 7) + 8

        # Zugliste (letzte Züge)
        s.blit(self.ui_small.render("Letzte Züge:", True, PANEL_DIM), (x, y))
        y += 22
        start = max(0, len(b.history) - (HEIGHT - y - 10) // 20)
        for i in range(start, len(b.history)):
            (fr, fc, tr, tc), cap, (color, kind) = b.history[i]
            txt = f"{i // 2 + 1}{'.' if color == RED else '…'} {NAMES_DE[kind]} " \
                  f"{square_name(fr, fc)}-{square_name(tr, tc)}{' x' if cap else ''}"
            ink = (240, 120, 110) if color == RED else PANEL_TEXT
            s.blit(self.ui_small.render(txt, True, ink), (x, y))
            y += 20

    def draw_result(self):
        if self.result is None:
            return
        winner, reason = self.result
        overlay = pygame.Surface((BOARD_W, 150), pygame.SRCALPHA)
        overlay.fill((20, 15, 10, 200))
        y = BOARD_H // 2 - 75
        self.screen.blit(overlay, (0, y))
        t1 = self.ui_big.render(f"{reason} – {COLOR_DE[winner]} gewinnt!", True, (255, 240, 220))
        t2 = self.ui_font.render("N = Neues Spiel   ·   U = Zug zurück", True, PANEL_DIM)
        self.screen.blit(t1, t1.get_rect(center=(BOARD_W // 2, y + 60)))
        self.screen.blit(t2, t2.get_rect(center=(BOARD_W // 2, y + 100)))

    def draw_help(self):
        if not self.show_help:
            return
        overlay = pygame.Surface((BOARD_W, BOARD_H), pygame.SRCALPHA)
        overlay.fill((30, 22, 16, 235))
        self.screen.blit(overlay, (0, 0))
        x, y = 30, 22
        self.screen.blit(self.ui_big.render("Die Figuren", True, PANEL_TEXT), (x, y))
        y += 46
        text_x = x + 2 * 26 + 2 * 30 + 16
        for kind, name, desc in HELP:
            self.draw_piece(self.screen, x + 26, y + 26, (RED, kind), 24)
            self.draw_piece(self.screen, x + 26 + 58, y + 26, (BLACK, kind), 24)
            self.screen.blit(self.ui_font.render(name, True, PANEL_TEXT), (text_x, y))
            ty = y + 22
            for line in wrap(self.ui_small, desc, BOARD_W - text_x - 24):
                self.screen.blit(self.ui_small.render(line, True, PANEL_DIM), (text_x, ty))
                ty += 18
            y = max(y + 64, ty + 12)
        hint = self.ui_small.render("Klick aufs Brett oder H schließt diese Erklärung.", True, PANEL_TEXT)
        self.screen.blit(hint, hint.get_rect(center=(BOARD_W // 2, BOARD_H - 22)))

    # ------------------------------------------------------------ Hauptschleife
    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.click(event.pos)
                elif event.type == pygame.KEYDOWN:
                    self.key(event.key)
            mouse = pygame.mouse.get_pos()
            self.draw_board()
            self.draw_pieces()
            self.draw_panel(mouse)
            self.draw_result()
            self.draw_help()
            pygame.display.flip()
            self.clock.tick(60)


if __name__ == "__main__":
    Game().run()
    sys.exit(0)
