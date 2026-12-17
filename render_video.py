#!/usr/bin/env python3
"""Headless video maker (no Kivy window needed):

    python render_video.py example_script.txt out.mp4
    python render_video.py script.txt out.mp4 --ss 2 --fps 30          # smoother edges (2x supersampling)
    python render_video.py script.txt out.mp4 --seconds 8 --still 3,12   # quick test: first 8 s + PNG stills at 3 s and 12 s

It draws with the character library's PIL renderer and pipes the frames into ffmpeg.  The Kivy app (main.py) renders through the
GPU instead; both use the same script, lip sync and backgrounds.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # a pip package must not shadow our modules
import vmpath
vmpath.ensure_graphics(force_preview=True)          # must come before anything imports kivy.graphics
import export                                        # noqa: E402
import scene                                         # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script')
    ap.add_argument('out')
    ap.add_argument('--fps', type=int)
    ap.add_argument('--ss', type=float, default=1.5, help='supersampling factor (default 1.5)')
    ap.add_argument('--seconds', type=float, help='only render the first N seconds')
    ap.add_argument('--still', help='comma separated times (s) to also save as PNG')
    a = ap.parse_args()
    text = open(a.script, encoding='utf-8').read()
    try:
        tl = scene.parse_script(text, os.path.dirname(os.path.abspath(a.script)))
    except scene.ScriptError as e:
        sys.exit('script error: %s' % e)
    for w in tl.warnings:
        print('warning:', w)
    print('%s: %.1f s, %d scenes, %dx%d @ %d fps' % (tl.title, tl.duration, len(tl.scenes), tl.size[0], tl.size[1], a.fps or tl.fps))
    t0 = time.time()

    def prog(p):
        sys.stdout.write('\r%3d%%  %.0fs' % (p * 100, time.time() - t0))
        sys.stdout.flush()
    stills = [float(x) for x in a.still.split(',')] if a.still else None
    export.render_raster(tl, a.out, fps=a.fps, ss=a.ss, progress=prog, max_seconds=a.seconds, still_at=stills)
    print('\nsaved', a.out)


if __name__ == '__main__':
    main()
