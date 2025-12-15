import pygame
import sys
import random
from collections import deque

# Constants
CELL_SIZE = 20
GRID_WIDTH = 30
GRID_HEIGHT = 20
SCREEN_WIDTH = CELL_SIZE * GRID_WIDTH
SCREEN_HEIGHT = CELL_SIZE * GRID_HEIGHT

# Speeds (ticks per second)
SPEEDS = {
    "SLOW": 8,
    "MEDIUM": 12,
    "FAST": 18,
}

# Themes
THEMES = {
    "DEFAULT": {
        "bg": (0, 0, 0),
        "grid": (40, 40, 40),
        "snake": (0, 200, 0),
        "snake_head": (0, 255, 0),
        "food": (200, 0, 0),
        "text": (255, 255, 255),
    },
    "CHRISTMAS": {
        "bg": (5, 30, 10),
        "grid": (20, 50, 20),
        "snake": [(200, 0, 0), (255, 255, 255)],  # candy cane (alternating)
        "snake_head": (255, 215, 0),
        "food": (180, 30, 30),  # gift box base
        "text": (240, 240, 240),
        "snow": (240, 250, 255),
    },
}

pygame.init()
FONT = pygame.font.SysFont("Arial", 20)
BIG_FONT = pygame.font.SysFont("Arial", 36)
CLOCK = pygame.time.Clock()

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Snake - Pygame")


def draw_text(surface, text, pos, color, font=FONT):
    surf = font.render(text, True, color)
    surface.blit(surf, pos)


def random_cell(exclude):
    while True:
        x = random.randrange(GRID_WIDTH)
        y = random.randrange(GRID_HEIGHT)
        if (x, y) not in exclude:
            return x, y


def bfs_path_to_food(snake, food, grid_width, grid_height):
    """Find shortest path from snake head to food using BFS.

    Returns a list of direction tuples [(dx,dy), ...] representing steps from head
    to food. If no path found returns empty list.
    """
    head = snake[0]
    if head == food:
        return []

    # Treat body except tail as obstacles (tail will move)
    blocked = set(snake[:-1])

    queue = deque([(head, [])])
    visited = {head}

    directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]  # up, down, left, right

    while queue:
        (x, y), path = queue.popleft()

        for dx, dy in directions:
            nx, ny = x + dx, y + dy

            # Check bounds
            if not (0 <= nx < grid_width and 0 <= ny < grid_height):
                continue

            if (nx, ny) in blocked or (nx, ny) in visited:
                continue

            new_path = path + [(dx, dy)]

            if (nx, ny) == food:
                return new_path

            visited.add((nx, ny))
            queue.append(((nx, ny), new_path))

    return []


class Snowflake:
    def __init__(self):
        self.x = random.uniform(0, SCREEN_WIDTH)
        self.y = random.uniform(-SCREEN_HEIGHT, 0)
        self.speed = random.uniform(20, 80)
        self.size = random.randint(1, 3)

    def update(self, dt):
        self.y += self.speed * dt
        if self.y > SCREEN_HEIGHT:
            self.y = random.uniform(-SCREEN_HEIGHT, 0)
            self.x = random.uniform(0, SCREEN_WIDTH)

    def draw(self, surface, color):
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), self.size)


