"""Generate procedural 512x512 PBR PNG textures using NumPy + zlib (no third-party images)."""
import hashlib
import json
import struct
import zlib
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent.parent / "textures"
OUT.mkdir(parents=True, exist_ok=True)


def write_png_rgba(path: Path, rgba: np.ndarray) -> dict:
    h, w, c = rgba.shape
    assert c == 4 and rgba.dtype == np.uint8
    raw = b"".join(b"\x00" + rgba[y].tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    path.write_bytes(png)
    return {
        "file": path.name,
        "width": w,
        "height": h,
        "bytes": len(png),
        "sha256": hashlib.sha256(png).hexdigest(),
    }


def write_gray_png(path: Path, gray: np.ndarray) -> dict:
    g = np.clip(gray, 0, 255).astype(np.uint8)
    rgba = np.stack([g, g, g, np.full_like(g, 255)], axis=-1)
    return write_png_rgba(path, rgba)


def value_noise(h: int, w: int, scale: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    gh = max(2, int(h / scale) + 2)
    gw = max(2, int(w / scale) + 2)
    grid = rng.random((gh, gw), dtype=np.float32)
    ys = np.linspace(0, gh - 2, h, dtype=np.float32)
    xs = np.linspace(0, gw - 2, w, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32)[:, None]
    x0 = np.floor(xs).astype(np.int32)[None, :]
    fy = (ys - y0[:, 0])[:, None]
    fx = (xs - x0[0, :])[None, :]
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)
    v00 = grid[y0, x0]
    v10 = grid[y0, x0 + 1]
    v01 = grid[y0 + 1, x0]
    v11 = grid[y0 + 1, x0 + 1]
    return (v00 * (1 - fx) + v10 * fx) * (1 - fy) + (v01 * (1 - fx) + v11 * fx) * fy


def fbm(h: int, w: int, seed: int, base_scale: float = 64.0) -> np.ndarray:
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    s = base_scale
    for i in range(4):
        acc += amp * value_noise(h, w, max(2.0, s), seed + i * 31)
        norm += amp
        amp *= 0.5
        s *= 0.5
    return acc / norm


def make_wood(name: str, base_rgb: tuple, dark_rgb: tuple, seed: int, size: int = 512, edge_wear: bool = True):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    n1 = fbm(size, size, seed, 72.0)
    n2 = fbm(size, size, seed + 7, 16.0)
    rings = np.sin((x * 18.0 + n1 * 3.8 + np.sin(y * np.pi * 2.0) * 0.4) * np.pi) * 0.5 + 0.5
    fibers = np.sin((x * 140.0 + n2 * 8.0) * np.pi) * 0.5 + 0.5
    grain = 0.65 * rings + 0.35 * fibers
    plank_seam = np.exp(-((np.abs(((x * 3.0) % 1.0) - 0.5) - 0.5) ** 2) / 0.00018)
    stain = fbm(size, size, seed + 99, 96.0)
    weather = (1.0 - np.clip(y * 3.2, 0.0, 1.0)) * 0.35 if edge_wear else 0.0
    mix = np.clip(grain * 0.55 + stain * 0.25 + plank_seam * 0.45 + weather, 0.0, 1.0)
    rgb = np.zeros((size, size, 3), dtype=np.float32)
    for ch in range(3):
        rgb[:, :, ch] = (base_rgb[ch] * (1.0 - mix) + dark_rgb[ch] * mix) * 255.0
    rgba = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), np.full((size, size), 255, dtype=np.uint8)])
    rough = np.clip((0.58 + 0.26 * mix + 0.10 * fibers) * 255.0, 0, 255)
    return [
        write_png_rgba(OUT / f"{name}_albedo.png", rgba),
        write_gray_png(OUT / f"{name}_rough.png", rough),
    ]


def make_urushi(size: int = 512):
    n1 = fbm(size, size, 201, 48.0)
    n2 = fbm(size, size, 209, 12.0)
    wear = np.clip((n1 - 0.58) * 3.2, 0.0, 1.0)
    base = np.array([0.045, 0.028, 0.022], dtype=np.float32)
    under = np.array([0.16, 0.065, 0.032], dtype=np.float32)
    rgb = (base[None, None, :] * (1.0 - wear[:, :, None]) + under[None, None, :] * wear[:, :, None]) * (0.9 + 0.2 * n2[:, :, None])
    rgba = np.dstack([np.clip(rgb * 255.0, 0, 255).astype(np.uint8), np.full((size, size), 255, dtype=np.uint8)])
    rough = np.clip((0.20 + 0.35 * wear + 0.08 * n2) * 255.0, 0, 255)
    return [
        write_png_rgba(OUT / "urushi_black_albedo.png", rgba),
        write_gray_png(OUT / "urushi_black_rough.png", rough),
    ]


def make_iron(size: int = 512):
    hammer = fbm(size, size, 303, 18.0)
    ox = fbm(size, size, 317, 64.0)
    base = np.array([0.09, 0.09, 0.095], dtype=np.float32)
    rust = np.array([0.16, 0.10, 0.07], dtype=np.float32)
    m = np.clip((ox - 0.55) * 2.1, 0.0, 1.0)
    rgb = (base[None, None, :] * (1.0 - m[:, :, None]) + rust[None, None, :] * m[:, :, None]) * (0.75 + 0.45 * hammer[:, :, None])
    rgba = np.dstack([np.clip(rgb * 255.0, 0, 255).astype(np.uint8), np.full((size, size), 255, dtype=np.uint8)])
    rough = np.clip((0.38 + 0.28 * hammer + 0.22 * m) * 255.0, 0, 255)
    return [
        write_png_rgba(OUT / "iron_patina_albedo.png", rgba),
        write_gray_png(OUT / "iron_patina_rough.png", rough),
    ]


