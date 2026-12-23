#!/bin/bash
# Copy the engine and DMA-2B to a phone (USB debugging on). usage: setup_phone.sh SERIAL
set -e
S=${1:?serial, see: adb devices}; cd "$(dirname "$0")"; B=b13665; D=/data/local/tmp/dma
[ -f models/llama.tgz ] || curl -L --fail -o models/llama.tgz https://github.com/ggml-org/llama.cpp/releases/download/$B/llama-$B-bin-android-arm64.tar.gz
echo "0056cc65b99eb80d19df451495b93b3c006b228c36e5ce480e22f7c3f0b28098  models/llama.tgz" | shasum -a 256 -c
mkdir -p models/bin; tar -xzf models/llama.tgz -C models/bin
adb -s $S shell mkdir -p $D/bin
adb -s $S push models/bin/llama-$B/. $D/bin/
adb -s $S push models/dma-q4_0.gguf models/mmproj-dma-q8_0.gguf $D/
adb -s $S shell "chmod 755 $D/bin/llama-server; cd $D/bin; LD_LIBRARY_PATH=. ./llama-server --version"
