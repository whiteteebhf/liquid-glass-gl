#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright>=1.55", "pillow>=11"]
# ///
"""Render the 20.0s 4:5 (1080x1350, 60fps) showcase loop via Chrome + ffmpeg.

Prerequisites: uv, Chrome, ffmpeg, ffprobe.
    uv run scripts/render-hype.py [--forest-video loop.mp4]
"""
import argparse
import base64
import platform
import subprocess
import tempfile
import time
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / 'media'
W, H, FPS, FRAMES, MOVIE = 1080, 1350, 60, 1200, 'liquid-glass-hype-4x5.mp4'
FRAME_BYTES = W * H * 4
HERO = [986, 342, 786]
SHEET = [0, 44, 78, 150, 294, 342, 396, 456, 582, 680, 720, 786, 945, 986, 1028, 1199]


def extract_video(video: Path, out: Path, crop_y: int | None) -> tuple[int, float]:
    out.mkdir(parents=True, exist_ok=True)
    probe = subprocess.check_output(
        [
            'ffprobe', '-v', 'error', '-select_streams', 'v:0',
            '-show_entries', 'stream=width,height,avg_frame_rate',
            '-of', 'csv=p=0', str(video),
        ],
        text=True,
    ).strip().split(',')
    sw, sh = int(probe[0]), int(probe[1])
    fps = float(Fraction(probe[2])) if len(probe) > 2 and probe[2] not in ('', '0/0') else 24.0
    ratio = 1316 / 776
    if sw / max(1, sh) >= ratio:
        cw, ch = min(sw, round(sh * ratio)), sh
    else:
        cw, ch = sw, min(sh, round(sw / ratio))
    cx = max(0, (sw - cw) // 2)
    cy = max(0, min(crop_y if crop_y is not None else (sh - ch) // 2, sh - ch))
    vf = f'crop={cw}:{ch}:{cx}:{cy},scale=1316:776:flags=lanczos'
    subprocess.run(
        [
            'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(video),
            '-vf', vf, '-q:v', '2', '-start_number', '0', str(out / '%04d.jpg'),
        ],
        check=True,
    )
    files = sorted(out.glob('*.jpg'))
    if len(files) >= 2:
        im0 = Image.open(files[0]).resize((256, 128))
        im_last = Image.open(files[-1]).resize((256, 128))
        if sum(ImageStat.Stat(ImageChops.difference(im0, im_last)).mean) / 3 < 1.2:
            files.pop().unlink()
    return len(files), fps


def start(p, tmp: Path, vdir: Path | None, vcount: int, vfps: float, layout: str, theme: str):
    allowed = {'scripts/hype-scene.html', 'src/liquid-glass.js', 'demo/index.html', 'demo/earthrise.jpg'}

    def asset(route):
        rel = route.request.url.removeprefix('https://glass.invalid/')
        if rel.startswith('forest/') and vdir and (fpath := vdir / Path(rel).name).exists():
            return route.fulfill(path=fpath, content_type='image/jpeg')
        route.fulfill(path=ROOT / rel) if rel in allowed else route.abort()

    args = [
        '--enable-webgl', '--ignore-gpu-blocklist',
        '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
    ]
    if platform.system() == 'Darwin':
        args = ['--use-gl=angle', '--use-angle=metal', *args]
    browser = p.chromium.launch(channel='chrome', headless=True, downloads_path=str(tmp), args=args)
    page = browser.new_page(viewport={'width': W, 'height': H}, offline=True)
    page.on('pageerror', lambda e: print('PAGEERROR:', e, flush=True))
    page.route('**/*', asset)
    page.goto('https://glass.invalid/scripts/hype-scene.html')
    cfg = {'forestFrames': vcount, 'forestFps': vfps, 'layout': layout, 'theme': theme}
    print(page.evaluate('c => setup(c)', cfg), flush=True)
    return browser, page


def image_at(page, frame: int) -> Image.Image:
    b64 = page.evaluate(
        '''async i => {
          const b = await capture(i);
          let s = "";
          for (let k = 0; k < b.length; k += 0x8000) {
            s += String.fromCharCode(...b.subarray(k, k + 0x8000));
          }
          return btoa(s);
        }''',
        frame,
    )
    return Image.frombytes('RGBA', (W, H), base64.b64decode(b64)).convert('RGB')


def encode(page, tmp: Path):
    movie = tmp / MOVIE
    sheet = Image.new('RGB', (2160, 2700))
    first, t0 = None, time.monotonic()
    cmd = [
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin',
        '-f', 'rawvideo', '-pixel_format', 'rgba', '-video_size', f'{W}x{H}',
        '-framerate', str(FPS), '-i', 'pipe:0', '-an',
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
        '-c:v', 'libx264', '-profile:v', 'high', '-level:v', '4.2', '-pix_fmt', 'yuv420p',
        '-crf', '14', '-preset', 'slow', '-movflags', '+faststart', '-r', str(FPS), str(movie),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for begin in range(0, FRAMES, 10):
            count = min(10, FRAMES - begin)
            with page.expect_download(timeout=120000) as ev:
                page.evaluate('a => batch(...a)', [begin, count])
            dl = ev.value
            with dl.path().open('rb') as src:
                for f in range(begin, begin + count):
                    data = src.read(FRAME_BYTES)
                    if len(data) != FRAME_BYTES:
                        raise RuntimeError(f'Incomplete frame {f}')
                    enc.stdin.write(data)
                    if f in SHEET or f in HERO:
                        im = Image.frombytes('RGBA', (W, H), data).convert('RGB')
                        if f in SHEET:
                            i = SHEET.index(f)
                            sheet.paste(im.resize((540, 675), Image.Resampling.LANCZOS), (540 * (i % 4), 675 * (i // 4)))
                        if f in HERO:
                            im.save(tmp / f'hype-still-{1 + HERO.index(f)}.png')
                        if f == 0:
                            first = im
                        if f == FRAMES - 1:
                            diff = ImageStat.Stat(ImageChops.difference(im, first)).mean
                            print('Loop seam (last -> first) RGB mean diff:', [round(v, 2) for v in diff])
                            if max(diff) > 4.0:
                                raise RuntimeError(f'Loop seam drift too large: {diff}')
            dl.delete()
            if begin % 100 == 0 or begin + count == FRAMES:
                print(f'{begin + count}/{FRAMES} in {time.monotonic() - t0:.1f}s', flush=True)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('ffmpeg failed')
    ld = ImageStat.Stat(ImageChops.difference(first, image_at(page, FRAMES))).mean
    print(f'Frame {FRAMES} vs Frame 0 RGB mean diff:', [round(v, 3) for v in ld])
    if max(ld) > 0.5:
        raise RuntimeError(f'Loop period did not reproduce frame zero: {ld}')
    sheet.save(tmp / 'hype-contact-sheet.jpg', quality=96, subsampling=0)
    for f in [movie, tmp / 'hype-contact-sheet.jpg', *sorted(tmp.glob('hype-still-*.png'))]:
        f.replace(MEDIA / f.name)
    subprocess.run(
        [
            'ffprobe', '-v', 'error',
            '-show_entries', 'stream=codec_name,profile,width,height,pix_fmt,avg_frame_rate,nb_frames:format=duration,size',
            str(MEDIA / MOVIE),
        ],
        check=True,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--forest-video', type=Path)
    ap.add_argument('--crop-y', type=int, default=210)
    ap.add_argument('--layout', choices=['a', 'b'], default='a')
    ap.add_argument('--theme', choices=['dark', 'light'], default='light')
    ap.add_argument('--proof', nargs='+', type=int)
    ap.add_argument('--proof-dir', type=Path)
    args = ap.parse_args()
    MEDIA.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.hype-', dir=MEDIA) as tmp_str, sync_playwright() as p:
        tmp, vdir, vcount, vfps = Path(tmp_str), None, 0, 24.0
        if args.forest_video:
            t0 = time.monotonic()
            vdir = tmp / 'forest'
            vcount, vfps = extract_video(args.forest_video, vdir, args.crop_y)
            print(f'Extracted {vcount} seamless video frames ({vfps:g} fps) in {time.monotonic() - t0:.1f}s', flush=True)
        browser, page = start(p, tmp, vdir, vcount, vfps, args.layout, args.theme)
        try:
            if args.proof:
                out = args.proof_dir or (MEDIA / '.proof')
                out.mkdir(parents=True, exist_ok=True)
                for f in args.proof:
                    print(f, page.evaluate('i => poses[i % poses.length]', f), flush=True)
                    image_at(page, f).save(out / f'{f:04}.png')
            else:
                encode(page, tmp)
        finally:
            browser.close()


if __name__ == '__main__':
    main()
