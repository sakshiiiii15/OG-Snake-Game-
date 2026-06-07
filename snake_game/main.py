import pygame
import random
import sys
import os
import math
import urllib.request
import array
import threading

# Initialize pygame
pygame.init()
pygame.font.init()

# --- Config and Color Palette ---
class Config:
    # Screen and Grid Dimensions
    CELL_SIZE = 30
    GRID_COLS = 20
    GRID_ROWS = 20
    HEADER_HEIGHT = 80
    
    WINDOW_WIDTH = GRID_COLS * CELL_SIZE  # 600 px
    WINDOW_HEIGHT = (GRID_ROWS * CELL_SIZE) + HEADER_HEIGHT  # 680 px
    
    # Game States
    STATE_START = "START"
    STATE_PLAYING = "PLAYING"
    STATE_PAUSED = "PAUSED"
    STATE_GAME_OVER = "GAME_OVER"
    
    # Difficulty Speeds (FPS/movement steps per second)
    DIFFICULTY_SPEEDS = {
        "EASY": 6,
        "MEDIUM": 10,
        "HARD": 15
    }
    
    # Colors (Pastel Girl Aesthetic)
    COLOR_BG = (248, 246, 255)         # #F8F6FF (Soft Lavender White)
    COLOR_GRID = (232, 226, 255)       # #E8E2FF (Light lavender grid)
    COLOR_HEAD = (205, 180, 255)       # #CDB4FF (Pastel Purple)
    COLOR_BODY = (160, 196, 255)       # #A0C4FF (Pastel Blue)
    COLOR_FOOD = (255, 175, 204)       # #FFAFCC (Pastel Pink)
    COLOR_BUTTON = (189, 224, 254)     # #BDE0FE (Pastel Sky Blue)
    COLOR_ACCENT = (255, 200, 221)     # #FFC8DD (Pastel Rose Accent)
    COLOR_TEXT = (94, 84, 142)         # #5E548E (Dark Slate Purple)
    COLOR_WHITE = (255, 255, 255)      # White for highlights/text contrast
    
    # Font Settings
    FONT_FILE = None  # Will be dynamically set

# --- Directory setup ---
ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)

# Custom events
EVENT_PLAY_MUSIC = pygame.USEREVENT + 1

# --- Sound Effect Synthesizer (Chiptunes) ---
def generate_sfx(sfx_type):
    """Generates retro chiptune SFX mathematically as 16-bit PCM arrays."""
    try:
        sample_rate = 22050
        if sfx_type == "eat":
            freq_start, freq_end, duration, volume = 400, 900, 0.12, 0.25
        elif sfx_type == "gameover":
            freq_start, freq_end, duration, volume = 220, 80, 0.45, 0.35
        elif sfx_type == "click":
            freq_start, freq_end, duration, volume = 600, 450, 0.04, 0.2
        elif sfx_type == "hover":
            freq_start, freq_end, duration, volume = 500, 500, 0.02, 0.1
        else:
            return None

        num_samples = int(duration * sample_rate)
        buf = array.array('h', [0] * num_samples)
        
        for i in range(num_samples):
            t = i / sample_rate
            # Frequency slide
            freq = freq_start + (freq_end - freq_start) * (t / duration)
            # Amplitude envelope (fade out at the end)
            envelope = 1.0
            if t > duration * 0.7:
                envelope = (duration - t) / (duration * 0.3)
            
            # Simple chiptune buzz: mix sine + square elements
            val = math.sin(2 * math.pi * freq * t) + 0.25 * (1.0 if math.sin(2 * math.pi * freq * t) > 0 else -1.0)
            val = val / 1.25 # Normalize
            
            buf[i] = int(val * envelope * volume * 16384)
            
        return pygame.mixer.Sound(buffer=buf)
    except Exception as e:
        print(f"Error generating SFX {sfx_type}: {e}")
        return None

