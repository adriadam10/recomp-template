#include "launcher.h"

#include <SDL3/SDL.h>

#include <cstdlib>
#include <filesystem>

#include "app.h"
#include "host/launcher.h"
#include "pages.h"
#include "update.h"

namespace launcher {

void Run(bool straight) {
    rmenu::App a;
    a.id = app::kId;
    a.look = pages::Look();
    a.icon = rmenu::AppIcon();
    a.manifest = app::Utf8(app::Source("packaging/recomplauncher.json")), a.settings = app::Settings();
    a.game_folder = app::Utf8(app::Data() / "game"), a.log_folder = app::Utf8(app::Data() / "logs");
    a.fullscreen = app::g_values.fullscreen;
    a.ready = app::Ready;
    a.kept = [] { return std::filesystem::exists(app::Data() / "game/copy.example"); };
    a.prepare = [](const std::string &copy, bool again) {
        std::vector<std::string> command{app::Utf8(app::Program()), "--prepare", "--data", app::Utf8(app::Data())};
        if (!copy.empty()) command.push_back("--game=" + copy);
        if (again) command.push_back("--again");
        return command;
    };
    a.changed = app::LoadSettings;
    a.language = pages::Language;
    a.news = update::Rows;
    a.more_settings = pages::MoreSettings;
    a.page = pages::Own;
    a.tick = [] {
        update::Tick();
        return false;
    };
    a.play_when_ready = straight;
    const rmenu::Leave left = rmenu::Launch(a);
    if (left == rmenu::Leave::Failed) app::Fatal(std::string("The window cannot be opened: ") + SDL_GetError());
    if (left == rmenu::Leave::Quit) std::exit(0);
    app::LoadSettings();
}

}  // namespace launcher
