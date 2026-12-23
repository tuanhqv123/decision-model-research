"""DMA-2B through llama.cpp's /v1/systemone, with the SAME full input the model was trained on (contract v4).

Nothing is dropped from the input: the 720 px screenshot, every element that contract v4 keeps, every installed app,
the action history and all question types. One adaptation: llama.cpp has no `text` question, so "which text to type"
is asked as a `choice` between the candidate texts found in the goal / step instruction (quoted texts, numbers).
"""
import base64, io, os, re, sys, time
import requests
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "integrations", "mobile-use"))
from mobile_use.agents.dma import ac_common as v  # noqa: E402

RULE = v.CONTRACTS["v4"]["element_rule"]


def load_image(im, width=720):
    """As in training: RGB, 720 px wide (bicubic), JPEG q90 round trip."""
    im = im.convert("RGB")
    if im.width != width:
        im = im.resize((width, round(im.height * width / im.width)), Image.BICUBIC)
        b = io.BytesIO(); im.save(b, "JPEG", quality=90)
        im = Image.open(io.BytesIO(b.getvalue())).convert("RGB")
    return im


def text_candidates(*sources):
    out = []
    for s in sources:
        for q in re.findall(r'"([^"]+)"', s or ""):
            if q not in out:
                out.append(q)
    if not out:
        for s in sources:
            out += [n for n in re.findall(r"\+?\d[\d ]{2,}\d", s or "") if n not in out]
    return out


class LocalDMA:
    def __init__(self, url, apps, timeout=600):
        self.url, self.apps, self.timeout = url.rstrip("/"), list(apps), timeout
        self.log = []

    def build(self, goal, history, image, elements, instruction=None):
        W, H = image.size
        state, kept, keep_idx = v.element_inputs_v3(goal, history, elements, W, H, RULE, instruction)
        q = v.build_questions("VA", kept, contract="v4", apps=self.apps)
        cands = text_candidates(instruction, goal)
        text_q = q.pop("type_text")
        if len(cands) > 1:
            q["type_text"] = {"type": "choice", "instructions": text_q["instructions"],
                              "criteria": {str(i): c for i, c in enumerate(cands, 1)}}
        b = io.BytesIO(); load_image(image).save(b, "PNG")
        body = {"state": state, "questions": q,
                "images": ["data:image/png;base64," + base64.b64encode(b.getvalue()).decode()]}
        return body, kept, keep_idx, cands

    def __call__(self, req):
        """Drop-in for `serving/d1_api.py` POST /v1/decide (pass as Executor(post=...))."""
        image = Image.open(io.BytesIO(base64.b64decode(req["image_b64"])))
        els = req["elements"]
        body, kept, keep_idx, cands = self.build(req["goal"], req["history"], image, els, req.get("instruction"))
        t = time.time()
        r = requests.post(self.url + "/v1/systemone", json=body, timeout=self.timeout)
        if r.status_code != 200:
            raise RuntimeError("systemone HTTP %s: %s" % (r.status_code, r.text[:300]))
        res = r.json(); ms = (time.time() - t) * 1000
        ans = res["answers"]
        probs = {v.FROM_OPTION[k]: float(p) for k, p in ans["action"]["probabilities"].items()}
        act = max(probs, key=probs.get)
        out = {"action": act, "confidence": probs[act], "probabilities": probs, "screen": list(image.size),
               "n_elements": len(kept), "input_tokens": res["usage"]["input_tokens"],
               "latency_ms": {"model": round(ms, 1)}}
        if act == "scroll":
            out["direction"] = ans["scroll_dir"]["choice"]
        elif act == "open_app":
            out["app_name"] = v.decode_app_choice(ans["app_name"], self.apps)
        elif act == "type_text":
            out["text"] = cands[int(ans["type_text"]["choice"]) - 1] if "type_text" in ans else (cands or [""])[0]
        elif act == "answer":
            out["answer_value"], out["answer_text"] = v.answer_text(ans, els, kept, keep_idx)
        i, e = v.chosen_element(ans, kept) if kept else (None, None)
        out["element"] = {"idx": i, "label": v.element_label(e) if e else None,
                          "history_label": v.history_label(e) if e else None,
                          "confidence": max(ans["target_el"]["probabilities"].values()) if e else None,
                          "aw_index": keep_idx[i - 1] if i else None}
        if e:
            out["element_point"] = v.element_centre(e)
        self.log.append({"tokens": out["input_tokens"], "ms": ms, "elements": len(kept)})
        return out