class Game:
    def __init__(self):
        self.state = "MENU"
        self.speed_choice = "MEDIUM"
        self.theme_choice = "DEFAULT"
        self.autoplay = False
        self.reset()

    def reset(self):
        self.snake = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = (1, 0)
        self.next_direction = self.direction
        self.spawn_food()
        self.grow = False
        self.score = 0
        self.game_over = False
        self.snowflakes = [Snowflake() for _ in range(80)]
        self.ai_path = []

    def spawn_food(self):
        self.food = random_cell(self.snake)

    def set_speed(self, key):
        if key == pygame.K_1:
            self.speed_choice = "SLOW"
        elif key == pygame.K_2:
            self.speed_choice = "MEDIUM"
        elif key == pygame.K_3:
            self.speed_choice = "FAST"

    def set_theme(self, key):
        if key == pygame.K_d:
            self.theme_choice = "DEFAULT"
        elif key == pygame.K_c:
            self.theme_choice = "CHRISTMAS"

    def handle_menu_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.set_speed(event.key)
            elif event.key in (pygame.K_d, pygame.K_c):
                self.set_theme(event.key)
            elif event.key == pygame.K_RETURN:
                self.reset()
                self.state = "PLAYING"
            elif event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()

    def handle_playing_event(self, event):
        if event.type == pygame.KEYDOWN:
            # Toggle autoplay with P
            if event.key == pygame.K_p:
                self.autoplay = not self.autoplay
                return

            # Only accept manual input when autoplay is off
            if not self.autoplay:
                if event.key in (pygame.K_UP, pygame.K_w) and self.direction != (0, 1):
                    self.next_direction = (0, -1)
                elif event.key in (pygame.K_DOWN, pygame.K_s) and self.direction != (
                    0,
                    -1,
                ):
                    self.next_direction = (0, 1)
                elif event.key in (pygame.K_LEFT, pygame.K_a) and self.direction != (
                    1,
                    0,
                ):
                    self.next_direction = (-1, 0)
                elif event.key in (pygame.K_RIGHT, pygame.K_d) and self.direction != (
                    -1,
                    0,
                ):
                    self.next_direction = (1, 0)

            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()

    def get_ai_direction(self):
        """Compute next move using BFS towards the food, fallback to safe move."""
        path = bfs_path_to_food(self.snake, self.food, GRID_WIDTH, GRID_HEIGHT)
        if path:
            dx, dy = path[0]
            # avoid reversing directly
            if (dx, dy) == (-self.direction[0], -self.direction[1]):
                return self.direction
            return dx, dy

        # Fallback: choose any safe non-reverse direction
        head = self.snake[0]
        directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]
        safe = []
        for dx, dy in directions:
            nx, ny = head[0] + dx, head[1] + dy
            if (
                0 <= nx < GRID_WIDTH
                and 0 <= ny < GRID_HEIGHT
                and (nx, ny) not in self.snake
            ):
                if (dx, dy) != (-self.direction[0], -self.direction[1]):
                    safe.append((dx, dy))

        if safe:
            return random.choice(safe)

        return self.direction

    def update(self, dt):
        if self.state == "PLAYING" and not self.game_over:
            # Move snake at fixed intervals controlled by speed setting
            pass

    def step(self):
        # Apply next direction and move
        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (
            (head[0] + self.direction[0]) % GRID_WIDTH,
            (head[1] + self.direction[1]) % GRID_HEIGHT,
        )

        # Check wall collision if we do not want wrap-around
        # For classic behavior, consider walls as death. We'll enforce walls.
        if not (0 <= new_head[0] < GRID_WIDTH and 0 <= new_head[1] < GRID_HEIGHT):
            self.game_over = True
            return

        if new_head in self.snake:
            self.game_over = True
            return

        self.snake.insert(0, new_head)
        if new_head == self.food:
            self.score += 1
            self.spawn_food()
        else:
            self.snake.pop()

    def draw_grid(self, theme):
        # optional subtle grid
        grid_color = theme.get("grid")
        for x in range(0, SCREEN_WIDTH, CELL_SIZE):
            pygame.draw.line(screen, grid_color, (x, 0), (x, SCREEN_HEIGHT))
        for y in range(0, SCREEN_HEIGHT, CELL_SIZE):
            pygame.draw.line(screen, grid_color, (0, y), (SCREEN_WIDTH, y))

    def draw(self):
        theme = THEMES[self.theme_choice]
        screen.fill(theme["bg"])

        if self.theme_choice == "CHRISTMAS":
            for s in self.snowflakes:
                s.draw(screen, theme["snow"])

        # draw grid
        self.draw_grid(theme)

        # draw food
        fx, fy = self.food
        food_rect = pygame.Rect(fx * CELL_SIZE, fy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        if self.theme_choice == "CHRISTMAS":
            # draw as gift box with ribbon
            pygame.draw.rect(screen, (200, 20, 20), food_rect)
            pygame.draw.rect(
                screen,
                (245, 210, 0),
                (food_rect.x + 6, food_rect.y + 2, 4, CELL_SIZE - 4),
            )
            pygame.draw.rect(
                screen,
                (245, 210, 0),
                (food_rect.x + 2, food_rect.y + 6, CELL_SIZE - 4, 4),
            )
        else:
            pygame.draw.rect(screen, theme["food"], food_rect)

        # draw snake
        for i, (x, y) in enumerate(self.snake):
            rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            if i == 0:
                pygame.draw.rect(screen, theme["snake_head"], rect)
            else:
                if self.theme_choice == "CHRISTMAS":
                    # candy cane pattern
                    color = theme["snake"][i % 2]
                    pygame.draw.rect(screen, color, rect)
                else:
                    pygame.draw.rect(screen, theme["snake"], rect)

        # HUD
        draw_text(screen, f"Score: {self.score}", (10, 10), theme["text"])
        draw_text(screen, f"Speed: {self.speed_choice}", (10, 34), theme["text"])
        draw_text(screen, f"Theme: {self.theme_choice}", (10, 58), theme["text"])
        autoplay_status = "ON" if self.autoplay else "OFF"
        draw_text(screen, f"Autoplay (P): {autoplay_status}", (10, 82), theme["text"])

        if self.game_over:
            draw_text(
                screen,
                "GAME OVER",
                (SCREEN_WIDTH // 2 - 80, SCREEN_HEIGHT // 2 - 30),
                theme["text"],
                BIG_FONT,
            )
            draw_text(
                screen,
                "R = Restart    M = Menu",
                (SCREEN_WIDTH // 2 - 120, SCREEN_HEIGHT // 2 + 10),
                theme["text"],
            )

    def run(self):
        tick_accumulator = 0.0
        tick_interval = 1.0 / SPEEDS[self.speed_choice]
        while True:
            dt = CLOCK.tick(60) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if self.state == "MENU":
                    self.handle_menu_event(event)
                elif self.state == "PLAYING":
                    self.handle_playing_event(event)
                elif self.state == "GAME_OVER":
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_r:
                            self.reset()
                            self.state = "PLAYING"
                        elif event.key == pygame.K_m:
                            self.state = "MENU"

            # Update theme-specific animations
            if self.theme_choice == "CHRISTMAS":
                for s in self.snowflakes:
                    s.update(dt)

            if self.state == "PLAYING" and not self.game_over:
                # update tick interval in case speed choice changed
                tick_interval = 1.0 / SPEEDS[self.speed_choice]
                tick_accumulator += dt
                # step when enough time accumulated
                while tick_accumulator >= tick_interval:
                    tick_accumulator -= tick_interval
                    # AI decides next move when autoplay is enabled
                    if self.autoplay:
                        self.next_direction = self.get_ai_direction()
                    self.step()

            # state transitions
            if self.game_over:
                self.state = "GAME_OVER"

            # Drawing
            if self.state == "MENU":
                screen.fill(THEMES[self.theme_choice]["bg"])
                draw_text(
                    screen,
                    "Snake - Pygame",
                    (SCREEN_WIDTH // 2 - 120, 60),
                    THEMES[self.theme_choice]["text"],
                    BIG_FONT,
                )
                draw_text(
                    screen,
                    "Select Speed: 1) Slow  2) Medium  3) Fast",
                    (SCREEN_WIDTH // 2 - 200, 140),
                    THEMES[self.theme_choice]["text"],
                )
                draw_text(
                    screen,
                    f"Selected: {self.speed_choice}",
                    (SCREEN_WIDTH // 2 - 80, 170),
                    THEMES[self.theme_choice]["text"],
                )
                draw_text(
                    screen,
                    "Select Theme: D) Default  C) Christmas",
                    (SCREEN_WIDTH // 2 - 200, 210),
                    THEMES[self.theme_choice]["text"],
                )
                draw_text(
                    screen,
                    f"Selected Theme: {self.theme_choice}",
                    (SCREEN_WIDTH // 2 - 100, 240),
                    THEMES[self.theme_choice]["text"],
                )
                draw_text(
                    screen,
                    "Press Enter to Start",
                    (SCREEN_WIDTH // 2 - 110, SCREEN_HEIGHT - 80),
                    THEMES[self.theme_choice]["text"],
                )
                draw_text(
                    screen,
                    "During play: P = Toggle Autoplay",
                    (SCREEN_WIDTH // 2 - 140, SCREEN_HEIGHT - 50),
                    THEMES[self.theme_choice]["text"],
                )
            else:
                self.draw()

            pygame.display.flip()


if __name__ == "__main__":
    Game().run()
