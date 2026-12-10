import html
import io
import re

import pytest
from PIL import Image

MESSAGE = "Halo, ini pesan rahasia!"


PASSWORD = "kata sandi"


def embed(client, image, message=MESSAGE, filename="foto.jpg", password=PASSWORD):
    return client.post("/embed", data={
        "file": (io.BytesIO(image), filename),
        "message": (
            io.BytesIO(message if isinstance(message, bytes) else message.encode()),
            "pesan.txt",
        ),
        "password": password,
    })


def extract(client, image, filename="stego.jpg", password=PASSWORD):
    return client.post("/extract", data={
        "file": (io.BytesIO(image), filename), "password": password})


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


def error_text(response):
    match = re.search(r'role="alert".*?<p>(.*?)</p>', response.text, re.S)
    assert match, "pesan error tidak tampil"
    return html.unescape(match.group(1))


def jpeg(image):
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=95)
    return buffer.getvalue()


def test_non_ascii_message(client, cover_jpg):
    message = "é ü 🔒 日本"
    url = stego_url(embed(client, cover_jpg, message))
    assert message in extract(client, client.get(url).data).text


def test_grayscale_cover(client, cover):
    url = stego_url(embed(client, jpeg(cover.convert("L"))))
    assert MESSAGE in extract(client, client.get(url).data).text


def test_message_too_long(client, cover_jpg, tmp_path):
    error = error_text(embed(client, cover_jpg, "x" * 5000))
    assert "too long" in error and "5000 bytes" in error
    assert not list(tmp_path.rglob("*.jpg"))


def test_empty_message(client, cover_jpg):
    assert "empty" in error_text(embed(client, cover_jpg, ""))


def test_message_must_be_utf8(client, cover_jpg):
    assert "UTF-8" in error_text(embed(client, cover_jpg, b"caf\xe9"))


def test_utf8_bom_is_dropped(client, cover_jpg):
    url = stego_url(embed(client, cover_jpg, b"\xef\xbb\xbfhalo"))
    text = extract(client, client.get(url).data).text
    assert "halo" in text and "\ufeff" not in text


def test_image_and_message_types_are_not_interchangeable(client, cover_jpg):
    assert ".jpg" in error_text(embed(client, cover_jpg, filename="foto.txt"))
    assert ".jpg" in error_text(extract(client, cover_jpg, filename="foto.txt"))
    response = client.post("/embed", data={
        "file": (io.BytesIO(cover_jpg), "foto.jpg"),
        "message": (io.BytesIO(cover_jpg), "pesan.jpg"),
    })
    assert ".txt" in error_text(response)


def test_invalid_image(client):
    assert "valid image" in error_text(embed(client, b"bukan gambar"))


def test_image_with_too_many_pixels(client):
    huge = jpeg(Image.new("L", (5000, 5000)))
    assert "megapixels" in error_text(embed(client, huge))


@pytest.mark.parametrize("path, title", [("/embed", "Embed"), ("/extract", "Extract")])
def test_upload_size_limit(client, path, title):
    response = client.post(path, data={"file": (io.BytesIO(b"x" * 11_000_000), "a.jpg")})
    assert response.status_code == 413
    assert "10 MB" in error_text(response)
    assert f"{title} Message</h1>" in response.text


def test_extract_from_ordinary_image(client, cover_jpg):
    assert "No readable message" in error_text(extract(client, cover_jpg))


def test_extract_from_flat_image(client):
    flat = jpeg(Image.new("RGB", (64, 64), "white"))
    assert "No readable message" in error_text(extract(client, flat))


def test_metrics_are_shown(client, cover_jpg):
    text = re.sub(r"<[^>]+>|\s+", " ", embed(client, cover_jpg).text)
    text = re.sub(r"\s+", " ", text)
    for name in ("Stego image vs original image", "Stego image vs JPEG without message",
                 "Plain F3 vs JPEG without message"):
        assert re.search(name + r" [\d.]+ [\d.]+ dB", text)
    assert re.search(rf"{len(MESSAGE)} of about \d+ bytes", text)


def test_wrong_password(client, cover_jpg):
    image = client.get(stego_url(embed(client, cover_jpg))).data
    response = extract(client, image, password="salah")
    assert "password is wrong" in error_text(response)
    assert MESSAGE not in response.text


def test_password_is_required(client, cover_jpg):
    assert "password" in error_text(embed(client, cover_jpg, password=""))
    assert "password" in error_text(extract(client, cover_jpg, password=""))


def post_embed(client, image, **fields):
    data = {"file": (io.BytesIO(image), "foto.jpg"), "password": PASSWORD, **fields}
    return client.post("/embed", data=data)


def test_typed_message(client, cover_jpg):
    response = post_embed(client, cover_jpg, message_text="baris satu\r\nbaris dua 🔒")
    text = extract(client, client.get(stego_url(response)).data).text
    assert "baris satu\nbaris dua 🔒" in text


def test_message_is_typed_or_uploaded_not_both(client, cover_jpg):
    assert "message" in error_text(post_embed(client, cover_jpg, message_text=""))
    error = error_text(post_embed(
        client, cover_jpg, message_text="a", message=(io.BytesIO(b"b"), "pesan.txt")))
    assert "not both" in error


def test_typed_message_and_quality_survive_an_error(client, cover_jpg):
    text = post_embed(
        client, cover_jpg, message_text="<b>jangan hilang</b>", quality="90", password="").text
    assert "&lt;b&gt;jangan hilang&lt;/b&gt;" in text
    assert re.search(r'value="90"\s+selected', text)
    assert PASSWORD not in text


def test_quality_choice(client, cover_jpg):
    sizes = []
    for quality in ("50", "90"):
        url = stego_url(post_embed(client, cover_jpg, message_text="halo", quality=quality))
        image = client.get(url).data
        assert "halo" in extract(client, image).text
        sizes.append(len(image))
    assert sizes[1] > sizes[0] * 1.5


@pytest.mark.parametrize("quality", ["0", "101", "abc", ""])
def test_invalid_quality(client, cover_jpg, quality):
    assert "quality" in error_text(
        post_embed(client, cover_jpg, message_text="halo", quality=quality))


def test_output_does_not_name_the_tool(client, cover_jpg):
    url = stego_url(post_embed(client, cover_jpg, message_text="halo"))
    assert "comment" not in Image.open(io.BytesIO(client.get(url).data)).info


@pytest.mark.parametrize("path", ["/", "/embed", "/extract"])
def test_no_template_leftovers(client, path):
    text = client.get(path).text
    for leftover in ("Your Company", "tailwindui", "tw-elements", "#!", "device-width>", "Simlated"):
        assert leftover not in text
