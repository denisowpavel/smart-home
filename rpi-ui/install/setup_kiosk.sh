#!/bin/bash
set -e

# 1. Обновляем индексы пакетов и ставим только необходимые компоненты:
# - cage: однооконный Wayland-композитор для режима киоска без рабочего стола
# - seatd: системный менеджер доступа к экрану (DRM/KMS) и устройствам ввода
# - chromium: браузер для отрисовки веб-интерфейса
# - mc: консольный файловый менеджер и редактор mcedit
sudo apt update
sudo apt install -y cage seatd chromium mc

# 2. Включаем и запускаем системную службу seatd (без неё cage не сможет захватить HDMI)
sudo systemctl enable --now seatd

# 3. Выдаем текущему пользователю права на видеовыход, рендеринг, ввод и консоль
sudo usermod -aG video,render,input,tty "$USER"

# 4. Создаем удобный скрипт ручного или автоматического запуска киоска
cat << 'EOF' > "$HOME/run_kiosk.sh"
#!/bin/bash
# Адрес вашего веб-интерфейса (замените example.com на http://localhost:8000 после поднятия сервера)
TARGET_URL="${1:-http://example.com}"

# Создаем директорию для сокетов Wayland, если запускаем сессию вручную по SSH
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

# WLR_LIBINPUT_NO_DEVICES=1 позволяет запустить киоск без подключенных мыши и клавиатуры
export WLR_LIBINPUT_NO_DEVICES=1

# Запускаем Chromium в полноэкранном режиме киоска поверх cage
exec cage -- chromium \
  --kiosk \
  --noerrdialogs \
  --disable-infobars \
  --incognito \
  --check-for-update-interval=31536000 \
  "$TARGET_URL"
EOF

chmod +x "$HOME/run_kiosk.sh"

echo "--------------------------------------------------------"
echo "Установка завершена! Перезагрузите плату: sudo reboot"
echo "Для запуска киоска по SSH используйте команду:"
echo "sudo openvt -s -w -- su - $USER -c \"\$HOME/run_kiosk.sh http://example.com\""
echo "--------------------------------------------------------"
