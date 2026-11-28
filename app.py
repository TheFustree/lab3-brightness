import io
import os
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from flask import Flask, flash, redirect, render_template, request, send_file, session, url_for
from PIL import Image, ImageEnhance, ImageOps
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "local-development-key-change-me")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp"}
MAX_SIDE = 1600
RESULT_CACHE = {}  # Учебный кеш результатов; не хранит изображения в cookie сессии.
DB_PATH = os.environ.get("HISTORY_DB", str(Path(app.instance_path) / "history.db"))


def init_db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                processed_at TEXT NOT NULL,
                filename TEXT NOT NULL,
                brightness REAL NOT NULL
            )
        """)


def add_history(filename, factor):
    processed_at = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            "INSERT INTO history (processed_at, filename, brightness) VALUES (?, ?, ?)",
            (processed_at, filename, factor),
        )


def get_history():
    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT processed_at, filename, brightness FROM history ORDER BY id DESC LIMIT 50"
        ).fetchall()
    return rows


init_db()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def open_image(file_stream):
    image = Image.open(file_stream)
    image = ImageOps.exif_transpose(image)
    image.load()
    if image.width > MAX_SIDE or image.height > MAX_SIDE:
        image.thumbnail((MAX_SIDE, MAX_SIDE))
    return image.convert("RGB")


def change_brightness(image, factor):
    return ImageEnhance.Brightness(image).enhance(factor)


def make_histogram(image):
    rgb = np.asarray(image.convert("RGB"))
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=120)
    colors = ("red", "green", "blue")
    labels = ("Красный", "Зелёный", "Синий")
    for channel, color, label in zip(range(3), colors, labels):
        counts, bins = np.histogram(rgb[:, :, channel], bins=256, range=(0, 256))
        ax.plot(bins[:-1], counts, color=color, linewidth=1.2, label=label)
    ax.set_xlim(0, 255)
    ax.set_xlabel("Значение канала (0–255)")
    ax.set_ylabel("Количество пикселей")
    ax.grid(alpha=0.2)
    ax.legend()
    fig.tight_layout()
    output = io.BytesIO()
    fig.savefig(output, format="png", bbox_inches="tight")
    plt.close(fig)
    output.seek(0)
    return output.getvalue()


def image_to_png(image):
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def create_captcha():
    a, b = secrets.randbelow(8) + 2, secrets.randbelow(8) + 2
    session["captcha_answer"] = str(a + b)
    return f"{a} + {b}"


@app.get("/")
def index():
    question = create_captcha()
    return render_template("index.html", captcha_question=question, history=get_history())


@app.post("/process")
def process():
    answer = request.form.get("captcha_answer", "").strip()
    expected = session.pop("captcha_answer", None)
    if expected is None or not secrets.compare_digest(answer, expected):
        flash("CAPTCHA не пройдена. Реши новый пример и попробуй ещё раз.", "error")
        return redirect(url_for("index"))

    upload = request.files.get("image")
    if not upload or not upload.filename:
        flash("Выбери изображение для обработки.", "error")
        return redirect(url_for("index"))
    filename = secure_filename(upload.filename)
    if not allowed_file(filename):
        flash("Поддерживаются PNG, JPG, JPEG, WEBP и BMP.", "error")
        return redirect(url_for("index"))

    try:
        original = open_image(upload.stream)
    except (OSError, ValueError):
        flash("Не удалось прочитать файл как изображение.", "error")
        return redirect(url_for("index"))

    try:
        factor = float(request.form.get("brightness", "1"))
    except (TypeError, ValueError):
        flash("Уровень яркости должен быть числом.", "error")
        return redirect(url_for("index"))
    if not 0 <= factor <= 2:
        flash("Уровень яркости должен быть от 0 до 2.", "error")
        return redirect(url_for("index"))

    result = change_brightness(original, factor)
    add_history(filename, factor)
    result_id = secrets.token_urlsafe(18)
    RESULT_CACHE[result_id] = {
        "original_png": image_to_png(original),
        "result_png": image_to_png(result),
        "original_hist": make_histogram(original),
        "result_hist": make_histogram(result),
        "factor": factor,
    }
    session["result_id"] = result_id
    return redirect(url_for("result"))


@app.get("/result")
def result():
    result_id = session.get("result_id")
    data = RESULT_CACHE.get(result_id)
    if data is None:
        return redirect(url_for("index"))
    return render_template("result.html", factor=data["factor"])


@app.get("/image/<kind>")
def image(kind):
    key = {"original": "original_png", "processed": "result_png"}.get(kind)
    data = RESULT_CACHE.get(session.get("result_id"))
    if not key or data is None:
        return ("Изображение не найдено", 404)
    return send_file(io.BytesIO(data[key]), mimetype="image/png")


@app.get("/histogram/<kind>")
def histogram(kind):
    key = {"original": "original_hist", "processed": "result_hist"}.get(kind)
    data = RESULT_CACHE.get(session.get("result_id"))
    if not key or data is None:
        return ("График не найден", 404)
    return send_file(io.BytesIO(data[key]), mimetype="image/png")


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=True)
