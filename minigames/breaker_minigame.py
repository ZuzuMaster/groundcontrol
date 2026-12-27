import pygame
import random

from settings import SCALE, scale_rect
from minigames.minigame import Minigame

# Breaker panel bounds
BREAKER_RECT = pygame.Rect(scale_rect(380, SCALE), scale_rect(205, SCALE), scale_rect(240, SCALE), scale_rect(340, SCALE))
BREAKER_OUTLINE = pygame.Rect(scale_rect(375, SCALE), scale_rect(200, SCALE), scale_rect(250, SCALE), scale_rect(350, SCALE))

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

        # Main breaker switch + down-pointing triangle
        base_switch_rect = pygame.Rect(BREAKER_RECT.centerx - scale_rect(42, self.scale), BREAKER_RECT.bottom - scale_rect(65, self.scale), scale_rect(84, self.scale), scale_rect(46, self.scale))
        self.switch_rect = base_switch_rect.move(0, self.switch_drag_y)
        switch_color = (210, 80, 80)
        pygame.draw.rect(surface, switch_color, self.switch_rect)
        pygame.draw.rect(surface, (195, 65, 65), self.switch_rect, scale_rect(3, self.scale))
        cx, cy = self.switch_rect.center
        pygame.draw.polygon(surface, (255, 230, 230), [
            (cx, cy + scale_rect(12, self.scale)),
            (cx - scale_rect(10, self.scale), cy - scale_rect(2, self.scale)),
            (cx + scale_rect(10, self.scale), cy - scale_rect(2, self.scale)),
        ])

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
