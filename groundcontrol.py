import pygame
import random

from settings import SCALE, WIDTH, HEIGHT, scale_rect
from minigames.minigame import Minigame
from minigames.breaker_minigame import BreakerMinigame
from minigames.pipe_minigame import PipeMinigame

pygame.init()

# Screen, clock, and HUD text setup
state = "menu"
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, max(16, round(36 * SCALE)))
score = 0
score_text = font.render(f"{score}", True, (240, 240, 240))
score_rect = score_text.get_rect(center=(40, 40))

# Loop the title music on the menu; a random shift track takes over when play starts
title_song = pygame.mixer.Sound("assets/songs/title.wav")
song = pygame.mixer.Sound(random.choice([
    "assets/songs/song1.wav",
    "assets/songs/song2.wav",
    "assets/songs/song3.wav",
    "assets/songs/night_shift.wav",
    "assets/songs/rush_hour.wav",
]))
title_song.play(-1)

# Shared popup container and semi-transparent dim overlay
popup_rect = pygame.Rect(scale_rect(350, SCALE), scale_rect(75, SCALE), scale_rect(300, SCALE), scale_rect(600, SCALE))
backdrop = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
backdrop.fill((0, 0, 0, 100))

# Instantiate all minigames once and reuse them
pipe_leak = PipeMinigame(gravity=420, scale=SCALE)
breaker_trip = BreakerMinigame(scale=SCALE)
active_popup: Minigame | None = None
minigames = [pipe_leak, breaker_trip]

def start_minigame():
    """Starts a minigame and ends the current one."""
    chosen = random.choice(minigames)
    chosen.reset()
    return chosen

# Main game loop
running = True
while running:
    dt = max(0.001, min(0.1, clock.tick(60) / 1000.0))  # Cap dt for stability

    if state == "menu":
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                state = "playing"
                title_song.stop()
                song.play(-1)

        screen.fill((30, 30, 35))
        title = font.render("GROUND CONTROL", True, (255, 255, 255))
        start_text = font.render("PRESS SPACE TO START", True, (255, 255, 255))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - round(90 * SCALE)))
        screen.blit(start_text, (WIDTH // 2 - start_text.get_width() // 2, HEIGHT // 2 + round(10 * SCALE)))
        pygame.display.flip()

    elif state == "playing":
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif active_popup is None and event.type == pygame.KEYDOWN and event.key == pygame.K_p:
                active_popup = start_minigame()
            elif active_popup is not None:
                if active_popup.is_done():
                    continue
                # Press ESC to close the active popup
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    active_popup.result = "closed"
                else:
                    active_popup.handle_event(event)

        if active_popup is not None:
            active_popup.update(dt, popup_rect)
            if active_popup.is_done():
                outcome = active_popup.result
                active_popup = None
                pygame.mouse.set_visible(True)
                # React to outcome in your main game ("won" or "closed")
                if outcome == "won":
                    score += 1
                    print("Fixed!")

        # Generate a random minigame every so often.
        make_ticket = random.randrange(1000) == 123
        if active_popup is None:
            if make_ticket:
                active_popup = start_minigame()

        # Main game background
        screen.fill((100, 100, 100))
        score_text = font.render(f"{score}", True, (240, 240, 240))
        screen.blit(score_text, score_rect)

        # Active popup layer
        if active_popup is not None:
            screen.blit(backdrop, (0, 0))
            active_popup.draw(screen, popup_rect)

        pygame.display.flip()

pygame.mouse.set_visible(True)
pygame.quit()
