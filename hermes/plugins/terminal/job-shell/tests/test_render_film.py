"""render-film: a page that moves becomes a film in which every kind of motion follows the film's own clock."""

from concurrent.futures import ThreadPoolExecutor
from importlib.machinery import SourceFileLoader
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import types
import wave

import pytest

pytest.importorskip("agent.terminal_env_provider", reason="needs the Hermes runtime")
np = pytest.importorskip("numpy")

ROOT = Path(__file__).resolve().parents[1]
RENDER = ROOT / "bin" / "render-film"
spec = importlib.util.spec_from_file_location("job_shell_film_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
loader = SourceFileLoader("job_shell_render_film", str(RENDER))
film = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(film)

BROWSER = plugin.sandbox_shell.chromium()  # read before a test moves HOME, which is where Playwright keeps it
BROWSER_CACHE = str(Path(plugin.sandbox_shell.CHROMIUM_CACHE).expanduser())
in_macos = pytest.mark.skipif(sys.platform != "darwin", reason="only macOS has the sandbox")
draws = pytest.mark.skipif(BROWSER is None or shutil.which("ffmpeg") is None,
                           reason="needs Playwright's headless Chromium and ffmpeg")
NO_NESTING = "macOS starts no sandbox inside another one"

WIDTH, HEIGHT = 240, 160
SPEED = 200  # pixels a second, which every box of MOTIONS goes
ROW = 20  # pixels high
# One box a row, each moved in a way of its own.
MOTIONS = f"""<!doctype html><meta charset=utf-8><style>
body {{ margin: 0; background: #000 }}
div {{ position: absolute; left: 0; width: 20px; height: {ROW}px; background: #fff }}
@keyframes go {{ to {{ left: {SPEED}px }} }}
#css {{ top: 0; animation: go 1s linear forwards }}
#changed {{ top: {ROW}px; transition: left 1s linear }}
#animated {{ top: {2 * ROW}px }} #stepped {{ top: {3 * ROW}px }} #ticked {{ top: {4 * ROW}px }} #dated {{ top: {5 * ROW}px }}
svg {{ position: absolute; left: 0; top: {6 * ROW}px }}
</style>
<div id=css></div><div id=changed></div><div id=animated></div><div id=stepped></div><div id=ticked></div><div id=dated></div>
<svg width={WIDTH} height={ROW}><rect width=20 height={ROW} fill=#fff>
<animate attributeName=x from=0 to={SPEED} dur=1s fill=freeze /></rect></svg>
<script>
const place = (box, seconds) => {{ box.style.left = seconds * {SPEED} + "px" }}, began = new Date();
changed.getBoundingClientRect(); changed.style.left = "{SPEED}px";
animated.animate({{ left: ["0px", "{SPEED}px"] }}, {{ duration: 1000, fill: "forwards" }});
(function step(now) {{ place(stepped, performance.now() / 1000); requestAnimationFrame(step) }})();
let ticks = 0; setInterval(() => place(ticked, ++ticks / 100), 10);
(async () => {{ for (;;) {{ await new Promise(done => setTimeout(done, 10)); place(dated, (new Date() - began) / 1000) }} }})();
</script>"""
STILL = '<!doctype html><body style="margin:0;background:#00f">'


def render(*args, browser=BROWSER, libraries="/nonexistent", **options):
    environment = {**os.environ, "SHELL_CHROMIUM": str(browser), "JOB_SHELL_LIBRARIES": str(libraries), **options}
    return subprocess.run([sys.executable, str(RENDER), *map(str, args)], env=environment, capture_output=True,
                          text=True, timeout=120)


def page_in(folder, text, name="page.html"):
    page = folder / name
    page.write_text(text, encoding="utf-8")
    return page


def frames(path, width=WIDTH, height=HEIGHT):
    """The film's frames as brightness, one row of the array each."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, height, width)


def streams(path):
    """What ffprobe says of a film's picture and sound."""
    done = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)], capture_output=True,
                          check=True)
    return {stream["codec_type"]: stream for stream in json.loads(done.stdout)["streams"]}


