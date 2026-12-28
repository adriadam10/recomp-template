# tools

| Tool | What it does |
|---|---|
| [prepare.py](prepare.py) | Sets the game up on the player's PC from their copy: translate, compile |
| [translate.py](translate.py) | The game's code to C (EXAMPLE: the console's recompiler goes here) |
| [pgo.py](pgo.py) | Trains the game's profile on the scenes and leaves it in `game.profdata.xz`, which every set-up compiles with |
| [live.sh](live.sh) | The game open, hidden and taking orders: press, wait, take a picture |
| [pictures.py](pictures.py) | Plays the scenes of `tests/pictures` and compares what they show |
| [package.py](package.py) | The release's files, run by `packaging/build.sh` |
| [update_try.py](update_try.py) | The program's own update from end to end, from one package to another |
| [git/pre-commit](git/pre-commit) | Refuses anything of the game in a commit |
