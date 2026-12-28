"""film-sheet: which frames it lays out, and what it measures of a film whose every fault was put there."""

from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest

np = pytest.importorskip("numpy")
Image = pytest.importorskip("PIL.Image")

SHEET = Path(__file__).resolve().parents[1] / "bin" / "film-sheet"
pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")

RATE = 10
WIDTH, HEIGHT = 320, 180
RED, BLUE, BLACK = (200, 0, 0), (0, 0, 200), (0, 0, 0)


def ground(color):
    return np.full((HEIGHT, WIDTH, 3), color, np.uint8)


def moving(color, count, step=12):
    """A white box that goes to the right on a ground of one color."""
    for number in range(count):
        frame = ground(color)
        frame[60:120, number * step % 260:number * step % 260 + 60] = 255
        yield frame


def film(path, frames, sound=None):
    """Writes the frames as a film, with ``sound`` as an expression of ffmpeg's ``aevalsrc``."""
    frames = list(frames)
    height, width, _ = frames[0].shape
    argv = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
            "-r", str(RATE), "-i", "-"]
    if sound:
        argv += ["-f", "lavfi", "-t", str(len(frames) / RATE), "-i", f"aevalsrc={sound}:s=48000", "-c:a", "aac"]
    subprocess.run([*argv, "-pix_fmt", "yuv420p", "-c:v", "libx264", str(path)],
                   input=b"".join(frame.tobytes() for frame in frames), check=True)
    return path


def sheet(*args):
    return subprocess.run([sys.executable, str(SHEET), *map(str, args)], capture_output=True, text=True, timeout=120)


def told(done):
    """What it says of the film, by the words each line begins with."""
    assert done.returncode == 0, done.stderr
    return done.stdout.splitlines()[1:]


def test_a_film_is_measured(tmp_path):
    path = film(tmp_path / "film.mp4", (*moving(RED, 10), *moving(BLUE, 10), *[ground(BLACK)] * 2, *moving(BLUE, 5),
                                        *[ground(RED)] * 15), sound=r"0.5*sin(2*PI*440*t)*lt(t\,2)")
    size, *lines = told(sheet(path, tmp_path / "sheet.png"))
    assert size.startswith("320x180 10 fps 4.20 s, ") and size.endswith(" MB, with sound")
    assert lines[:3] == ["the picture changes at once at 1.00, 2.00, 2.20, 2.70 s", "nothing moves from 2.70 to 4.20 s",
                         "black from 2.00 to 2.20 s"]
    assert re.fullmatch(r"sound -1\d\.\d LUFS, peak -\d\.\d dBTP", lines[3])
    assert lines[4].startswith("silent from 2.0") and lines[4].endswith(" to 4.20 s")


def test_a_film_without_a_fault_says_none(tmp_path):
    assert len(told(sheet(film(tmp_path / "film.mp4", moving(RED, 20)), tmp_path / "sheet.png"))) == 1


def test_a_frame_between_two_regular_ones_counts(tmp_path):
    """A phone and a screen recorder write as many frames as they get, so a rate on average hides one that stood
    briefly."""
    for name, color in (("red", RED), ("black", BLACK), ("blue", BLUE)):
        Image.fromarray(ground(color)).save(tmp_path / f"{name}.png")
    held = (("red", 2), ("black", 0.04), ("blue", 2), ("blue", 0.04))
    (tmp_path / "list.txt").write_text("".join(f"file {name}.png\nduration {seconds}\n" for name, seconds in held))
    path = tmp_path / "film.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "concat", "-i", str(tmp_path / "list.txt"), "-fps_mode", "vfr",
                    "-pix_fmt", "yuv420p", "-c:v", "libx264", str(path)], check=True)
    cuts, rests, black = told(sheet(path, tmp_path / "sheet.png"))[1:]
    assert cuts == "the picture changes at once at 2.00, 2.04 s" and black == "black from 2.00 to 2.04 s"
    assert rests.startswith("nothing moves from 0.00 to 2.00, 2.04 to 4.0")


