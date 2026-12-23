"""DMA-2B alone, from the goal only: observe -> one decision -> act, until DMA-2B itself says the goal is done."""
import argparse, base64, io, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dma_local import LocalDMA  # also puts mobile_use on the path
from tasks import T
from phone import Phone as Device
from mobile_use.agents.dma.executor import history_line, probability, screen_changed, to_device_action
from mobile_use.agents.dma.recovery import centre, detect_popup

ap = argparse.ArgumentParser(); ap.add_argument("tasks", nargs="*"); ap.add_argument("--url", default="http://127.0.0.1:9961")
ap.add_argument("--instr", action="store_true"); ap.add_argument("--serial", default="emulator-5580"); ap.add_argument("--apps", default="apps.json"); ap.add_argument("--max-steps", type=int, default=14)
ap.add_argument("--out", default="runs/solo"); a = ap.parse_args()
apps = json.load(open(a.apps)); dev = Device(serial=a.serial, packages={x["name"]: x["package"] for x in apps})
dma = LocalDMA(a.url, [x["name"] for x in apps]); os.makedirs(a.out, exist_ok=True)
for name in a.tasks or T:
    t = T[name]; dev.d.shell("am force-stop " + t["app"])
    for c in t["setup"]: dev.d.shell(c)
    dev.d.keyevent("HOME"); time.sleep(1.5); hist, end, t0, rows = [], "budget", time.time(), []
    assert not t["check"](dev.d), "setup leaves the task done"
    for k in range(a.max_steps):
        im, els = dev.screenshot(), dev.elements()
        pop = detect_popup(els)
        if pop: dev.act("click", **centre(pop["press"])); continue
        b = io.BytesIO(); im.save(b, "PNG")
        dec = dma({"goal": t["goal"], "history": hist, "image_b64": base64.b64encode(b.getvalue()).decode(), "elements": els, "instruction": t["goal"] if a.instr else None})
        kind, p, desc = to_device_action(dec)
        rows.append((dec["action"], desc, round(probability(dec), 2), "done=%.2f" % dec["probabilities"]["status"], dec["input_tokens"], round(dec["latency_ms"]["model"] / 1000, 1)))
        print("  ", name, k, *rows[-1], "device:" + ("DONE" if t["check"](dev.d) else "-"), flush=True); im.resize((360, 800)).save("%s/%s_%02d.png" % (a.out, name, k))
        if dec["action"] in ("status", "answer"): end = "model says done"; break
        dev.act(kind, **p); hist.append(history_line(dec, screen_changed(els, dev.elements())))
        if len(hist) >= 3 and len(set(hist[-3:])) == 1: end = "stuck"; break
    print("==", name, "DEVICE CHECK:", "PASS" if t["check"](dev.d) else "FAIL", "|", end, "| %.0fs" % (time.time() - t0), flush=True)
    for c in t.get("teardown", []): dev.d.shell(c)
