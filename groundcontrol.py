import pygame
import random
import math

pygame.init()

# Base resolution and UI scaling factor
BASE_WIDTH = 1000
BASE_HEIGHT = 750
SCALE = 1.4

# Scaled window size
WIDTH = int(BASE_WIDTH * SCALE)
HEIGHT = int(BASE_HEIGHT * SCALE)

# Screen, clock, and HUD text setup
state = "menu"
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, max(16, round(36 * SCALE)))
prompt = font.render("Press P for a popup", True, (240, 240, 240))
prompt_rect = prompt.get_rect(center=(WIDTH // 2, round(60 * SCALE)))
score = 0
score_text = font.render(f"{score}", True, (240, 240, 240))
score_rect = score_text.get_rect(center=(40, 40))

# Loop the title music on the menu; a random shift track takes over when play starts
title_song = pygame.mixer.Sound("songs/title.wav")
song = pygame.mixer.Sound(random.choice([
    "songs/song1.wav",
    "songs/song2.wav",
    "songs/song3.wav",
    "songs/night_shift.wav",
    "songs/rush_hour.wav",
]))
title_song.play(-1)

def scale_rect(base, s):
    """Scale a base-resolution size or coordinate by factor s (at least 1 px)."""
    return max(1, round(base * s))

# Shared popup container and semi-transparent dim overlay
popup_rect = pygame.Rect(scale_rect(350, SCALE), scale_rect(75, SCALE), scale_rect(300, SCALE), scale_rect(600, SCALE))
backdrop = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
backdrop.fill((0, 0, 0, 100))

# Tape cursor sprite
tape = pygame.image.load("tape.png")
tape = pygame.transform.scale(tape, (max(1, round(20 * SCALE)), max(1, round(40 * SCALE))))

# Pipe and breaker panel bounds
PIPE_RECT = pygame.Rect(scale_rect(430, SCALE), scale_rect(125, SCALE), scale_rect(140, SCALE), scale_rect(500, SCALE))
PIPE_OUTLINE = pygame.Rect(scale_rect(425, SCALE), scale_rect(120, SCALE), scale_rect(150, SCALE), scale_rect(510, SCALE))

BREAKER_RECT = pygame.Rect(scale_rect(380, SCALE), scale_rect(205, SCALE), scale_rect(240, SCALE), scale_rect(340, SCALE))
BREAKER_OUTLINE = pygame.Rect(scale_rect(375, SCALE), scale_rect(200, SCALE), scale_rect(250, SCALE), scale_rect(350, SCALE))

class Minigame:
    """Base interface that every popup minigame implements for the main loop."""
    def __init__(self):
        self.result = None  # "won", "closed", or None while active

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

class BreakerMinigame(Minigame):
    """Popup minigame where the player places colored fuses in a specified order and turns the power on."""
    def __init__(self, gravity=420, scale=SCALE):
        super().__init__()
        self.scale = scale
        self.slots = []
        self.fuses = []
        self.lights = []
        self.switch_flipped = False
        self.dragging = False
        self.dragged_fuse = None
        self.switch_rect = None
        self.dragging_switch = False
        self.switch_drag_start_y = 0
        self.switch_drag_y = 0
        self.fuse_rects = []
        self.slot_rects = []
        self.type = "breaker_trip"
        self.reset()

    def reset(self):
        """Resets the minigame."""
        super().reset()
        self.dragging = False
        self.switch_flipped = False
        self.dragging_switch = False
        self.dragged_fuse = None
        self.switch_rect = None

        # Deal unique colors to slots and fuses so each appears once
        colors_s = ["red", "green", "blue", "yellow"]
        colors_f = ["red", "green", "blue", "yellow"]
        new_slots = []
        new_fuses = []
        new_lights = []

        for _ in range(4):
            color = random.choice(colors_s)
            new_slots.append({
                "correct": color,
                "answered": False,
                "fixed": False,
                "location": None
            })
            colors_s.remove(color)

            color = random.choice(colors_f)
            new_fuses.append({
                "color": color,
                "placed": False,
                "correct": False,
                "location": None
            })
            colors_f.remove(color)

            new_lights.append("none")

        self.slots = new_slots
        self.fuses = new_fuses
        self.lights = new_lights

    def handle_event(self, event):
        """Restart on SPACE, drag to place breakers, and win when all breakers are fixed and the switch is flipped."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.reset()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.switch_rect is None:
                return
            pos = event.pos

            # Drag main switch only after all slots are fixed
            if self.switch_rect.collidepoint(pos):
                if self.slots and all(slot["fixed"] for slot in self.slots):
                    self.dragging_switch = True
                    self.switch_drag_start_y = pos[1]
                    self.switch_drag_y = 0
                return
            # Pick up an unplaced or wrong fuse and clear its old slot
            else:
                for fuse, rect in zip(self.fuses, self.fuse_rects):
                    if not fuse["correct"] and rect.collidepoint(pos):
                        if fuse["placed"] and fuse["location"] is not None:
                            slot_idx = fuse["location"] - 1
                            self.slots[slot_idx]["answered"] = False
                            self.slots[slot_idx]["fixed"] = False
                        fuse["placed"] = False
                        fuse["location"] = None
                        self.dragging = True
                        self.dragged_fuse = fuse
                        break

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            # Complete switch pull to win
            if self.dragging_switch:
                drag_distance = event.pos[1] - self.switch_drag_start_y
                if drag_distance >= scale_rect(18, self.scale) and self.slots and all(slot["fixed"] for slot in self.slots):
                    self.switch_flipped = True
                    self.result = "won"
                self.dragging_switch = False
                self.switch_drag_start_y = 0
                self.switch_drag_y = 0
                return

            # Drop fuse into an open slot nearby, or leave it unplaced
            self.dragging = False
            pos = event.pos

            if self.dragged_fuse is not None and hasattr(self, "slot_rects"):
                for i, (slot, slot_rect) in enumerate(zip(self.slots, self.slot_rects)):
                    location = i + 1
                    if slot["answered"] == True or not slot_rect.inflate(scale_rect(16, self.scale), scale_rect(16, self.scale)).collidepoint(pos):
                        pass
                    else:
                        self.dragged_fuse["placed"] = True
                        self.dragged_fuse["location"] = location
                        slot["fixed"] = self.dragged_fuse["correct"] = (self.dragged_fuse["color"] == slot["correct"])
                        slot["answered"] = True
                        break

            self.dragged_fuse = None
            self.dragging = False

        # Fallback win check if both conditions are met
        if self.slots and all(slot["fixed"] for slot in self.slots) and self.switch_flipped:
            self.result = "won"

    def update(self, dt, popup_rect):
        """Updates indicator lights and dragging the switch down."""
        for i, slot in enumerate(self.slots):
            if slot["fixed"]:
                self.lights[i] = "right"
            elif not slot["fixed"] and slot["answered"]:
                self.lights[i] = "wrong"
            else:
                self.lights[i] = "none"

        # Clamp vertical switch pull distance between 0 and 24 px
        if self.dragging_switch:
            raw_dy = pygame.mouse.get_pos()[1] - self.switch_drag_start_y
            self.switch_drag_y = max(0, min(scale_rect(24, self.scale), raw_dy))
        else:
            self.switch_drag_y = 0

    def _color_rgb(self, color_name):
        """Map a fuse/slot color name to an RGB tuple."""
        palette = {
            "red": (220, 60, 60),
            "green": (60, 200, 90),
            "blue": (70, 130, 240),
            "yellow": (235, 205, 55),
        }
        return palette.get(color_name, (180, 180, 180))

    def draw(self, surface, popup_rect):
        """Draw the popup, breaker box, slots, lights, switch, and fuses."""
        # Popup box + border
        pygame.draw.rect(surface, (100, 100, 100), popup_rect)
        pygame.draw.rect(surface, (230, 230, 230), popup_rect, scale_rect(4, self.scale))

        # Breaker box
        pygame.draw.rect(surface, (65, 65, 65), BREAKER_OUTLINE)
        pygame.draw.rect(surface, (75, 75, 75), BREAKER_RECT)

        # Slots + indicator lights
        num_slots = len(self.slots)
        slot_w = scale_rect(40, self.scale)
        slot_h = scale_rect(60, self.scale)
        slot_gap = scale_rect(12, self.scale)
        total_slots_w = num_slots * slot_w + max(0, num_slots - 1) * slot_gap
        slots_start_x = BREAKER_RECT.centerx - total_slots_w // 2

        self.slot_rects = []
        for i, slot in enumerate(self.slots):
            slot["location"] = i + 1
            slot_rect = pygame.Rect(
                slots_start_x + i * (slot_w + slot_gap),
                BREAKER_RECT.centery - slot_h // 2,
                slot_w,
                slot_h,
            )
            self.slot_rects.append(slot_rect)
            pygame.draw.rect(surface, (45, 45, 45), slot_rect)
            pygame.draw.rect(surface, self._color_rgb(slot.get("correct")), slot_rect, scale_rect(3, self.scale))

            if self.lights[i] == "none":
                light_color = (200, 200, 200)
            elif self.lights[i] == "wrong":
                light_color = (220, 115, 115)
            elif self.lights[i] == "right":
                light_color = (80, 240, 110)
            pygame.draw.circle(surface, light_color, (slot_rect.centerx, slot_rect.top - scale_rect(22, self.scale)), scale_rect(9, self.scale))

        # Main breaker switch
        base_switch_rect = pygame.Rect(BREAKER_RECT.centerx - scale_rect(42, self.scale), BREAKER_RECT.bottom - scale_rect(65, self.scale), scale_rect(84, self.scale), scale_rect(46, self.scale))
        self.switch_rect = base_switch_rect.move(0, self.switch_drag_y)
        switch_color = (210, 80, 80)
        pygame.draw.rect(surface, switch_color, self.switch_rect)
        pygame.draw.rect(surface, (195, 65, 65), self.switch_rect, scale_rect(3, self.scale))

        # Fuses
        num_fuses = len(self.fuses)
        fuse_w = slot_w
        fuse_h = slot_h
        fuse_gap = scale_rect(14, self.scale)
        total_fuses_w = num_fuses * fuse_w + max(0, num_fuses - 1) * fuse_gap
        fuses_start_x = popup_rect.centerx - total_fuses_w // 2

        self.fuse_rects = []
        dragged_draw_data = None

        for i, fuse in enumerate(self.fuses):
            if fuse["placed"] and fuse["location"] in (1, 2, 3, 4):
                target_slot = self.slot_rects[fuse["location"] - 1]
                fuse_rect = pygame.Rect(0, 0, fuse_w - scale_rect(8, self.scale), fuse_h - scale_rect(10, self.scale))
                fuse_rect.center = target_slot.center
            else:
                fuse["location"] = None
                fuse_rect = pygame.Rect(
                    fuses_start_x + i * (fuse_w + fuse_gap),
                    popup_rect.bottom - fuse_h - scale_rect(15, self.scale),
                    fuse_w,
                    fuse_h,
                )

            # Defer drawing the active dragged fuse so it renders on top
            if self.dragging and fuse is self.dragged_fuse:
                fuse_rect.center = pygame.mouse.get_pos()
                dragged_draw_data = (fuse, fuse_rect)
            else:
                pygame.draw.rect(surface, self._color_rgb(fuse.get("color")), fuse_rect)

            self.fuse_rects.append(fuse_rect)

        if dragged_draw_data is not None:
            fuse, fuse_rect = dragged_draw_data
            pygame.draw.rect(surface, self._color_rgb(fuse.get("color")), fuse_rect)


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
        self.type = "pipe_leak"
        self.reset()

    def _random_crack_pos(self, pad):
        """Generates a random crack position accounting for the padding."""
        min_x = PIPE_RECT.left + pad
        max_x = max(min_x, PIPE_RECT.right - pad)
        min_y = PIPE_RECT.top + pad
        max_y = max(min_y, PIPE_RECT.bottom - pad)
        return (
            random.randint(round(min_x), round(max_x)),
            random.randint(round(min_y), round(max_y)),
        )

    def reset(self):
        """Resets the minigame."""
        super().reset()
        self.dragging = False
        self.drag_s = None
        self.tapes = []

        max_len = round(60 * self.scale)
        pad = max_len + round(8 * self.scale)

        new_cracks = [
            {
                "pos": self._random_crack_pos(pad),
                "angle": random.randint(0, 359),
                "patched": False,
                "length": random.randint(round(45 * self.scale), max_len),
            }
            for _ in range(random.randint(3, 5))
        ]

        # Push crack origins apart so they keep at least min_dist pixels of spacing
        min_dist = 75 * self.scale
        for crack in new_cracks:
            for _ in range(100):
                candidate = self._random_crack_pos(pad)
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

        # Project point onto clamped segment [0, 1]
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
            # Ignore tiny accidental clicks and put tape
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

        # Preview of tape while dragging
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

        # Custom tape cursor
        pygame.mouse.set_visible(False)
        rect = tape.get_rect(center=pygame.mouse.get_pos())
        surface.blit(tape, rect)

# Instantiate all minigames once and reuse them
pipe_game = PipeMinigame(gravity=420, scale=SCALE)
breaker_game = BreakerMinigame(scale=SCALE)
active_popup: Minigame | None = None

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
            elif active_popup is not None:
                if active_popup.is_done():
                    continue
                # Press ESC to close the active popup
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    active_popup.result = "closed"
                else:
                    active_popup.handle_event(event)
            else:
                # Press P in the main game to open a random popup
                if event.type == pygame.KEYDOWN and event.key == pygame.K_p:
                    active_popup = random.choice([pipe_game, breaker_game])
                    active_popup.reset()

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

        # Main game background
        screen.fill((100, 100, 100))
        screen.blit(prompt, prompt_rect)
        score_text = font.render(f"{score}", True, (240, 240, 240))
        screen.blit(score_text, score_rect)

        # Active popup layer
        if active_popup is not None:
            screen.blit(backdrop, (0, 0))
            active_popup.draw(screen, popup_rect)

        pygame.display.flip()

pygame.mouse.set_visible(True)
pygame.quit()
