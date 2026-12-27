// The running game takes orders, for tests and for finding a way through it: the lines of the file RECOMP_LIVE names, read as they
// are added (tools/live.sh writes them). One at a time, each for a number of frames:
//     A 6, UP 30, A+LEFT 10    buttons held              WAIT 60        nothing held
//     KEY Escape               a key of the keyboard     QUIT           the program ends
//     SHOT file.png            the window's picture      FRAME file.png the game's own, before it is scaled
#pragma once

#include <SDL3/SDL.h>

#include <cstdint>
#include <string>

namespace live {

struct Orders {
    uint32_t held = 0;
    std::string shot, frame;
    bool quit = false;
};
bool On();
Orders Next(SDL_Window *window);  // each frame

}  // namespace live
