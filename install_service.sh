#!/bin/bash
# ============================================================
# Установка автозапуска Sputnik Face Unlock как системного сервиса
# Запустите: sudo bash install_service.sh
# ============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SERVICE_NAME="sputnik-face-unlock"
USER=$(whoami)

echo "🔧 Установка сервиса ${SERVICE_NAME}..."

# Создание файла сервиса
sudo tee /etc/systemd/system/${SERVICE_NAME}.service > /dev/null << EOF
[Unit]
Description=Sputnik Face Unlock - Автоматическое открытие домофона
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=${USER}
WorkingDirectory=${SCRIPT_DIR}
ExecStart=${SCRIPT_DIR}/venv/bin/python3 ${SCRIPT_DIR}/face_unlock.py
Restart=always
RestartSec=10

# Логирование
StandardOutput=journal
StandardError=journal

# Безопасность
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
EOF

# Активация и запуск
sudo systemctl daemon-reload
sudo systemctl enable ${SERVICE_NAME}
sudo systemctl start ${SERVICE_NAME}

echo ""
echo "✅ Сервис установлен и запущен!"
echo ""
echo "Полезные команды:"
echo "  Статус:     sudo systemctl status ${SERVICE_NAME}"
echo "  Логи:       sudo journalctl -u ${SERVICE_NAME} -f"
echo "  Стоп:       sudo systemctl stop ${SERVICE_NAME}"
echo "  Рестарт:    sudo systemctl restart ${SERVICE_NAME}"
echo "  Удалить:    sudo systemctl disable ${SERVICE_NAME}"
echo ""
