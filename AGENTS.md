# Guide for coding agents

Read this before changing recomp-template with an AI agent. What it is: [README.md](README.md).

- **Nothing of a console or a game.** What serves one console only goes to that console's own repository; the example's game is ours.
- **It always works as it is**: the CI sets the example up, plays it and updates it on Linux and Windows. A new part comes with its try there.
- **A new repository is this tree** (`tools/new_repo.py`): names are written `example-recomp`, `Example Game` and `Example Console`, and what a
  real recomp has to replace is marked `EXAMPLE`.
- **What the menu or the update need** goes to recomp-menu or recomp-update, not here. The submodule is moved by hand, after trying it.
- `runtime/machine.h` changes as little as possible: each change makes every player build the game again.
- Everything in English: code, comments, docs, commits (Conventional Commits) and pull requests.
