import base64
import io
import json

import pytest
from PIL import Image

from conftest import web

MESSAGE = "Halo, ini pesan rahasia!"
PASSWORD = "kata sandi"


def jpeg(image):
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=95)
    return buffer.getvalue()


def png(image):
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def post(client, path, photo=None, filename="foto.jpg", **fields):
    if photo is not None:
        fields["photo"] = (io.BytesIO(photo), filename)
    return client.post(path, data=fields)


def hide_events(client, photo, filename="foto.jpg", **fields):
    fields = {"message": MESSAGE, "password": PASSWORD, **fields}
    response = post(client, "/api/hide", photo, filename, **fields)
    assert response.status_code == 200, response.text
    return [json.loads(line) for line in response.text.splitlines()]


def hide(client, photo, filename="foto.jpg", **fields):
    result = hide_events(client, photo, filename, **fields)[-1]["result"]
    result["bytes"] = base64.b64decode(result["photo"].split(",")[1])
    return result


def read(client, photo, password=PASSWORD):
    return post(client, "/api/read", photo, password=password)


@pytest.mark.parametrize("message", [MESSAGE, "é ü 🔒 日本", "baris satu\nbaris dua"])
def test_hide_then_read(client, cover_jpg, message):
    result = hide(client, cover_jpg, message=message)
    assert result["filename"] == "foto-hidden.jpg"
    assert result["used"] == len(message.encode()) < result["capacity"]
    assert read(client, result["bytes"]).json == {"message": message}


def test_browser_line_breaks_are_normalized(client, cover_jpg):
    result = hide(client, cover_jpg, message="satu\r\ndua")
    assert read(client, result["bytes"]).json["message"] == "satu\ndua"


def test_progress_is_reported_in_order(client, cover_jpg):
    *progress, last = hide_events(client, cover_jpg)
    assert "result" in last
    assert [event["step"] for event in progress] == sorted(event["step"] for event in progress)
    assert {event["step"] for event in progress} == {1, 2, 3, 4}
    shares = [event["done"] for event in progress]
    assert shares == sorted(shares) and len(shares) > 10 and shares[-1] < 1


def test_grayscale_and_png_covers(client, cover):
    for photo, name in ((jpeg(cover.convert("L")), "a.jpg"), (png(cover), "a.png")):
        result = hide(client, photo, name)
        assert result["filename"] == "a-hidden.jpg"
        assert read(client, result["bytes"]).json["message"] == MESSAGE


def test_transparent_pixels_become_white(client, cover):
    cover = cover.convert("RGBA")
    cover.paste((0, 0, 0, 0), (0, 0, 32, 48))
    stego = Image.open(io.BytesIO(hide(client, png(cover), "a.png")["bytes"]))
    assert min(stego.getpixel((8, 24))) > 200


def test_quality_changes_capacity_and_size(client, cover_jpg):
    low, high = (hide(client, cover_jpg, quality=quality) for quality in ("50", "80"))
    assert low["capacity"] < high["capacity"]
    assert len(low["bytes"]) < len(high["bytes"])


def test_capacity_matches_the_result(client, cover_jpg):
    capacity = post(client, "/api/capacity", cover_jpg, quality="80").json["capacity"]
    assert capacity == hide(client, cover_jpg, quality="80")["capacity"]


def test_message_too_long(client, cover_jpg):
    last = hide_events(client, cover_jpg, message="x" * 5000)[-1]
    assert last["field"] == "message" and "too long" in last["error"]


def test_measurements(client, cover_jpg):
    measurements = hide(client, cover_jpg)["measurements"]
    assert [method["name"] for method in measurements["methods"]] == [
        "Simulated Annealing", "Plain F3"]
    for method in measurements["methods"]:
        assert method["message_only"]["mse"] < method["original"]["mse"]
        assert method["message_only"]["psnr"] > method["original"]["psnr"]
    for name in ("before", "changes"):
        assert measurements[name].startswith("data:image/jpeg;base64,")


def test_difference_map_shows_only_changed_pixels():
    before = Image.new("RGB", (2, 1), (100, 100, 100))
    after = before.copy()
    after.putpixel((1, 0), (98, 100, 200))
    changes = web.difference(before, after)
    assert changes.getpixel((0, 0)) == (0, 0, 0)
    assert changes.getpixel((1, 0)) == (128, 0, 255)


@pytest.mark.parametrize("fields, field", [
    ({"photo": None}, "photo"),
    ({"filename": "foto.txt"}, "photo"),
    ({"photo": b"bukan gambar"}, "photo"),
    ({"photo": jpeg(Image.new("L", (5000, 5000)))}, "photo"),
    ({"message": ""}, "message"),
    ({"password": ""}, "password"),
    ({"quality": "101"}, "quality"),
    ({"quality": "abc"}, "quality"),
])
def test_invalid_input_names_the_field(client, cover_jpg, fields, field):
    data = {"photo": cover_jpg, "message": MESSAGE, "password": PASSWORD, **fields}
    response = post(client, "/api/hide", **data)
    assert response.status_code == 400
    assert response.json["field"] == field and response.json["error"]


@pytest.mark.parametrize("path", ["/api/hide", "/api/capacity", "/api/read"])
def test_upload_size_limit(client, path):
    response = post(client, path, b"x" * 11_000_000, password=PASSWORD)
    assert response.status_code == 413
    assert "10 MB" in response.json["error"]


def test_nothing_is_read_without_the_right_password_or_message(client, cover, cover_jpg):
    stego = hide(client, cover_jpg)["bytes"]
    flat = jpeg(Image.new("RGB", (64, 64), "white"))
    for photo, password in (
        (stego, "salah"), (cover_jpg, PASSWORD), (flat, PASSWORD),
        (png(cover), PASSWORD), (b"bukan gambar", PASSWORD),
    ):
        response = read(client, photo, password)
        assert response.status_code == 404
        assert "message" not in response.json


def test_output_does_not_name_the_tool(client, cover_jpg):
    assert "comment" not in Image.open(io.BytesIO(hide(client, cover_jpg)["bytes"])).info


def test_nothing_is_stored_on_the_server(client, cover_jpg, tmp_path):
    read(client, hide(client, cover_jpg)["bytes"])
    assert not list(tmp_path.iterdir())


def test_cancelled_job_stops(client, cover_jpg, monkeypatch):
    stopped = web.threading.Event()
    original = web.hide_message

    def spy(*args):
        try:
            return original(*args)
        except web.Cancelled:
            stopped.set()
            raise

    monkeypatch.setattr(web, "hide_message", spy)
    response = client.post("/api/hide", buffered=False, data={
        "photo": (io.BytesIO(cover_jpg), "foto.jpg"), "message": MESSAGE, "password": PASSWORD})
    next(iter(response.response))
    response.close()
    assert stopped.wait(5)
