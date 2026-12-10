import importlib.util
import io
import random
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def load_web():
    # Folder app/ menutupi app.py saat `import app`, jadi app.py dimuat lewat path.
    spec = importlib.util.spec_from_file_location("web", ROOT / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


web = load_web()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(web.app.config, "DOWNLOAD_FOLDER", str(tmp_path / "download"))
    return web.app.test_client()


@pytest.fixture
def cover():
    """Gambar RGB 64x48 bertekstur, supaya koefisien AC-nya cukup banyak."""
    rng = random.Random(1)
    image = Image.new("RGB", (64, 48))
    image.putdata([tuple(rng.randrange(256) for _ in range(3)) for _ in range(64 * 48)])
    return image


@pytest.fixture
def cover_jpg(cover):
    buffer = io.BytesIO()
    cover.save(buffer, "JPEG", quality=95)
    return buffer.getvalue()
