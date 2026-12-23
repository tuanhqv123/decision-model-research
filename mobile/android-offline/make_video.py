"""Raw phone recording + trace.json -> one captioned, sped-up mp4. Nothing is cut: every real second is in the video."""
import argparse, json, os, subprocess, textwrap, time
from PIL import Image, ImageDraw, ImageFont
W, H, PH = 1280, 960, 432          # canvas; phone is 432x960
F = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"; B = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
f = lambda s, b=False: ImageFont.truetype(B if b else F, s)

def panel(tr, t, speed, out):
    im = Image.new("RGB", (W - PH, H), "#101418"); d = ImageDraw.Draw(im); x = 40
    d.text((x, 34), "DMA-2B chạy offline trong máy Android ảo", font=f(27), fill="#7FD1FF")
    d.text((x, 74), "Đã tắt mạng · Q4_0 · llama.cpp CPU · không có LLM khác", font=f(19), fill="#9AA7B2")
    y = 124
    for l in textwrap.wrap("Mục tiêu: " + tr["goal"], 48): d.text((x, y), l, font=f(25), fill="white"); y += 34
    y += 18; done = [s for s in tr["steps"] if s["t_act"] <= t]; shown = done[-10:]
    for s in shown:
        n = tr["steps"].index(s) + 1; label = "Xong (model tự báo)" if s.get("action") == "status" else s["desc"]
        d.text((x, y), ("%d. %s" % (n, label))[:52], font=f(23), fill="#C8F7C5" if s is done[-1] else "#D5DDE3")
        d.text((x, y + 29), "tin cậy %.0f%% · %d token · %.1f giây" % (100 * s["p"], s["tokens"], s["model_s"]) if "p" in s else "luật cố định, không phải model", font=f(17), fill="#8593A0"); y += 62
    if len(done) < len(tr["steps"]) and t >= tr["t0"]: d.text((x, y), "Model đang đọc màn hình…", font=f(21), fill="#FFD479")
    if t >= tr["t1"] - 3 and len(done) == len(tr["steps"]):
        d.text((x, 838), "Kiểm tra trên máy: " + ("ĐẠT" if tr["success"] else "KHÔNG ĐẠT"), font=f(29), fill="#5CE08A" if tr["success"] else "#FF6B6B")
    e = max(0, min(t, tr["t1"]) - tr["t0"]); d.text((x, 890), "Thời gian thật %d:%02d   ·   video tua nhanh %gx" % (e // 60, e % 60, speed), font=f(23), fill="#FFD479")
    im.save(out)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("out"); ap.add_argument("--speed", type=float, default=8); a = ap.parse_args()
    tr = json.load(open(os.path.join(a.run, "trace.json"))); tmp = os.path.join(a.run, "tmp"); os.makedirs(tmp, exist_ok=True)
    start, end = tr["parts"][0][1], tr["t1"]; ff = ["ffmpeg", "-y", "-loglevel", "error"]
    # a part recorded over a completely still screen holds no usable frames: the previous part's last frame is held instead
    def frames(q):
        r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", os.path.join(a.run, q)], capture_output=True, text=True).stdout.strip()
        return int(r) if r.isdigit() else 0
    tr["parts"] = [q for i, q in enumerate(tr["parts"]) if i == 0 or frames(q[0]) > 1]
    # each part is padded to the start of the next one, so phone and captions stay in sync
    starts = [p[1] for p in tr["parts"]] + [end]; inp, flt = [], ""
    for i, (p, s) in enumerate(tr["parts"]):
        if starts[i + 1] <= s: continue
        inp += ["-i", os.path.join(a.run, p)]
        flt += "[%d:v]fps=30,scale=%d:%d,setsar=1,tpad=stop_mode=clone:stop_duration=600,trim=duration=%.2f,setpts=PTS-STARTPTS[p%d];" % (i, PH, H, starts[i + 1] - s, i)
    n = len(inp) // 2; lst = open(os.path.join(tmp, "l.txt"), "w"); t = start; k = 0
    while t < end:
        png = "%05d.png" % k; panel(tr, t, a.speed, os.path.join(tmp, png)); lst.write("file '%s'\nduration 1\n" % png); t += 1; k += 1
    lst.write("file '%s'\n" % png); lst.close()
    flt += "".join("[p%d]" % i for i in range(n)) + "concat=n=%d:v=1[ph];[%d:v]fps=30[pa];[ph][pa]hstack=shortest=1,setpts=PTS/%g,fps=30,tpad=stop_mode=clone:stop_duration=2[v]" % (n, n, a.speed)
    subprocess.run(ff + inp + ["-f", "concat", "-i", os.path.join(tmp, "l.txt"), "-filter_complex", flt, "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", a.out], check=True)
    got = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.out], capture_output=True, text=True).stdout)
    want = (end - start) / a.speed + 2
    assert abs(got - want) < 1.5, "video is %.1f s, the run needs %.1f s" % (got, want)
    for x in os.listdir(tmp): os.remove(os.path.join(tmp, x))
    os.rmdir(tmp)
if __name__ == "__main__": main()
