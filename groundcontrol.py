import pygame
import random
import math

# Start Pygame and set up window and clock
pygame.init()
screen = pygame.display.set_mode((1000, 750))
clock = pygame.time.Clock()


# Generate spaced cracks and clear active drops
def reset_game():
    new_cracks = [
        {
            "pos": (random.randint(475, 525), random.randint(170, 580)),
            "angle": random.randint(0, 359),
            "patched": False,
            "length": random.randint(45, 60),
            "rect": None
        }
        for _ in range(random.randint(3, 5))
    ]

    min_dist = 75
    for crack in new_cracks:
        for _ in range(100):
            candidate = (random.randint(475, 525), random.randint(170, 580))
            if all(math.dist(candidate, other["pos"]) >= min_dist for other in new_cracks if other is not crack):
                crack["pos"] = candidate
                break

    return new_cracks, []


cracks, drops = reset_game()

# Load background music
song = pygame.mixer.Sound("songs/song1.wav")


# Draw crack line and store its clickable hitbox
def draw_crack(surface, crack):
    x, y = crack["pos"]
    rad = math.radians(crack["angle"])
    xf = x + crack["length"] * math.cos(rad)
    yf = y + crack["length"] * math.sin(rad)
    color = (40, 40, 40)
    left = min(x, xf) - 10
    top = min(y, yf) - 10
    width = abs(xf - x) + 10 * 2
    height = abs(yf - y) + 10 * 2

    pygame.draw.line(surface, color, (x, y), (xf, yf), 3)
    crack["rect"] = pygame.Rect(left, top, width, height)


# Start looping audio and set physics timing values
song.play(-1)
dlt = 1 / 60
gravity = 420

running = True
while running:
    # Clear screen and draw pipe and cracks
    screen.fill((100, 100, 100))
    pipe = pygame.Rect(430, 125, 140, 500)
    pipe_outline = pygame.Rect(425, 120, 150, 510)
    pygame.draw.rect(screen, (65, 65, 65), pipe_outline)
    pygame.draw.rect(screen, (75, 75, 75), pipe)
    for crack in cracks:
        draw_crack(screen, crack)

    # Spawn drops along unpatched cracks randomly
    for crack in cracks:
        if not crack["patched"] and random.random() < 0.25:
            x, y = crack["pos"]
            rad = math.radians(crack["angle"])
            xf = x + crack["length"] * math.cos(rad)
            yf = y + crack["length"] * math.sin(rad)
            t = random.random()
            spawn_x = x + (xf - x) * t
            spawn_y = y + (yf - y) * t
            drops.append([spawn_x, spawn_y, random.uniform(140, 240)])

    # Accelerate drops downward and remove off-screen ones
    for drop in drops[:]:
        drop[2] += gravity * dlt
        drop[1] += drop[2] * dlt
        if drop[1] > 750:
            drops.remove(drop)

    # Handle quit, spacebar restart, and left-click patching
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                cracks, drops = reset_game()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                for crack in cracks:
                    if crack["rect"] and crack["rect"].collidepoint(event.pos):
                        crack["patched"] = True
                        break

    # Draw tape over patched cracks and count them
    patched = 0
    for crack in cracks:
        if crack["patched"]:
            tape = crack["rect"]
            pygame.draw.rect(screen, (150, 150, 150), tape)
            patched += 1

    # Draw drops above tape
    for drop in drops:
        pygame.draw.circle(screen, (80, 170, 255), (int(drop[0]), int(drop[1])), 4)

    # Flip display and update clamped frame delta time
    pygame.display.flip()
    dlt = clock.tick(60) / 1000.0
    dlt = max(0.001, min(0.1, dlt))

pygame.quit()
