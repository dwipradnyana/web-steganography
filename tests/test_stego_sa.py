import io
import random

import pytest
from PIL import Image

import stego_sa
from jsteg_f3 import Encoder, MessageTooLong
from psnr import compare


def embed(encoder, message, password="rahasia"):
    stego = io.BytesIO()
    stego_sa.embed(encoder, message, password, stego, random.Random(1))
    return stego.getvalue()


@pytest.fixture
def encoder(cover):
    return Encoder(cover, 50, io.BytesIO())


@pytest.mark.parametrize("message", [b"", b"A", "é 🔒 日本".encode(), bytes(range(196, 256))])
def test_embed_then_extract(encoder, message):
    assert stego_sa.extract(embed(encoder, message), "rahasia") == message


@pytest.mark.parametrize("size", [(32, 32), (33, 150), (150, 33), (97, 64)])
def test_image_sizes(cover, size):
    encoder = Encoder(cover.resize(size), 90, io.BytesIO())
    assert stego_sa.extract(embed(encoder, b"ok"), "rahasia") == b"ok"


@pytest.mark.parametrize("password", ["Rahasia", "rahasia ", "", "x"])
def test_wrong_password(encoder, password):
    stego = embed(encoder, b"pesan")
    with pytest.raises(stego_sa.MessageNotFound):
        stego_sa.extract(stego, password)


def test_not_a_stego_image(cover_jpg):
    for data in (cover_jpg, b"", b"bukan gambar"):
        with pytest.raises(stego_sa.MessageNotFound):
            stego_sa.extract(data, "rahasia")


def test_capacity_boundary(encoder):
    """Semua panjang pesan harus utuh, atau ditolak: tidak boleh hilang diam-diam."""
    capacity = stego_sa.capacity(encoder)
    rejected = 0
    for length in range(int(capacity * 0.9), int(capacity * 1.1), 4):
        message = random.Random(length).randbytes(length)
        try:
            stego = embed(encoder, message)
        except MessageTooLong as error:
            assert 0 < error.capacity < length
            rejected += 1
        else:
            assert stego_sa.extract(stego, "rahasia") == message
    assert rejected > 0


def test_flat_image_has_no_capacity():
    encoder = Encoder(Image.new("RGB", (64, 64), "white"), 50, io.BytesIO())
    with pytest.raises(MessageTooLong) as error:
        embed(encoder, b"x")
    assert error.value.capacity == 0


def test_annealing_finds_the_best_order():
    """Biaya = jumlah inversi, jadi urutan terbaiknya diketahui: 0..15 dengan biaya 1."""
    def objective(order):
        return 1 + sum(a > b for i, a in enumerate(order) for b in order[i + 1:])

    rng = random.Random(1)
    runs = [stego_sa.anneal(objective, rng) for _ in range(stego_sa.RESTARTS)]
    best = min(runs, key=lambda run: run.mse)
    assert best.start_mse > 30
    assert best.mse <= 3


def test_less_distortion_than_plain_f3():
    image = Image.effect_mandelbrot((256, 256), (-2, -1.5, 1, 1.5), 60).convert("RGB")
    plain, cover = io.BytesIO(), io.BytesIO()
    encoder = Encoder(image, 50, plain)
    message = b"pesan rahasia " * 5
    encoder.write(message)
    encoder.write_cover(cover)

    annealed = embed(encoder, message)

    plain_mse = compare(Image.open(cover), Image.open(plain))[0]
    annealed_mse = compare(Image.open(cover), Image.open(io.BytesIO(annealed)))[0]
    assert annealed_mse < plain_mse / 2