def gray_video(path, levels, rate=10):
    """A video whose every frame is one gray of its own."""
    raw = b"".join(bytes([level]) * (64 * 64) for level in levels)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "64x64", "-r", str(rate),
                    "-i", "-", "-pix_fmt", "yuv420p", "-g", "250", "-c:v", "libx264", "-crf", "1", str(path)],
                   input=raw, check=True)


def tone(path, seconds):
    with wave.open(str(path), "wb") as file:
        file.setparams((1, 2, 48000, 0, "NONE", ""))
        file.writeframes((np.sin(np.arange(int(seconds * 48000)) / 20) * 8000).astype("<i2").tobytes())
    return path


@draws
def test_every_kind_of_motion_follows_the_films_clock(tmp_path):
    out = tmp_path / "film.mp4"
    done = render(page_in(tmp_path, MOTIONS), out, f"{WIDTH}x{HEIGHT}", 1, "--fps", 10)
    assert (done.returncode, done.stderr) == (0, ""), done.stderr
    assert done.stdout.startswith(f"{out} {WIDTH}x{HEIGHT} 10 fps 1 s ") and "nothing moves" not in done.stdout
    drawn = frames(out)
    assert len(drawn) == 10
    for number, frame in enumerate(drawn):
        for row in range(7):
            left = int(np.argmax(frame[row * ROW + ROW // 2] > 128))
            assert abs(left - number * SPEED / 10) <= 2, f"frame {number}, row {row}"


@draws
@pytest.mark.parametrize("size, scale, width, height", (("240x160", 2, 480, 320), ("240x150", 0.5, 120, 76)))
def test_the_film_is_one_a_phone_plays(tmp_path, size, scale, width, height):
    """Half of a common size can be odd, which no phone plays: that side gets one pixel more."""
    out = tmp_path / "film.mp4"
    done = render(page_in(tmp_path, STILL), out, size, 0.2, "--scale", scale)
    assert done.returncode == 0 and f" {width}x{height} " in done.stdout, done.stderr
    picture = streams(out)["video"]
    assert (picture["codec_name"], picture["pix_fmt"], picture["avg_frame_rate"]) == ("h264", "yuv420p", "30/1")
    assert (picture["width"], picture["height"], picture["color_space"]) == (width, height, "bt709")


def footage_shown(folder, page, seconds, clip=20):
    """Which frame of ``clip.mp4``, 10 a second and each a gray of its own, stands in the middle of each frame of the
    film."""
    gray_video(folder / "clip.mp4", [20 + 10 * number for number in range(clip)])
    done = render(page_in(folder, f'<!doctype html><style>body{{margin:0;background:#000}}</style>{page}'),
                  folder / "film.mp4", f"{WIDTH}x{HEIGHT}", seconds, "--fps", 10)
    assert (done.returncode, done.stderr) == (0, ""), done.stderr
    return [round((int(frame[80, 120]) - 20) / 10) for frame in frames(folder / "film.mp4")]


@draws
@pytest.mark.parametrize("page, shown", (
    ("<video src=clip.mp4 autoplay muted width=240></video>", [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]),
    ("<video src=clip.mp4#t=0.5 autoplay muted width=240></video>", [5, 6, 7, 8, 9, 10, 11, 12, 13, 14]),
    ("""<video src=clip.mp4 autoplay muted width=240 id=clip></video>
        <script>setTimeout(() => { clip.playbackRate = 2 }, 500)</script>""", [0, 1, 2, 3, 4, 5, 7, 9, 11, 13]),
    ("""<video src=clip.mp4 autoplay muted width=240 id=clip></video>
        <script>setTimeout(() => { clip.currentTime = 1.5 }, 500)</script>""", [0, 1, 2, 3, 4, 15, 16, 17, 18, 19]),
    ("""<video src=clip.mp4 muted width=240 id=clip></video>
        <script>setTimeout(() => clip.play(), 300); setTimeout(() => clip.pause(), 700)</script>""",
     [0, 0, 0, 0, 1, 2, 3, 4, 4, 4]),
), ids=("plays", "from-a-second-on", "faster", "jumps", "starts-and-stops"))
def test_a_video_in_the_page_shows_the_frame_of_its_moment(tmp_path, page, shown):
    assert footage_shown(tmp_path, page, 1) == shown


@draws
@pytest.mark.parametrize("again", ("clip.loop = true", "clip.onended = () => clip.play()"), ids=("loop", "by-hand"))
def test_a_video_begins_again_after_its_end(tmp_path, again):
    page = f"<video src=clip.mp4 autoplay muted width=240 id=clip></video><script>{again}</script>"
    assert footage_shown(tmp_path, page, 0.8, clip=3) == [0, 1, 2, 0, 1, 2, 0, 1]


@draws
@pytest.mark.parametrize("clip", (
    "document.querySelector('video')",
    "Object.assign(document.createElement('video'), { src: 'clip.mp4', muted: true }); clip.play()",
), ids=("in-the-page", "made-by-a-script"))
@pytest.mark.parametrize("ask", ("", "fresh = false; clip.requestVideoFrameCallback(function next() { fresh = true;"
                                     "clip.requestVideoFrameCallback(next) })"), ids=("each-frame", "when-told"))
def test_what_draws_a_video_gets_the_frame_of_the_moment(tmp_path, clip, ask):
    """A canvas and a texture of a scene take the video's picture inside the page's own frame."""
    page = f"""<video src=clip.mp4 autoplay muted hidden></video><canvas id=drawing width=240 height=160></canvas><script>
        let fresh = true; const clip = {clip}, pen = drawing.getContext("2d"); {ask};
        requestAnimationFrame(function draw() {{
          if (fresh) pen.drawImage(clip, 0, 0, 240, 160);
          if ({json.dumps(bool(ask))}) fresh = false;
          requestAnimationFrame(draw);
        }})</script>"""
    assert footage_shown(tmp_path, page, 0.8) == [0, 1, 2, 3, 4, 5, 6, 7]


IN_THE_PAGE = "<video src=clip.mp4 autoplay muted width=240 id=clip></video>"


@draws
@pytest.mark.parametrize("page", (
    IN_THE_PAGE + "<script>setTimeout(() => { clip.src = 'next.mp4'; clip.play() }, 400)</script>",
    IN_THE_PAGE + "<script>setTimeout(() => { clip.src = 'next.mp4' }, 400)</script>",
    IN_THE_PAGE + "<script>clip.onended = () => { clip.onended = null; clip.src = 'next.mp4' }</script>",
    """<canvas id=drawing width=240 height=160></canvas><script>
        const clip = Object.assign(document.createElement("video"), { src: "clip.mp4", muted: true }); clip.play();
        setTimeout(() => { clip.src = "next.mp4"; clip.play() }, 400);
        requestAnimationFrame(function draw() {
          drawing.getContext("2d").drawImage(clip, 0, 0, 240, 160); requestAnimationFrame(draw) })</script>""",
), ids=("told-to-play", "by-autoplay", "after-the-end", "made-by-a-script"))
def test_another_clip_in_the_same_element_begins_at_its_start(tmp_path, page):
    """Each frame takes longer than it lasts, so a clip that the browser plays by its own clock is ahead in it."""
    gray_video(tmp_path / "next.mp4", [120, 130, 140, 150, 160])
    slow = """<script>const real = () => new Event("").timeStamp; // the page's own clocks give the film's time
        requestAnimationFrame(function hold() {
          for (const until = real() + 150; real() < until;); requestAnimationFrame(hold) })</script>"""
    assert footage_shown(tmp_path, slow + page, 0.8, clip=4) == [0, 1, 2, 3, 10, 11, 12, 13]


@draws
def test_another_clip_tells_the_page_that_it_plays(tmp_path):
    page = page_in(tmp_path, f"""<body style="margin:0;background:#000">
        <video src=clip.mp4 autoplay muted hidden id=clip></video><script>setTimeout(() => {{ clip.src = "next.mp4";
          clip.onplaying = () => {{ document.body.style.background = "#fff" }} }}, 200)</script>""")
    for name in ("clip.mp4", "next.mp4"):
        gray_video(tmp_path / name, [0] * 5)
    done = render(page, tmp_path / "film.mp4", f"{WIDTH}x{HEIGHT}", 0.4, "--fps", 10)
    assert (done.returncode, done.stderr) == (0, "")
    assert [bool(frame.min() > 250) for frame in frames(tmp_path / "film.mp4")] == [False, False, True, True]


@draws
def test_a_video_that_the_page_puts_away_is_no_trouble(tmp_path):
    page = IN_THE_PAGE + "<script>setTimeout(() => { clip.pause(); clip.src = '' }, 400)</script>"
    assert footage_shown(tmp_path, page, 0.6)[:4] == [0, 1, 2, 3]


@draws
@pytest.mark.parametrize("cover", ((), ("-f", "lavfi", "-i", "color=red:s=64x64:d=0.04", "-map", "0", "-map", "1",
                                        "-c:v", "png", "-disposition:v", "attached_pic")),
                         ids=("plain", "with-a-cover"))
def test_a_page_that_follows_a_sound_follows_the_films_clock(tmp_path, cover):
    voice = tone(tmp_path / "voice.wav", 2)
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(voice), *cover, str(tmp_path / "voice.mp3")], check=True)
    page = page_in(tmp_path, f"""<body style="margin:0;background:#000"><audio id=voice src=voice.mp3 autoplay></audio>
        <div id=box style="position:absolute;width:20px;height:160px;background:#fff"></div><script>
        requestAnimationFrame(function step() {{
          box.style.left = voice.currentTime * {SPEED} + "px"; requestAnimationFrame(step) }})</script>""")
    done = render(page, tmp_path / "film.mp4", f"{WIDTH}x{HEIGHT}", 1, "--fps", 10)
    assert (done.returncode, done.stderr) == (0, "")
    lefts = [int(np.argmax(frame[80] > 128)) for frame in frames(tmp_path / "film.mp4")]
    assert all(abs(left - number * SPEED / 10) <= 2 for number, left in enumerate(lefts)), lefts


@draws
@pytest.mark.parametrize("video", ("<video src=broken.mp4 autoplay muted></video>",
                                   "<video autoplay muted><source src=broken.mp4></video>"), ids=("address", "source"))
def test_a_video_that_does_not_play_is_named_and_nothing_is_drawn(tmp_path, video):
    (tmp_path / "broken.mp4").write_text("no film")
    done = render(page_in(tmp_path, video), tmp_path / "film.mp4", "240x160", 600)
    assert done.returncode == 1 and not (tmp_path / "film.mp4").exists()
    assert f"not shown: {(tmp_path / 'broken.mp4').as_uri()} (" in done.stderr


@draws
def test_a_video_too_long_to_copy_is_refused(tmp_path):
    gray_video(tmp_path / "clip.mp4", [0] * (film.FOOTAGE_S + 60), rate=1)
    done = render(page_in(tmp_path, "<video src=clip.mp4 autoplay muted></video>"), tmp_path / "film.mp4", "240x160", 1)
    assert done.returncode == 1 and "clip.mp4 is 11 minutes long: cut out what the page shows of it" in done.stderr


def test_the_copy_of_a_video_ends_with_the_drawing(tmp_path, monkeypatch):
    (tmp_path / "ffmpeg").write_text(f"#!/bin/sh\ntouch '{tmp_path}/began'; exec sleep 60\n")
    (tmp_path / "ffmpeg").chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    stop = threading.Event()
    with ThreadPoolExecutor() as pool:
        copying = pool.submit(film.Footage(str(tmp_path), stop).copy, (tmp_path / "clip.mp4").as_uri())
        while not (tmp_path / "began").exists():
            time.sleep(0.02)
        stop.set()
        with pytest.raises(InterruptedError):
            copying.result(timeout=5)


@draws
@pytest.mark.parametrize("script", (
    "(function again() { setTimeout(again, 0) })()",
    "(async () => { for (;;) await new Promise((done) => setTimeout(done)) })()",
), ids=("nested", "awaited"))
def test_a_timer_that_starts_itself_again_holds_no_frame_up(tmp_path, script):
    done = render(page_in(tmp_path, f"<script>{script}</script>"), tmp_path / "film.mp4", "240x160", 0.3, "--fps", 10)
    assert (done.returncode, done.stderr) == (0, "")


@draws
def test_a_stretch_is_drawn_as_the_whole_film_shows_it(tmp_path):
    page, whole, part = page_in(tmp_path, MOTIONS), tmp_path / "whole.mp4", tmp_path / "part.mp4"
    assert render(page, whole, f"{WIDTH}x{HEIGHT}", 1, "--fps", 10).returncode == 0
    assert render(page, part, f"{WIDTH}x{HEIGHT}", 1, "--fps", 10, "--from", 0.4, "--to", 0.7).returncode == 0
    drawn = frames(part)
    assert len(drawn) == 3
    assert np.abs(drawn.astype(int) - frames(whole)[4:7].astype(int)).mean() < 2


@draws
def test_chance_falls_the_same_way_in_every_drawing(tmp_path):
    """The frames come from several browsers, each of which runs the page by itself."""
    page = page_in(tmp_path, '<body style="margin:0"><script>document.body.style.background ='
                             '`rgb(${[1, 2, 3].map(() => Math.random() * 255)})`</script>')
    assert render(page, tmp_path / "film.mp4", f"{WIDTH}x{HEIGHT}", 0.8, "--fps", 10).returncode == 0
    drawn = frames(tmp_path / "film.mp4").astype(int)
    assert len(drawn) == 8 and np.abs(drawn - drawn[0]).max() <= 2


@draws
def test_what_nothing_moves_in_is_named(tmp_path):
    page = page_in(tmp_path, '<body style="margin:0;background:#000">'
                             '<script>setTimeout(() => { document.body.style.background = "#fff" }, 1400)</script>')
    done = render(page, tmp_path / "film.mp4", f"{WIDTH}x{HEIGHT}", 2, "--fps", 10)
    assert done.returncode == 0 and done.stdout.splitlines()[1:] == ["nothing moves from 0.0 to 1.4 s"]


@draws
@pytest.mark.parametrize("seconds, said",
                         ((2, ["the sound goes on for 1.5 s after the film and is cut off"]), (0.2, [])),
                         ids=("longer", "shorter"))
def test_the_sound_ends_with_the_film(tmp_path, seconds, said):
    out = tmp_path / "film.mp4"
    done = render(page_in(tmp_path, STILL), out, "240x160", 0.5, "--sound", tone(tmp_path / "sound.wav", seconds))
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines()[1:] == said
    assert abs(float(streams(out)["audio"]["duration"]) - 0.5) < 0.05


@draws
def test_a_page_that_is_not_as_it_was_written_is_not_drawn(tmp_path):
    """A film takes long to draw, so what is wrong from the start is said at once."""
    out = tmp_path / "film.mp4"
    page = page_in(tmp_path, '<img src="gone.png"><img src="https://example.invalid/far.png">'
                             '<script>throw new Error("broken on purpose")</script>')
    done = render(page, out, "240x160", 600)
    assert done.returncode == 1 and not out.exists() and "nothing was drawn" in done.stderr
    assert f"not loaded: {(tmp_path / 'gone.png').as_uri()}\n" in done.stderr
    assert "not loaded: https://example.invalid/far.png (no network here" in done.stderr
    assert any(line.startswith("script: ") and "broken on purpose" in line for line in done.stderr.splitlines())


@draws
def test_what_goes_wrong_in_the_middle_is_named_beside_the_film(tmp_path):
    out = tmp_path / "film.mp4"
    page = page_in(tmp_path, '<script>setTimeout(() => { throw new Error("broken later") }, 100)</script>')
    done = render(page, out, "240x160", 0.3)
    assert done.returncode == 1 and out.is_file()
    assert done.stderr.startswith("script: ") and "broken later" in done.stderr


@draws
def test_a_long_drawing_says_how_much_longer_it_takes(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(film, "TELL_S", 0)
    monkeypatch.setenv("SHELL_CHROMIUM", str(BROWSER))
    monkeypatch.setattr(sys, "argv", ["render-film", str(page_in(tmp_path, MOTIONS)), str(tmp_path / "film.mp4"),
                                      "240x160", "0.5"])
    assert film.main() == 0
    told, result = capsys.readouterr().out.splitlines()
    assert re.fullmatch(r"2 of 15 frames are drawn after \d+ s: about \d+ s more", told)
    assert result.startswith(str(tmp_path / "film.mp4"))


@draws
def test_a_page_gets_its_libraries_from_the_copy_on_this_machine(tmp_path):
    packages = tmp_path / "node_modules"
    for name, text in (("gsap/dist/gsap.min.js", "window.paint = color => { document.body.style.background = color }"),
                       ("three/build/three.module.js", "export const white = '#fff'")):
        file = packages / name
        file.parent.mkdir(parents=True)
        file.write_text(text)
    page = page_in(tmp_path, """<body style="margin:0;background:#000">
        <script src="https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/gsap.min.js"></script>
        <script type=importmap>{"imports":{"three":"https://unpkg.com/three@0.170/build/three.module.js"}}</script>
        <script type=module>import { white } from "three"; paint(white)</script>""")
    done = render(page, tmp_path / "film.mp4", "240x160", 0.2, libraries=packages)
    assert (done.returncode, done.stderr) == (0, "")
    assert frames(tmp_path / "film.mp4").min() > 250


@pytest.mark.parametrize("address, found", (
    ("https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js", True),
    ("https://cdn.jsdelivr.net/npm/gsap/dist/gsap.min.js", True),
    ("https://unpkg.com/gsap@3/dist/gsap.min.js", True),
    ("https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js", True),
    ("https://cdn.jsdelivr.net/npm/gsap@3/dist/gone.js", False),
    ("https://cdn.jsdelivr.net/npm/gsap@3/../../secret.js", False),
    ("https://example.org/gsap@3/dist/gsap.min.js", False),
))
def test_the_address_of_a_library_leads_into_the_copies_alone(tmp_path, monkeypatch, address, found):
    packages = tmp_path / "node_modules"
    (packages / "gsap/dist").mkdir(parents=True)
    (packages / "gsap/dist/gsap.min.js").write_text("library")
    (tmp_path / "secret.js").write_text("secret")
    monkeypatch.setattr(film, "LIBRARIES", packages)
    assert film.library(address) == (b"library" if found else None)


@pytest.mark.parametrize("address, reason", (
    ("https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/Gone.js",
     "the copy on this machine, three 0.180.0, has no such file"),
    ("https://cdn.jsdelivr.net/npm/pixi.js@8/dist/pixi.min.js", "no network here: save it beside the page"),
    ("https://example.org/far.png", "no network here: save it beside the page"),
))
def test_a_file_the_copy_lacks_is_told_from_one_of_the_web(tmp_path, monkeypatch, address, reason):
    (tmp_path / "three").mkdir()
    (tmp_path / "three/package.json").write_text('{"version": "0.180.0"}')
    monkeypatch.setattr(film, "LIBRARIES", tmp_path)
    assert film.why_absent(address) == reason


@draws
@pytest.mark.parametrize("page, out, size, seconds, options, message", (
    ("gone.html", "film.mp4", "240x160", 1, (), "gone.html does not exist"),
    ("page.html", "film.mp4", "240", 1, (), "give WIDTHxHEIGHT"),
    ("page.html", "film.mp4", "240x160", 1, ("--scale", 0), "a side has 2 to 4096 pixels"),
    ("page.html", "film.mp4", "240x160", 1, ("--scale", 20), "a side has 2 to 4096 pixels"),
    ("page.html", "film.gif", "240x160", 1, (), "convert it afterwards"),
    ("page.html", "film.mp4", "240x160", 0, (), "a film is up to"),
    ("page.html", "film.mp4", "240x160", 1, ("--from", 2), "outside the film"),
    ("page.html", "film.mp4", "240x160", 1, ("--fps", 5), "invalid choice"),
    ("page.html", "film.mp4", "240x160", 1, ("--sound", "gone.wav"), "gone.wav does not exist"),
    ("page.html", "film.mp4", "240x160", 1, ("--sound", "page.html"), "holds no sound"),
))
def test_a_film_that_cannot_be_made_leaves_no_file(tmp_path, monkeypatch, page, out, size, seconds, options, message):
    monkeypatch.chdir(tmp_path)
    page_in(tmp_path, STILL)
    done = render(page, out, size, seconds, *options)
    assert done.returncode != 0 and message in done.stderr
    assert [path.name for path in tmp_path.iterdir()] == ["page.html"]


@draws
def test_a_browser_that_does_not_run_is_said_and_the_earlier_film_stays(tmp_path):
    page, out = page_in(tmp_path, STILL), tmp_path / "film.mp4"
    out.write_text("the earlier film")
    done = render(page, out, "240x160", 1, browser="/usr/bin/true")
    assert done.returncode == 1 and done.stderr.startswith("render-film: ")
    assert out.read_text() == "the earlier film"
    assert "npx playwright install --only-shell chromium" in render(page, out, "240x160", 1, browser="").stderr
    assert sorted(path.name for path in tmp_path.iterdir()) == ["film.mp4", "page.html"]


@draws
@pytest.mark.parametrize("sent", (signal.SIGTERM, signal.SIGKILL, None),
                         ids=("asked-to-stop", "killed", "browser-gone"))
@pytest.mark.outside_a_sandbox("no process may look at the others there")
def test_neither_the_drawing_nor_its_browser_outlives_the_other(tmp_path, sent):
    folder = tmp_path / "scratch"
    folder.mkdir()

    def browsers():
        """The processes that keep their profile in the folder of this drawing."""
        return subprocess.run(["/usr/bin/pgrep", "-f", str(folder)], capture_output=True, text=True).stdout.split()

    def waits_for(answer, seconds=20):
        until = time.monotonic() + seconds
        while time.monotonic() < until and bool(browsers()) is not answer:
            time.sleep(0.2)
        return bool(browsers()) is answer

    environment = {**os.environ, "SHELL_CHROMIUM": str(BROWSER), "TMPDIR": str(folder)}
    drawing = subprocess.Popen([sys.executable, str(RENDER), str(page_in(tmp_path, MOTIONS)),
                                str(tmp_path / "film.mp4"), "1280x720", "600"],
                               env=environment, stderr=subprocess.PIPE, text=True)
    try:
        assert waits_for(True)
        if sent:
            drawing.send_signal(sent)
        else:
            subprocess.run(["/usr/bin/pkill", "-9", "-f", str(folder)])
        said = drawing.communicate(timeout=30)[1]
        assert drawing.returncode and (sent or "the browser ended" in said), said
        assert waits_for(False)
        assert not (tmp_path / "film.mp4").exists()
    finally:
        drawing.kill()
        subprocess.run(["/usr/bin/pkill", "-9", "-f", str(folder)])


@pytest.fixture
def sandbox(tmp_path_factory, monkeypatch, in_a_sandbox):
    """Runs a command in a job folder of its own, inside the sandbox; the folder is its ``job``."""
    if in_a_sandbox:
        pytest.skip(f"in a sandbox: {NO_NESTING}")
    base = tmp_path_factory.mktemp("workspace").resolve()
    root, job = base / "root", base / "root/.agent/20260101-job"
    job.mkdir(parents=True)
    (base / "layout.json").write_text(json.dumps({**plugin.workspace_layout.DEFAULT, "root": str(root),
                                                  "areas": [{"name": "Projects"}]}))
    monkeypatch.setenv("DESK_TOOLS_LAYOUT_FILE", str(base / "layout.json"))
    monkeypatch.delenv("WORKSPACES_ROOT", raising=False)
    monkeypatch.setenv("HERMES_HOME", str(base / "home"))
    monkeypatch.setenv("HERMES_LOCAL", str(base / "local"))
    monkeypatch.setattr(plugin.sandbox_shell, "CHROMIUM_CACHE", BROWSER_CACHE)
    monkeypatch.setattr(plugin, "OWN_CACHE", f"{plugin.OWN_CACHE}.test-{os.getpid()}")
    cache = Path(os.confstr(plugin.SYSTEM_CACHES), plugin.OWN_CACHE)
    environment = plugin.JobShellProvider([]).create_environment(cwd=str(job), timeout=100)
    yield types.SimpleNamespace(job=job, run=environment.execute, cache=cache)
    environment.cleanup()
    shutil.rmtree(cache, ignore_errors=True)


@draws
@in_macos
def test_a_film_is_drawn_inside_the_sandbox(sandbox):
    job = sandbox.job
    library = plugin.page_libraries() / "gsap/dist/gsap.min.js"
    library.parent.mkdir(parents=True)
    library.write_text("document.body.style.background = '#fff'")
    gray_video(job / "clip.mp4", [200] * 5)
    page_in(job, '<body style="margin:0"><script src="https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js"></script>'
                 '<video src="clip.mp4" autoplay muted style="position:absolute;right:0;top:0"></video>')
    done = sandbox.run("render-film page.html film.mp4 240x160 0.5 --fps 10 && film-sheet film.mp4 sheet.png")
    assert done["returncode"] == 0, done["output"]
    assert "240x160 10 fps 0.50 s" in done["output"] and (job / "sheet.png").is_file()
    drawn = frames(job / "film.mp4")
    assert len(drawn) == 5 and drawn[2][80, 20] > 250 and abs(int(drawn[2][30, 210]) - 200) <= 4


@draws
@in_macos
@pytest.mark.skipif(platform.machine() != "arm64", reason="the rule names the graphics processor of Apple's own chips")
def test_the_graphics_processor_draws_inside_the_sandbox(sandbox):
    """Without it a lit scene takes a second a frame, and without a cache every film waits for the same shaders. The
    page tells who draws it by what its script throws."""
    page_in(sandbox.job, """<canvas id=drawing></canvas><script>
        const by = drawing.getContext("webgl2"), who = by.getExtension("WEBGL_debug_renderer_info");
        setTimeout(() => { throw new Error("drawn by " + by.getParameter(who.UNMASKED_RENDERER_WEBGL)) })</script>""")
    done = sandbox.run("render-film page.html film.mp4 240x160 0.1")
    assert "Metal" in done["output"].partition("drawn by ")[2], done["output"]
    assert any(file.stat().st_size for file in sandbox.cache.rglob("*") if file.is_file())
