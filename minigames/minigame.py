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
