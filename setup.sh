#!/bin/bash
# ============================================================
# 🏠 Sputnik Face Unlock — Скрипт установки
# Запустите: bash setup.sh
# ============================================================

set -e

echo ""
echo "=========================================="
echo "🏠 Sputnik Face Unlock — Установка"
echo "=========================================="
echo ""

# 1. Обновление системы и установка зависимостей
echo "📦 [1/5] Установка системных зависимостей..."
sudo apt-get update -qq
sudo apt-get install -y -qq \
    python3 \
    python3-pip \
    python3-venv \
    cmake \
    build-essential \
    libopenblas-dev \
    liblapack-dev \
    libx11-dev \
    libgtk-3-dev \
    libboost-python-dev \
    ffmpeg \
    > /dev/null 2>&1
echo "   ✅ Системные зависимости установлены"

# 2. Создание виртуального окружения
echo "🐍 [2/5] Создание виртуального окружения Python..."
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip -q
echo "   ✅ Виртуальное окружение создано"

# 3. Установка Python-зависимостей
echo "📚 [3/5] Установка Python-библиотек (это может занять 5-15 минут)..."
pip install -r requirements.txt -q
pip install python-dotenv -q
echo "   ✅ Python-библиотеки установлены"

# 4. Создание папок
echo "📁 [4/5] Создание папок..."
mkdir -p known_faces
mkdir -p logs/snapshots
echo "   ✅ Папки созданы"

# 5. Создание .env из шаблона (если не существует)
if [ ! -f .env ]; then
    cp .env.example .env
    echo "   ✅ Файл .env создан из шаблона"
else
    echo "   ℹ️  Файл .env уже существует, пропускаю"
fi

echo ""
echo "=========================================="
echo "✅ Установка завершена!"
echo "=========================================="
echo ""
echo "📋 Что делать дальше:"
echo ""
echo "1. Положите свои фотографии в папку known_faces/"
echo "   (например: Иван.jpg, Мария.png)"
echo ""
echo "2. Отредактируйте файл .env — заполните:"
echo "   • RTSP_URL    — адрес камеры домофона"
echo "   • SPUTNIK_TOKEN — ваш API-токен"
echo "   • INTERCOM_UID  — UID домофона"
echo ""
echo "3. Запустите:"
echo "   source venv/bin/activate"
echo "   python3 face_unlock.py"
echo ""
echo "4. Для автозапуска при включении сервера:"
echo "   sudo bash install_service.sh"
echo ""
