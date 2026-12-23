"""Run tasks with DMA-2B on the phone while the phone records its own screen. Saves raw mp4 parts + trace.json per task.
The recording is never edited here; make_video.py only speeds it up and puts the trace next to it."""
import argparse, base64, io, json, os, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dma_local import LocalDMA
from tasks import T
from phone import Phone
from mobile_use.agents.dma.executor import history_line, probability, screen_changed, to_device_action
from mobile_use.agents.dma.recovery import centre, detect_popup


class Recorder:
    """`screenrecord` stops after 180 s, so parts are chained; each part keeps its wall-clock start."""
    def __init__(self, serial, out):
        self.adb, self.out, self.parts, self.on = ["adb", "-s", serial], out, [], True
        self.t = threading.Thread(target=self.loop); self.t.start()
    def loop(self):
        while self.on:
            f = "/sdcard/dma_part%d.mp4" % len(self.parts); self.parts.append([f, time.time()])
            subprocess.run(self.adb + ["shell", "screenrecord --size 720x1600 --bit-rate 4000000 --time-limit 175 " + f], capture_output=True)
    def stop(self):
        self.on = False; time.sleep(1.5)
        subprocess.run(self.adb + ["shell", "pkill -INT screenrecord"]); self.t.join(); time.sleep(1); got = []
        for i, (f, t) in enumerate(self.parts):
            local = os.path.join(self.out, "part%d.mp4" % i)
            subprocess.run(self.adb + ["pull", f, local], capture_output=True, check=True); subprocess.run(self.adb + ["shell", "rm " + f]); got.append([os.path.basename(local), t])
        return got


def run(name, dev, dma, out, max_steps):
    t = T[name]; d = dev.d; os.makedirs(out, exist_ok=True)
    d.shell("am force-stop " + t["app"])
    for c in t["setup"]: d.shell(c)
    d.keyevent("HOME"); time.sleep(2)
    before = bool(t["check"](d)); assert not before, "setup leaves the task already done"
    net = d.shell("ping -c1 -W2 8.8.8.8 2>&1 | tail -1").strip()
    rec = Recorder(dev.d.serial, out); time.sleep(2); t0 = time.time(); hist, steps, end = [], [], "step budget"
    try:
        for k in range(max_steps):
            t_obs = time.time(); im, els = dev.screenshot(), dev.elements(); pop = detect_popup(els)
            if pop:
                dev.act("click", **centre(pop["press"])); steps.append({"t": t_obs, "t_act": time.time(), "by": "rule", "desc": pop["reason"]}); continue
            b = io.BytesIO(); im.save(b, "PNG")
            dec = dma({"goal": t["goal"], "history": hist, "image_b64": base64.b64encode(b.getvalue()).decode(), "elements": els, "instruction": t["goal"]})
            kind, p, desc = to_device_action(dec)
            s = {"t": t_obs, "t_act": time.time(), "by": "DMA-2B", "desc": desc, "action": dec["action"], "p": round(probability(dec), 3), "done_p": round(dec["probabilities"]["status"], 3),
                 "tokens": dec["input_tokens"], "elements": dec["n_elements"], "model_s": round(dec["latency_ms"]["model"] / 1000, 1)}
            steps.append(s); print("  ", name, k, desc, s["p"], s["tokens"], "tok", s["model_s"], "s", flush=True)
            if dec["action"] in ("status", "answer"): end = "model declared done"; break
            dev.act(kind, **p); hist.append(history_line(dec, screen_changed(els, dev.elements())))
            if len(hist) >= 3 and len(set(hist[-3:])) == 1: end = "stuck"; break
        time.sleep(3)
    finally:
        t1 = time.time(); parts = rec.stop()
    ok = bool(t["check"](d)); tr = {"task": name, "goal": t["goal"], "success": ok, "end": end, "seconds": round(t1 - t0, 1), "t0": t0, "t1": t1, "network": net, "steps": steps, "parts": parts}
    json.dump(tr, open(os.path.join(out, "trace.json"), "w"), indent=1)
    print("==", name, "PASS" if ok else "FAIL", "|", end, "| %d steps | %.0f s | net: %s" % (len(steps), t1 - t0, net), flush=True)
    for c in t.get("teardown", []): d.shell(c)
    return tr

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("tasks", nargs="*"); ap.add_argument("--url", default="http://127.0.0.1:9971")
    ap.add_argument("--serial", default="emulator-5580"); ap.add_argument("--apps", default="apps.json"); ap.add_argument("--out", default="runs/phone"); ap.add_argument("--max-steps", type=int, default=14)
    a = ap.parse_args(); apps = json.load(open(a.apps)); dev = Phone(serial=a.serial, packages={x["name"]: x["package"] for x in apps}); dma = LocalDMA(a.url, [x["name"] for x in apps])
    for n in a.tasks or T: run(n, dev, dma, os.path.join(a.out, n), a.max_steps)
