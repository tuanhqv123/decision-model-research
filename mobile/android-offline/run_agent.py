"""The project's DMAgent, fully on local models: LFM3-1.7B plans, DMA-2B picks every on-screen action."""
import argparse, json, logging, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dma_local import LocalDMA
from tasks import T
from phone import Phone
from mobile_use.agents.dma.executor import Executor
from mobile_use.agents.dma.planner import Planner
from mobile_use.agents.dma.safety import AutoApprover, Policy
from mobile_use.agents.dma_agent import DMAgent

def make(serial, dma_url, llm_url, apps_json, max_steps=20, on_event=None, max_seconds=3000):
    apps = json.load(open(apps_json)); dev = Phone(serial=serial, packages={x["name"]: x["package"] for x in apps})
    dma = LocalDMA(dma_url, [x["name"] for x in apps])
    ag = DMAgent(dma_url=dma_url, llm_url="", llm_key="", llm_model="", device=dev, executor=Executor(dma_url, post=dma),
                 planner=Planner(llm_url + "/v1/chat/completions", "local", "local", timeout=600), max_steps=max_steps,
                 policy=Policy(max_steps=max_steps, max_seconds=max_seconds), approver=AutoApprover(True), on_event=on_event)
    return ag, dma

def prepare(dev, t):
    dev.d.shell("am force-stop " + t["app"])
    for c in t["setup"]: dev.d.shell(c)
    dev.d.keyevent("HOME"); time.sleep(1.5)
    assert not t["check"](dev.d), "the setup must leave the task undone"

def show(ev):
    k = ev["type"]; keep = {"plan": ("next", "instruction", "text", "direction", "thought"), "action": ("action", "probability", "changed"), "goal_done": ("local_goal",),
        "blocked": ("reason",), "reflection": ("complete", "missing"), "recovery": ("reason",), "error": ("error",), "end": ("outcome",)}.get(k)
    if keep: print("   %6.1f %-10s %s" % (ev["t"], k, {x: (str(ev[x])[:150]) for x in keep if ev.get(x) is not None}), flush=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("tasks", nargs="*"); ap.add_argument("--dma", default="http://127.0.0.1:9961")
    ap.add_argument("--llm", default="http://127.0.0.1:9962"); ap.add_argument("--serial", default="emulator-5580"); ap.add_argument("--apps", default="apps.json")
    a = ap.parse_args(); ag, dma = make(a.serial, a.dma, a.llm, a.apps, on_event=show)
    for n in a.tasks or T:
        t = T[n]; prepare(ag.device, t); print("##", n, t["goal"], flush=True)
        for _ in ag.iter_run(t["goal"]): pass
        s = ag.summary(); print("==", n, "CHECK:", "PASS" if t["check"](ag.device.d) else "FAIL", s["outcome"], s["steps"], "steps", s["seconds"], "s", flush=True)
        for c in t.get("teardown", []): ag.device.d.shell(c)