def test_a_film_that_breaks_off_is_said_to(tmp_path):
    """The file of a download that was cut short still tells the whole length."""
    path = tmp_path / "film.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(film(tmp_path / "whole.mp4", moving(RED, 40))), "-c", "copy",
                    "-movflags", "+faststart", str(path)], check=True)
    path.write_bytes(path.read_bytes()[:path.stat().st_size * 3 // 4])
    size, *lines = told(sheet(path, tmp_path / "sheet.png"))
    assert "4.00 s" in size and any(line.startswith("not all of it can be read: ") for line in lines)


def test_a_slow_move_is_no_rest(tmp_path):
    path = film(tmp_path / "film.mp4", moving(RED, 40, step=1))
    assert not [line for line in told(sheet(path, tmp_path / "sheet.png")) if "nothing moves" in line]


def test_a_fast_move_is_no_cut(tmp_path):
    path = film(tmp_path / "film.mp4", moving(RED, 20, step=80))
    assert not [line for line in told(sheet(path, tmp_path / "sheet.png")) if "at once" in line]


@pytest.mark.parametrize("options, colors", (
    (("--every", 1), [RED, BLUE, RED]),
    (("--from", 1, "--to", 2, "--every", 0.5), [BLUE, BLUE]),
    (("--from", 1.9, "--to", 2.2, "--every", 0.1), [BLUE, RED, RED]),
), ids=("whole", "stretch", "close"))
def test_the_frames_are_those_of_their_seconds(tmp_path, options, colors):
    path = film(tmp_path / "film.mp4", [*[ground(RED)] * 10, *[ground(BLUE)] * 10, *[ground(RED)] * 10])
    assert sheet(path, tmp_path / "sheet.png", *options, "--columns", 1).returncode == 0
    with Image.open(tmp_path / "sheet.png") as drawn:
        width, height = drawn.size
        tile = (height + 6) // len(colors)
        assert width == 1920 and height == tile * len(colors) - 6
        found = [drawn.getpixel((width - 20, tile * number + tile // 2)) for number in range(len(colors))]
    close = (max(abs(one - other) for one, other in zip(got, wanted)) < 12 for got, wanted in zip(found, colors))
    assert all(close), found


def test_a_tall_film_has_more_frames_in_a_row(tmp_path):
    tall = film(tmp_path / "tall.mp4", [np.rot90(frame) for frame in moving(RED, 30)])
    told(sheet(tall, tmp_path / "tall.png", "--every", 0.1, "--to", 1))
    with Image.open(tmp_path / "tall.png") as drawn:
        width, height = drawn.size
    assert width <= 1920 and height < 2 * ((width // 8) * 16 / 9 + 26 + 6)


def test_a_film_turned_by_its_file_is_laid_out_as_it_is_seen(tmp_path):
    film(tmp_path / "wide.mp4", moving(RED, 5))
    subprocess.run(["ffmpeg", "-v", "error", "-display_rotation", "90", "-i", str(tmp_path / "wide.mp4"), "-c", "copy",
                    str(tmp_path / "turned.mp4")], check=True)
    assert told(sheet(tmp_path / "turned.mp4", tmp_path / "sheet.png"))[0].startswith("180x320 ")


@pytest.mark.parametrize("name, options, message", (
    ("gone.mp4", (), "gone.mp4 does not exist"),
    ("notes.txt", (), "holds no film"),
    ("film.mp4", ("--from", 9), "2.00 s long"),
    ("film.mp4", ("--from", 1, "--to", 0.5), "lies outside"),
), ids=("missing", "no-film", "after-the-end", "backwards"))
def test_what_cannot_be_laid_out_is_said(tmp_path, name, options, message):
    film(tmp_path / "film.mp4", moving(RED, 20))
    (tmp_path / "notes.txt").write_text("no film")
    done = sheet(tmp_path / name, tmp_path / "sheet.png", *options)
    assert done.returncode == 1 and message in done.stderr
    assert not (tmp_path / "sheet.png").exists()


def test_more_frames_than_can_be_looked_at_are_refused(tmp_path):
    path = film(tmp_path / "film.mp4", moving(RED, 80))
    done = sheet(path, tmp_path / "sheet.png", "--every", 0.1)
    assert done.returncode == 1 and "80 frames are too many" in done.stderr
