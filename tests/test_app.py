import io
from PIL import Image
from app import app, change_brightness


def test_health():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_brightness_factor_one_keeps_pixels():
    image = Image.new("RGB", (2, 2), (100, 120, 140))
    result = change_brightness(image, 1)
    assert result.getpixel((0, 0)) == (100, 120, 140)


def test_brightness_zero_is_black():
    image = Image.new("RGB", (2, 2), (100, 120, 140))
    result = change_brightness(image, 0)
    assert result.getpixel((0, 0)) == (0, 0, 0)


def test_home_page_loads_and_has_captcha():
    response = app.test_client().get("/")
    assert response.status_code == 200
    assert "CAPTCHA".encode() in response.data
