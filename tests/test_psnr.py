import math

import pytest
from PIL import Image

from psnr import compare


def test_known_values():
    black, gray = Image.new("RGB", (8, 8)), Image.new("RGB", (8, 8), (10, 10, 10))
    # Selisih 10 di semua piksel: MSE 100, PSNR 10*log10(255^2/100).
    # Kedua arah harus sama; versi lama overflow di uint8.
    for pair in ((black, gray), (gray, black)):
        mse, psnr = compare(*pair)
        assert mse == 100
        assert psnr == pytest.approx(28.1308, abs=1e-4)


def test_identical_images():
    image = Image.new("RGB", (8, 8), "red")
    assert compare(image, image) == (0, math.inf)


def test_different_sizes_are_rejected():
    with pytest.raises(ValueError):
        compare(Image.new("RGB", (8, 8)), Image.new("RGB", (8, 9)))