# --- BGM Generator (Procedural Chiptune) ---
def generate_bgm():
    """Generates a fun, whimsical chiptune BGM as a WAV file — no downloads needed."""
    bgm_path = os.path.join(ASSETS_DIR, "bgm_generated.wav")
    if os.path.exists(bgm_path) and os.path.getsize(bgm_path) > 1000:
        # Already generated, just trigger playback
        pygame.event.post(pygame.event.Event(EVENT_PLAY_MUSIC))
        return

    try:
        import struct
        import wave

        sample_rate = 22050
        bpm = 160
        beat_duration = 60.0 / bpm  # seconds per beat

        # Fun pentatonic melody pattern (note frequencies in Hz)
        # Two phrases that loop — upbeat and playful
        C4, D4, E4, G4, A4 = 261.63, 293.66, 329.63, 392.00, 440.00
        C5, D5, E5, G5, A5 = 523.25, 587.33, 659.25, 783.99, 880.00
        REST = 0

        # Melody: each tuple = (frequency, duration_in_beats)
        melody = [
            # Phrase 1 — bouncy ascending
            (C4, 0.5), (E4, 0.5), (G4, 0.5), (A4, 0.5),
            (C5, 1.0), (A4, 0.5), (G4, 0.5),
            (E4, 0.5), (G4, 0.5), (A4, 1.0), (REST, 0.5), (G4, 0.5),
            # Phrase 2 — playful descending
            (C5, 0.5), (A4, 0.5), (G4, 0.5), (E4, 0.5),
            (D4, 1.0), (E4, 0.5), (G4, 0.5),
            (A4, 0.5), (G4, 0.5), (E4, 0.5), (D4, 0.5), (C4, 1.0), (REST, 0.5),
            # Phrase 3 — quirky high part
            (E5, 0.5), (D5, 0.5), (C5, 0.5), (A4, 0.5),
            (G4, 0.75), (A4, 0.25), (C5, 0.5), (D5, 0.5),
            (E5, 1.0), (C5, 0.5), (A4, 0.5),
            # Phrase 4 — resolution
            (G4, 0.5), (A4, 0.5), (C5, 0.5), (E5, 0.5),
            (D5, 1.0), (C5, 0.5), (A4, 0.5),
            (G4, 1.0), (REST, 0.5), (E4, 0.25), (G4, 0.25),
        ]

        # Bass line pattern (simple root notes, half the melody frequency range)
        bass_pattern = [
            (C4/2, 1.0), (C4/2, 1.0), (G4/2, 1.0), (A4/2, 1.0),
            (C4/2, 1.0), (E4/2, 1.0), (G4/2, 1.0), (D4/2, 1.0),
        ]

        def square_wave(freq, t, volume=0.15):
            """Square wave with soft volume for chiptune feel."""
            if freq == 0:
                return 0
            val = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
            return val * volume

        def triangle_wave(freq, t, volume=0.12):
            """Triangle wave for bass — softer than square."""
            if freq == 0:
                return 0
            period = 1.0 / freq
            phase = (t % period) / period
            val = 4.0 * abs(phase - 0.5) - 1.0
            return val * volume

        # Generate melody samples
        melody_samples = []
        for freq, beats in melody:
            num_samples = int(beats * beat_duration * sample_rate)
            for i in range(num_samples):
                t = i / sample_rate
                # Add slight envelope for less harsh attack
                env = min(1.0, i / (sample_rate * 0.01)) * min(1.0, (num_samples - i) / (sample_rate * 0.01))
                melody_samples.append(square_wave(freq, t, 0.15) * env)

        # Generate bass samples to match melody length
        total_melody_samples = len(melody_samples)
        bass_samples = []
        bass_idx = 0
        while len(bass_samples) < total_melody_samples:
            freq, beats = bass_pattern[bass_idx % len(bass_pattern)]
            num_samples = int(beats * beat_duration * sample_rate)
            for i in range(num_samples):
                if len(bass_samples) >= total_melody_samples:
                    break
                t = i / sample_rate
                bass_samples.append(triangle_wave(freq, t, 0.10))
            bass_idx += 1

        # Mix melody + bass
        total_samples = min(len(melody_samples), len(bass_samples))
        mixed = array.array('h', [0] * total_samples)
        for i in range(total_samples):
            val = melody_samples[i] + bass_samples[i]
            mixed[i] = max(-32767, min(32767, int(val * 32767)))

        # Write as WAV
        with wave.open(bgm_path, 'w') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(mixed.tobytes())

        print("Successfully generated chiptune BGM!")
        pygame.event.post(pygame.event.Event(EVENT_PLAY_MUSIC))

    except Exception as e:
        print(f"BGM generation failed: {e}")

def start_bgm_generation():
    thread = threading.Thread(target=generate_bgm, daemon=True)
    thread.start()

# --- Asset Downloader (Cute Font) ---
def download_cute_font():
    """Downloads a cute rounded Google Font (Quicksand) if not already present."""
    font_path = os.path.join(ASSETS_DIR, "Quicksand.ttf")
    if not os.path.exists(font_path):
        url = "https://github.com/google/fonts/raw/main/ofl/quicksand/Quicksand%5Bwght%5D.ttf"
        try:
            import ssl
            context = ssl._create_unverified_context()
            
            # Using urllib with custom headers and unverified SSL context
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, context=context) as response:
                with open(font_path, 'wb') as out_file:
                    out_file.write(response.read())
                    
            Config.FONT_FILE = font_path
            print("Successfully downloaded Quicksand font!")
        except Exception as e:
            print(f"Font download failed: {e}. Falling back to system fonts.")
            Config.FONT_FILE = None
    else:
        Config.FONT_FILE = font_path

# Download font and start BGM download before game loading
download_cute_font()
start_bgm_generation()

# Helper function to load font with multiple fallbacks
def load_font(size):
    """Loads the downloaded font, or falls back to system fonts if needed."""
    if Config.FONT_FILE and os.path.exists(Config.FONT_FILE):
        try:
            return pygame.font.Font(Config.FONT_FILE, size)
        except Exception:
            pass
            
    # System font fallbacks
    fallbacks = ["quicksand", "nunito", "comicsansms", "arialroundedmtbold", "helvetica", "arial"]
    for font_name in fallbacks:
        try:
            font = pygame.font.SysFont(font_name, size, bold=True)
            if font:
                return font
        except Exception:
            continue
            
    return pygame.font.Font(None, size)

# --- Highscore Manager ---
class HighscoreManager:
    """Handles saving and loading the high score locally."""
    def __init__(self, filename="highscore.txt"):
        self.filepath = os.path.join(os.path.dirname(__file__), filename)
        
    def load(self):
        """Loads high score from text file. Defaults to 0 if file not found or corrupted."""
        if not os.path.exists(self.filepath):
            return 0
        try:
            with open(self.filepath, "r") as f:
                content = f.read().strip()
                return int(content) if content.isdigit() else 0
        except Exception:
            return 0
            
    def save(self, score):
        """Saves high score to the text file."""
        try:
            with open(self.filepath, "w") as f:
                f.write(str(score))
        except Exception as e:
            print(f"Error saving highscore: {e}")

