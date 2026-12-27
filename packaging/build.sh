#!/usr/bin/env bash
# Build the program and its release files inside an ubuntu:22.04 container: for Linux with glibc 2.35, so they run on any
# since 2022, and for Windows with llvm-mingw, as a cross build. The workflows run it, and so does a developer:
#   docker run --rm -v "$PWD:/src" -w /src ubuntu:22.04 packaging/build.sh VERSION [linux|windows] [deps]
# With "deps" it stops once SDL is built, for the CI to keep it. Output: build-release/dist. SDL goes inside the program.
# build-release/SYSTEM/deps keeps it; ccache, the program's objects.
set -euo pipefail
cd "$(dirname "$0")/.."
version=${1:?usage: packaging/build.sh VERSION [linux|windows] [deps]} system=${2:-linux}
version=${version#v}  # (a tag)
sdl=3.4.22 mingw=20261020
mingw_sha=55064b60b991a1e1e8090b8c2f84e82b22cfe5903d12c159d65064cf5e8ae335
app=example-recomp
release=$PWD/build-release out=$PWD/build-release/$system
deps=$out/deps downloads=$release/downloads
mkdir -p "$out" "$downloads"
packages() {  # NAME...: installs them, on Ubuntu
    export DEBIAN_FRONTEND=noninteractive
    [ -n "${updated:-}" ] || apt-get update -qq
    updated=1
    apt-get install -qq -y --no-install-recommends "$@" > /dev/null
}
if [ -e /etc/debian_version ]; then
    packages ca-certificates curl git python3 xz-utils zip file binutils ninja-build cmake ccache g++-12
fi
export CC=gcc-12 CXX=g++-12
export CCACHE_DIR=${CCACHE_DIR:-$release/ccache} CCACHE_MAXSIZE=500M CCACHE_BASEDIR=$PWD
options=(-G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache)
if [ "$system" = windows ]; then
    export LLVM_MINGW=$out/llvm-mingw
    if [ ! -d "$LLVM_MINGW" ]; then
        name=llvm-mingw-$mingw-ucrt-ubuntu-22.04-x86_64
        [ -e "$downloads/$name.tar.xz" ] || curl -fsSL -o "$downloads/$name.tar.xz" \
            "https://github.com/mstorsjo/llvm-mingw/releases/download/$mingw/$name.tar.xz"
        echo "$mingw_sha  $downloads/$name.tar.xz" | sha256sum -c --quiet
        tar xJf "$downloads/$name.tar.xz" -C "$out"
        mv "$out/$name" "$LLVM_MINGW"
    fi
    options+=(-DCMAKE_TOOLCHAIN_FILE="$PWD/packaging/windows.cmake")
fi

stamp=$deps/.sdl-$sdl-$mingw
if [ ! -e "$stamp" ]; then
    if [ "$system" = linux ] && [ -e /etc/debian_version ]; then  # (SDL loads these libraries as it runs)
        packages libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxi-dev libxfixes-dev libxss-dev libxtst-dev \
            libxkbcommon-dev libwayland-dev libdecor-0-dev libegl-dev libgl-dev libgbm-dev libdrm-dev libasound2-dev \
            libpulse-dev libpipewire-0.3-dev libdbus-1-dev libudev-dev pkg-config
    fi
    rm -rf "$deps"; mkdir -p "$deps/src"
    curl -fsSL "https://github.com/libsdl-org/SDL/releases/download/release-$sdl/SDL3-$sdl.tar.gz" | tar xz -C "$deps/src"
    cmake -S "$deps/src/SDL3-$sdl" -B "$deps/src/build" "${options[@]}" -DCMAKE_INSTALL_PREFIX="$deps" -DCMAKE_INSTALL_LIBDIR=lib \
        -DSDL_SHARED=OFF -DSDL_STATIC=ON -DSDL_TEST_LIBRARY=OFF
    ninja -C "$deps/src/build" install
    rm -rf "$deps/src"
    touch "$stamp"
fi
[ "${3:-}" != deps ] || { chown -R --reference=. "$release"; exit 0; }

options+=(-DCMAKE_PREFIX_PATH="$deps")
if [ "$system" = windows ]; then
    cmake -S . -B "$out/program" "${options[@]}"
    ninja -C "$out/program" $app
    program=$out/program/$app.exe
    needed=$("$LLVM_MINGW/bin/llvm-readobj" --coff-imports "$program" | sed -n 's/^ *Name: //p' | sort -u)
    echo "$needed"
    if grep -iE '^(SDL|libc\+\+|libunwind|libwinpthread)' <<< "$needed"; then echo "should be inside the program" >&2; exit 1; fi
else
    cmake -S . -B "$out/program" "${options[@]}" -DCMAKE_EXE_LINKER_FLAGS="-static-libstdc++ -static-libgcc"
    ninja -C "$out/program" $app
    program=$out/program/$app
    ldd "$program"
    if ldd "$program" | grep -E 'not found|SDL|stdc'; then echo "should be inside the program" >&2; exit 1; fi
fi
ccache -s | head -5
rm -rf "$release/dist/$app-$version-$system"-*
python3 tools/package.py "$program" "$version" "$release/dist" --system "$system" --downloads "$downloads"
chown -R --reference=. "$release"  # root made it, in the container
