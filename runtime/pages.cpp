#include "pages.h"

#include <SDL3/SDL.h>

#include "app.h"
#include "host/launcher.h"
#include "menu/manifest.h"
#include "menu/settings_page.h"
#include "update.h"

using namespace rmenu;

namespace pages {
namespace {

// The game's words: the labels of recomplauncher.json and the steps of tools/prepare.py that recomp-menu does not have.
const Phrase kWords[] = {
    {"Your copy of Example Game (.example)", "Tu copia de Example Game (.example)", "Votre copie d'Example Game (.example)",
     "Deine Kopie von Example Game (.example)", "La tua copia di Example Game (.example)"},
    {"Smooth picture", "Imagen suavizada", "Image lissée", "Geglättetes Bild", "Immagine sfumata"},
    {"Copying the game's files", "Copiar los archivos del juego", "Copie des fichiers du jeu", "Spieldateien kopieren", "Copia dei file del gioco"},
    {"Translating the game's code", "Traducir el código del juego", "Traduction du code du jeu", "Spielcode übersetzen", "Traduzione del codice del gioco"},
    {"Compiling the game's code", "Compilar el código del juego", "Compilation du code du jeu", "Spielcode kompilieren", "Compilazione del codice del gioco"},
    {"A folder for each mod, with its files inside.", "Una carpeta por mod, con sus archivos dentro.", "Un dossier par mod, avec ses fichiers à l'intérieur.",
     "Ein Ordner pro Mod mit seinen Dateien darin.", "Una cartella per ogni mod, con i suoi file dentro."},
};

}  // namespace

rmenu::Look Look() {
    AddPhrases(kWords);
    SetLang(Language());
    rmenu::Look look;
    look.title = app::kTitle, look.subtitle = T("Recompiled for PC");
    look.version = std::string(app::kId) + " " + (app::Version().empty() ? "(dev)" : app::Version());
    look.colours = {0xFF0E1420, 0xFF1A2436, 0xFF22304A, 0xFF35476A, 0xFFF1F5FB, 0xFFA7B4C8, 0xFF4FC3A1, 0xFF0B1A16};
    return look;
}

Lang Language() {
    std::string code = app::g_values.language;
    if (code.empty()) {
        int count = 0;
        SDL_Locale **locales = SDL_GetPreferredLocales(&count);
        if (locales && count) code = locales[0]->language;
        SDL_free(locales);
    }
    return LangFromCode(code);
}

ModList &Mods() {
    static ModList mods(app::Utf8(app::Data() / "mods"), app::Utf8(app::Data() / "mods.txt"));
    return mods;
}

std::vector<Row> MoreSettings(Menu &) {
    std::vector<Row> rows{ModsLink(Mods())};
    if (update::Packaged())
        rows.push_back(UpdateSwitch(app::g_values.check_updates, [](int on) {
            Ini(app::Settings()).Set("check_updates", on ? "1" : "0");
            app::LoadSettings();
        }));
    return rows;
}

Page Own(const std::string &id, Menu &menu) {
    if (!IsModsPage(id)) return {};
    return ModsPage(id, Mods(), menu, {T("A folder for each mod, with its files inside."), {}, [&menu] {
                                           if (!OpenFolder(Mods().Folder())) menu.Say(Mods().Folder());
                                       }});
}

Page Settings(Ini &ini, Menu &menu, std::function<void()> changed) {
    static const Manifest manifest = [] {
        Manifest read;
        std::string error;
        if (!LoadManifest(app::Utf8(app::Source("packaging/recomplauncher.json")), &read, &error)) app::Log("menu: %s", error.c_str());
        return read;
    }();
    Page page = SettingsPage(manifest, ini, std::move(changed));
    for (Row &row : MoreSettings(menu)) page.rows.push_back(std::move(row));
    return page;
}

}  // namespace pages
