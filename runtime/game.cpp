#include "game.h"

#include <SDL3/SDL.h>

#include <fstream>
#include <vector>

#include "app.h"
#include "host/icon.h"
#include "live.h"
#include "machine.h"
#include "pages.h"
#include "pause.h"
#include "update.h"

namespace fs = std::filesystem;

namespace game {
namespace {

#ifdef _WIN32
constexpr const char *kModule = "game.dll";
#else
constexpr const char *kModule = "game.so";
#endif
constexpr Uint64 kFrame = SDL_NS_PER_SECOND / 60;

Machine g_machine;
std::vector<SDL_Gamepad *> g_pads;

fs::path Save() { return app::Data() / "user/save.bin"; }

uint32_t Held() {
    static const struct {
        SDL_Scancode key;
        SDL_GamepadButton button;
        uint32_t is;
    } kButtons[] = {{SDL_SCANCODE_UP, SDL_GAMEPAD_BUTTON_DPAD_UP, KEY_UP},
                    {SDL_SCANCODE_DOWN, SDL_GAMEPAD_BUTTON_DPAD_DOWN, KEY_DOWN},
                    {SDL_SCANCODE_LEFT, SDL_GAMEPAD_BUTTON_DPAD_LEFT, KEY_LEFT},
                    {SDL_SCANCODE_RIGHT, SDL_GAMEPAD_BUTTON_DPAD_RIGHT, KEY_RIGHT},
                    {SDL_SCANCODE_X, SDL_GAMEPAD_BUTTON_EAST, KEY_A}};
    const bool *keys = SDL_GetKeyboardState(nullptr);
    uint32_t held = 0;
    for (const auto &b : kButtons) {
        if (keys[b.key]) held |= b.is;
        for (SDL_Gamepad *pad : g_pads)
            if (SDL_GetGamepadButton(pad, b.button)) held |= b.is;
    }
    return held;
}

void Write(SDL_Surface *picture, const std::string &name) {
    const std::string part = name + ".part";  // (who waits for the file sees it whole)
    if (!picture || !SDL_SavePNG(picture, part.c_str()) || !SDL_RenamePath(part.c_str(), name.c_str())) app::Log("%s: %s", name.c_str(), SDL_GetError());
    SDL_DestroySurface(picture);
}

}  // namespace

bool Run() {
    SDL_SharedObject *module = SDL_LoadObject(app::Utf8(app::Data() / kModule).c_str());
    const auto frame = module ? reinterpret_cast<GameFrame>(SDL_LoadFunction(module, GAME_FRAME)) : nullptr;
    if (!frame) app::Fatal(std::string("The game's code cannot be loaded: ") + SDL_GetError());
    SDL_Window *window = SDL_CreateWindow(app::kTitle, SCREEN_W * 4, SCREEN_H * 4,
                                          SDL_WINDOW_RESIZABLE | SDL_WINDOW_HIGH_PIXEL_DENSITY | (app::g_values.fullscreen ? SDL_WINDOW_FULLSCREEN : 0));
    SDL_Renderer *renderer = window ? SDL_CreateRenderer(window, nullptr) : nullptr;
    SDL_Texture *texture =
        renderer ? SDL_CreateTexture(renderer, SDL_PIXELFORMAT_XRGB8888, SDL_TEXTUREACCESS_STREAMING, SCREEN_W, SCREEN_H) : nullptr;
    if (!texture) app::Fatal(std::string("The window cannot be opened: ") + SDL_GetError());
    rmenu::SetWindowIcon(window, rmenu::AppIcon());
    pause_menu::Init(window, renderer);
    g_machine = {.frame = 0, .held = 0, .x = SCREEN_W / 2, .y = SCREEN_H / 2, .screen = {}};
    std::ifstream(Save(), std::ios::binary).read(reinterpret_cast<char *>(&g_machine.x), 2 * sizeof g_machine.x);
    // EXAMPLE: here their files take the place of the game's, the first winning, in the format that the console's players use
    for (const std::string &mod : pages::Mods().Paths()) app::Log("mods: on: %s", mod.c_str());
    app::Log("game: running");

    pause_menu::Wish wish = pause_menu::Wish::None;
    for (Uint64 next = SDL_GetTicksNS(); wish == pause_menu::Wish::None; next += kFrame) {
        const live::Orders orders = live::Next(window);
        for (SDL_Event event; SDL_PollEvent(&event);) {
            if (event.type == SDL_EVENT_GAMEPAD_ADDED) g_pads.push_back(SDL_OpenGamepad(event.gdevice.which));
            if (event.type == SDL_EVENT_GAMEPAD_REMOVED)
                std::erase_if(g_pads, [&](SDL_Gamepad *pad) {
                    const bool gone = SDL_GetGamepadID(pad) == event.gdevice.which;
                    if (gone) SDL_CloseGamepad(pad);
                    return gone;
                });
            if (!pause_menu::Event(event) && event.type == SDL_EVENT_QUIT) wish = pause_menu::Wish::Quit;
        }
        if (!pause_menu::Open()) {
            g_machine.held = live::On() ? orders.held : Held();  // (a test's run does not depend on who is at the keyboard)
            frame(&g_machine);
            g_machine.frame++;
            SDL_UpdateTexture(texture, nullptr, g_machine.screen, SCREEN_W * 4);
        }
        if (!orders.frame.empty())
            Write(SDL_ConvertSurface(SDL_CreateSurfaceFrom(SCREEN_W, SCREEN_H, SDL_PIXELFORMAT_XRGB8888, g_machine.screen, SCREEN_W * 4), SDL_PIXELFORMAT_RGBA32),
                  orders.frame);
        int width = 0, height = 0;
        SDL_GetRenderOutputSize(renderer, &width, &height);
        const float scale = SDL_min(static_cast<float>(width) / SCREEN_W, static_cast<float>(height) / SCREEN_H);
        const SDL_FRect place{(width - SCREEN_W * scale) / 2, (height - SCREEN_H * scale) / 2, SCREEN_W * scale, SCREEN_H * scale};
        SDL_SetTextureScaleMode(texture, app::g_values.smooth ? SDL_SCALEMODE_LINEAR : SDL_SCALEMODE_NEAREST);
        SDL_SetRenderDrawColor(renderer, 0, 0, 0, 255);
        SDL_RenderClear(renderer);
        SDL_RenderTexture(renderer, texture, nullptr, &place);
        const pause_menu::Wish asked = pause_menu::Draw();
        if (wish == pause_menu::Wish::None) wish = asked;
        if (!orders.shot.empty()) Write(SDL_RenderReadPixels(renderer, nullptr), orders.shot);
        SDL_RenderPresent(renderer);
        if (orders.quit) wish = pause_menu::Wish::Quit;
        update::Tick();
        const Uint64 now = SDL_GetTicksNS();
        if (now < next + kFrame) SDL_DelayPrecise(next + kFrame - now);
        else if (now > next + 6 * kFrame) next = now;  // (it was stopped: it does not run after the time lost)
    }
    std::ofstream(Save(), std::ios::binary).write(reinterpret_cast<const char *>(&g_machine.x), 2 * sizeof g_machine.x);
    pause_menu::Close();
    for (SDL_Gamepad *pad : g_pads) SDL_CloseGamepad(pad);
    g_pads.clear();
    SDL_DestroyTexture(texture);
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_UnloadObject(module);
    return wish == pause_menu::Wish::Launcher;
}

}  // namespace game
