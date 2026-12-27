# Base resolution and UI scaling factor
BASE_WIDTH = 1000
BASE_HEIGHT = 750
SCALE = 1.4

# Scaled window size
WIDTH = int(BASE_WIDTH * SCALE)
HEIGHT = int(BASE_HEIGHT * SCALE)

# Music option
music_on = True

def scale_rect(base, s):
    """Scale a base-resolution size or coordinate by factor s (at least 1 px)."""
    return max(1, round(base * s))
