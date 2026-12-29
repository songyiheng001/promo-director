"""对已核对的原作元数据分组。不联网，不推断缺失值。"""
import argparse
import csv
import math
import re
import statistics
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

FIELDS = '平台,组别,作品ID,原链接,采集日,点赞,播放,时长秒,看过范围'.split(',')


def number(s):
    if s in ('', '-', '未知', '不可见'):
        return None
    m = re.fullmatch(r'(\d+(?:\.\d+)?|\d{1,3}(?:,\d{3})+)([万亿kKwW]?)', s)
    if not m:
        raise ValueError('计数格式不支持，保留数字、千位逗号或万/亿/k/w')
    scale = {'': 1, '万': 10000, '亿': 100000000, 'w': 10000, 'k': 1000}
    n = float(m[1].replace(',', '')) * scale[m[2].lower()]
    if not math.isfinite(n) or not math.isclose(n, round(n), rel_tol=0, abs_tol=1e-6):
        raise ValueError('计数应为整数')
    return round(n)


def clean(s):
    return s.replace('\n', ' ').replace('\r', ' ').replace('|', '｜').replace('<', '＜').replace('>', '＞')


def compare(src):
    groups = {}
    with Path(src).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError('表头应为 ' + ','.join(FIELDS))
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError('列数不符，含逗号的字段请加英文双引号')
                platform, cohort, uid, url, day, like, view, secs, seen = [row[k].strip() for k in FIELDS]
                if not all((platform, cohort, uid, url, day)):
                    raise ValueError('前五列必填')
                parsed = urlsplit(url)
                if parsed.scheme not in ('http', 'https') or not parsed.hostname or re.search(r'[\s<>]', url):
                    raise ValueError('需原作网页链接')
                day = date.fromisoformat(day)
                duration = float(secs) if secs else None
                if duration is not None and (not math.isfinite(duration) or duration <= 0):
                    raise ValueError('作品时长应为正数或留空')
                likes, views = number(like), number(view)
                entries = groups.setdefault((platform, cohort), {})
                if uid in entries:
                    raise ValueError('组内 ID 重复，请选同口径的一次采样')
                rate = f'约 {100 * likes / views:.2f}%' if views and likes is not None else '—'
                entries[uid] = (likes, duration, [uid, str(day), like or '未知', view or '未知',
                                                 rate, secs or '—', seen or '未记录', url])
            except ValueError as err:
                raise ValueError(f'第 {reader.line_num} 行，{err}') from err
    if not groups:
        raise ValueError('缺少作品记录')
    lines = ['# 同组原作对照', '', '按可见点赞降序。缩写按展示值估算，未知排末尾。播放和点赞不能证明成交。']
    for (platform, cohort), entries in groups.items():
        data = list(entries.values())
        lengths = [t for _, t, _ in data if t is not None]
        med = f'{statistics.median(lengths):.2f} 秒' if lengths else '未知'
        lines += ['', f'## {clean(platform)} · {clean(cohort)}', '',
                  f'共 {len(data)} 条，点赞可见 {sum(a is not None for a, _, _ in data)} 条，时长有效 {len(lengths)} 条，中位数 {med}。', '',
                  '|作品 ID|采集日|赞|播放|赞播比|秒|看过范围|原作|', '|---|---|---|---|---|---|---|---|']
        for _, _, cells in sorted(data, key=lambda r: -(r[0] if r[0] is not None else -1)):
            lines.append('|' + '|'.join(map(clean, cells[:-1])) + '|<'+cells[-1].replace('|','%7C')+'>|')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    try:
        report = compare(args.csv)
        if args.out:
            with args.out.open('x', encoding='utf-8') as f:
                f.write(report)
        else:
            print(report)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
