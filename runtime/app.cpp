#include "app.h"

#include <SDL3/SDL.h>

#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <fstream>

#include "menu/ini.h"

namespace fs = std::filesystem;

namespace app {
namespace {
fs::path g_data;
FILE *g_log = nullptr;
}  // namespace

Values g_values;

fs::path Path(const std::string &s) { return fs::path(std::u8string(s.begin(), s.end())); }
std::string Utf8(const fs::path &p) {
    const std::u8string s = p.u8string();
    return std::string(s.begin(), s.end());
}

fs::path Program() {
#ifdef _WIN32
    return Root() / (std::string(kId) + ".exe");
#else
    return Root() / kId;
#endif
}

fs::path Root() {
    static const fs::path root = [] {
        const char *base = SDL_GetBasePath();
        const std::string s = base ? base : "./";
        return Path(s.substr(0, s.find_last_not_of("/\\") + 1));
    }();
    return root;
}

std::string Version() {
    static const std::string version = [] {
        std::string s;
        std::ifstream(Root() / "setup/VERSION") >> s;
        return s;
    }();
    return version;
}

fs::path Source(const std::string &name) {
    return (Version().empty() ? Path(RECOMP_SOURCE_DIR) : Root() / "setup/src") / Path(name);
}

void SetData(const std::string &folder) {
    const char *launcher = SDL_getenv("RECOMPLAUNCHER_DATA");
    if (!folder.empty()) {
        g_data = fs::absolute(Path(folder));
    } else if (launcher && *launcher) {
        g_data = Path(launcher);
    } else {
#ifdef _WIN32  // (tools/prepare.py has the same rule)
        const char *local = SDL_getenv("LOCALAPPDATA");
        g_data = Path(local ? local : ".") / kId;
#else
        const char *share = SDL_getenv("XDG_DATA_HOME"), *home = SDL_getenv("HOME");
        g_data = (share && *share ? Path(share) : Path(home ? home : ".") / ".local/share") / kId;
#endif
    }
    fs::create_directories(g_data / "logs");
    fs::create_directories(g_data / "user");
    fs::create_directories(g_data / "mods");
}
const fs::path &Data() { return g_data; }

bool Ready() {
    std::ifstream file(g_data / "ready");
    std::string made_by;
    file >> made_by;
    return file.is_open() && made_by == Version();
}

std::string Settings() { return Utf8(g_data / "user/settings.ini"); }

void LoadSettings() {
    const rmenu::Ini ini(Settings());
    g_values.language = ini.Get("language", "");
    g_values.fullscreen = ini.Get("fullscreen", "0") == "1";
    g_values.smooth = ini.Get("smooth", "0") == "1";
    g_values.check_updates = ini.Get("check_updates", "1") == "1";
}

void OpenLog() {
    const fs::path file = g_data / "logs" / (std::string(kId) + ".log");
    std::error_code ec;
    fs::rename(file, fs::path(file) += ".prev", ec);
#ifdef _WIN32
    g_log = _wfopen(file.c_str(), L"w");
#else
    g_log = std::fopen(file.c_str(), "w");
#endif
    SDL_SetLogOutputFunction([](void *, int, SDL_LogPriority, const char *text) { Log("%s", text); }, nullptr);
}

void Log(const char *format, ...) {
    char line[2048];
    va_list args;
    va_start(args, format);
    std::vsnprintf(line, sizeof line, format, args);
    va_end(args);
    for (FILE *f : {stderr, g_log})
        if (f) std::fprintf(f, "%7.2f %s\n", static_cast<double>(SDL_GetTicks()) / 1000, line), std::fflush(f);
}

void Fatal(const std::string &why) {
    Log("fatal: %s", why.c_str());
    SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, kTitle, (why + "\nLog: " + Utf8(g_data / "logs")).c_str(), nullptr);
    std::exit(1);
}

int Run(const std::vector<std::string> &command, bool wait) {
    std::vector<const char *> args;
    for (const std::string &s : command) args.push_back(s.c_str());
    args.push_back(nullptr);
    const SDL_PropertiesID props = SDL_CreateProperties();
    SDL_SetPointerProperty(props, SDL_PROP_PROCESS_CREATE_ARGS_POINTER, args.data());
    const Sint64 io = wait ? SDL_PROCESS_STDIO_INHERITED : SDL_PROCESS_STDIO_NULL;
    SDL_SetNumberProperty(props, SDL_PROP_PROCESS_CREATE_STDOUT_NUMBER, io);
    SDL_SetNumberProperty(props, SDL_PROP_PROCESS_CREATE_STDERR_NUMBER, io);
    SDL_Process *process = SDL_CreateProcessWithProperties(props);
    SDL_DestroyProperties(props);
    if (!process) {
        Log("%s: %s", command[0].c_str(), SDL_GetError());
        return 1;
    }
    int code = 0;
    if (wait) SDL_WaitProcess(process, true, &code);
    SDL_DestroyProcess(process);
    return code;
}

}  // namespace app
