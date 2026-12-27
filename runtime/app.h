// Which recomp this is, where its files are, its settings and its log.
#pragma once

#include <filesystem>
#include <string>
#include <vector>

namespace app {

inline constexpr const char *kId = "example-recomp";  // the package's name, the program's, the data folder's
inline constexpr const char *kTitle = "Example Game";
inline constexpr const char *kRepo = "adriadam10/example-recomp";  // on GitHub: where an update comes from

std::filesystem::path Path(const std::string &s);  // (SDL and the settings speak UTF-8; Windows does not)
std::string Utf8(const std::filesystem::path &p);

std::filesystem::path Program();  // this program's file
std::filesystem::path Root();     // the package's folder; from a source tree, the program's
std::string Version();            // the package's, "1.2.0"; "" from a source tree
std::filesystem::path Source(const std::string &name);  // a file of the repository: in a package, a copy in setup/src

void SetData(const std::string &folder);  // "": the usual one
const std::filesystem::path &Data();      // where all of a player's things are
bool Ready();                             // this version has set the game up
std::string Settings();                   // the settings file's name

struct Values {  // the settings, as recomplauncher.json names them
    std::string language;
    bool fullscreen = false, smooth = false, check_updates = true;
};
extern Values g_values;
void LoadSettings();

void OpenLog();  // from here on, in Data()/logs too
void Log(const char *format, ...);
[[noreturn]] void Fatal(const std::string &why);  // the player is told

// Another program in this one's place: it runs with these arguments and this one gives its exit code (wait), or it is only started.
int Run(const std::vector<std::string> &command, bool wait);

}  // namespace app