# --- UI Button Class ---
class Button:
    """A clean, rounded button with modern pastel colors, text, and hover animations."""
    def __init__(self, x, y, width, height, text, action_cb, bg_color=Config.COLOR_BUTTON, text_color=Config.COLOR_TEXT, click_cb=None, hover_cb=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action_cb = action_cb
        self.bg_color = bg_color
        self.text_color = text_color
        self.hovered = False
        self.click_cb = click_cb
        self.hover_cb = hover_cb
        
        # Calculate size and position for text
        self.font = load_font(22)
        
    def handle_event(self, event):
        """Checks if the button was hovered or clicked."""
        if event.type == pygame.MOUSEMOTION:
            was_hovered = self.hovered
            self.hovered = self.rect.collidepoint(event.pos)
            if self.hovered and not was_hovered and self.hover_cb:
                self.hover_cb()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.rect.collidepoint(event.pos):
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
                if self.click_cb:
                    self.click_cb()
                self.action_cb()
                
    def draw(self, screen):
        """Draws the button with rounded corners, drop shadows, and scale/color feedback."""
        # Hover adjustments: make background slightly brighter/colored
        current_bg = self.bg_color
        current_rect = self.rect.copy()
        
        if self.hovered:
            pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND)
            # Create a hover effect by lightening the color slightly
            current_bg = tuple(min(c + 20, 255) for c in self.bg_color)
            # Subtle expansion effect on hover
            current_rect = current_rect.inflate(4, 4)
        
        # Draw soft shadow
        shadow_rect = current_rect.copy()
        shadow_rect.y += 3
        pygame.draw.rect(screen, (220, 212, 242), shadow_rect, border_radius=12)
        
        # Draw primary button face
        pygame.draw.rect(screen, current_bg, current_rect, border_radius=12)
        
        # Draw subtle white highlight border on top
        pygame.draw.rect(screen, Config.COLOR_WHITE, current_rect, width=2, border_radius=12)
        
        # Render text
        text_surf = self.font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=current_rect.center)
        screen.blit(text_surf, text_rect)

# --- Particle System ---
class Particle:
    """A floating, fading pastel spark that spawns when eating food."""
    def __init__(self, x, y):
        self.x = x
        self.y = y
        # Random velocity vector floating upwards slightly
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1.5, 4.0)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - 1.0  # Drift upwards
        
        self.radius = random.uniform(4.0, 7.0)
        self.alpha = 1.0  # 1.0 down to 0.0
        self.fade_speed = random.uniform(0.04, 0.08)
        self.color = random.choice([Config.COLOR_FOOD, Config.COLOR_ACCENT, Config.COLOR_HEAD])
        
    def update(self):
        """Moves particle and handles fading."""
        self.x += self.vx
        self.y += self.vy
        self.alpha -= self.fade_speed
        # Slow down due to friction
        self.vx *= 0.95
        self.vy *= 0.95
        
    def draw(self, screen):
        """Draws particle by interpolating its color towards the background color (simulating alpha fade)."""
        if self.alpha <= 0:
            return
            
        # Draw by blending particle color with background color to simulate transparency
        bg_r, bg_g, bg_b = Config.COLOR_BG
        pt_r, pt_g, pt_b = self.color
        
        r = int(pt_r * self.alpha + bg_r * (1 - self.alpha))
        g = int(pt_g * self.alpha + bg_g * (1 - self.alpha))
        b = int(pt_b * self.alpha + bg_b * (1 - self.alpha))
        
        pygame.draw.circle(screen, (r, g, b), (int(self.x), int(self.y)), int(self.radius))

