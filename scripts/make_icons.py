import struct
import zlib
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
ICON_DIR = ROOT / "frontend" / "public" / "icons"
ICON_DIR.mkdir(parents=True, exist_ok=True)

def png(size: int, path: Path) -> None:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff)
    pixels = bytearray()
    inner = size // 3
    inset = (size - inner) // 2
    for y in range(size):
        pixels.append(0)
        for x in range(size):
            inside = inset <= x < inset + inner and inset <= y < inset + inner
            pixels.extend((255, 255, 255, 255) if inside else (21, 94, 58, 255))
    raw = bytes(pixels)
    body = b"\x89PNG\r\n\x1a\n"
    body += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    body += chunk(b"IDAT", zlib.compress(raw, 9))
    body += chunk(b"IEND", b"")
    path.write_bytes(body)

png(192, ICON_DIR / "icon-192.png")
png(512, ICON_DIR / "icon-512.png")
manifest = {
    "name": "Khet-OS",
    "short_name": "Khet-OS",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#F6F5F0",
    "theme_color": "#155E3A",
    "icons": [
        {"src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
    ],
}
(ROOT / "frontend" / "public" / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
