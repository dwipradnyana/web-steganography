import argparse
import math

import numpy as np
from PIL import Image, ImageOps


def compare(original, modified):
    """Return (MSE, PSNR in dB) of two images, over all RGB channels."""
    if original.size != modified.size:
        raise ValueError(f'Image sizes differ: {original.size} and {modified.size}')
    # float64: subtracting uint8 arrays wraps around and gives a wrong result.
    original = np.asarray(original.convert('RGB'), dtype=np.float64)
    modified = np.asarray(modified.convert('RGB'), dtype=np.float64)
    mse = float(np.mean((original - modified) ** 2))
    psnr = 10 * math.log10(255 ** 2 / mse) if mse else math.inf
    return mse, psnr


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('original')
    parser.add_argument('modified')
    args = parser.parse_args()
    mse, psnr = compare(*(
        ImageOps.exif_transpose(Image.open(path)) for path in (args.original, args.modified)))
    print(f'MSE: {mse:.4f}')
    print(f'PSNR: {psnr:.2f} dB')

# python psnr.py original.jpg stego.jpg
