import pygame
import random
import json

from settings import SCALE, WIDTH, HEIGHT, scale_rect, music_on
from minigames.minigame import Minigame
from minigames.breaker_minigame import BreakerMinigame
from minigames.pipe_minigame import PipeMinigame
from minigames.lost_minigame import LostMinigame

pygame.init()

# Screen, clock, and HUD text setup
state = "menu"
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, max(16, round(36 * SCALE)))
time_left = 180
time_text = font.render(f"{time_left}", True, (240, 240, 240))
time_rect = time_text.get_rect(center=(40, 40))
ticket_font = pygame.font.SysFont(None, max(12, round(20 * SCALE)))
ticket_title_font = pygame.font.SysFont(None, max(14, round(24 * SCALE)))

COOLDOWN = 0
end_jingle_played = False

# Load the locations file
with open("data/locations.json", "r", encoding="utf-8") as file:
    data = json.load(file)

# Load a random location:
locations = data.get("locations", {})
location = {}
if locations:
    location_id = random.choice(list(locations.keys()))
    location = locations[location_id]

# Loop the title music on the menu; a random shift track takes over when play starts
title_song = pygame.mixer.Sound("assets/songs/title.wav")
end_jingle = pygame.mixer.Sound("assets/songs/shift_complete.wav")
shop_song = pygame.mixer.Sound("assets/songs/shop.wav")
song = pygame.mixer.Sound(random.choice([
    "assets/songs/song1.wav",
    "assets/songs/song2.wav",
    "assets/songs/song3.wav",
    "assets/songs/night_shift.wav",
    "assets/songs/rush_hour.wav",
]))

for sound in (title_song, end_jingle, shop_song, song):
    sound.set_volume(0.5)

if music_on:
    title_song.play(-1)

# Shared popup container and semi-transparent dim overlay
popup_rect = pygame.Rect(scale_rect(350, SCALE), scale_rect(75, SCALE), scale_rect(300, SCALE), scale_rect(600, SCALE))
backdrop = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
backdrop.fill((0, 0, 0, 100))

# Minigame factories + tickets list
active_popup: Minigame | None = None
active_ticket: dict | None = None
minigame_factories = {
    "pipe_leak": lambda: PipeMinigame(gravity=420, scale=SCALE),
    "breaker_trip": lambda: BreakerMinigame(scale=SCALE),
    "lost_customer": lambda: LostMinigame(scale=SCALE),
}

tickets = []

