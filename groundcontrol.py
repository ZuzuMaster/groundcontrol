import pygame
import random
import math


class Minigame:
    """Base interface that every popup minigame implements for the main loop."""
    def __init__(self):
        # Tracks outcome: None while running, or a status string like "won", "lost", or "closed"
        self.result = None

    def reset(self):
        """Clear previous state and set self.result back to None for a fresh run."""
        self.result = None

    def handle_event(self, event, popup_rect):
        """Process a single Pygame event (clicks, keys) while the popup is active."""
        pass

    def update(self, dt, popup_rect):
        """Advance minigame logic, timers, and physics by dt seconds."""
        pass

    def draw(self, surface, popup_rect):
        """Render the popup panel and minigame visuals onto surface inside popup_rect."""
        pass

    def is_done(self):
        """Return True once the minigame has a result for the main loop to handle."""
        return self.result is not None


class PipeMinigame(Minigame):
    """Popup minigame where the player clicks cracks on a pipe to patch leaks with tape."""
    def __init__(self, gravity=420):
        super().__init__()
        self.gravity = gravity  # Downward acceleration (pixels/sec^2) applied to water drops
        self.cracks = []        # List of crack dicts storing position, angle, hitbox rect, and patched flag
        self.drops = []         # Active falling drops as [x, y, vy]
        self.reset()

    def reset(self):
        """Generate spaced, unpatched cracks and clear any active water drops."""
        super().reset()
        new_cracks = [
            {
                "pos": (random.randint(475, 525), random.randint(170, 580)),
                "angle": random.randint(0, 359),
                "patched": False,
                "length": random.randint(45, 60),
                "rect": None,
            }
            for _ in range(random.randint(3, 5))
        ]

        # Push crack origins apart so they keep at least min_dist pixels of spacing
        min_dist = 75
        for crack in new_cracks:
            for _ in range(100):
                candidate = (random.randint(475, 525), random.randint(170, 580))
                if all(
                    math.dist(candidate, other["pos"]) >= min_dist
                    for other in new_cracks
                    if other is not crack
                ):
                    crack["pos"] = candidate
                    break

        self.cracks = new_cracks
        self.drops = []

    def _crack_endpoints(self, crack):
        """Compute start (x, y) and end (xf, yf) coordinates of a crack line."""
        x, y = crack["pos"]
        rad = math.radians(crack["angle"])
        xf = x + crack["length"] * math.cos(rad)
        yf = y + crack["length"] * math.sin(rad)
        return x, y, xf, yf

    def _draw_crack(self, surface, crack):
        """Draw a single crack line and update its padded clickable bounding rect."""
        x, y, xf, yf = self._crack_endpoints(crack)
        left = min(x, xf) - 10
        top = min(y, yf) - 10
        width = abs(xf - x) + 20
        height = abs(yf - y) + 20

        pygame.draw.line(surface, (40, 40, 40), (x, y), (xf, yf), 3)
        crack["rect"] = pygame.Rect(left, top, width, height)

    def handle_event(self, event, popup_rect):
        """Restart on SPACE, patch clicked cracks on left-click, and win when all are patched."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.reset()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for crack in self.cracks:
                if crack["rect"] and crack["rect"].collidepoint(event.pos):
                    crack["patched"] = True
                    break

        # Mark as won once every crack is patched
        if self.cracks and all(crack["patched"] for crack in self.cracks):
            self.result = "won"

    def update(self, dt, popup_rect):
        """Spawn new drops from unpatched cracks and move existing drops downward."""
        # Spawn drops along unpatched cracks
        for crack in self.cracks:
            if not crack["patched"] and random.random() < 0.25:
                x, y, xf, yf = self._crack_endpoints(crack)
                t = random.random()
                spawn_x = x + (xf - x) * t
                spawn_y = y + (yf - y) * t
                self.drops.append([spawn_x, spawn_y, random.uniform(140, 240)])

        # Move drops downward and remove those past the popup bottom
        for drop in self.drops[:]:
            drop[2] += self.gravity * dt
            drop[1] += drop[2] * dt
            if drop[1] > popup_rect.bottom:
                self.drops.remove(drop)

    def draw(self, surface, popup_rect):
        """Draw the popup container, pipe, cracks, patch tape, and falling drops."""
        # Popup box + border
        pygame.draw.rect(surface, (100, 100, 100), popup_rect)
        pygame.draw.rect(surface, (230, 230, 230), popup_rect, 4)

        # Pipe and cracks
        pipe = pygame.Rect(430, 125, 140, 500)
        pipe_outline = pygame.Rect(425, 120, 150, 510)
        pygame.draw.rect(surface, (65, 65, 65), pipe_outline)
        pygame.draw.rect(surface, (75, 75, 75), pipe)

        for crack in self.cracks:
            self._draw_crack(surface, crack)

        # Tape over patched cracks
        for crack in self.cracks:
            if crack["patched"]:
                pygame.draw.rect(surface, (150, 150, 150), crack["rect"])

        # Water drops above tape
        for drop in self.drops:
            pygame.draw.circle(surface, (80, 170, 255), (int(drop[0]), int(drop[1])), 4)


# --- Main game loop ---
pygame.init()
screen = pygame.display.set_mode((1000, 750))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 36)
prompt = font.render("Press P for a popup", True, (240, 240, 240))
prompt_rect = prompt.get_rect(center=(500, 60))

song = pygame.mixer.Sound("songs/song1.wav")
song.play(-1)

popup_rect = pygame.Rect(350, 75, 300, 600)
backdrop = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
backdrop.fill((0, 0, 0, 100))  # To dim the main screen when popups happen

pipe_game = PipeMinigame(gravity=420)
active_popup: Minigame | None = None

running = True
while running:
    dt = max(0.001, min(0.1, clock.tick(60) / 1000.0))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif active_popup is not None:
            # Press ESC to close the active popup
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                active_popup.result = "closed"
            else:
                active_popup.handle_event(event, popup_rect)
        else:
            # Press P in the main game to open the pipe popup
            if event.type == pygame.KEYDOWN and event.key == pygame.K_p:
                pipe_game.reset()
                active_popup = pipe_game

    if active_popup is not None:
        active_popup.update(dt, popup_rect)
        if active_popup.is_done():
            outcome = active_popup.result
            active_popup = None
            # React to outcome in your main game ("won" or "closed")
            if outcome == "won":
                print("Fixed!")

    # Main game background
    screen.fill((100, 100, 100))
    if active_popup is None:
        screen.blit(prompt, prompt_rect)

    # Active popup layer
    if active_popup is not None:
        screen.blit(backdrop, (0, 0))
        active_popup.draw(screen, popup_rect)

    pygame.display.flip()

pygame.quit()