# --- Snake Entity ---
class Snake:
    """Manages Snake state, movement, and aesthetic rendering (gradient body, eyes, blush)."""
    def __init__(self):
        self.reset()
        
    def reset(self):
        # Spawn in the middle
        self.body = [
            (Config.GRID_COLS // 2, Config.GRID_ROWS // 2),
            (Config.GRID_COLS // 2 - 1, Config.GRID_ROWS // 2),
            (Config.GRID_COLS // 2 - 2, Config.GRID_ROWS // 2)
        ]
        self.direction = (1, 0)  # Move right initially
        self.next_direction = (1, 0)
        self.grow_pending = False
        
    def set_direction(self, new_dir):
        """Changes snake direction, avoiding immediate self-collision/reversal."""
        # Opposites: (dx1 * dx2 + dy1 * dy2) == -1 means opposite directions
        if (new_dir[0] * self.direction[0] + new_dir[1] * self.direction[1]) != -1:
            self.next_direction = new_dir
            
    def move(self):
        """Updates snake segments. Returns True if collision with wall or self occurs."""
        self.direction = self.next_direction
        head = self.body[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])
        
        # Check Wall Collision
        if (new_head[0] < 0 or new_head[0] >= Config.GRID_COLS or 
            new_head[1] < 0 or new_head[1] >= Config.GRID_ROWS):
            return True
            
        # Check Self Collision (excluding the tail tip if it's not growing, as it moves away)
        body_to_check = self.body[:-1] if not self.grow_pending else self.body
        if new_head in body_to_check:
            return True
            
        # Move head forward
        self.body.insert(0, new_head)
        
        # Pop tail if not growing
        if self.grow_pending:
            self.grow_pending = False
        else:
            self.body.pop()
            
        return False
        
    def grow(self):
        self.grow_pending = True
        
    def draw(self, screen):
        """Draws the snake with rounded segments, gradients, anime eyes, and blush cheeks."""
        # Render body first (tail to neck) so head layers cleanly on top
        body_length = len(self.body)
        
        for i in range(body_length - 1, 0, -1):
            segment = self.body[i]
            x = segment[0] * Config.CELL_SIZE
            y = segment[1] * Config.CELL_SIZE + Config.HEADER_HEIGHT
            
            # Smooth gradient interpolation between Head (Purple) and Body (Blue) colors
            t = i / (body_length - 1) if body_length > 2 else 0.5
            r = int(Config.COLOR_HEAD[0] * (1 - t) + Config.COLOR_BODY[0] * t)
            g = int(Config.COLOR_HEAD[1] * (1 - t) + Config.COLOR_BODY[1] * t)
            b = int(Config.COLOR_HEAD[2] * (1 - t) + Config.COLOR_BODY[2] * t)
            
            # Slight padding to make body parts look connected but distinct
            rect = pygame.Rect(x + 2, y + 2, Config.CELL_SIZE - 4, Config.CELL_SIZE - 4)
            pygame.draw.rect(screen, (r, g, b), rect, border_radius=6)
            
        # Draw Head with unique purple color
        head = self.body[0]
        hx = head[0] * Config.CELL_SIZE
        hy = head[1] * Config.CELL_SIZE + Config.HEADER_HEIGHT
        head_rect = pygame.Rect(hx + 1, hy + 1, Config.CELL_SIZE - 2, Config.CELL_SIZE - 2)
        pygame.draw.rect(screen, Config.COLOR_HEAD, head_rect, border_radius=10)
        
        # --- Cute Face Details ---
        # Eye locations based on movement direction
        dx, dy = self.direction
        
        # Base head coordinates
        cx = hx + Config.CELL_SIZE // 2
        cy = hy + Config.CELL_SIZE // 2
        
        # Calculate eye & blush offsets based on movement direction
        # We define left/right eyes relative to direction of travel
        if dx == 1:  # Right
            eye1_offset = (4, -5)
            eye2_offset = (4, 5)
            blush1_offset = (1, -8)
            blush2_offset = (1, 8)
        elif dx == -1:  # Left
            eye1_offset = (-4, -5)
            eye2_offset = (-4, 5)
            blush1_offset = (-1, -8)
            blush2_offset = (-1, 8)
        elif dy == 1:  # Down
            eye1_offset = (-5, 4)
            eye2_offset = (5, 4)
            blush1_offset = (-8, 1)
            blush2_offset = (8, 1)
        else:  # Up (dy == -1)
            eye1_offset = (-5, -4)
            eye2_offset = (5, -4)
            blush1_offset = (-8, -1)
            blush2_offset = (8, -1)
            
        # Draw Blush Cheeks (Cute Pink)
        pygame.draw.circle(screen, Config.COLOR_ACCENT, (cx + blush1_offset[0], cy + blush1_offset[1]), 3)
        pygame.draw.circle(screen, Config.COLOR_ACCENT, (cx + blush2_offset[0], cy + blush2_offset[1]), 3)
        
        # Draw Eyes (Dark Slate Purple)
        pygame.draw.circle(screen, Config.COLOR_TEXT, (cx + eye1_offset[0], cy + eye1_offset[1]), 3.5)
        pygame.draw.circle(screen, Config.COLOR_TEXT, (cx + eye2_offset[0], cy + eye2_offset[1]), 3.5)
        
        # Anime shine highlights in eyes (tiny white dots)
        shine_offset1 = (eye1_offset[0] - 1 if dx <= 0 else eye1_offset[0] + 1, eye1_offset[1] - 1 if dy <= 0 else eye1_offset[1] + 1)
        shine_offset2 = (eye2_offset[0] - 1 if dx <= 0 else eye2_offset[0] + 1, eye2_offset[1] - 1 if dy <= 0 else eye2_offset[1] + 1)
        pygame.draw.circle(screen, Config.COLOR_WHITE, (cx + shine_offset1[0], cy + shine_offset1[1]), 1.0)
        pygame.draw.circle(screen, Config.COLOR_WHITE, (cx + shine_offset2[0], cy + shine_offset2[1]), 1.0)

# --- Food Entity ---
class Food:
    """Manages Food spawn mechanics and renders a cute pulsing circle with a shine."""
    def __init__(self):
        self.position = (0, 0)
        
    def respawn(self, snake_body, obstacles=None):
        """Finds a random grid cell not currently occupied by the snake's body or obstacles."""
        while True:
            pos = (random.randint(0, Config.GRID_COLS - 1), random.randint(0, Config.GRID_ROWS - 1))
            if pos not in snake_body:
                if obstacles is None or pos not in obstacles:
                    self.position = pos
                    break
                
    def draw(self, screen):
        """Draws food with a slow, smooth breathing pulse and a tiny light shine."""
        x = self.position[0] * Config.CELL_SIZE
        y = self.position[1] * Config.CELL_SIZE + Config.HEADER_HEIGHT
        
        # Calculate pulse size using sine wave based on time ticks
        time_ms = pygame.time.get_ticks()
        pulse = math.sin(time_ms * 0.007) * 2.0
        radius = (Config.CELL_SIZE // 2) - 3 + pulse
        
        # Center of the food tile
        cx = x + Config.CELL_SIZE // 2
        cy = y + Config.CELL_SIZE // 2
        
        # Draw main pastel pink food body
        pygame.draw.circle(screen, Config.COLOR_FOOD, (cx, cy), int(radius))
        
        # Draw a cute light green leaf at the top or a tiny shine
        shine_radius = max(1, int(radius * 0.25))
        shine_cx = cx - int(radius * 0.35)
        shine_cy = cy - int(radius * 0.35)
        pygame.draw.circle(screen, Config.COLOR_WHITE, (shine_cx, shine_cy), shine_radius)

# --- Cloud Decoration (Start Screen) ---
class Cloud:
    """Dreamy background clouds that slowly drift on the start screen."""
    def __init__(self):
        self.x = random.uniform(-100, Config.WINDOW_WIDTH)
        self.y = random.uniform(50, Config.WINDOW_HEIGHT - 100)
        self.speed = random.uniform(0.1, 0.4)
        self.size = random.uniform(40, 80)
        
    def update(self):
        self.x += self.speed
        if self.x > Config.WINDOW_WIDTH + 100:
            self.x = -150
            self.y = random.uniform(50, Config.WINDOW_HEIGHT - 100)
            self.speed = random.uniform(0.1, 0.4)
            
    def draw(self, screen):
        """Draws soft pastel clouds using stacked transparent-looking circles."""
        # Mix cloud color with lavender bg color
        cloud_color = (255, 255, 255) # Pure soft white
        cx, cy = int(self.x), int(self.y)
        r = int(self.size // 2)
        
        # Draw bubble groups
        pygame.draw.circle(screen, cloud_color, (cx, cy), r)
        pygame.draw.circle(screen, cloud_color, (cx - r // 2, cy + 5), int(r * 0.7))
        pygame.draw.circle(screen, cloud_color, (cx + r // 2, cy + 5), int(r * 0.7))
        pygame.draw.circle(screen, cloud_color, (cx + r // 3, cy - 5), int(r * 0.8))

# --- Game Controller Class ---
class Game:
    """Main game engine regulating screens, inputs, scores, and frame renders."""
    def __init__(self):
        # Set up display window
        self.screen = pygame.display.set_mode((Config.WINDOW_WIDTH, Config.WINDOW_HEIGHT))
        pygame.display.set_caption("Pastel Snake ☁️✨")
        self.clock = pygame.time.Clock()
        
        # Game states & scores
        self.state = Config.STATE_START
        self.score = 0
        self.highscore_manager = HighscoreManager()
        self.highscore = self.highscore_manager.load()
        self.difficulty = "MEDIUM"
        self.music_enabled = True
        
        # Audio Initialization & Synth SFX Generation
        try:
            # We initialize the mixer safely
            pygame.mixer.init(frequency=22050, size=-16, channels=1)
            self.sfx_eat = generate_sfx("eat")
            self.sfx_gameover = generate_sfx("gameover")
            self.sfx_click = generate_sfx("click")
            self.sfx_hover = generate_sfx("hover")
        except Exception as e:
            print(f"Mixer initialization failed: {e}")
            self.sfx_eat = None
            self.sfx_gameover = None
            self.sfx_click = None
            self.sfx_hover = None
        
        # Game objects
        self.snake = Snake()
        self.food = Food()
        self.particles = []
        
        # Symmetrical obstacle coordinates for Hard mode (avoiding center where snake spawns)
        self.obstacles = [
            (5, 5), (14, 5),
            (5, 14), (14, 14),
            (9, 5), (10, 5),
            (9, 14), (10, 14)
        ]
        
        # Decor elements for Start Screen
        self.clouds = [Cloud() for _ in range(5)]
        
        # Create start screen buttons with SFX callbacks
        btn_y = 350
        btn_width = 110
        btn_gap = 135
        start_x = (Config.WINDOW_WIDTH - (3 * btn_width + 2 * 25)) // 2
        
        self.diff_buttons = [
            Button(start_x, btn_y, btn_width, 45, "Easy", lambda: self.set_difficulty("EASY"), click_cb=lambda: self.play_sfx("click"), hover_cb=lambda: self.play_sfx("hover")),
            Button(start_x + btn_width + 25, btn_y, btn_width, 45, "Medium", lambda: self.set_difficulty("MEDIUM"), click_cb=lambda: self.play_sfx("click"), hover_cb=lambda: self.play_sfx("hover")),
            Button(start_x + (btn_width + 25) * 2, btn_y, btn_width, 45, "Hard", lambda: self.set_difficulty("HARD"), click_cb=lambda: self.play_sfx("click"), hover_cb=lambda: self.play_sfx("hover"))
        ]
        
        # Big start button
        self.btn_start = Button(
            Config.WINDOW_WIDTH // 2 - 100, 440, 200, 50,
            "Start Game ✨", self.start_game, bg_color=Config.COLOR_ACCENT,
            click_cb=lambda: self.play_sfx("click"), hover_cb=lambda: self.play_sfx("hover")
        )
        
        # Game Over Buttons
        self.btn_restart = Button(
            Config.WINDOW_WIDTH // 2 - 160, 440, 140, 45,
            "Play Again", self.start_game, bg_color=Config.COLOR_ACCENT,
            click_cb=lambda: self.play_sfx("click"), hover_cb=lambda: self.play_sfx("hover")
        )
        self.btn_quit = Button(
            Config.WINDOW_WIDTH // 2 + 20, 440, 140, 45,
            "Quit Game", self.quit_game, bg_color=Config.COLOR_BUTTON,
            click_cb=lambda: self.play_sfx("click"), hover_cb=lambda: self.play_sfx("hover")
        )
        
        # Universal mute button at top right
        self.btn_mute = Button(
            Config.WINDOW_WIDTH - 45 - 20, 18, 45, 44,
            "🔊", self.toggle_music, bg_color=Config.COLOR_BUTTON,
            click_cb=lambda: self.play_sfx("click"), hover_cb=lambda: self.play_sfx("hover")
        )
        
        # Track active mouse cursor status
        self.custom_cursor = False
        
    def start_game(self):
        """Initializes game entities and transitions to PLAYING state."""
        self.snake.reset()
        obstacles = self.obstacles if self.difficulty == "HARD" else []
        self.food.respawn(self.snake.body, obstacles)
        self.score = 0
        self.particles.clear()
        self.state = Config.STATE_PLAYING
        
    def set_difficulty(self, diff_name):
        self.difficulty = diff_name
        
    def quit_game(self):
        pygame.quit()
        sys.exit()
        
    def spawn_eating_particles(self, pos):
        """Spawns particle burst at the food coordinates."""
        # Convert food grid index to pixel coordinates
        x = pos[0] * Config.CELL_SIZE + Config.CELL_SIZE // 2
        y = pos[1] * Config.CELL_SIZE + Config.HEADER_HEIGHT + Config.CELL_SIZE // 2
        for _ in range(12):
            self.particles.append(Particle(x, y))
            
    def run(self):
        """Primary execution loop matching Pygame lifecycles."""
        running = True
        
        while running:
            # Check state-specific tick rate (Start screen and Game over run at a steady 60 FPS for smooth UI animations)
            if self.state == Config.STATE_PLAYING:
                # Use current difficulty speeds
                fps = Config.DIFFICULTY_SPEEDS[self.difficulty]
            else:
                fps = 60
                
            self.clock.tick(fps)
            self.handle_events()
            self.update()
            self.draw()
            
    def play_sfx(self, sfx_type):
        """Plays one of the mathematically generated retro sound effects."""
        if not self.music_enabled:
            return
        if sfx_type == "eat" and self.sfx_eat:
            self.sfx_eat.play()
        elif sfx_type == "gameover" and self.sfx_gameover:
            self.sfx_gameover.play()
        elif sfx_type == "click" and self.sfx_click:
            self.sfx_click.play()
        elif sfx_type == "hover" and self.sfx_hover:
            self.sfx_hover.play()

    def play_bgm(self):
        """Loads and plays background music from downloaded assets."""
        bgm_path = os.path.join(ASSETS_DIR, "bgm_generated.wav")
        if os.path.exists(bgm_path) and self.music_enabled:
            try:
                pygame.mixer.music.load(bgm_path)
                pygame.mixer.music.set_volume(0.20) # Soft, cozy volume
                pygame.mixer.music.play(loops=-1) # Loop indefinitely
            except Exception as e:
                print(f"Error playing BGM: {e}")

    def toggle_music(self):
        """Toggles music playback and sound availability."""
        self.music_enabled = not self.music_enabled
        if self.music_enabled:
            self.play_bgm()
        else:
            pygame.mixer.music.pause()

    def handle_events(self):
        """Processes user keystrokes, mouse operations, and window closures."""
        # Reset mouse cursor style to default at frame start. Buttons can set it to HAND if hovered.
        self.custom_cursor = False
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
        
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                self.quit_game()
                
            # Play music once background thread completes the download
            if event.type == EVENT_PLAY_MUSIC:
                self.play_bgm()
                
            # Process events for universal mute button
            self.btn_mute.handle_event(event)
                
            # --- START SCREEN EVENT HANDLING ---
            if self.state == Config.STATE_START:
                self.btn_start.handle_event(event)
                for btn in self.diff_buttons:
                    btn.handle_event(event)
                    
            # --- GAME OVER EVENT HANDLING ---
            elif self.state == Config.STATE_GAME_OVER:
                self.btn_restart.handle_event(event)
                self.btn_quit.handle_event(event)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                        self.start_game()
                    elif event.key == pygame.K_ESCAPE:
                        self.quit_game()
                        
            # --- PLAYING STATE EVENT HANDLING ---
            elif self.state == Config.STATE_PLAYING:
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.snake.set_direction((0, -1))
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.snake.set_direction((0, 1))
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        self.snake.set_direction((-1, 0))
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self.snake.set_direction((1, 0))
                    elif event.key == pygame.K_p:
                        self.state = Config.STATE_PAUSED
                        
            # --- PAUSED STATE EVENT HANDLING ---
            elif self.state == Config.STATE_PAUSED:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p or event.key == pygame.K_ESCAPE:
                        self.state = Config.STATE_PLAYING
                        
    def update(self):
        """Executes game logic updates (movements, physics, boundaries)."""
        # Updates cloud drifting (only on menus for cozy atmosphere)
        if self.state in (Config.STATE_START, Config.STATE_GAME_OVER):
            for cloud in self.clouds:
                cloud.update()
                
        # Handle snake movement and collisions in active play
        elif self.state == Config.STATE_PLAYING:
            collision = self.snake.move()
            
            # Check Obstacle Collision in Hard mode
            if not collision and self.difficulty == "HARD":
                if self.snake.body[0] in self.obstacles:
                    collision = True
                    
            if collision:
                self.trigger_game_over()
                return
                
            # Check if snake reached food
            if self.snake.body[0] == self.food.position:
                self.score += 10
                self.snake.grow()
                self.play_sfx("eat")
                self.spawn_eating_particles(self.food.position)
                obstacles = self.obstacles if self.difficulty == "HARD" else []
                self.food.respawn(self.snake.body, obstacles)
                
                # Check and update high score
                if self.score > self.highscore:
                    self.highscore = self.score
                    self.highscore_manager.save(self.highscore)
                    
        # Update particles (even during Game Over or Pause, if spawned)
        for particle in self.particles[:]:
            particle.update()
            if particle.alpha <= 0:
                self.particles.remove(particle)
                
    def trigger_game_over(self):
        """Enables transitioning to GAME OVER layout and saves final records."""
        self.state = Config.STATE_GAME_OVER
        self.play_sfx("gameover")
        if self.score > self.highscore:
            self.highscore = self.score
            self.highscore_manager.save(self.highscore)
            
    def draw(self):
        """Draws visual layers to the active window surface."""
        # Clear screen with background color
        self.screen.fill(Config.COLOR_BG)
        
        if self.state == Config.STATE_START:
            self.draw_start_screen()
        elif self.state == Config.STATE_PLAYING:
            self.draw_gameplay_screen()
        elif self.state == Config.STATE_PAUSED:
            self.draw_gameplay_screen()
            self.draw_pause_overlay()
        elif self.state == Config.STATE_GAME_OVER:
            self.draw_gameover_screen()
            
        # Draw universal mute button on top of all screens
        self.btn_mute.text = "🔊" if self.music_enabled else "🔇"
        self.btn_mute.draw(self.screen)
            
        pygame.display.flip()
        
    # --- Screen Draw Methods ---
    
    def draw_grid(self):
        """Draws a subtle grid patterns representing paths."""
        for x in range(0, Config.WINDOW_WIDTH, Config.CELL_SIZE):
            pygame.draw.line(self.screen, Config.COLOR_GRID, (x, Config.HEADER_HEIGHT), (x, Config.WINDOW_HEIGHT), 1)
        for y in range(Config.HEADER_HEIGHT, Config.WINDOW_HEIGHT, Config.CELL_SIZE):
            pygame.draw.line(self.screen, Config.COLOR_GRID, (0, y), (Config.WINDOW_WIDTH, y), 1)
            
    def draw_top_bar(self):
        """Renders beautiful top cards showing current score, highest records, and active state."""
        # Bottom dividing line
        pygame.draw.rect(self.screen, Config.COLOR_GRID, (0, Config.HEADER_HEIGHT - 3, Config.WINDOW_WIDTH, 3))
        
        # Left Score Card
        score_bg = pygame.Rect(20, 18, 140, 44)
        pygame.draw.rect(self.screen, Config.COLOR_BUTTON, score_bg, border_radius=8)
        # Inner white shine for depth
        pygame.draw.rect(self.screen, Config.COLOR_WHITE, score_bg, width=1, border_radius=8)
        
        font_score = load_font(20)
        score_lbl = font_score.render(f"Score: {self.score}", True, Config.COLOR_TEXT)
        self.screen.blit(score_lbl, score_lbl.get_rect(center=score_bg.center))
        
        # Title Header
        title_font = load_font(24) # Slightly smaller to ensure clean spacing
        title_lbl = title_font.render("Pastel Snake", True, Config.COLOR_TEXT)
        self.screen.blit(title_lbl, title_lbl.get_rect(center=(Config.WINDOW_WIDTH // 2, 40)))
        
        # Right High Score Card (Shifted left to make room for universal mute button)
        hs_bg = pygame.Rect(Config.WINDOW_WIDTH - 140 - 20 - 55, 18, 140, 44)
        pygame.draw.rect(self.screen, Config.COLOR_ACCENT, hs_bg, border_radius=8)
        pygame.draw.rect(self.screen, Config.COLOR_WHITE, hs_bg, width=1, border_radius=8)
        
        hs_lbl = font_score.render(f"Best: {self.highscore}", True, Config.COLOR_TEXT)
        self.screen.blit(hs_lbl, hs_lbl.get_rect(center=hs_bg.center))
        
    def draw_start_screen(self):
        """Start Screen: soft floating animations, difficulty selects, and cute clouds."""
        # 1. Background elements (clouds)
        for cloud in self.clouds:
            cloud.draw(self.screen)
            
        # Draw some soft floating decorative background circles
        t_ms = pygame.time.get_ticks()
        for i, color in enumerate([Config.COLOR_BUTTON, Config.COLOR_ACCENT, Config.COLOR_HEAD]):
            x = 80 + i * 200 + int(math.sin(t_ms * 0.001 + i) * 15)
            y = 120 + int(math.cos(t_ms * 0.0012 + i) * 12)
            pygame.draw.circle(self.screen, color, (x, y), 35, width=3)
            
        # 2. Cozy floating game logo
        float_y = math.sin(t_ms * 0.003) * 8.0
        
        # Card shadow
        logo_card = pygame.Rect(Config.WINDOW_WIDTH // 2 - 200, 110 + int(float_y), 400, 100)
        shadow_card = logo_card.copy()
        shadow_card.y += 4
        pygame.draw.rect(self.screen, (226, 218, 248), shadow_card, border_radius=20)
        
        # Card body
        pygame.draw.rect(self.screen, Config.COLOR_WHITE, logo_card, border_radius=20)
        pygame.draw.rect(self.screen, Config.COLOR_GRID, logo_card, width=3, border_radius=20)
        
        # Logo text
        title_font = load_font(44)
        title_surf = title_font.render("Pastel Snake", True, Config.COLOR_TEXT)
        self.screen.blit(title_surf, title_surf.get_rect(center=(logo_card.centerx, logo_card.centery - 10)))
        
        # Subtitle
        sub_font = load_font(18)
        sub_surf = sub_font.render("☁️ a dreamy classic snake adventure ☁️", True, Config.COLOR_BODY)
        self.screen.blit(sub_surf, sub_surf.get_rect(center=(logo_card.centerx, logo_card.centery + 25)))
        
        # High Score label
        hs_font = load_font(20)
        hs_surf = hs_font.render(f"High Score: {self.highscore}", True, Config.COLOR_TEXT)
        self.screen.blit(hs_surf, hs_surf.get_rect(center=(Config.WINDOW_WIDTH // 2, 250)))
        
        # Difficulty selection divider / header
        diff_lbl = sub_font.render("Choose Difficulty:", True, Config.COLOR_TEXT)
        self.screen.blit(diff_lbl, diff_lbl.get_rect(center=(Config.WINDOW_WIDTH // 2, 310)))
        
        # 3. Draw buttons
        for btn in self.diff_buttons:
            # Highlight selected difficulty button
            if btn.text.upper() == self.difficulty:
                btn.bg_color = Config.COLOR_HEAD  # Darker pastel purple when selected
                btn.text_color = Config.COLOR_WHITE
            else:
                btn.bg_color = Config.COLOR_BUTTON
                btn.text_color = Config.COLOR_TEXT
            btn.draw(self.screen)
            
        self.btn_start.draw(self.screen)
        
        # Footer
        footer_font = load_font(16)
        footer_surf = footer_font.render("Use Arrow Keys or WASD to navigate", True, Config.COLOR_TEXT)
        self.screen.blit(footer_surf, footer_surf.get_rect(center=(Config.WINDOW_WIDTH // 2, Config.WINDOW_HEIGHT - 40)))

    def draw_obstacles(self):
        """Draws static obstacles as cute rounded blocks in accent color with borders."""
        for obs in self.obstacles:
            x = obs[0] * Config.CELL_SIZE
            y = obs[1] * Config.CELL_SIZE + Config.HEADER_HEIGHT
            # Draw a cute, slightly smaller rounded box for the obstacle
            rect = pygame.Rect(x + 3, y + 3, Config.CELL_SIZE - 6, Config.CELL_SIZE - 6)
            # Accent color is #FFC8DD (Rose Accent) - looks like a cute barrier!
            pygame.draw.rect(self.screen, Config.COLOR_ACCENT, rect, border_radius=6)
            # Draw a soft dark border to make it distinct
            pygame.draw.rect(self.screen, Config.COLOR_TEXT, rect, width=2, border_radius=6)

    def draw_gameplay_screen(self):
        """Active Game State: Grid, Snake segments, Pulsing Food, and top score card."""
        self.draw_grid()
        self.food.draw(self.screen)
        
        # Draw obstacles if difficulty is HARD
        if self.difficulty == "HARD":
            self.draw_obstacles()
            
        self.snake.draw(self.screen)
        
        # Draw particles
        for particle in self.particles:
            particle.draw(self.screen)
            
        self.draw_top_bar()
        
    def draw_pause_overlay(self):
        """Translucent pause indicator overlaid on active grid."""
        # Draw translucent grey surface overlay
        overlay = pygame.Surface((Config.WINDOW_WIDTH, Config.WINDOW_HEIGHT - Config.HEADER_HEIGHT), pygame.SRCALPHA)
        # Soft transparent background (white-lavender at 65% opacity)
        overlay.fill((248, 246, 255, 160))
        self.screen.blit(overlay, (0, Config.HEADER_HEIGHT))
        
        # Draw Pause Card
        card_rect = pygame.Rect(Config.WINDOW_WIDTH // 2 - 120, Config.WINDOW_HEIGHT // 2 - 40, 240, 80)
        pygame.draw.rect(self.screen, Config.COLOR_WHITE, card_rect, border_radius=15)
        pygame.draw.rect(self.screen, Config.COLOR_GRID, card_rect, width=2, border_radius=15)
        
        pause_font = load_font(26)
        pause_surf = pause_font.render("Game Paused ☁️", True, Config.COLOR_TEXT)
        self.screen.blit(pause_surf, pause_surf.get_rect(center=(card_rect.centerx, card_rect.centery - 10)))
        
        resume_font = load_font(16)
        resume_surf = resume_font.render("Press 'P' to resume", True, Config.COLOR_BODY)
        self.screen.blit(resume_surf, resume_surf.get_rect(center=(card_rect.centerx, card_rect.centery + 20)))
        
    def draw_gameover_screen(self):
        """Game Over layout displaying scores, restart buttons, and cloud drifting."""
        for cloud in self.clouds:
            cloud.draw(self.screen)
            
        # Draw floating accent circles
        t_ms = pygame.time.get_ticks()
        for i, color in enumerate([Config.COLOR_FOOD, Config.COLOR_ACCENT]):
            x = 120 + i * 360 + int(math.sin(t_ms * 0.001 + i) * 12)
            y = 100 + int(math.cos(t_ms * 0.0011 + i) * 10)
            pygame.draw.circle(self.screen, color, (x, y), 25, width=2)
            
        # Game Over Card
        logo_card = pygame.Rect(Config.WINDOW_WIDTH // 2 - 200, 130, 400, 250)
        shadow_card = logo_card.copy()
        shadow_card.y += 4
        pygame.draw.rect(self.screen, (226, 218, 248), shadow_card, border_radius=20)
        pygame.draw.rect(self.screen, Config.COLOR_WHITE, logo_card, border_radius=20)
        pygame.draw.rect(self.screen, Config.COLOR_GRID, logo_card, width=3, border_radius=20)
        
        # Game Over title
        go_font = load_font(38)
        go_surf = go_font.render("Game Over 💖", True, Config.COLOR_TEXT)
        self.screen.blit(go_surf, go_surf.get_rect(center=(logo_card.centerx, logo_card.centery - 70)))
        
        # Details inside the card
        info_font = load_font(22)
        score_surf = info_font.render(f"Final Score: {self.score}", True, Config.COLOR_TEXT)
        self.screen.blit(score_surf, score_surf.get_rect(center=(logo_card.centerx, logo_card.centery - 10)))
        
        # Cute messages based on score
        sub_font = load_font(18)
        if self.score >= self.highscore and self.score > 0:
            msg = "Woohoo! New High Score! 🎉"
            msg_color = Config.COLOR_FOOD
        elif self.score > 100:
            msg = "Excellent run! So close! 💕"
            msg_color = Config.COLOR_BODY
        else:
            msg = "Sweet attempt! Try again! 🌸"
            msg_color = Config.COLOR_BODY
            
        msg_surf = sub_font.render(msg, True, msg_color)
        self.screen.blit(msg_surf, msg_surf.get_rect(center=(logo_card.centerx, logo_card.centery + 25)))
        
        hs_surf = sub_font.render(f"High Score to beat: {self.highscore}", True, Config.COLOR_TEXT)
        self.screen.blit(hs_surf, hs_surf.get_rect(center=(logo_card.centerx, logo_card.centery + 70)))
        
        # Draw action buttons
        self.btn_restart.draw(self.screen)
        self.btn_quit.draw(self.screen)

# --- Entrypoint execution ---
if __name__ == "__main__":
    game = Game()
    game.run()
