#include "live.h"

#include <fstream>
#include <map>
#include <sstream>

#include "app.h"
#include "machine.h"

namespace live {
namespace {

const std::map<std::string, uint32_t> kKeys = {{"UP", KEY_UP}, {"DOWN", KEY_DOWN}, {"LEFT", KEY_LEFT}, {"RIGHT", KEY_RIGHT}, {"A", KEY_A}};
std::streamoff g_at = 0;
std::string g_line;  // the one that is being written
uint32_t g_held = 0;
int g_left = 0;

bool Read(std::string *line) {  // the next whole line
    std::ifstream file(app::Path(SDL_getenv("RECOMP_LIVE")), std::ios::binary);
    file.seekg(g_at);
    if (!std::getline(file, g_line) || file.eof()) return false;  // (no end of line yet)
    g_at = file.tellg();
    *line = g_line;
    if (!line->empty() && line->back() == '\r') line->pop_back();
    return true;
}

void Key(SDL_Window *window, const std::string &name) {
    for (const bool down : {true, false}) {
        SDL_Event event{};
        event.type = down ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP;
        event.key.windowID = SDL_GetWindowID(window);
        event.key.key = SDL_GetKeyFromName(name.c_str());
        event.key.scancode = SDL_GetScancodeFromName(name.c_str());
        event.key.down = down;
        SDL_PushEvent(&event);
    }
}

}  // namespace

bool On() { return SDL_getenv("RECOMP_LIVE") != nullptr; }

Orders Next(SDL_Window *window) {
    Orders orders;
    std::string line;
    while (On() && !g_left && Read(&line)) {
        std::istringstream words(line);
        std::string what, value;
        words >> what;
        std::getline(words >> std::ws, value);
        if (what.empty() || what[0] == '#') continue;
        app::Log("live: %s", line.c_str());
        if (what != "SHOT" && what != "FRAME") g_held = 0;  // (a picture shows what is held)
        if (what == "KEY") {
            Key(window, value);
            g_left = 2;  // (seen by the program before the next order)
        } else if (what == "SHOT") {
            orders.shot = value, g_left = 1;
        } else if (what == "FRAME") {
            orders.frame = value, g_left = 1;
        } else if (what == "QUIT") {
            orders.quit = true, g_left = 1;
        } else {
            std::istringstream names(what);
            for (std::string name; std::getline(names, name, '+');) {
                if (kKeys.contains(name)) g_held |= kKeys.at(name);
                else if (name != "WAIT") app::Log("live: there is no %s", name.c_str());
            }
            g_left = std::max(1, SDL_atoi(value.c_str()));
        }
    }
    if (g_left) g_left--, orders.held = g_held;
    return orders;
}

}  // namespace live
