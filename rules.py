"""Spiellogik für Xiangqi (Chinesisches Schach).

Brett: 10 Reihen x 9 Linien. Reihe 0 ist oben (Schwarz), Reihe 9 unten (Rot).
Eine Figur ist ein Tupel (farbe, typ), ein leeres Feld ist None.
"""

ROWS, COLS = 10, 9
RED, BLACK = "r", "b"

KING, ADVISOR, ELEPHANT, HORSE, ROOK, CANNON, PAWN = "K", "A", "E", "H", "R", "C", "P"

ORTHO = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIAG = ((-1, -1), (-1, 1), (1, -1), (1, 1))
# Pferd: (Bein-Richtung, Zielversatz). Ein besetztes Beinfeld blockiert den Zug.
HORSE_STEPS = (
    ((-1, 0), (-2, -1)), ((-1, 0), (-2, 1)),
    ((1, 0), (2, -1)), ((1, 0), (2, 1)),
    ((0, -1), (-1, -2)), ((0, -1), (1, -2)),
    ((0, 1), (-1, 2)), ((0, 1), (1, 2)),
)


def other(color):
    return BLACK if color == RED else RED


def on_board(r, c):
    return 0 <= r < ROWS and 0 <= c < COLS


def in_palace(color, r, c):
    if not 3 <= c <= 5:
        return False
    return 7 <= r <= 9 if color == RED else 0 <= r <= 2


def own_side(color, r):
    """True, wenn Reihe r auf der eigenen Flussseite liegt."""
    return r >= 5 if color == RED else r <= 4


def forward(color):
    return -1 if color == RED else 1


class Board:
    def __init__(self):
        self.reset()

    def reset(self):
        g = [[None] * COLS for _ in range(ROWS)]
        back = [ROOK, HORSE, ELEPHANT, ADVISOR, KING, ADVISOR, ELEPHANT, HORSE, ROOK]
        for c, t in enumerate(back):
            g[0][c] = (BLACK, t)
            g[9][c] = (RED, t)
        for c in (1, 7):
            g[2][c] = (BLACK, CANNON)
            g[7][c] = (RED, CANNON)
        for c in (0, 2, 4, 6, 8):
            g[3][c] = (BLACK, PAWN)
            g[6][c] = (RED, PAWN)
        self.grid = g
        self.turn = RED
        self.history = []  # Liste von (zug, geschlagene_figur, bewegte_figur)

    # ------------------------------------------------------------ Züge
    def pseudo_moves(self, r, c):
        """Zielfelder nach Gangart, ohne Prüfung auf eigenes Schach."""
        piece = self.grid[r][c]
        if piece is None:
            return []
        color, kind = piece
        g = self.grid
        out = []

        def add(nr, nc):
            if on_board(nr, nc):
                q = g[nr][nc]
                if q is None or q[0] != color:
                    out.append((nr, nc))

        if kind == KING:
            for dr, dc in ORTHO:
                if in_palace(color, r + dr, c + dc):
                    add(r + dr, c + dc)
        elif kind == ADVISOR:
            for dr, dc in DIAG:
                if in_palace(color, r + dr, c + dc):
                    add(r + dr, c + dc)
        elif kind == ELEPHANT:
            for dr, dc in DIAG:
                nr, nc = r + 2 * dr, c + 2 * dc
                if on_board(nr, nc) and own_side(color, nr) and g[r + dr][c + dc] is None:
                    add(nr, nc)
        elif kind == HORSE:
            for (lr, lc), (dr, dc) in HORSE_STEPS:
                if on_board(r + lr, c + lc) and g[r + lr][c + lc] is None:
                    add(r + dr, c + dc)
        elif kind == ROOK:
            for dr, dc in ORTHO:
                nr, nc = r + dr, c + dc
                while on_board(nr, nc):
                    q = g[nr][nc]
                    if q is None:
                        out.append((nr, nc))
                    else:
                        if q[0] != color:
                            out.append((nr, nc))
                        break
                    nr, nc = nr + dr, nc + dc
        elif kind == CANNON:
            for dr, dc in ORTHO:
                nr, nc = r + dr, c + dc
                jumped = False
                while on_board(nr, nc):
                    q = g[nr][nc]
                    if not jumped:
                        if q is None:
                            out.append((nr, nc))
                        else:
                            jumped = True  # Schirm gefunden
                    elif q is not None:
                        if q[0] != color:
                            out.append((nr, nc))
                        break
                    nr, nc = nr + dr, nc + dc
        elif kind == PAWN:
            add(r + forward(color), c)
            if not own_side(color, r):  # nach Flussüberquerung auch seitwärts
                add(r, c - 1)
                add(r, c + 1)
        return out

    def find_king(self, color):
        for r in range(ROWS):
            for c in range(COLS):
                if self.grid[r][c] == (color, KING):
                    return r, c
        return None

    def kings_facing(self):
        """Die beiden Generäle dürfen sich nicht ungedeckt auf einer Linie gegenüberstehen."""
        rk, bk = self.find_king(RED), self.find_king(BLACK)
        if rk is None or bk is None or rk[1] != bk[1]:
            return False
        c = rk[1]
        return all(self.grid[r][c] is None for r in range(bk[0] + 1, rk[0]))

    def in_check(self, color):
        king = self.find_king(color)
        if king is None:
            return True
        if self.kings_facing():
            return True
        enemy = other(color)
        for r in range(ROWS):
            for c in range(COLS):
                p = self.grid[r][c]
                if p is not None and p[0] == enemy and p[1] != KING:
                    if king in self.pseudo_moves(r, c):
                        return True
        return False

    def legal_moves(self, r, c):
        piece = self.grid[r][c]
        if piece is None:
            return []
        color = piece[0]
        result = []
        for tr, tc in self.pseudo_moves(r, c):
            captured = self.grid[tr][tc]
            self.grid[tr][tc], self.grid[r][c] = piece, None
            if not self.in_check(color):
                result.append((tr, tc))
            self.grid[r][c], self.grid[tr][tc] = piece, captured
        return result

    def all_legal_moves(self, color):
        moves = []
        for r in range(ROWS):
            for c in range(COLS):
                p = self.grid[r][c]
                if p is not None and p[0] == color:
                    moves.extend((r, c, tr, tc) for tr, tc in self.legal_moves(r, c))
        return moves

    def has_legal_move(self, color):
        for r in range(ROWS):
            for c in range(COLS):
                p = self.grid[r][c]
                if p is not None and p[0] == color and self.legal_moves(r, c):
                    return True
        return False

    def make(self, move):
        fr, fc, tr, tc = move
        captured = self.grid[tr][tc]
        self.grid[tr][tc] = self.grid[fr][fc]
        self.grid[fr][fc] = None
        self.history.append((move, captured, self.grid[tr][tc]))
        self.turn = other(self.turn)
        return captured

    def undo(self):
        if not self.history:
            return None
        (fr, fc, tr, tc), captured, _ = self.history.pop()
        self.grid[fr][fc] = self.grid[tr][tc]
        self.grid[tr][tc] = captured
        self.turn = other(self.turn)
        return fr, fc, tr, tc

    def status(self):
        """None, solange das Spiel läuft; sonst (gewinner, grund)."""
        if self.has_legal_move(self.turn):
            return None
        reason = "Schachmatt" if self.in_check(self.turn) else "Kein Zug mehr möglich"
        return other(self.turn), reason
