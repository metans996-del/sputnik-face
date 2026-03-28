#!/usr/bin/env python3
"""
🏠 Sputnik Face Unlock
Автоматическое открытие домофона Спутник по распознаванию лица.

Как это работает:
1. Скрипт скачивает снимок с камеры домофона каждые N секунд
2. Анализирует снимок на наличие лиц
3. Если лицо совпадает с вашим — отправляет команду на открытие двери
"""

import cv2
import face_recognition
import numpy as np
import requests
import time
import os
import logging

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from datetime import datetime, timedelta
from pathlib import Path

# ============================================================
# ⚙️  НАСТРОЙКИ
# ============================================================

SPUTNIK_API_BASE = "https://api-mobile-gorod.sputnik.systems"
SPUTNIK_JWT = os.environ.get("SPUTNIK_JWT", "ВАШ_JWT_ТОКЕН")
ADDRESS_ID = os.environ.get("ADDRESS_ID", "ВАШ_ADDRESS_ID")
DEVICE_UID = os.environ.get("DEVICE_UID", "ВАШ_DEVICE_UID")
CAMERA_UUID = os.environ.get("CAMERA_UUID", "ВАШ_CAMERA_UUID")

SNAPSHOT_URL = os.environ.get(
    "SNAPSHOT_URL",
    f"https://snapshots.sputnik.systems/{CAMERA_UUID}/preview.jpg"
)

FACES_DIR = Path(__file__).parent / "known_faces"
TOLERANCE = float(os.environ.get("TOLERANCE", "0.55"))
CHECK_INTERVAL = float(os.environ.get("CHECK_INTERVAL", "2.0"))
COOLDOWN_SECONDS = int(os.environ.get("COOLDOWN_SECONDS", "60"))
LOGS_DIR = Path(__file__).parent / "logs"

# ============================================================


def setup_logging():
    LOGS_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOGS_DIR / "face_unlock.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def load_known_faces(faces_dir):
    known_encodings = []
    known_names = []

    if not faces_dir.exists():
        faces_dir.mkdir(parents=True)
        logging.warning(f"📁 Создана папка {faces_dir} — положите туда свои фото")
        return known_encodings, known_names

    for f in faces_dir.iterdir():
        if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
            name = f.stem
            logging.info(f"📷 Загружаю лицо: {name}")
            image = face_recognition.load_image_file(str(f))
            encodings = face_recognition.face_encodings(image)
            if encodings:
                known_encodings.append(encodings[0])
                known_names.append(name)
                logging.info(f"   ✅ Лицо «{name}» загружено")
            else:
                logging.warning(f"   ❌ Лицо не найдено на {f.name}")

    logging.info(f"🎯 Загружено лиц: {len(known_encodings)}")
    return known_encodings, known_names


def fetch_snapshot():
    try:
        url = f"{SNAPSHOT_URL}?rand={int(time.time())}"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200 and len(resp.content) > 1000:
            img = np.frombuffer(resp.content, dtype=np.uint8)
            return cv2.imdecode(img, cv2.IMREAD_COLOR)
        return None
    except requests.RequestException:
        return None


def open_door():
    url = (
        f"{SPUTNIK_API_BASE}/api/mobile/v2/addresses/"
        f"{ADDRESS_ID}/devices/{DEVICE_UID}/open_door"
    )
    headers = {
        "Content-Type": "application/json",
        "jwt": SPUTNIK_JWT,
        "X-APP-NAME": "ios",
        "X-APP-VERSION": "4.42.0(8)",
        "Accept": "application/json",
        "Accept-Language": "ru",
    }
    try:
        resp = requests.post(url, headers=headers, json={"producer": "app"}, timeout=10)
        if resp.status_code == 200:
            logging.info("🚪 ✅ Дверь открыта!")
            return True
        logging.error(f"🚪 ❌ Ошибка: HTTP {resp.status_code} — {resp.text}")
        return False
    except requests.RequestException as e:
        logging.error(f"🚪 ❌ Ошибка сети: {e}")
        return False


def save_snapshot(frame, name, match=True):
    snap_dir = LOGS_DIR / "snapshots"
    snap_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    cv2.imwrite(str(snap_dir / f"{ts}_{'MATCH' if match else 'UNKNOWN'}_{name}.jpg"), frame)
    # Чистим старые снимки
    cutoff = datetime.now() - timedelta(days=7)
    for old in snap_dir.iterdir():
        if old.stat().st_mtime < cutoff.timestamp():
            old.unlink()


def process_frame(frame, known_encodings, known_names):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    locations = face_recognition.face_locations(rgb, model="hog")
    if not locations:
        return None

    for enc in face_recognition.face_encodings(rgb, locations):
        matches = face_recognition.compare_faces(known_encodings, enc, tolerance=TOLERANCE)
        if True in matches:
            dists = face_recognition.face_distance(known_encodings, enc)
            best = np.argmin(dists)
            if matches[best]:
                name = known_names[best]
                conf = round((1 - dists[best]) * 100, 1)
                logging.info(f"👤 Распознан: {name} ({conf}%)")
                save_snapshot(frame, name, match=True)
                return name

    save_snapshot(frame, "unknown", match=False)
    logging.info("👤 Неизвестное лицо")
    return None


def main():
    setup_logging()
    logging.info("=" * 50)
    logging.info("🏠 Sputnik Face Unlock запущен")
    logging.info("=" * 50)

    if "ВАШ" in SPUTNIK_JWT:
        logging.error("❌ Укажите JWT-токен в файле .env")
        return
    if "ВАШ" in CAMERA_UUID:
        logging.error("❌ Укажите CAMERA_UUID в файле .env")
        return

    known_enc, known_names = load_known_faces(FACES_DIR)
    if not known_enc:
        logging.error("❌ Добавьте фотографии в папку known_faces/")
        return

    last_open = None
    errors = 0

    logging.info(f"📷 Камера: {SNAPSHOT_URL}")
    logging.info(f"⏱  Интервал: {CHECK_INTERVAL} сек")
    logging.info(f"🔒 Кулдаун: {COOLDOWN_SECONDS} сек")
    logging.info(f"🎯 Порог: {TOLERANCE}")

    # Тест камеры
    test = fetch_snapshot()
    if test is not None:
        logging.info(f"📷 ✅ Камера доступна ({test.shape[1]}x{test.shape[0]})")
    else:
        logging.warning("📷 ⚠️  Тестовый снимок не получен, продолжаю...")

    while True:
        try:
            frame = fetch_snapshot()
            if frame is None:
                errors += 1
                if errors % 30 == 0:
                    logging.warning(f"📷 Камера недоступна ({errors} попыток)")
                time.sleep(CHECK_INTERVAL)
                continue
            errors = 0

            name = process_frame(frame, known_enc, known_names)
            if name:
                now = datetime.now()
                if last_open is None or (now - last_open).total_seconds() > COOLDOWN_SECONDS:
                    logging.info(f"🔓 Открываю дверь для: {name}")
                    if open_door():
                        last_open = now

            time.sleep(CHECK_INTERVAL)

        except KeyboardInterrupt:
            logging.info("\n👋 Остановка")
            break
        except Exception as e:
            logging.error(f"💥 {e}")
            time.sleep(10)

    logging.info("🏠 Остановлен")


if __name__ == "__main__":
    main()
