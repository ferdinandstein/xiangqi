"""Prüft die Zuggenerierung gegen bekannte Perft-Werte der Startstellung."""
from rules import Board


def perft(b, depth):
    if depth == 0:
        return 1
    n = 0
    for m in b.all_legal_moves(b.turn):
        b.make(m)
        n += perft(b, depth - 1)
        b.undo()
    return n


def test_perft():
    b = Board()
    assert perft(b, 1) == 44
    assert perft(b, 2) == 1920
    assert perft(b, 3) == 79666


if __name__ == "__main__":
    test_perft()
    print("ok")
