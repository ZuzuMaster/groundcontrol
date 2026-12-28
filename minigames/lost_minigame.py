import pygame
import random
import json

from settings import SCALE, scale_rect
from minigames.minigame import Minigame

# Load the locations file
with open("data/locations.json", "r", encoding="utf-8") as file:
    data = json.load(file)

class LostMinigame(Minigame):
    """Popup minigame where the player guides a lost customer."""
    def __init__(self, scale=SCALE):
        super().__init__()
        self.scale = scale
        self.plat_a_dests = []
        self.plat_b_dests = []
        self.plat_c_dests = []
        self.destination = None
        self.correct_answer = None
        self.answer = None
        self.board_opened = False
        self.board_rect = None
        self.x_rect = False
        self.a_rect = None
        self.b_rect = None
        self.c_rect = None
        self.type = "lost_customer"
        self.reset()

    def reset(self):
        """Resets the minigame."""
        super().reset()
        all_dests = list(data["locations"]["subway_station"]["train_options"]["destinations"])
        available_dests = all_dests.copy()

        self.plat_a_dests = []
        self.plat_b_dests = []
        self.plat_c_dests = []

        for _ in range(4):
            for plat in (self.plat_a_dests, self.plat_b_dests, self.plat_c_dests):
                pick = random.choice(available_dests)
                plat.append(pick)
                available_dests.remove(pick)

        # Pick the target destination from the assigned platforms
        assigned = self.plat_a_dests + self.plat_b_dests + self.plat_c_dests
        self.destination = random.choice(assigned)

        # Set the correct platform answer
        if self.destination in self.plat_a_dests:
            self.correct_answer = "A"
        elif self.destination in self.plat_b_dests:
            self.correct_answer = "B"
        elif self.destination in self.plat_c_dests:
            self.correct_answer = "C"

        self.board_opened = False
        self.board_rect = None
        self.a_rect = None
        self.b_rect = None
        self.c_rect = None
        self.x_rect = None
        self.answer = None


    def handle_event(self, event):
        """Restart on SPACE, if answer is clicked, update data."""
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.reset()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos

            if self.a_rect.collidepoint(pos):
                self.answer = "A"
            elif self.b_rect.collidepoint(pos):
                self.answer = "B"
            elif self.c_rect.collidepoint(pos):
                self.answer = "C"
            elif self.board_rect.collidepoint(pos) and not self.board_opened:
                self.board_opened = True
            elif self.x_rect.collidepoint(pos) and self.board_opened:
                self.board_opened = False


    def update(self, dt, popup_rect):
        """Check if question has been answered and respond accordingly."""
        if self.answer is not None:
            if self.answer == self.correct_answer:
                self.result = "won"
            else:
                self.result = "lost"
    

    def draw(self, surface, popup_rect):
        """Draw the popup container, customer, dialogue, the departure board, and options."""
        font = pygame.font.SysFont(None, scale_rect(24, self.scale))

        # Popup box + border
        pygame.draw.rect(surface, (100, 100, 100), popup_rect)
        pygame.draw.rect(surface, (230, 230, 230), popup_rect, scale_rect(4, self.scale))

        # Customer
        head = (popup_rect.centerx, popup_rect.top + scale_rect(70, self.scale))
        pygame.draw.circle(surface, (235, 205, 170), head, scale_rect(30, self.scale))
        body = pygame.Rect(0, 0, scale_rect(70, self.scale), scale_rect(80, self.scale))
        body.midtop = (popup_rect.centerx, popup_rect.top + scale_rect(105, self.scale))
        pygame.draw.rect(surface, (70, 130, 240), body)

        # Dialogue
        for i, line in enumerate(("How do I get to", f"{self.destination}?")):
            text = font.render(line, True, (240, 240, 240))
            y = popup_rect.top + scale_rect(220 + i * 26, self.scale)
            surface.blit(text, text.get_rect(center=(popup_rect.centerx, y)))

        # Departure board button
        self.board_rect = pygame.Rect(0, 0, scale_rect(200, self.scale), scale_rect(60, self.scale))
        self.board_rect.center = (popup_rect.centerx, popup_rect.top + scale_rect(350, self.scale))
        pygame.draw.rect(surface, (45, 45, 45), self.board_rect)
        text = font.render("DEPARTURES", True, (235, 205, 55))
        surface.blit(text, text.get_rect(center=self.board_rect.center))

        # Platform answer buttons
        buttons = []
        for i, letter in enumerate(("A", "B", "C")):
            button = pygame.Rect(0, 0, scale_rect(70, self.scale), scale_rect(60, self.scale))
            button.center = (popup_rect.centerx + (i - 1) * scale_rect(85, self.scale),
                             popup_rect.bottom - scale_rect(60, self.scale))
            pygame.draw.rect(surface, (75, 75, 75), button)
            text = font.render(letter, True, (240, 240, 240))
            surface.blit(text, text.get_rect(center=button.center))
            buttons.append(button)
        self.a_rect, self.b_rect, self.c_rect = buttons

        # Departure board (drawn last so it sits on top)
        board = pygame.Rect(0, 0, scale_rect(260, self.scale), scale_rect(440, self.scale))
        board.midtop = (popup_rect.centerx, popup_rect.top + scale_rect(30, self.scale))
        self.x_rect = pygame.Rect(0, 0, scale_rect(30, self.scale), scale_rect(30, self.scale))
        self.x_rect.topright = (board.right - scale_rect(8, self.scale), board.top + scale_rect(8, self.scale))

        if self.board_opened:
            pygame.draw.rect(surface, (45, 45, 45), board)
            pygame.draw.rect(surface, (210, 80, 80), self.x_rect)
            text = font.render("X", True, (240, 240, 240))
            surface.blit(text, text.get_rect(center=self.x_rect.center))

            y = board.top + scale_rect(20, self.scale)
            for letter, dests in (("A", self.plat_a_dests), ("B", self.plat_b_dests), ("C", self.plat_c_dests)):
                surface.blit(font.render(f"PLATFORM {letter}", True, (235, 205, 55)), (board.left + scale_rect(20, self.scale), y))
                y += scale_rect(26, self.scale)
                for dest in dests:
                    surface.blit(font.render(dest, True, (240, 240, 240)), (board.left + scale_rect(35, self.scale), y))
                    y += scale_rect(22, self.scale)
                y += scale_rect(18, self.scale)
