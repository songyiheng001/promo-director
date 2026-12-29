"""从任意目录运行。输出始终写入一个新目录，不覆盖已有文件。"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent


def browser_path():
    override = os.environ.get("PROMO_BROWSER")
    if override:
        return Path(override).expanduser()
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge"):
        if path := shutil.which(name):
            return Path(path)
    for var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if base := os.environ.get(var):
            for sub in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
                if (p := Path(base) / sub).is_file():
                    return p
    for name in ("Google Chrome", "Microsoft Edge", "Chromium"):
        p = Path("/Applications") / (name + ".app") / "Contents/MacOS" / name
        if p.is_file():
            return p
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        return Path(pw.chromium.executable_path)


def main():
    cli = argparse.ArgumentParser(description="试跑 24 秒灯带案例")
    cli.add_argument("--proof", action="store_true", help="仅生成分镜预览")
    cli.add_argument("--out", type=Path, help="指定尚不存在的输出目录")
    args = cli.parse_args()
    dest = (args.out or Path("runs") / datetime.now().strftime("corner-%Y%m%d-%H%M%S")).resolve()
    if dest.exists():
        raise SystemExit(f"目录已存在，换一个 --out 路径即可。{dest}")
    for exe in ("ffmpeg", "ffprobe"):
        if not shutil.which(exe):
            raise SystemExit(f"找不到 {exe}，请先按 README 安装 FFmpeg 并加入 PATH。")
    try:
        import cv2, numpy, scipy, PIL, playwright.sync_api, bs4, requests
    except ImportError as exc:
        raise SystemExit(f"{exc}。请在仓库根目录运行 python -m pip install -r requirements.txt")
    browser = browser_path()
    if not browser.is_file():
        raise SystemExit("未找到浏览器，请设置 PROMO_BROWSER 或运行 python -m playwright install chromium。")
    cmd = [sys.executable, "-B", "-X", "utf8", str(ROOT / "scripts/film.py"),
           "proof" if args.proof else "render", str(ROOT / "examples/corner"),
           str(dest), "--concept", "--browser", str(browser), "--music", "off"]
    subprocess.run(cmd, check=True)
    if not args.proof:
        qa = json.loads((dest / "qa.json").read_text(encoding="utf8"))
        if not (qa["technical"] and qa["frames"] == 576 and qa["dark_frames"] == 0
                and abs(qa["seconds"] - 24) < 0.05 and (dest / "sample.mp4").stat().st_size):
            raise SystemExit(f"样片未通过检查，请查看 {dest / 'qa.json'}")
        print("样片已生成", dest / "sample.mp4")
    else:
        print("分镜目录", dest)


if __name__ == "__main__":
    main()
