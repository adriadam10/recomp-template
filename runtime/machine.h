/* What the game's translated code sees of the runtime, and the only header it includes: it is compiled on the player's PC, so
 * what is here changes as little as possible (each change makes every player build the game again).
 * EXAMPLE: a real recomp has its console's processor and memory here. */
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SCREEN_W 256
#define SCREEN_H 192
enum { KEY_UP = 1, KEY_DOWN = 2, KEY_LEFT = 4, KEY_RIGHT = 8, KEY_A = 16 };

typedef struct Machine {
    uint32_t frame;                        /* since the start */
    uint32_t held;                         /* KEY_ */
    int32_t x, y;                          /* the player's place: what the game saves */
    uint32_t screen[SCREEN_W * SCREEN_H];  /* 0x00RRGGBB */
} Machine;

#ifdef _WIN32
#define GAME_API __declspec(dllexport)
#else
#define GAME_API __attribute__((visibility("default")))
#endif
#define GAME_FRAME "game_frame"
typedef void (*GameFrame)(Machine *m); /* one frame of the game */

#ifdef __cplusplus
}
#endif
