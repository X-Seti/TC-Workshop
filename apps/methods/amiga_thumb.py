#this belongs in apps/methods/amiga_thumb.py - Version: 1
# X-Seti - November 17 2026 - TC Workshop - Amiga Icon Thumbnailer.

"""
Amiga Icon Thumbnailer - desktop thumbnailer: png of a file's .info icon for KDE and other file managers.
Usage: amiga_thumb.py input output size
"""

##Methods list -
# main
# render

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QImage, QPainter


def render(img: QImage, size: int) -> QImage: #vers 1
    """Icon scaled in whole steps, centred on a transparent square."""
    k = max(1, size // max(img.width(), img.height(), 1))
    big = img.scaled(img.width() * k, img.height() * k, Qt.AspectRatioMode.KeepAspectRatio,
                     Qt.TransformationMode.FastTransformation)
    if max(big.width(), big.height()) > size:
        big = big.scaled(QSize(size, size), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    out = QImage(size, size, QImage.Format.Format_ARGB32)
    out.fill(0)
    p = QPainter(out)
    p.drawImage((size - big.width()) // 2, (size - big.height()) // 2, big)
    p.end()
    return out


def main(argv: list) -> int: #vers 1
    """Exit 1 when the file has no .info icon, so the file manager keeps its own thumbnail."""
    if len(argv) < 3:
        return 2
    src, dst = argv[1], argv[2]
    size = int(argv[3]) if len(argv) > 3 else 128
    from apps.methods import amiga_info
    info = src if src.lower().endswith(".info") else src + ".info"
    if not os.path.isfile(info):
        return 1
    img = amiga_info.load_info(info)
    if img is None:
        return 1
    return 0 if render(img, size).save(dst, "PNG") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
