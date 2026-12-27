#!/usr/bin/env python3
"""Translate the game's code to C. EXAMPLE: a real recomp has its console's recompiler here.

The example's "game" is a text file of ours (tests/example.example), so that everything around the game can be built and tried
with no game: a first line EXAMPLE1 and one line for each thing it does in a frame.
    background RRGGBB      stripes RRGGBB WIDTH SPEED      player RRGGBB SIZE SPEED

Usage: python3 tools/translate.py COPY OUT.c"""

import sys
from pathlib import Path

MAGIC = "EXAMPLE1"


def translate(copy: str) -> str:
    out = ['#include "machine.h"', "static void box(Machine *m, int x0, int y0, int x1, int y1, uint32_t colour) {"]
    out += ["    for (int y = y0 < 0 ? 0 : y0; y < y1 && y < SCREEN_H; y++)"]
    out += ["        for (int x = x0 < 0 ? 0 : x0; x < x1 && x < SCREEN_W; x++) m->screen[y * SCREEN_W + x] = colour;", "}"]
    out += ["GAME_API void game_frame(Machine *m) {"]
    for number, line in enumerate(copy.splitlines()[1:], 2):
        match line.split():
            case []:
                pass
            case ["background", colour]:
                out.append(f"    box(m, 0, 0, SCREEN_W, SCREEN_H, 0x{int(colour, 16):06x});")
            case ["stripes", colour, width, speed]:
                w, s = int(width), int(speed)
                out.append(f"    for (int x = (int)(m->frame * {s} % {2 * w}) - {2 * w}; x < SCREEN_W; x += {2 * w})")
                out.append(f"        box(m, x, 0, x + {w}, SCREEN_H, 0x{int(colour, 16):06x});")
            case ["player", colour, size, speed]:
                z, s = int(size), int(speed)
                out.append(f"    m->x += (!!(m->held & KEY_RIGHT) - !!(m->held & KEY_LEFT)) * {s};")
                out.append(f"    m->y += (!!(m->held & KEY_DOWN) - !!(m->held & KEY_UP)) * {s};")
                out.append(f"    m->x = m->x < 0 ? 0 : m->x > SCREEN_W - {z} ? SCREEN_W - {z} : m->x;")
                out.append(f"    m->y = m->y < 0 ? 0 : m->y > SCREEN_H - {z} ? SCREEN_H - {z} : m->y;")
                out.append(f"    box(m, m->x, m->y, m->x + {z}, m->y + {z}, m->held & KEY_A ? 0xffffff : 0x{int(colour, 16):06x});")
            case _:
                raise ValueError(f"line {number}: {line}")
    return "\n".join([*out, "}", ""])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    Path(sys.argv[2]).write_text(translate(Path(sys.argv[1]).read_text()))
