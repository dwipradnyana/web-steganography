import io

import pytest
from PIL import Image

from jsteg_f3 import Decoder, Encoder, MessageTooLong


def embed(image, message):
    stego = io.BytesIO()
    Encoder(image, 50, stego).write(message)
    return stego.getvalue()


def extract(stego):
    out = io.BytesIO()
    Decoder(stego, out).read()
    return out.getvalue()


@pytest.mark.parametrize("message", [
    b"A",
    b"Halo, ini pesan rahasia!\nBaris kedua.",
    "é ü 🔒 日本".encode("utf-8"),
    bytes(range(256))[:60],
])
def test_embed_then_extract(cover, message):
    assert extract(embed(cover, message)) == message


def test_tall_portrait_image(cover):
    assert extract(embed(cover.resize((33, 150)), b"portrait")) == b"portrait"


@pytest.mark.parametrize("mode", ["L", "RGBA", "CMYK", "P", "1"])
def test_non_rgb_images(cover, mode):
    assert extract(embed(cover.convert(mode), b"mode")) == b"mode"


def test_exif_orientation_is_applied(cover):
    source = io.BytesIO()
    exif = Image.Exif()
    exif[0x0112] = 6  # putar 90 derajat, seperti foto portrait dari HP
    cover.save(source, "JPEG", quality=95, exif=exif)
    stego = embed(Image.open(source), b"putar")
    assert Image.open(io.BytesIO(stego)).size == (48, 64)


def test_capacity_boundary(cover):
    """Semua panjang pesan harus utuh, atau ditolak: tidak boleh hilang diam-diam."""
    rejected = 0
    for length in range(1, 1200, 7):
        message = (b"pesan rahasia " * 100)[:length]
        try:
            stego = embed(cover, message)
        except MessageTooLong as error:
            assert 0 < error.capacity < length
            rejected += 1
        else:
            assert rejected == 0
            assert extract(stego) == message
    assert rejected > 0


def test_flat_image_has_no_capacity():
    with pytest.raises(MessageTooLong) as error:
        embed(Image.new("RGB", (64, 64), "white"), b"x")
    assert error.value.capacity == 0


def test_cover_is_the_same_jpeg_without_message(cover):
    """Pembanding tanpa pesan tidak boleh tergantung urutan pemanggilan."""
    before, after, stego = io.BytesIO(), io.BytesIO(), io.BytesIO()
    encoder = Encoder(cover, 50, stego)
    encoder.write_cover(before)
    encoder.write(b"pesan")
    encoder.write_cover(after)
    assert before.getvalue() == after.getvalue() != stego.getvalue()
    assert extract(stego.getvalue()) == b"pesan"


def test_capacity_estimate(cover):
    encoder = Encoder(cover, 50, io.BytesIO())
    encoder.write(b"x")
    capacity = encoder.capacity()
    embed(cover, (b"pesan rahasia " * 100)[:int(capacity * 0.9)])
    with pytest.raises(MessageTooLong):
        embed(cover, (b"pesan rahasia " * 100)[:int(capacity * 1.1)])
