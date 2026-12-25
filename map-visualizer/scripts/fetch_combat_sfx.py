"""Download Mixkit melee SFX and write trimmed 16-bit mono WAVs into public/sfx/.

Replaces the old procedural sine-wave placeholders in generate_sfx.py.
License: Mixkit Sound Effects Free License (commercial/personal use; credit optional).
https://mixkit.co/license/#sfxFree
"""

from __future__ import annotations

import struct
import tempfile
import urllib.request
from pathlib import Path

RATE_OUT = 44100
PEAK = 0.85
PAD_MS = 8
TAIL_MS = 30
FADE_MS = 40
ENERGY_LO = 0.04
ENERGY_HI = 0.97
MAX_MS = 340

# Mixkit active-storage ids. Preview/full WAV:
# https://assets.mixkit.co/active_storage/sfx/{id}/{id}.wav
SOURCES: dict[str, tuple[int, str]] = {
    "swing": (1506, "Sword blade swish"),
    "swing_2": (1487, "Dagger woosh"),
    "hit": (2764, "Fast sword hit in medieval battle"),
    "hit_2": (2794, "Heavy sword hit"),
    "miss": (2765, "Sword strikes armor"),
    "miss_2": (2799, "Metallic sword scrape"),
}


def _read_wav(blob: bytes) -> tuple[int, list[float]]:
    if blob[:4] != b"RIFF" or blob[8:12] != b"WAVE":
        raise ValueError("not a RIFF WAVE")
    pos = 12
    nch = rate = bits = 0
    raw = b""
    while pos + 8 <= len(blob):
        cid = blob[pos : pos + 4]
        size = struct.unpack_from("<I", blob, pos + 4)[0]
        chunk = blob[pos + 8 : pos + 8 + size]
        if cid == b"fmt ":
            _fmt, nch, rate, _br, _ba, bits = struct.unpack_from("<HHIIHH", chunk, 0)
        elif cid == b"data":
            raw = chunk
        pos += 8 + size
        if size % 2:
            pos += 1
    if not raw or nch < 1 or rate < 1:
        raise ValueError("missing fmt/data")
    samples: list[float] = []
    if bits == 16:
        count = len(raw) // 2
        packed = struct.unpack("<" + "h" * count, raw[: count * 2])
        samples = [s / 32768.0 for s in packed]
    elif bits == 24:
        for i in range(0, len(raw) - 2, 3):
            val = raw[i] | (raw[i + 1] << 8) | (raw[i + 2] << 16)
            if val & 0x800000:
                val -= 0x1000000
            samples.append(val / 8388608.0)
    else:
        raise ValueError(f"unsupported bits={bits}")
    if nch == 1:
        mono = samples
    else:
        mono = [
            sum(samples[i : i + nch]) / nch for i in range(0, len(samples) - nch + 1, nch)
        ]
    if rate == RATE_OUT:
        return rate, mono
    # Linear resample to 44.1 kHz if Mixkit ever ships another rate.
    ratio = RATE_OUT / rate
    out_len = int(len(mono) * ratio)
    out: list[float] = []
    for i in range(out_len):
        src = i / ratio
        lo = int(src)
        hi = min(lo + 1, len(mono) - 1)
        frac = src - lo
        out.append(mono[lo] * (1.0 - frac) + mono[hi] * frac)
    return RATE_OUT, out


def _trim(samples: list[float]) -> list[float]:
    total = sum(s * s for s in samples) or 1.0
    acc = 0.0
    start = 0
    end = len(samples) - 1
    for i, sample in enumerate(samples):
        acc += sample * sample
        if start == 0 and acc >= ENERGY_LO * total:
            start = i
        if acc >= ENERGY_HI * total:
            end = i
            break
    pad = int(RATE_OUT * PAD_MS / 1000)
    tail = int(RATE_OUT * TAIL_MS / 1000)
    start = max(0, start - pad)
    end = min(len(samples) - 1, end + tail)
    max_len = int(RATE_OUT * MAX_MS / 1000)
    if end - start + 1 > max_len:
        end = start + max_len - 1
    cut = samples[start : end + 1]
    fade = int(RATE_OUT * FADE_MS / 1000)
    if fade > 0 and len(cut) > fade:
        for i in range(fade):
            cut[-(i + 1)] *= i / fade
    peak = max((abs(s) for s in cut), default=0.0)
    if peak > 1e-6:
        scale = PEAK / peak
        cut = [max(-1.0, min(1.0, s * scale)) for s in cut]
    return cut


def _write_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = b"".join(
        struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples
    )
    with path.open("wb") as handle:
        handle.write(b"RIFF")
        handle.write(struct.pack("<I", 36 + len(frames)))
        handle.write(b"WAVEfmt ")
        handle.write(struct.pack("<IHHIIHH", 16, 1, 1, RATE_OUT, RATE_OUT * 2, 2, 16))
        handle.write(b"data")
        handle.write(struct.pack("<I", len(frames)))
        handle.write(frames)


def _download(sfx_id: int) -> bytes:
    url = f"https://assets.mixkit.co/active_storage/sfx/{sfx_id}/{sfx_id}.wav"
    req = urllib.request.Request(url, headers={"User-Agent": "tactical-engine-sfx/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        blob = resp.read()
    if blob[:4] != b"RIFF":
        raise RuntimeError(f"Mixkit {sfx_id} did not return a WAV ({blob[:80]!r})")
    return blob


def _write_license(out: Path) -> None:
    lines = [
        "Combat SFX from Mixkit (Sound Effects Free License).",
        "https://mixkit.co/license/#sfxFree",
        "Converted to 16-bit mono PCM, trimmed, and peak-normalized for the visualizer.",
        "",
        "Files:",
    ]
    for name, (sfx_id, title) in SOURCES.items():
        lines.append(
            f"  {name}.wav  —  {title}  (Mixkit #{sfx_id}, "
            f"https://assets.mixkit.co/active_storage/sfx/{sfx_id}/{sfx_id}.wav)"
        )
    (out / "LICENSE.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out = root / "public" / "sfx"
    cache = Path(tempfile.gettempdir()) / "combat-sfx"
    cache.mkdir(parents=True, exist_ok=True)
    for name, (sfx_id, title) in SOURCES.items():
        cached = cache / f"{sfx_id}.wav"
        if cached.exists() and cached.stat().st_size > 1000:
            blob = cached.read_bytes()
        else:
            print(f"download {sfx_id} {title}")
            blob = _download(sfx_id)
            cached.write_bytes(blob)
        _rate, samples = _read_wav(blob)
        trimmed = _trim(samples)
        dest = out / f"{name}.wav"
        _write_wav(dest, trimmed)
        ms = 1000 * len(trimmed) / RATE_OUT
        print(f"wrote {dest.name}  {ms:.0f} ms  ({title})")
    _write_license(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
