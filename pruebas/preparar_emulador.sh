#!/bin/sh
set -eu
tool_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
core_dir="$tool_dir/smsplus"
revision=ebb3fe198834b655162aed6a58cba270ff3de508
if [ ! -d "$core_dir/.git" ]; then
    git clone https://github.com/libretro/smsplus-gx.git "$core_dir"
    git -C "$core_dir" checkout --detach "$revision"
fi
if [ "$(git -C "$core_dir" rev-parse HEAD)" != "$revision" ]; then
    echo 'La carpeta smsplus existente no corresponde a la revisión fijada.' >&2
    exit 1
fi
python3 "$tool_dir/instrumentar_core.py" "$core_dir"
make -C "$core_dir" -f Makefile.libretro -j2
