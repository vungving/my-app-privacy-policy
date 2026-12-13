#!/usr/bin/env python3
"""สร้างรูปผ่าน Kie AI: ส่งงาน -> รอผล -> ดาวน์โหลดไฟล์"""
import argparse, json, os, sys, time, urllib.request, urllib.error

BASE = "https://api.kie.ai"

def call(method, path, key, body=None):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("prompt")
    p.add_argument("--model", default="nano-banana-2")
    p.add_argument("--aspect", default="auto")
    p.add_argument("--resolution", default="1K", choices=["1K", "2K", "4K"])
    p.add_argument("--format", default="png", choices=["png", "jpg"])
    p.add_argument("--image", action="append", default=[], help="URL รูปอ้างอิง (ซ้ำได้)")
    p.add_argument("--out", default="./output")
    p.add_argument("--timeout", type=int, default=300)
    a = p.parse_args()

    key = os.environ.get("KIE_API_KEY")
    if not key:
        sys.exit("ไม่พบ KIE_API_KEY: สมัครที่ https://kie.ai แล้วตั้งค่าตัวแปรนี้ก่อน")

    inp = {"prompt": a.prompt, "aspect_ratio": a.aspect,
           "resolution": a.resolution, "output_format": a.format}
    if a.image:
        inp["image_input"] = a.image

    res = call("POST", "/api/v1/jobs/createTask", key, {"model": a.model, "input": inp})
    if res.get("code") != 200:
        sys.exit(f"สร้างงานไม่สำเร็จ: {res}")
    task = res["data"]["taskId"]
    print(f"ส่งงานแล้ว taskId={task} กำลังรอผล...", flush=True)

    end = time.time() + a.timeout
    while time.time() < end:
        time.sleep(4)
        d = call("GET", f"/api/v1/jobs/recordInfo?taskId={task}", key).get("data") or {}
        state = d.get("state")
        if state == "success":
            urls = json.loads(d["resultJson"])["resultUrls"]
            os.makedirs(a.out, exist_ok=True)
            for i, u in enumerate(urls, 1):
                path = os.path.join(a.out, f"{task}_{i}.{a.format}")
                urllib.request.urlretrieve(u, path)
                print("SAVED:", os.path.abspath(path))
            return
        if state == "fail":
            sys.exit(f"สร้างไม่สำเร็จ: {d.get('failMsg')}")
    sys.exit("หมดเวลารอ ลองเช็คอีกครั้งด้วย taskId: " + task)

if __name__ == "__main__":
    main()