def make_odoshi(size: int = 512):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    cord = np.sin((x * 48.0 + np.sin(y * 160.0) * 0.4) * np.pi) * 0.5 + 0.5
    tier = ((y * 14.0) % 1.0)
    shadow = np.clip(1.0 - np.exp(-tier * 8.0) * 0.55, 0.35, 1.0)
    weft = 0.8 + 0.2 * (np.sin(y * 220.0 * np.pi) * 0.5 + 0.5)
    noise = fbm(size, size, 405, 48.0)
    navy = np.array([0.075, 0.115, 0.235], dtype=np.float32)
    highlight = np.array([0.15, 0.21, 0.38], dtype=np.float32)
    lace_mask = (np.sin(x * 26.0 * np.pi) > -0.35).astype(np.float32)
    lacquer = np.array([0.05, 0.04, 0.038], dtype=np.float32)
    thread = navy[None, None, :] * (1.0 - 0.5 * cord[:, :, None]) + highlight[None, None, :] * (0.5 * cord[:, :, None])
    col = (lacquer[None, None, :] * (1.0 - lace_mask[:, :, None]) + thread * lace_mask[:, :, None]) * shadow[:, :, None] * weft[:, :, None] * (0.88 + 0.22 * noise[:, :, None])
    rgba = np.dstack([np.clip(col * 255.0, 0, 255).astype(np.uint8), np.full((size, size), 255, dtype=np.uint8)])
    rough = np.clip((0.72 * lace_mask + 0.28 * (1.0 - lace_mask) + 0.1 * (1.0 - cord)) * 255.0, 0, 255)
    return [
        write_png_rgba(OUT / "odoshi_navy_albedo.png", rgba),
        write_gray_png(OUT / "odoshi_navy_rough.png", rough),
    ]


def make_hemp(size: int = 512):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    warp = np.sin(x * 180.0 * np.pi) * 0.5 + 0.5
    weft = np.sin(y * 180.0 * np.pi) * 0.5 + 0.5
    weave = 0.5 * warp + 0.5 * weft
    n = fbm(size, size, 511, 40.0)
    base = np.array([0.09, 0.11, 0.16], dtype=np.float32)
    hi = np.array([0.16, 0.19, 0.26], dtype=np.float32)
    rgb = (base[None, None, :] * (1.0 - weave[:, :, None]) + hi[None, None, :] * weave[:, :, None]) * (0.82 + 0.30 * n[:, :, None])
    rgba = np.dstack([np.clip(rgb * 255.0, 0, 255).astype(np.uint8), np.full((size, size), 255, dtype=np.uint8)])
    return [write_png_rgba(OUT / "hemp_indigo_albedo.png", rgba)]


def make_rattan(size: int = 256):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    strip = np.sin(y * 48.0 * np.pi) * 0.5 + 0.5
    n = fbm(size, size, 612, 32.0)
    c1 = np.array([0.62, 0.45, 0.22], dtype=np.float32)
    c2 = np.array([0.36, 0.24, 0.10], dtype=np.float32)
    rgb = (c2[None, None, :] * (1.0 - strip[:, :, None]) + c1[None, None, :] * strip[:, :, None]) * (0.85 + 0.25 * n[:, :, None])
    rgba = np.dstack([np.clip(rgb * 255.0, 0, 255).astype(np.uint8), np.full((size, size), 255, dtype=np.uint8)])
    return [write_png_rgba(OUT / "rattan_wrap_albedo.png", rgba)]


def make_brass(size: int = 256):
    n1 = fbm(size, size, 701, 48.0)
    n2 = fbm(size, size, 719, 12.0)
    c1 = np.array([0.74, 0.56, 0.24], dtype=np.float32)
    c2 = np.array([0.42, 0.31, 0.14], dtype=np.float32)
    m = np.clip(n1 * 0.7 + n2 * 0.3, 0.0, 1.0)
    rgb = c1[None, None, :] * (1.0 - m[:, :, None] * 0.55) + c2[None, None, :] * (m[:, :, None] * 0.55)
    rgba = np.dstack([np.clip(rgb * 255.0, 0, 255).astype(np.uint8), np.full((size, size), 255, dtype=np.uint8)])
    rough = np.clip((0.26 + 0.30 * m) * 255.0, 0, 255)
    return [
        write_png_rgba(OUT / "brass_aged_albedo.png", rgba),
        write_gray_png(OUT / "brass_aged_rough.png", rough),
    ]


def main():
    records = []
    records.extend(make_wood("wood_aged", (0.46, 0.29, 0.15), (0.17, 0.095, 0.042), 101, 512, True))
    records.extend(make_wood("wood_stock", (0.28, 0.14, 0.065), (0.10, 0.048, 0.022), 151, 512, False))
    records.extend(make_urushi(512))
    records.extend(make_iron(512))
    records.extend(make_odoshi(512))
    records.extend(make_hemp(512))
    records.extend(make_rattan(256))
    records.extend(make_brass(256))
    (OUT / "textures-manifest.json").write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Generated {len(records)} procedural textures, total bytes={sum(r['bytes'] for r in records)}")


if __name__ == "__main__":
    main()
