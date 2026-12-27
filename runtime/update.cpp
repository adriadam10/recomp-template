#include "update.h"

#include <SDL3/SDL.h>

#include <cstdlib>
#include <filesystem>

#include "app.h"
#include "host/updater.h"

namespace fs = std::filesystem;
using Step = rmenu::UpdateState::Step;

namespace update {
namespace {

// The running AppImage's file ("" if this is not one: the variables of another AppImage may have been inherited).
fs::path AppImage() {
    const char *file = SDL_getenv("APPIMAGE"), *dir = SDL_getenv("APPDIR");
    std::error_code ec;
    return file && dir && fs::equivalent(app::Path(dir), app::Root(), ec) ? app::Path(file) : fs::path();
}

const char *Package() {
#ifdef _WIN32
    return "-windows-x86_64.zip";
#else
    return AppImage().empty() ? "-linux-x86_64.tar.xz" : "-linux-x86_64.AppImage";
#endif
}

rmenu::Updater &Updater() {
    // (never destroyed: the program ends without waiting for a download)
    static rmenu::Updater &updater = *new rmenu::Updater({
#ifdef _WIN32
        .program = app::Utf8(app::Root() / "setup/recomp-update.exe"),
#else
        .program = app::Utf8(app::Root() / "setup/recomp-update"),
#endif
        .repo = app::kRepo,
        .package = Package(),
        .version = app::Version(),
        .at = app::Utf8(AppImage().empty() ? app::Root() : AppImage()),
        .name = app::kId,
        .keep = "",
        .has = "",
        .log = [](const std::string &line) { app::Log("update: %s", line.c_str()); }});
    return updater;
}

void Install() {
    if (Updater().Now().step != Step::Ready) return;
    // (both before the program moves)
    const std::string program = app::Utf8(AppImage().empty() ? app::Program() : AppImage());
    const fs::path copy = app::Data() / "backups" / ("before " + Updater().Now().version);
    std::error_code ec;
    fs::create_directories(copy, ec);
    fs::copy(app::Data() / "user", copy, fs::copy_options::recursive | fs::copy_options::overwrite_existing, ec);
    if (ec) return app::Log("update: the saves could not be copied, so it is not installed: %s", ec.message().c_str());
    if (!Updater().Install()) return;
    app::Log("update: starting %s", program.c_str());
    app::Run({program, "--data", app::Utf8(app::Data())}, false);
    std::exit(0);
}

}  // namespace

bool Packaged() { return !app::Version().empty() && !SDL_getenv("RECOMPLAUNCHER"); }

void Start() {
    if (Packaged() && app::g_values.check_updates) Updater().Look();
}

void Tick() {
    static const bool take = SDL_getenv("RECOMP_UPDATE") != nullptr;
    if (!take || !Packaged()) return;
    const Step step = Updater().Now().step;
    if (step == Step::Available) Updater().Download();
    if (step == Step::Ready) Install();
}

std::vector<rmenu::Row> Rows(rmenu::Menu &menu) {
    if (!Packaged()) return {};
    const auto page = [] { SDL_OpenURL(("https://github.com/" + std::string(app::kRepo) + "/releases/latest").c_str()); };
    return rmenu::UpdateRows(menu, Updater().Now(), {[] { Updater().Download(); }, Install, page, ""});
}

}  // namespace update
