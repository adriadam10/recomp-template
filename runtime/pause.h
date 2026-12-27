// The menu over the paused game: Escape, or the controller's Guide button.
#pragma once

#include <SDL3/SDL.h>

namespace pause_menu {

enum class Wish { None, Launcher, Quit };

void Init(SDL_Window *window, SDL_Renderer *renderer);
bool Open();
bool Event(const SDL_Event &event);  // true: it is not for the game
Wish Draw();                         // over the picture; what the player asked for
void Close();                        // before the renderer goes

}  // namespace pause_menu
