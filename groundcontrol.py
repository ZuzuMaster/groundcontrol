import pygame
import random
import math

pygame.init()

BASE_WIDTH = 1000
BASE_HEIGHT = 750
SCALE = 1.4

WIDTH = int(BASE_WIDTH * SCALE)
HEIGHT = int(BASE_HEIGHT * SCALE)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, max(16, round(36 * SCALE)))
prompt = font.render("Press P for a popup", True, (240, 240, 240))
prompt_rect = prompt.get_rect(center=(WIDTH // 2, round(60 * SCALE)))

song = pygame.mixer.Sound(random.choice([
    "songs/song1.wav",
    "songs/song2.wav",
    "songs/song3.wav",
]))
song.play(-1)


def scale_rect(rect, s):
    return pygame.Rect(
        round(rect.x * s),
        round(rect.y * s),
        round(rect.w * s),
        round(rect.h * s),
    )


popup_rect = scale_rect(pygame.Rect(350, 75, 300, 600), SCALE)
backdrop = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
backdrop.fill((0, 0, 0, 100))

tape = pygame.image.load("tape.png")
tape = pygame.transform.scale(tape, (max(1, round(20 * SCALE)), max(1, round(40 * SCALE))))

PIPE_RECT = scale_rect(pygame.Rect(430, 125, 140, 500), SCALE)
PIPE_OUTLINE = scale_rect(pygame.Rect(425, 120, 150, 510), SCALE)


class Minigame:
    """Base interface that every popup minigame implements for the main loop."""
    def __init__(self):
        # Tracks outcome: None while running, or a status string like "won", "lost", or "closed"
        self.result = None

    def reset(self):
        """Clear previous state and set self.result back to None for a fresh run."""
        self.result = None

    def handle_event(self, event):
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
    def __init__(self, gravity=420, scale=SCALE):
        super().__init__()
        self.scale = scale
        self.gravity = gravity * scale
        self.cracks = []
        self.drops = []
        self.dragging = False
        self.drag_s = None
        self.tapes = []
        self.reset()

    def _random_crack_pos(self):
        return (
            random.randint(round(475 * self.scale), round(525 * self.scale)),
            random.randint(round(170 * self.scale), round(580 * self.scale)),
        )

    def reset(self):
        """Generate spaced, unpatched cracks and clear any active water drops."""
        super().reset()
        self.dragging = False
        self.drag_s = None
        self.tapes = []
        new_cracks = [
            {
                "pos": self._random_crack_pos(),
                "angle": random.randint(0, 359),
                "patched": False,
                "length": random.randint(round(45 * self.scale), round(60 * self.scale)),
            }
            for _ in range(random.randint(3, 5))
        ]

        # Push crack origins apart so they keep at least min_dist pixels of spacing
        min_dist = 75 * self.scale
        for crack in new_cracks:
            for _ in range(100):
                candidate = self._random_crack_pos()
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

    def _draw_tape_strip(self, surface, start_pos, end_pos, thickness=None, fill=(140, 140, 140), border=(95, 95, 95)):
        """Draw a tape strip from start_pos to end_pos so the end tracks end_pos."""
        if thickness is None:
            thickness = 20 * self.scale
        s = pygame.math.Vector2(start_pos)
        e = pygame.math.Vector2(end_pos)
        delta = e - s
        if delta.length() < 1:
            return

        # Half-thickness vector perpendicular to the drag line (s -> e)
        perp = delta.normalize().rotate(90) * (thickness / 2)

        # Two corners at s (start) and two corners at e (mouse / end)
        corners = [
            s + perp,
            e + perp,
            e - perp,
            s - perp,
        ]
        pygame.draw.polygon(surface, fill, corners)
        pygame.draw.polygon(surface, border, corners, max(1, round(2 * self.scale)))

    def _point_near_segment(self, pt, a, b, radius):
        """Return True if a point near a segment from a to b."""
        p = pygame.math.Vector2(pt)
        start = pygame.math.Vector2(a)
        end = pygame.math.Vector2(b)
        seg = end - start
        seg_len_sq = seg.length_squared()

        if seg_len_sq == 0:
            return p.distance_to(start) <= radius

        t = max(0.0, min(1.0, (p - start).dot(seg) / seg_len_sq))
        closest = start + seg * t
        return p.distance_to(closest) <= radius

    def _is_crack_covered(self, crack, threshold=0.85):
        """Return True if at least `threshold` fraction of sampled crack points are covered."""
        x, y, xf, yf = self._crack_endpoints(crack)
        steps = 10
        points = [
            (x + (xf - x) * (i / (steps - 1)), y + (yf - y) * (i / (steps - 1)))
            for i in range(steps)
        ]
        covered = sum(
            1 for pt in points
            if any(
                self._point_near_segment(pt, t["start"], t["end"], t["thickness"] / 2)
                for t in self.tapes
            )
        )
        return (covered / len(points)) >= threshold

    def handle_event(self, event):
        """Restart on SPACE, drag to place tape strips, and win when all cracks are patched."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.reset()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.drag_s = event.pos
            self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.dragging:
            if self.drag_s is not None and math.dist(self.drag_s, event.pos) > 5 * self.scale:
                self.tapes.append({
                    "start": self.drag_s,
                    "end": event.pos,
                    "thickness": 20 * self.scale,
                })
                for crack in self.cracks:
                    if self._is_crack_covered(crack):
                        crack["patched"] = True
            self.drag_s = None
            self.dragging = False

        # Mark as won once every crack is patched
        if self.cracks and all(crack["patched"] for crack in self.cracks):
            self.result = "won"

    def update(self, dt, popup_rect):
        """Spawn new drops from unpatched cracks and move existing drops downward."""
        min_speed = 140 * self.scale
        max_speed = 240 * self.scale

        # Spawn drops along unpatched cracks
        for crack in self.cracks:
            if not crack["patched"] and random.random() < 0.25:
                x, y, xf, yf = self._crack_endpoints(crack)
                t = random.random()
                spawn_x = x + (xf - x) * t
                spawn_y = y + (yf - y) * t
                self.drops.append([spawn_x, spawn_y, random.uniform(min_speed, max_speed)])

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
        pygame.draw.rect(surface, (230, 230, 230), popup_rect, max(1, round(4 * self.scale)))

        # Pipe
        pygame.draw.rect(surface, (65, 65, 65), PIPE_OUTLINE)
        pygame.draw.rect(surface, (75, 75, 75), PIPE_RECT)

        # Cracks
        crack_width = max(1, round(3 * self.scale))
        for crack in self.cracks:
            x, y, xf, yf = self._crack_endpoints(crack)
            pygame.draw.line(surface, (40, 40, 40), (x, y), (xf, yf), crack_width)

        # Water drops above tape
        drop_radius = max(1, round(4 * self.scale))
        for drop in self.drops:
            pygame.draw.circle(surface, (80, 170, 255), (int(drop[0]), int(drop[1])), drop_radius)

        # Tape strips clipped to the pipe
        surface.set_clip(PIPE_RECT)
        for t in self.tapes:
            self._draw_tape_strip(surface, t["start"], t["end"], t["thickness"])

        # Preview of tape
        if self.dragging and self.drag_s is not None:
            self._draw_tape_strip(
                surface,
                self.drag_s,
                pygame.mouse.get_pos(),
                thickness=20 * self.scale,
                fill=(165, 165, 165),
                border=(220, 220, 220),
            )
        surface.set_clip(None)

        # Mouse tape icon
        pygame.mouse.set_visible(False)
        rect = tape.get_rect(center=pygame.mouse.get_pos())
        surface.blit(tape, rect)


# Main game loop
pipe_game = PipeMinigame(gravity=420, scale=SCALE)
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
                active_popup.handle_event(event)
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
            pygame.mouse.set_visible(True)
            # React to outcome in your main game ("won" or "closed")
            if outcome == "won":
                print("Fixed!")

    # Main game background
    screen.fill((100, 100, 100))
    screen.blit(prompt, prompt_rect)

    # Active popup layer
    if active_popup is not None:
        screen.blit(backdrop, (0, 0))
        active_popup.draw(screen, popup_rect)

    pygame.display.flip()

pygame.mouse.set_visible(True)
pygame.quit()
