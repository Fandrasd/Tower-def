import arcade

SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
BASE_ENEMIES = 5
ENEMIES_PER_WAVE = 15
TOWER_RADIUS = 18
VICTORY_WAVE = 8


class Enemy:
    def __init__(self, wave, enemy_id):
        self.id = enemy_id
        self.t = 0
        self.speed = 0.00035
        self.radius = 12
        self.max_health = 25 + wave * 25
        self.health = self.max_health
        self.reward = 25
        self.wave = wave

    def update(self):
        self.t += self.speed
        return self.t >= 1

    def get_position(self, road_points):
        num_segments = len(road_points) - 1
        segment_index = min(int(self.t * num_segments), num_segments - 1)
        segment_t = (self.t * num_segments) - segment_index
        x1, y1 = road_points[segment_index]
        x2, y2 = road_points[segment_index + 1]
        x = x1 + (x2 - x1) * segment_t
        y = y1 + (y2 - y1) * segment_t
        return x, y

    def draw(self, road_points):
        x, y = self.get_position(road_points)
        arcade.draw_circle_filled(x, y, self.radius, (200, 50, 50))
        if self.health < self.max_health:
            health_width = (self.health / self.max_health) * (self.radius * 2)
            health_rect = arcade.rect.XYWH(
                x - health_width / 2,
                y + self.radius + 8,
                health_width,
                4
            )
            arcade.draw_rect_filled(health_rect, (0, 255, 0))


class Tower:
    def __init__(self, x, y, tower_type="basic"):
        self.x = x
        self.y = y
        self.radius = TOWER_RADIUS
        self.type = tower_type
        if tower_type == "basic":
            self.color = (0, 0, 255)
            self.range = 150
            self.damage = 10
            self.cooldown_max = 15
            self.cost = 75
        elif tower_type == "sniper":
            self.color = (128, 0, 128)
            self.range = 400
            self.damage = 50
            self.cooldown_max = 100
            self.cost = 200
        else:
            self.color = (255, 0, 0)
            self.range = 100
            self.damage = 5
            self.cooldown_max = 5
            self.cost = 125
        self.cooldown = 0
        self.show_range = False

    def update(self, enemies, road_points):
        if self.cooldown > 0:
            self.cooldown -= 1
            return
        for enemy in enemies:
            enemy_x, enemy_y = enemy.get_position(road_points)
            distance = ((self.x - enemy_x) ** 2 + (self.y - enemy_y) ** 2) ** 0.5
            if distance <= self.range:
                enemy.health -= self.damage
                self.cooldown = self.cooldown_max
                break

    def draw(self):
        if self.show_range:
            arcade.draw_circle_filled(self.x, self.y, self.range, (0, 100, 255, 40))
        arcade.draw_circle_filled(self.x, self.y, self.radius, self.color)


class BuyButton:
    def __init__(self, x, y, width, height, tower_type, cost, name):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.tower_type = tower_type
        self.cost = cost
        self.name = name
        self.is_hovered = False
        self.rect = arcade.rect.XYWH(x - width / 2, y - height / 2, width, height)
        self.title_text = arcade.Text(
            name, x, y + 10,
            (255, 255, 255), 14,
            anchor_x="center", anchor_y="center", bold=True
        )
        self.price_text = arcade.Text(
            f"${cost}", x, y - 15,
            (255, 215, 0), 12,
            anchor_x="center", anchor_y="center", bold=True
        )

    def draw(self):
        color = (120, 120, 120) if self.is_hovered else (80, 80, 80)
        arcade.draw_rect_filled(self.rect, color)
        self.title_text.draw()
        self.price_text.draw()

    def check_hover(self, mouse_x, mouse_y):
        self.is_hovered = self.rect.point_in_rect((mouse_x, mouse_y))
        return self.is_hovered

    def check_click(self, mouse_x, mouse_y):
        return self.is_hovered


