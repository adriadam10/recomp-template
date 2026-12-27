#include "pause.h"

#include <memory>

#include "app.h"
#include "host/host.h"
#include "pages.h"
#include "update.h"

using namespace rmenu;

namespace pause_menu {
namespace {

SDL_Window *g_window;
SDL_Renderer *g_renderer;
bool g_open = false;
Wish g_wish = Wish::None;
std::unique_ptr<Host> g_host;  // made the first time it opens: its text takes a moment to rasterise
std::unique_ptr<Menu> g_menu;
std::unique_ptr<Ini> g_ini;

Row Leaving(const char *id, const char *label, Wish wish) {  // what a player loses is said before it is lost
    const std::string text = T(label);
    return Action(id, text, [text, wish] {
        g_menu->Ask({text, T("What the game has not saved is lost."), text, "", false, [wish] { g_wish = wish; }});
    });
}

void Changed() {
    app::LoadSettings();
    SetLang(pages::Language());
    SDL_SetWindowFullscreen(g_window, app::g_values.fullscreen);
}

void Toggle() {
    g_open = !g_open;
    if (!g_open) return;
    const Look look = pages::Look();
    if (!g_host) g_host = std::make_unique<Host>(g_window, g_renderer, MakeTheme(look.colours));
    g_host->Opened();
    g_ini = std::make_unique<Ini>(app::Settings());
    if (!g_menu) {
        g_menu = std::make_unique<Menu>(look, Menu::Mode::Paused);
        g_menu->on_back = Toggle;
        g_menu->pages = [](const std::string &id) {
            if (id == "settings") return pages::Settings(*g_ini, *g_menu, Changed);
            if (!id.empty()) return pages::Own(id, *g_menu);
            Page page;
            page.title = T("Paused");
            page.rows.push_back(Action("play", T("Resume"), Toggle));
            for (Row &row : update::Rows(*g_menu)) page.rows.push_back(std::move(row));
            page.rows.push_back(Link("settings", T("Settings")));
            if (!SDL_getenv("RECOMPLAUNCHER")) page.rows.push_back(Apart(Leaving("home", "Back to the start", Wish::Launcher)));
            page.rows.push_back(Leaving("quit", "Quit", Wish::Quit));
            return page;
        };
    }
    g_menu->Home();
}

}  // namespace

void Init(SDL_Window *window, SDL_Renderer *renderer) { g_window = window, g_renderer = renderer, g_open = false, g_wish = Wish::None; }

void Close() { g_menu.reset(), g_host.reset(); }

bool Open() { return g_open; }

bool Event(const SDL_Event &event) {
    const bool key = event.type == SDL_EVENT_KEY_DOWN && event.key.scancode == SDL_SCANCODE_ESCAPE && !event.key.repeat;
    const bool guide = event.type == SDL_EVENT_GAMEPAD_BUTTON_DOWN && event.gbutton.button == SDL_GAMEPAD_BUTTON_GUIDE;
    if (guide || (key && !g_open)) {
        Toggle();
        return true;
    }
    if (g_host && (g_open || event.type == SDL_EVENT_GAMEPAD_ADDED || event.type == SDL_EVENT_GAMEPAD_REMOVED)) g_host->Event(event);
    return g_open && event.type != SDL_EVENT_QUIT;
}

Wish Draw() {
    if (g_open) g_host->Frame([](kit::Ui &ui) { g_menu->Draw(ui); });
    return g_wish;
}

}  // namespace pause_menu