# Ticket card sizing
CARD_W = max(90, round(175 * SCALE))
CARD_GAP = max(6, round(10 * SCALE))
CARD_MARGIN_X = max(10, round(25 * SCALE))
MAX_TICKETS = max(1, (WIDTH - CARD_MARGIN_X - time_rect.right) // (CARD_W + CARD_GAP))

ticket_timer = 0.0
ticket_num = 0
tickets_solved = 0
tickets_missed = 0


def resolve_minigame(entry) -> Minigame | None:
    if isinstance(entry, Minigame):
        return entry
    if isinstance(entry, str):
        factory = minigame_factories.get(entry)
        return factory() if factory is not None else None
    if isinstance(entry, int):
        keys = list(minigame_factories.keys())
        if 0 <= entry < len(keys):
            return minigame_factories[keys[entry]]()
    return None


def make_ticket():
    """Starts a minigame and returns a new ticket dict, or None if unavailable."""
    global ticket_num

    if len(tickets) >= MAX_TICKETS:
        return None

    raw_locales = location.get("locales", [])
    locale_list = list(raw_locales.values()) if isinstance(raw_locales, dict) else list(raw_locales)
    available_locales = [loc for loc in locale_list if not loc.get("has_emergency", False)]
    if not available_locales:
        return None

    random.shuffle(available_locales)
    for locale in available_locales:
        emergencies = list(locale.get("possible_emergencies", []))
        random.shuffle(emergencies)
        for entry in emergencies:
            game = resolve_minigame(entry)
            if game is not None:
                locale["has_emergency"] = True
                locale["emergency"] = entry
                ticket_data = next((ticket for ticket in location.get("tickets", []) if ticket["type"] == entry), None)
                if ticket_data is None:
                    locale["has_emergency"] = False
                    locale.pop("emergency", None)
                    continue
                game.reset()

                ticket_num += 1
                ticket = {
                    "num": ticket_num,
                    "location": locale["name"],
                    "emergency": entry,
                    "rect": None,
                    "time_left": ticket_data["time_limit_sec"],
                    "pay": ticket_data["payout"],
                    "difficulty": ticket_data["difficulty"],
                    "game": game,
                    "locale": locale
                }
                return ticket

    return None


def draw_tickets():
    """Draws tickets in the top-right."""
    card_h = max(56, round(74 * SCALE))
    top_y = max(10, round(16 * SCALE))
    first_right_x = WIDTH - CARD_MARGIN_X

    for i, t in enumerate(tickets):
        if not t:
            continue

        right_x = first_right_x - i * (CARD_W + CARD_GAP)
        left_x = right_x - CARD_W
        rect = pygame.Rect(left_x, top_y, CARD_W, card_h)
        t["rect"] = rect

        pygame.draw.rect(screen, (245, 240, 220), rect, border_radius=4)
        pygame.draw.rect(screen, (210, 45, 45) if t["time_left"] <= 10 else (40, 40, 45), rect, width=2, border_radius=4)

        title = ticket_title_font.render(f"#{t['num']} {t['location']}", True, (25, 25, 30))
        sub = ticket_font.render(f"{t['emergency']}  {t['time_left']}s", True, (70, 70, 80))

        screen.blit(title, (rect.x + 6, rect.y + 6))
        screen.blit(sub, (rect.x + 6, rect.y + 6 + title.get_height() + 4))


def close_ticket(ticket, count_missed=False):
    """Closes a ticket safely."""
    global tickets_missed
    if ticket is None:
        return
    if ticket.get("locale"):
        ticket["locale"]["has_emergency"] = False
        ticket["locale"].pop("emergency", None)
    if ticket in tickets:
        tickets.remove(ticket)
    if count_missed:
        tickets_missed += 1


def enter_end_day():
    """Transitions cleanly into the end-of-day screen once."""
    global state, end_jingle_played
    song.stop()
    end_jingle_played = False
    state = "end_day"


# Main game loop
running = True
while running:
    dt = max(0.001, min(0.1, clock.tick(60) / 1000.0))

    if state == "menu":
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                state = "playing"
                title_song.stop()
                if music_on:
                    song.play(-1)

        screen.fill((30, 30, 35))
        title = font.render("GROUND CONTROL", True, (255, 255, 255))
        start_text = font.render("PRESS SPACE TO START", True, (255, 255, 255))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - round(90 * SCALE)))
        screen.blit(start_text, (WIDTH // 2 - start_text.get_width() // 2, HEIGHT // 2 + round(10 * SCALE)))
        pygame.display.flip()

    elif state == "end_day":
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((30, 30, 35))
        if music_on and not end_jingle_played:
            end_jingle.play()
            end_jingle_played = True

        total_tickets = tickets_solved + tickets_missed
        pct = (tickets_solved / total_tickets) * 100 if total_tickets else 0.0
        score = font.render(f"Score: {pct:.2f}%", True, (255, 255, 255))
        screen.blit(score, (WIDTH // 2 - score.get_width() // 2, HEIGHT // 2 - round(90 * SCALE)))
        pygame.display.flip()

    elif state == "playing":
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif active_popup is None and event.type == pygame.KEYDOWN and event.key == pygame.K_p:
                t = make_ticket()
                if t is not None:
                    tickets.append(t)
            elif active_popup is None and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for t in tickets:
                    if t.get("rect") and t["rect"].collidepoint(event.pos):
                        t["game"].reset()
                        active_ticket = t
                        active_popup = t["game"]
                        break
            # Press ESC to end the day
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                if active_popup:
                    active_popup.result = "closed"
                enter_end_day()
            else:
                if active_popup:
                    active_popup.handle_event(event)

        if state == "playing" and active_popup is not None:
            active_popup.update(dt, popup_rect)
            if active_popup.is_done():
                outcome = active_popup.result
                finished_ticket = active_ticket
                active_popup = None
                active_ticket = None
                pygame.mouse.set_visible(True)
                if outcome == "won":
                    if finished_ticket["time_left"] > 0:
                        tickets_solved += 1
                        close_ticket(finished_ticket, count_missed=False)
                        print("Fixed!")
                    else:
                        close_ticket(finished_ticket, count_missed=True)
                        print("Too late!")
                elif outcome == "lost":
                    close_ticket(finished_ticket, count_missed=True)
                    print("Failed!")
                else:
                    finished_ticket["game"].reset()

        if state == "playing":
            if COOLDOWN > 0:
                COOLDOWN -= 1
            elif active_popup is None and random.randrange(1000) == 123:
                t = make_ticket()
                if t is not None:
                    tickets.append(t)
                COOLDOWN = 900

            ticket_timer += dt
            if ticket_timer >= 1.0:
                ticket_timer -= 1.0
                time_left -= 1
                for ticket in list(tickets):
                    ticket["time_left"] = max(0, ticket["time_left"] - 1)
                    if ticket["time_left"] <= 0:
                        # Shut the popup right away if its ticket just expired
                        if ticket is active_ticket:
                            active_popup = None
                            active_ticket = None
                            pygame.mouse.set_visible(True)
                            print("Too late!")
                        close_ticket(ticket, count_missed=True)

            if time_left <= 0:
                if active_popup:
                    active_popup.result = "closed"
                enter_end_day()

        screen.fill((100, 100, 100))
        time_text = font.render(f"{time_left}", True, (240, 240, 240))
        screen.blit(time_text, time_rect)
        draw_tickets()

        if active_popup is not None:
            screen.blit(backdrop, (0, 0))
            active_popup.draw(screen, popup_rect)

            # Ticket countdown in its own box just above the popup
            color = (240, 90, 90) if active_ticket["time_left"] <= 10 else (240, 240, 240)
            countdown = font.render(f"Time left: {active_ticket['time_left']}s", True, color)
            countdown_rect = countdown.get_rect(midbottom=(popup_rect.centerx, popup_rect.top - scale_rect(12, SCALE)))
            pygame.draw.rect(screen, (40, 40, 45), countdown_rect.inflate(scale_rect(20, SCALE), scale_rect(10, SCALE)), border_radius=4)
            screen.blit(countdown, countdown_rect)

        pygame.display.flip()

pygame.mouse.set_visible(True)
pygame.quit()
