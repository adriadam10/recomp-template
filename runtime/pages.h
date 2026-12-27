// What the launcher (launcher.cpp) and the pause menu (pause.cpp) share: how they look and the game's words. The screens
// themselves are recomp-menu's.
#pragma once

#include "menu/ini.h"
#include "menu/menu.h"
#include "menu/mods.h"
#include "menu/words.h"

namespace pages {

rmenu::Look Look();
rmenu::Lang Language();  // the setting's, else the system's
rmenu::ModList &Mods();  // the player's: which are on, and in what order
std::vector<rmenu::Row> MoreSettings(rmenu::Menu &menu);
rmenu::Page Own(const std::string &id, rmenu::Menu &menu);  // the pages that are not the settings: the mods'
rmenu::Page Settings(rmenu::Ini &ini, rmenu::Menu &menu, std::function<void()> changed);

}  // namespace pages
