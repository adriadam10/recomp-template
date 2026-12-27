// The program's own update, only when the player accepts it. A package of ours, opened by itself and not by RecompLauncher (which
// updates its games), asks GitHub for the latest release, and the launcher and the pause menu offer it. The work is done by the
// recomp-update program of the package (github.com/adriadam10/recomp-update); nothing else uses the internet.
#pragma once

#include "menu/update_rows.h"

namespace update {

void Start();  // looks for a newer version, if the settings let it
void Tick();   // each frame. RECOMP_UPDATE=1 takes the update by itself: tools/update_try.py
bool Packaged();
std::vector<rmenu::Row> Rows(rmenu::Menu &menu);

}  // namespace update
