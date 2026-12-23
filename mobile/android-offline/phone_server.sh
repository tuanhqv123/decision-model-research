#!/bin/bash
# Start DMA-2B inside the phone. usage: phone_server.sh SERIAL [threads]
S=${1:-emulator-5580}; T=${2:-4}
adb -s $S shell 'kill $(pidof llama-server) 2>/dev/null; sleep 1'
adb -s $S shell "cd /data/local/tmp/dma/bin; LD_LIBRARY_PATH=. setsid nohup ./llama-server -m ../dma-q4_0.gguf --mmproj ../mmproj-dma-q8_0.gguf -t $T -tb $T -c 8192 -b 8192 -ub 6144 -np 1 --host 127.0.0.1 --port 8080 > ../dma.log 2>&1 < /dev/null & sleep 1"
adb -s $S forward tcp:9971 tcp:8080 >/dev/null
for i in $(seq 60); do curl -sf -m 2 127.0.0.1:9971/health && echo && exit 0; sleep 1; done; echo "server did not start"; exit 1
