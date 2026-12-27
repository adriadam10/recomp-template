// Usage: example-recomp [--data DIR] [--play]          the launcher; --play: straight to the game, set up first if it is not
//        example-recomp --prepare [--game=COPY] ...    sets the game up (tools/prepare.py, with the package's Python)
#include <SDL3/SDL.h>
#include <SDL3/SDL_main.h>

#include <string>
#include <vector>

#include "app.h"
#include "game.h"
#include "launcher.h"
#include "update.h"

namespace {

int Prepare(int count, char **args) {
    std::vector<std::string> command{"python3"};
    if (!app::Version().empty()) {
#ifdef _WIN32
        command = {app::Utf8(app::Root() / "setup/python/python.exe"), "-Es", "-Xutf8"};
#else
        command = {app::Utf8(app::Root() / "setup/python/bin/python3"), "-Es", "-Xutf8"};
#endif
    }
    command.push_back(app::Utf8(app::Source("tools/prepare.py")));
    command.insert(command.end(), args, args + count);
    return app::Run(command, true);
}

}  // namespace

int main(int argc, char **argv) {
    std::string data;
    bool straight = SDL_getenv("RECOMPLAUNCHER") || SDL_getenv("RECOMP_UPDATE");
    for (int i = 1; i < argc; i++) {
        const std::string arg = argv[i];
        if (arg == "--prepare") return Prepare(argc - i - 1, argv + i + 1);
        if (arg == "--data" && i + 1 < argc) data = argv[++i];
        else if (arg == "--play") straight = true;
    }
    app::SetData(data);
    app::OpenLog();
    app::LoadSettings();
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMEPAD)) app::Fatal(SDL_GetError());
    update::Start();
    do {
        if (!straight || !app::Ready()) launcher::Run(straight);
        straight = false;
    } while (game::Run());
    SDL_Quit();
    return 0;
}
