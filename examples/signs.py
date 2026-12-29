"""Read a single K++ or RD24 bitmap using the two projects' conventions.

Pure reference functions operate on row-major RGBA bytes. The optional CLI uses
Pillow to open a local asset. It never installs, converts or saves an image.
"""
import argparse
from pathlib import Path


def effective(request, k_ok, rd_ok):
    """Resolve one position without mutating its request or any other position."""
    if request in ("auto", "k++"):
        return "k++" if k_ok else "text"
    if request == "rd24":
        return "rd24" if rd_ok else "text"
    if request in ("off", "text"):
        return request
    raise ValueError("unknown sign request")


def pixel_reader(size, rgba):
    width, height = size
    if width < 1 or height < 1 or len(rgba) != width * height * 4:
        raise ValueError("expected tightly packed RGBA8")

    def read(x, y):
        if not (0 <= x < width and 0 <= y < height):
            raise IndexError((x, y))
        start = 4 * (y * width + x)
        return rgba[start:start + 4]

    return read


def krueger_rows(size, rgba):
    """Return inclusive x bounds and the rows to mask in the lower control gap."""
    if size not in ((128, 32), (256, 64)):
        raise ValueError("unsupported Krueger container")
    width, height = size
    read = pixel_reader(size, rgba)
    _, _, b, a = read(width - 1, height - 1)
    if not b or not a:
        raise ValueError("missing Krueger corner marker")
    scale = width // 128
    lo, hi = 25 * scale, 30 * scale - 1

    def blue(x, y):
        r, g, b, _ = read(x, y)
        return r <= 15 and g <= 15 and 88 <= b <= 142

    rows = [y for y in range(height // 2, height)
            if all(blue(x, y) for x in (lo, (lo + hi) // 2, hi))]
    return lo, hi, rows


def rd_lengths(size, rgba):
    """Return the two declared widths BEFORE the renderer's 220-column cap."""
    if size != (256, 64):
        raise ValueError("expected RD24 256x64")
    read = pixel_reader(size, rgba)
    if not read(255, 63)[3]:
        raise ValueError("transparent RD24 corner")
    pair = []
    for x in (43, 75):
        r, g, b, _ = read(x, 55)
        if r or g or b > 224:
            raise ValueError(f"bad RD24 length marker at ({x},55)")
        pair.append(b)
    if not any(pair):
        raise ValueError("both RD24 strips empty")
    return tuple(pair)


def rd_frame(size, rgba, tick=0, side=False):
    """Boolean mask at completed scrolling step tick. No engine timing or colour."""
    if not isinstance(tick, int) or tick < 0:
        raise ValueError("tick must be a nonnegative integer")
    left, right = (min(w, 220) for w in rd_lengths(size, rgba))
    read = pixel_reader(size, rgba)

    def band(w, y):
        for x in range(64):
            if w <= 64:
                col = x - (64 - w) // 2
            else:
                col = (x - 10 + 2 * tick) % (w + 14)
            yield 0 <= col < w and read(32 + col, y)[0] > 127

    rows = []
    for y in range(24):
        row = [] if side else list(band(left, y))
        row.extend(read(23 - y, x)[0] > 127 for x in range(48))
        row.extend(band(right, y + 24))
        rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["k++", "rd24"])
    parser.add_argument("image", type=Path)
    parser.add_argument("--tick", type=int, default=0, help="completed RD24 scroll steps")
    parser.add_argument("--side", action="store_true", help="crop RD24 to number and right strip")
    args = parser.parse_args()
    try:
        from PIL import Image
        with Image.open(args.image) as im:
            if im.size not in ((128, 32), (256, 64)):
                parser.error("unsupported dimensions")
            size, data = im.size, im.convert("RGBA").tobytes()
        if args.kind == "k++":
            if args.side or args.tick:
                parser.error("--side and --tick apply to RD24")
            print("K++", size, "control gap (first x, last x, rows)", krueger_rows(size, data))
        else:
            widths = rd_lengths(size, data)
            print("RD24 declared", widths, "rendered", tuple(min(w, 220) for w in widths))
            for row in rd_frame(size, data, args.tick, args.side):
                print("".join("#" if dot else "." for dot in row))
    except (ImportError, OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
