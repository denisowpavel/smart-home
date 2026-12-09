import os
import sys
import math
import time
import pygame

# 1. Настройка видеодрайвера для работы без рабочего стола на Raspberry Pi
IS_RPI = sys.platform.startswith('linux') and not os.environ.get('DISPLAY')

if IS_RPI:
    os.environ.setdefault('SDL_VIDEODRIVER', 'kmsdrm')
    os.environ.setdefault('SDL_FBDEV', '/dev/fb0')

pygame.init()

WIDTH, HEIGHT = 1024, 600
FPS = 30

if IS_RPI:
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
    pygame.mouse.set_visible(False)
else:
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Сауна UI (1024x600) — Отладка на ПК")

clock = pygame.time.Clock()

# Цветовая палитра (темная тема для комфорта в комнате отдыха)
BG_COLOR = (18, 22, 28)
CARD_COLOR = (28, 34, 44)
ACCENT_HOT = (245, 108, 66)
ACCENT_OK = (46, 204, 113)
ACCENT_WATER = (52, 152, 219)
TEXT_MAIN = (240, 244, 248)
TEXT_MUTED = (140, 152, 168)

# Загрузка шрифтов (замените на локальный файл fonts/DejaVuSans.ttf при переносе на Pi)
font_title = pygame.font.SysFont("dejavusans", 24, bold=True)
font_value = pygame.font.SysFont("dejavusans", 54, bold=True)
font_label = pygame.font.SysFont("dejavusans", 20)
font_small = pygame.font.SysFont("dejavusans", 16)


class MockDataProvider:
    """Симулятор датчиков для отладки на Windows (на Pi заменяется на реальные DS18B20 и GPIO)"""
    def __init__(self):
        self.start_time = time.time()
        self.relays = {
            "Обогреватель КО": True,
            "Вытяжка парная": False,
            "Вытяжка санузел": True,
            "Клапан воды": True,
        }

    def get_sensors(self):
        t = time.time() - self.start_time
        return {
            "sauna_temp": round(74.0 + math.sin(t * 0.2) * 3.5, 1),
            "rest_temp": round(24.5 + math.cos(t * 0.15) * 0.8, 1),
            "wc_temp": round(22.8 + math.sin(t * 0.1) * 0.5, 1),
            "water_level": 82,  # % в накопительной емкости
        }


def draw_card(surface, rect, title, value_str, unit, accent_color, subtitle=""):
    pygame.draw.rect(surface, CARD_COLOR, rect, border_radius=14)
    pygame.draw.rect(surface, accent_color, (rect.x, rect.y + 16, 5, rect.height - 32), border_radius=3)

    lbl = font_label.render(title, True, TEXT_MUTED)
    surface.blit(lbl, (rect.x + 22, rect.y + 18))

    val = font_value.render(f"{value_str}{unit}", True, TEXT_MAIN)
    surface.blit(val, (rect.x + 22, rect.y + 56))

    if subtitle:
        sub = font_small.render(subtitle, True, accent_color)
        surface.blit(sub, (rect.x + 22, rect.y + rect.height - 34))


def main():
    provider = MockDataProvider()
    relay_rects = {}

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                # Переключение реле по клику мышкой (или тапу по сенсорному экрану)
                for name, rect in relay_rects.items():
                    if rect.collidepoint(event.pos):
                        provider.relays[name] = not provider.relays[name]

        sensors = provider.get_sensors()
        screen.fill(BG_COLOR)

        # Верхняя панель
        header = font_title.render("КОНТРОЛЛЕР БАНИ", True, TEXT_MAIN)
        screen.blit(header, (28, 20))
        clock_str = time.strftime("%H:%M:%S")
        clock_surf = font_title.render(clock_str, True, TEXT_MUTED)
        screen.blit(clock_surf, (WIDTH - clock_surf.get_width() - 28, 20))

        # Сетка 4 основных карточек датчиков (верхний ряд)
        card_w, card_h = 228, 175
        gap = 18
        start_x, start_y = 28, 70

        draw_card(
            screen, pygame.Rect(start_x, start_y, card_w, card_h),
            "ПАРНАЯ", sensors["sauna_temp"], "°C", ACCENT_HOT, "Цель: 80.0°C"
        )
        draw_card(
            screen, pygame.Rect(start_x + (card_w + gap), start_y, card_w, card_h),
            "КОМНАТА ОТДЫХА", sensors["rest_temp"], "°C", ACCENT_OK, "Обогрев активен"
        )
        draw_card(
            screen, pygame.Rect(start_x + (card_w + gap) * 2, start_y, card_w, card_h),
            "САНУЗЕЛ", sensors["wc_temp"], "°C", ACCENT_OK, "Защита > +3°C"
        )
        draw_card(
            screen, pygame.Rect(start_x + (card_w + gap) * 3, start_y, card_w, card_h),
            "БАК ВОДЫ", sensors["water_level"], "%", ACCENT_WATER, "~ 165 литров"
        )

        # Нижний блок: интерактивные кнопки реле (можно нажимать мышью при отладке)
        relays_title = font_label.render("УПРАВЛЕНИЕ НАГРУЗКОЙ (клик для теста):", True, TEXT_MUTED)
        screen.blit(relays_title, (28, 275))

        relay_rects.clear()
        for idx, (name, state) in enumerate(provider.relays.items()):
            rx = 28 + idx * (card_w + gap)
            ry = 315
            rect = pygame.Rect(rx, ry, card_w, 110)
            relay_rects[name] = rect

            bg = (35, 65, 52) if state else CARD_COLOR
            border = ACCENT_OK if state else (50, 58, 70)
            pygame.draw.rect(screen, bg, rect, border_radius=12)
            pygame.draw.rect(screen, border, rect, width=2, border_radius=12)

            name_surf = font_small.render(name, True, TEXT_MAIN)
            state_surf = font_label.render("ВКЛ" if state else "ВЫКЛ", True, ACCENT_OK if state else TEXT_MUTED)
            screen.blit(name_surf, (rect.x + 16, rect.y + 20))
            screen.blit(state_surf, (rect.x + 16, rect.y + 62))

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()