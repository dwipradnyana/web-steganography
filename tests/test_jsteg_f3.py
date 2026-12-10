import io

import pytest
from jsteg_f3 import Decoder, Encoder


@pytest.mark.parametrize("message", ["A", "Halo, ini pesan rahasia!\nBaris kedua."])
def test_embed_then_extract(cover, message):
    stego = io.BytesIO()
    Encoder(cover, 50, stego).write(message)

    out = io.StringIO()
    Decoder(stego.getvalue(), out).read()

    assert out.getvalue() == message


def test_tall_portrait_image(cover):
    stego = io.BytesIO()
    Encoder(cover.resize((33, 150)), 50, stego).write("portrait")

    out = io.StringIO()
    Decoder(stego.getvalue(), out).read()

    assert out.getvalue() == "portrait"
