import html
import io
import re

import pytest

MESSAGE = "Halo, ini pesan rahasia!"


def embed(client, image, message=MESSAGE, filename="foto.jpg"):
    return client.post("/embed", data={
        "file": (io.BytesIO(image), filename),
        "message": (io.BytesIO(message.encode()), "pesan.txt"),
    })


def extract(client, image, filename="stego.jpg"):
    return client.post("/extract", data={"file": (io.BytesIO(image), filename)})


def stego_url(response):
    match = re.search(r'id="stego-image"\s+src="([^"]+)"', response.text)
    assert match, "gambar stego tidak tampil"
    return html.unescape(match.group(1))


@pytest.mark.parametrize("path", ["/", "/embed", "/extract"])
def test_pages_open(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert 'role="alert"' not in response.text


def test_embed_download_extract(client, cover_jpg):
    response = embed(client, cover_jpg)
    url = stego_url(response)
    assert re.search(rf'<a\s+href="{re.escape(url)}"\s+download', response.text)

    image = client.get(url)
    assert image.status_code == 200
    assert image.mimetype == "image/jpeg"
    assert MESSAGE in extract(client, image.data).text


def test_same_filename_does_not_overwrite(client, cover_jpg):
    first = stego_url(embed(client, cover_jpg, "pesan satu"))
    second = stego_url(embed(client, cover_jpg, "pesan dua"))
    assert "pesan satu" in extract(client, client.get(first).data).text
    assert "pesan dua" in extract(client, client.get(second).data).text


def test_filename_cannot_escape_download_folder(client, cover_jpg, tmp_path):
    url = stego_url(embed(client, cover_jpg, filename="../../jahat.jpg"))
    assert client.get(url).status_code == 200
    assert [p.parent for p in tmp_path.rglob("*.jpg")] == [tmp_path / "download"]


def test_embed_errors_are_shown(client, cover_jpg):
    for response in (
        client.post("/embed", data={}),
        embed(client, cover_jpg, filename="foto.bmp"),
        embed(client, b"bukan gambar"),
    ):
        assert 'role="alert"' in response.text
        assert "Embed Message</h1>" in response.text
        assert 'id="stego-image"' not in response.text


def test_extract_errors_stay_on_extract_page(client):
    for response in (
        client.post("/extract", data={}),
        extract(client, b"x", filename="foto.bmp"),
        extract(client, b"bukan gambar"),
    ):
        assert 'role="alert"' in response.text
        assert "Extract Message</h1>" in response.text
