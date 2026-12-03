#!/bin/sh
# ffmpeg with libvorbis and FLAC, in Docker (Homebrew's build has no libvorbis).
# The current directory is mounted, so give it paths relative to here:
#
#     tools/ffmpeg.sh -i in.wav -c:a libvorbis -q:a 4 out.ogg
#
# The image is pinned by digest; it is ffmpeg 9.1 for amd64 and arm64.
set -eu
image=mwader/static-ffmpeg:9.1@sha256:dd09509d8c2152bfa601c8c20e3dd166bde906d37951b9f7e8bbd922267f5ac9
exec docker run --rm --network none --user "$(id -u):$(id -g)" \
    -v "$PWD:/work" -w /work "$image" -nostdin -hide_banner "$@"