class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.background_color = (50, 50, 80)
        self.title = arcade.Text(
            "TOWER DEFENSE",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 100,
            (255, 255, 255), 60, anchor_x="center", bold=True
        )
        self.subtitle = arcade.Text(
            "Защитите башню от врагов!",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 40,
            (200, 200, 200), 24, anchor_x="center"
        )
        self.start_text = arcade.Text(
            "Нажмите ПРОБЕЛ для начала игры",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50,
            (255, 255, 255), 28, anchor_x="center", bold=True
        )
        self.exit_text = arcade.Text(
            "ESC - выход",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 100,
            (200, 200, 200), 18, anchor_x="center"
        )

    def on_draw(self):
        self.clear()
        self.title.draw()
        self.subtitle.draw()
        self.start_text.draw()
        self.exit_text.draw()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE:
            game_view = TD()
            self.window.show_view(game_view)
        elif key == arcade.key.ESCAPE:
            arcade.close_window()


class TD(arcade.View):
    def __init__(self):
        super().__init__()
        self.background_color = (220, 220, 220)
        self.enemies = []
        self.towers = []
        self.buttons = []
        self.selected_tower_type = None
        self.preview_tower = None
        self.money = 150
        self.health = 150
        self.wave = 1
        self.enemies_to_spawn = 0
        self.enemies_killed = 0
        self.enemies_escaped = 0
        self.spawn_timer = 0
        self.wave_active = False
        self.road_points = self.create_road()
        self.road_segments = self.create_road_segments()
        self.ui_texts = []
        self.setup_ui()
        self.start_wave()

    def create_road(self):
        points = []
        start_x = 30
        start_y = 200
        points.append((start_x, start_y))
        x, y = start_x, start_y
        segment = 120
        for _ in range(4):
            x += segment
            points.append((x, y))
            y += segment
            points.append((x, y))
            y += segment
            points.append((x, y))
            x += segment
            points.append((x, y))
            y -= segment
            points.append((x, y))
            y -= segment
            points.append((x, y))
        return points

    def create_road_segments(self):
        segments = []
        road_width = 45
        for i in range(len(self.road_points) - 1):
            x1, y1 = self.road_points[i]
            x2, y2 = self.road_points[i + 1]
            if x1 == x2:
                left = x1 - road_width // 2
                right = x1 + road_width // 2
                bottom = min(y1, y2) - road_width // 2
                top = max(y1, y2) + road_width // 2
            else:
                left = min(x1, x2) - road_width // 2
                right = max(x1, x2) + road_width // 2
                bottom = y1 - road_width // 2
                top = y1 + road_width // 2
            segments.append((left, right, bottom, top))
        return segments

    def is_on_road(self, x, y):
        for left, right, bottom, top in self.road_segments:
            if left <= x <= right and bottom <= y <= top:
                return True
        return False

    def setup_ui(self):
        x = 20
        y = SCREEN_HEIGHT - 40
        self.money_text = arcade.Text(f"Деньги: ${self.money}", x, y, (255, 215, 0), 24, bold=True)
        self.ui_texts.append(self.money_text)
        y -= 35
        self.health_text = arcade.Text(f"Здоровье: {self.health}", x, y, (0, 255, 0), 24, bold=True)
        self.ui_texts.append(self.health_text)
        y -= 35
        self.wave_text = arcade.Text(f"Волна: {self.wave}", x, y, (0, 255, 255), 24, bold=True)
        self.ui_texts.append(self.wave_text)
        y -= 35
        self.enemies_text = arcade.Text("Враги: 0/0", x, y, (255, 255, 255), 20, bold=True)
        self.ui_texts.append(self.enemies_text)
        button_width = 140
        button_height = 70
        start_x = 350
        start_y = 100
        tower_config = [
            ("basic", 75, "Обычная"),
            ("sniper", 200, "Снайпер"),
            ("machine", 125, "Пулемёт")
        ]
        for i, (tower_type, cost, name) in enumerate(tower_config):
            x = start_x + i * (button_width + 15)
            button = BuyButton(x, start_y, button_width, button_height, tower_type, cost, name)
            self.buttons.append(button)
        self.instruction_text = arcade.Text(
            "SPACE - пропустить\nM - деньги\nESC - меню",
            20, 60, (255, 255, 255), 14
        )
        self.ui_texts.append(self.instruction_text)

    def start_wave(self):
        total_enemies = BASE_ENEMIES + self.wave * ENEMIES_PER_WAVE
        self.enemies_to_spawn = total_enemies
        self.enemies_killed = 0
        self.enemies_escaped = 0
        self.spawn_timer = 10
        self.wave_active = True

    def enemies_left(self):
        return self.enemies_to_spawn + len(self.enemies)

    def update_ui(self):
        self.money_text.text = f"Деньги: ${self.money}"
        if self.health > 60:
            self.health_text.color = (0, 255, 0)
        elif self.health > 30:
            self.health_text.color = (255, 255, 0)
        else:
            self.health_text.color = (255, 0, 0)
        self.health_text.text = f"Здоровье: {self.health}"
        self.wave_text.text = f"Волна: {self.wave}"
        total = BASE_ENEMIES + self.wave * ENEMIES_PER_WAVE
        remaining = self.enemies_left()
        self.enemies_text.text = f"Враги: {remaining}/{total}"
        self.enemies_text.color = (255, 255, 255) if remaining > 0 else (0, 255, 0)

    def on_draw(self):
        self.clear()
        for i in range(len(self.road_points) - 1):
            x1, y1 = self.road_points[i]
            x2, y2 = self.road_points[i + 1]
            arcade.draw_line(x1, y1, x2, y2, (101, 67, 33), 45)
        for enemy in self.enemies:
            enemy.draw(self.road_points)
        for tower in self.towers:
            tower.draw()
        if self.preview_tower:
            self.preview_tower.draw()
        for button in self.buttons:
            button.draw()
        for text_obj in self.ui_texts:
            text_obj.draw()

    def on_update(self, delta_time):
        if self.health <= 0:
            game_over_view = GameOverView(self.wave)
            self.window.show_view(game_over_view)
            return
        if self.wave > VICTORY_WAVE:
            victory_view = VictoryView()
            self.window.show_view(victory_view)
            return
        if self.wave_active and self.enemies_to_spawn > 0:
            if self.spawn_timer <= 0:
                self.enemies.append(Enemy(self.wave, len(self.enemies)))
                self.enemies_to_spawn -= 1
                self.spawn_timer = 50
            else:
                self.spawn_timer -= 1
        if self.wave_active and self.enemies_to_spawn == 0 and len(self.enemies) == 0:
            self.wave += 1
            self.wave_active = False
            self.money += 50
            if self.wave <= VICTORY_WAVE:
                self.start_wave()
        enemies_to_remove = []
        for enemy in self.enemies:
            if enemy.update():
                self.health -= 15 + enemy.wave * 3
                self.enemies_escaped += 1
                enemies_to_remove.append(enemy)
            elif enemy.health <= 0:
                self.money += enemy.reward
                self.enemies_killed += 1
                enemies_to_remove.append(enemy)
        for enemy in enemies_to_remove:
            if enemy in self.enemies:
                self.enemies.remove(enemy)
        for tower in self.towers:
            tower.update(self.enemies, self.road_points)
        self.update_ui()

    def on_mouse_motion(self, x, y, dx, dy):
        for button in self.buttons:
            button.check_hover(x, y)
        if self.selected_tower_type and x < SCREEN_WIDTH:
            if not self.preview_tower:
                self.preview_tower = Tower(x, y, self.selected_tower_type)
                self.preview_tower.show_range = True
            else:
                self.preview_tower.x, self.preview_tower.y = x, y

    def on_mouse_press(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            for btn in self.buttons:
                if btn.check_click(x, y):
                    if self.money >= btn.cost:
                        self.selected_tower_type = btn.tower_type
                    return
            if self.selected_tower_type and x < SCREEN_WIDTH:
                if self.is_on_road(x, y):
                    return
                can_place = True
                for tower in self.towers:
                    distance = ((tower.x - x) ** 2 + (tower.y - y) ** 2) ** 0.5
                    if distance < (tower.radius + TOWER_RADIUS) * 2:
                        can_place = False
                        break
                if can_place:
                    cost = next((btn.cost for btn in self.buttons if btn.tower_type == self.selected_tower_type), 50)
                    if self.money >= cost:
                        self.towers.append(Tower(x, y, self.selected_tower_type))
                        self.money -= cost
                        self.selected_tower_type = None
                        self.preview_tower = None
            elif x >= SCREEN_WIDTH:
                self.selected_tower_type = None
                self.preview_tower = None
            elif not self.selected_tower_type:
                for tower in self.towers:
                    distance = ((tower.x - x) ** 2 + (tower.y - y) ** 2) ** 0.5
                    tower.show_range = distance <= tower.radius

    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE:
            self.enemies.clear()
            self.enemies_to_spawn = 0
            self.money += 50
        elif key == arcade.key.M:
            self.money += 100
        elif key == arcade.key.ESCAPE:
            menu_view = MenuView()
            self.window.show_view(menu_view)


class GameOverView(arcade.View):
    def __init__(self, wave):
        super().__init__()
        self.background_color = (30, 30, 30)
        self.title = arcade.Text(
            "GAME OVER",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50,
            (255, 0, 0), 60, anchor_x="center", bold=True
        )
        self.wave_text = arcade.Text(
            f"Волна: {wave}",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 20,
            (255, 255, 255), 30, anchor_x="center"
        )
        self.restart_text = arcade.Text(
            "Нажмите R для рестарта",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 80,
            (200, 200, 200), 24, anchor_x="center"
        )
        self.menu_text = arcade.Text(
            "ESC - главное меню",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 120,
            (200, 200, 200), 20, anchor_x="center"
        )

    def on_draw(self):
        self.clear()
        self.title.draw()
        self.wave_text.draw()
        self.restart_text.draw()
        self.menu_text.draw()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.R:
            game_view = TD()
            self.window.show_view(game_view)
        elif key == arcade.key.ESCAPE:
            menu_view = MenuView()
            self.window.show_view(menu_view)


class VictoryView(arcade.View):
    def __init__(self):
        super().__init__()
        self.background_color = (20, 40, 20)
        self.title = arcade.Text(
            "ПОБЕДА!",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50,
            (255, 215, 0), 70, anchor_x="center", bold=True
        )
        self.victory_text = arcade.Text(
            f"Вы прошли все {VICTORY_WAVE} волн!",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 20,
            (255, 255, 255), 30, anchor_x="center"
        )
        self.restart_text = arcade.Text(
            "Нажмите R для новой игры",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 80,
            (200, 200, 200), 24, anchor_x="center"
        )
        self.menu_text = arcade.Text(
            "ESC - главное меню",
            SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 120,
            (200, 200, 200), 20, anchor_x="center"
        )

    def on_draw(self):
        self.clear()
        self.title.draw()
        self.victory_text.draw()
        self.restart_text.draw()
        self.menu_text.draw()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.R:
            game_view = TD()
            self.window.show_view(game_view)
        elif key == arcade.key.ESCAPE:
            menu_view = MenuView()
            self.window.show_view(menu_view)


def main():
    window = arcade.Window(SCREEN_WIDTH, SCREEN_HEIGHT, "Tower Defense")
    menu_view = MenuView()
    window.show_view(menu_view)
    arcade.run()


if __name__ == "__main__":
    main()