"""只读本地素材，生成离线抽帧索引。需要 OpenCV 和 NumPy。"""
import argparse
import html
import math
from pathlib import Path

import cv2
import numpy as np

VIDEO = set('.mp4 .mov .m4v .webm .mkv .avi .mts .mxf'.split())
PHOTO = set('.png .jpg .jpeg .webp .bmp .tiff .tif .heic .avif'.split())
AUDIO = set('.wav .m4a .mp3 .flac .aac .ogg .opus'.split())


def sample(file, dest, serial):
    ext = file.suffix.lower()
    if ext in AUDIO:
        return '独立音频，需另行试听和转写', ''
    frames = []
    if ext in PHOTO:
        buf = np.fromfile(str(file), dtype=np.uint8)
        frame = cv2.imdecode(buf, cv2.IMREAD_COLOR) if buf.size else None
        if frame is None:
            return '图像无法解码，请查格式与原件', ''
        desc = f'图片 · {frame.shape[1]} × {frame.shape[0]}'
        frames.append(('静图', frame))
    else:
        cap = cv2.VideoCapture(str(file))
        try:
            fps, count = cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT)
            if not cap.isOpened() or not (0 < fps < 10000 and 0 < count < 1e11):
                return '读取失败或时基未知，请查原件', ''
            sec = count / fps
            desc = f'视频 · 约 {sec:.2f} 秒 · {int(cap.get(3))} × {int(cap.get(4))} · {fps:.3f} fps'
            times = [0, 1, 3, sec * .25, sec * .5, sec * .75, max(0, sec - .35)]
            positions = sorted(set(round(t*fps) for t in times if 0 <= t*fps < count))
            for pos in positions:
                if pos >= count:
                    continue
                if pos and not cap.set(cv2.CAP_PROP_POS_FRAMES, pos):
                    frames.append(('定位失败', None))
                    continue
                ok, frame = cap.read()
                frames.append((f'≈ {pos/fps:.2f} s', frame if ok else None))
        finally:
            cap.release()
    cards = []
    for j, (label, frame) in enumerate(frames):
        if frame is None:
            cards.append(f'<figure>{label} · 未解码</figure>')
            continue
        h, w = frame.shape[:2]
        scale = min(360/w, 320/h, 1)
        thumb = cv2.resize(frame, (max(1,round(w*scale)), max(1,round(h*scale))), interpolation=cv2.INTER_AREA)
        ok, encoded = cv2.imencode('.jpg', thumb)
        if not ok:
            raise ValueError('预览编码失败')
        name = f'{serial:04d}-{j}.jpg'
        (dest / name).write_bytes(encoded.tobytes())
        cards.append(f'<figure><img src="{name}" alt="{label}"><figcaption>{label}</figcaption></figure>')
    return desc, ''.join(cards)


def survey(src, dest):
    src, dest = src.resolve(), dest.resolve()
    if not src.is_dir() or src in dest.parents or dest == src:
        raise ValueError('指定可读的素材目录，输出须在素材目录之外')
    files = sorted(p for p in src.rglob('*') if p.is_file() and p.suffix.lower() in VIDEO | PHOTO | AUDIO
                   and not p.is_symlink() and src in p.resolve().parents)
    if not files:
        raise ValueError('未发现支持的文件，请检查路径、权限和格式，不能由此认定客户无素材')
    dest.mkdir(parents=True, exist_ok=False)
    page = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>本地素材索引</title>',
            '<style>body{background:#13181c;color:#efefef;font:15px/1.6 system-ui;padding:2vw}h2{border-top:1px solid #506069;padding-top:1em;overflow-wrap:anywhere}div{display:flex;gap:10px;flex-wrap:wrap}figure{margin:0;color:#92dcc3}img{max-width:74vw;height:150px;object-fit:contain;display:block}a{color:inherit}</style>',
            f'<h1>本地素材索引 · {len(files)} 件</h1><p>点文件名看原件。抽帧仅便于定位，时间近似。未核声音、内容真实性或使用权。仅在本地使用。</p>']
    for serial, file in enumerate(files, 1):
        try:
            desc, cards = sample(file, dest, serial)
        except (cv2.error, ValueError, OSError) as exc:
            desc, cards = f'检查失败 · {type(exc).__name__}，请回原件核查', ''
        label = html.escape(str(file.relative_to(src)))
        page.append(f'<h2>{serial:03d} · <a href="{file.as_uri()}">{label}</a></h2><p>{desc}</p><div>{cards}</div>')
    (dest / 'index.html').write_text('\n'.join(page) + '</html>', encoding='utf-8')
    print(dest / 'index.html')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('src', type=Path)
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    try:
        survey(args.src, args.dest)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
