import io

import pytest
from PIL import Image

from jsteg_f3 import Encoder
from psnr import compare


@pytest.mark.parametrize("quality", [50, 80, 95])
def test_quality_matches_pillow(quality):
    """Tabel kuantisasi di file harus sama dengan yang dipakai membagi koefisien.

    Gambarnya abu-abu karena Pillow merata-ratakan warna saat subsampling,
    sedangkan encoder ini mengambil satu dari empat piksel.
    """
    image = Image.radial_gradient("L").resize((64, 64)).convert("RGB")
    ours, pillow = io.BytesIO(), io.BytesIO()
    Encoder(image, quality, io.BytesIO()).write_cover(ours)
    image.save(pillow, "JPEG", quality=quality, subsampling=2)

    ours_psnr = compare(image, Image.open(ours))[1]
    pillow_psnr = compare(image, Image.open(pillow))[1]
    assert ours_psnr == pytest.approx(pillow_psnr, abs=0.5)
