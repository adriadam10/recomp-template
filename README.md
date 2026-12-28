# recomp-template

An empty native port of a console game (a static recompilation), with everything that is not the console or the game already done
and tried on Linux and Windows:

- **A launcher and a pause menu** ([recomp-menu](https://github.com/adriadam10/recomp-menu)), with the first set-up from the player's own copy.
- **The set-up on the player's PC**: the copy is translated to C and compiled there, with the Python and the compiler that the package brings,
  so nothing of the game is ever in the repository or its releases.
- **A trained profile** (`tools/pgo.py`): the game is compiled on the player's PC, Linux or Windows, for the code that really runs.
- **Its own update**, if the player accepts it ([recomp-update](https://github.com/adriadam10/recomp-update)), with a copy of the saves before.
- **The player's mods**: a page to turn each one on or off and put them in order, and the list that the game reads at each start.
- **Packages** for Linux (`.AppImage`, `.tar.xz`) and Windows (`.zip`), ready for [RecompLauncher](https://recomplauncher.com).
- **Tests with no game**: a run that takes orders while it is open, pictures that are compared, and an update from one package to the next.
- **CI and releases** on GitHub Actions that do all of that on both systems.

In the place of a game there is an example of ours: a text file (`tests/example.example`) that is translated, compiled and played like
one. A real recomp replaces the parts marked `EXAMPLE` with its console's recompiler and runtime.

## A new recomp

```console
$ python3 tools/new_repo.py my-recomp --game "My Game" --console "Nintendo 3DS" --apply
```

It makes `~/my-recomp`, a git repository with its own name everywhere, that builds and passes its CI from the first commit.

## Building

With SDL 3, CMake, Ninja and a C++20 compiler:

```console
$ git submodule update --init
$ cmake -S . -B build -G Ninja && ninja -C build
$ build/example-recomp --prepare --game=tests/example.example --data data
$ python3 tools/pictures.py build/example-recomp data
$ build/example-recomp --data data
```

The packages: `docker run --rm -v "$PWD:/src" -w /src ubuntu:22.04 packaging/build.sh 1.0.0 linux` (or `windows`).

## Layout

| Folder | What is in it |
|---|---|
| [runtime/](runtime/) | The program: launcher, game window, pause menu, update, and `machine.h`, what the translated code sees |
| [tools/](tools/) | Setting up, testing and packaging |
| [packaging/](packaging/) | How the packages are built, the icon and `recomplauncher.json` |
| [tests/](tests/) | The example's copy, its scenes and their pictures |
| [new/](new/) | What a new repository has in the place of ours: README, guide for agents, `.gitignore` |

## Licence

[MIT](LICENSE). A recomp made from it chooses its own, the one its console's base asks for.
