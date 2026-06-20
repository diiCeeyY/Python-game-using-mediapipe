import sys
import os
import sqlite3
import time
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtGui import QPainter, QPixmap, QKeyEvent, QTransform, QColor, QPen, QFont, QLinearGradient, QPolygonF, QBrush, QImage, QFontDatabase
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from mediapipe_blink_detector import MediaPipeBlinkDetector

class GameWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Player Walking Test")
        self.resize(1280, 720)

        self.custom_font_family = "Arial"
        font_path = os.path.join("assets", "minecraft.ttf")
        if os.path.exists(font_path):
            font_id = QFontDatabase.addApplicationFont(font_path)
            if font_id != -1:
                families = QFontDatabase.applicationFontFamilies(font_id)
                if families:
                    self.custom_font_family = families[0]
        else:
            print(f"Custom font not found at {font_path}, please place your downloaded font there.")

        self.walk_frames_right = []
        self.walk_frames_left = []
        
        walk_dir = os.path.join("assets", "walking")
        for i in range(1, 9):
            frame_path = os.path.join(walk_dir, f"walk{i}.png")
            pixmap = QPixmap(frame_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaledToHeight(
                    175, 
                    Qt.SmoothTransformation
                )
                self.walk_frames_right.append(scaled_pixmap)
                transform = QTransform().scale(-1, 1)
                self.walk_frames_left.append(scaled_pixmap.transformed(transform))
            else:
                print(f"Failed to load frame {frame_path}")
        
        if not self.walk_frames_right:
            print("No walk frames loaded! Make sure assets/walking/walk1.png to walk8.png exist.")

        self.idle_frames_right = []
        self.idle_frames_left = []
        
        idle_dir = os.path.join("assets", "idle")
        for i in range(1, 5):
            frame_path = os.path.join(idle_dir, f"idle{i}.png")
            pixmap = QPixmap(frame_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaledToHeight(
                    175, 
                    Qt.SmoothTransformation
                )
                self.idle_frames_right.append(scaled_pixmap)
                transform = QTransform().scale(-1, 1)
                self.idle_frames_left.append(scaled_pixmap.transformed(transform))
            else:
                print(f"Failed to load frame {frame_path}")

        self.jump_walk_frames_right = []
        self.jump_walk_frames_left = []
        jump_walk_dir = os.path.join("assets", "jump_walking")
        for i in range(1, 6):
            frame_path = os.path.join(jump_walk_dir, f"jump{i}.png")
            pixmap = QPixmap(frame_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaledToHeight(200, Qt.SmoothTransformation)
                self.jump_walk_frames_right.append(scaled_pixmap)
                transform = QTransform().scale(-1, 1)
                self.jump_walk_frames_left.append(scaled_pixmap.transformed(transform))
            else:
                print(f"Failed to load frame {frame_path}")

        self.jump_straight_frames_right = []
        self.jump_straight_frames_left = []
        jump_straight_dir = os.path.join("assets", "jump_straight")
        for i in range(1, 6):
            frame_path = os.path.join(jump_straight_dir, f"jump{i}.png")
            pixmap = QPixmap(frame_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaledToHeight(200, Qt.SmoothTransformation)
                self.jump_straight_frames_right.append(scaled_pixmap)
                transform = QTransform().scale(-1, 1)
                self.jump_straight_frames_left.append(scaled_pixmap.transformed(transform))
            else:
                print(f"Failed to load frame {frame_path}")

        self.blink_frames_right = []
        self.blink_frames_left = []
        blink_dir = os.path.join("assets", "blinking")
        for i in range(1, 4):
            frame_path = os.path.join(blink_dir, f"blink{i}.png")
            pixmap = QPixmap(frame_path)
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaledToHeight(175, Qt.SmoothTransformation)
                self.blink_frames_right.append(scaled_pixmap)
                transform = QTransform().scale(-1, 1)
                self.blink_frames_left.append(scaled_pixmap.transformed(transform))
            else:
                print(f"Failed to load frame {frame_path}")

        self.bedroom_pixmap = QPixmap(os.path.join("assets", "house", "bedroom_1", "bedroom1.png"))
        self.corridor_pixmap = QPixmap(os.path.join("assets", "house", "corridor", "corridor.png"))
        self.game_over_pixmap = QPixmap(os.path.join("assets", "gameover", "gameover.jpg"))
        self.title_pixmap = QPixmap(os.path.join("assets", "title screen", "title.jpg"))
        self.camera_pixmap = None
        
        self.current_room = "bedroom"
        self.bg_pixmap = self.bedroom_pixmap
        self.game_state = "title"
        self.title_blink_count = 0
        self.blackout_timer = 0
        
        if self.bedroom_pixmap.isNull() or self.corridor_pixmap.isNull():
            print("Failed to load background images")
            
        fl_path = os.path.join("assets", "flashlight", "flashlight.png")
        self.flashlight_pixmap = QPixmap(fl_path)
        if not self.flashlight_pixmap.isNull():
            self.flashlight_pixmap = self.flashlight_pixmap.scaledToHeight(30, Qt.SmoothTransformation)
        else:
            print(f"Failed to load flashlight image {fl_path}")

        self.proto_frames_right = []
        self.proto_frames_left = []
        proto_dir = os.path.join("assets", "them")
        
        for i in range(1, 3):
            frame_path = os.path.join(proto_dir, f"them{i}.png")
            pixmap = QPixmap(frame_path)
            if not pixmap.isNull():
                scaled = pixmap.scaledToHeight(175, Qt.SmoothTransformation)
                self.proto_frames_right.append(scaled)
                self.proto_frames_left.append(scaled.transformed(QTransform().scale(-1, 1)))
            else:
                print(f"Failed to load enemy frame {frame_path}")
                
        blind_path = os.path.join(proto_dir, "them_blind.png")
        blind_pixmap = QPixmap(blind_path)
        if not blind_pixmap.isNull():
            scaled = blind_pixmap.scaledToHeight(140, Qt.SmoothTransformation)
            self.proto_frames_right.append(scaled)
            self.proto_frames_left.append(scaled.transformed(QTransform().scale(-1, 1)))
                
        self.them_list = []
        self.them_max = 3
        self.them_spawn_timer = 120
        self.them_spawn_cooldown_base = 90
        self.proto_shake_timer = 0
        
        self.proto2_frames_right = []
        self.proto2_frames_left = []
        proto2_dir = os.path.join("assets", "the prototype")
        
        for i in range(1, 6):
            frame_path = os.path.join(proto2_dir, f"prototype{i}.png")
            pixmap = QPixmap(frame_path)
            if not pixmap.isNull():
                scaled = pixmap.scaledToHeight(175, Qt.SmoothTransformation)
                self.proto2_frames_right.append(scaled)
                self.proto2_frames_left.append(scaled.transformed(QTransform().scale(-1, 1)))
                
        self.proto2_x = 1280.0 * 1.5 / 2.0 - 500.0
        self.proto2_state = "idle" 
        self.proto2_frame = 0.0
        self.proto2_timer = 60
        self.proto2_facing_right = True
        self.proto2_visible = False
        self.proto2_spawn_timer = 240

        self.trigger_blink = False
        self.is_blinking = False
        self.eyelid_progress = 0.0
        self.eyes_closed_held = False
        self.blink_cooldown = 0
        self.blink_cooldown_max = 30
        self.blink_frame_counter = 0.0
        
        self.flashlight_active = False
        self.flashlight_target_angle = 0.0
        self.flashlight_display_angle = 0.0
        self.flashlight_equip_progress = 0.0

        def handle_real_blink(count):
            self.trigger_blink = True
            if getattr(self, 'game_state', 'playing') == "title":
                self.title_blink_count += 1
                if self.title_blink_count >= 1:
                    self.game_state = "playing"
            
        def handle_frame(annotated, info):
            self.flashlight_active = info.get("flashlight_active", False)
            self.flashlight_target_angle = info.get("flashlight_angle", 0.0)
            if annotated is not None:
                import cv2
                h, w, c = annotated.shape
                bytes_per_line = c * w
                q_img = QImage(annotated.data, w, h, bytes_per_line, QImage.Format_RGB888).rgbSwapped()
                self.camera_pixmap = QPixmap.fromImage(q_img)
            
        self.blink_detector = MediaPipeBlinkDetector(
            on_blink=handle_real_blink,
            on_frame=handle_frame,
            show_window=False,
            consec_frames=3,
            ear_threshold=0.18
        )
        self.blink_detector.run_async()

        self.player_x = 1280.0 * 1.5 / 2.0
        self.player_y = 720.0 * 1.5 * (600.0 / 720.0)
        self.player_speed = 5.0
        
        self.velocity_y = 0.0
        self.gravity = 0.45
        self.jump_strength = -7.5
        self.ground_y = 720.0 * 1.5 * (600.0 / 720.0)
        
        self.current_frame = 0
        self.walk_animation_speed = 0.08
        self.idle_animation_speed = 0.05
        self.jump_animation_speed = 0.05
        self.frame_counter = 0.0
        self.is_moving = False
        self.was_moving = False
        self.was_on_ground = True
        self.landing_timer = 0
        self.facing_right = True

        self.keys = {
            Qt.Key_Z: False,
            Qt.Key_Q: False,
            Qt.Key_S: False,
            Qt.Key_D: False,
            Qt.Key_Space: False,
            Qt.Key_E: False
        }

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_game)
        self.timer.start(16)

        self.survival_frames = 0
        self.enemies_killed = 0
        self.score_saved = False
        self.high_score = 0
        self.init_db()

    def init_db(self):
        try:
            self.db_conn = sqlite3.connect("game_data.db")
            cursor = self.db_conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    score INTEGER,
                    survival_time REAL,
                    enemies_killed INTEGER,
                    date TEXT
                )
            ''')
            self.db_conn.commit()
            self.high_score = self.get_high_score()
        except Exception as e:
            print("Database error:", e)

    def get_high_score(self):
        try:
            cursor = self.db_conn.cursor()
            cursor.execute("SELECT MAX(score) FROM scores")
            result = cursor.fetchone()
            return result[0] if result and result[0] is not None else 0
        except:
            return 0

    def save_score(self):
        if self.score_saved: return
        self.score_saved = True
        survival_seconds = self.survival_frames / 60.0
        final_score = int(survival_seconds * 10) + (self.enemies_killed * 100)
        try:
            cursor = self.db_conn.cursor()
            cursor.execute(
                "INSERT INTO scores (score, survival_time, enemies_killed, date) VALUES (?, ?, ?, ?)",
                (final_score, survival_seconds, self.enemies_killed, time.strftime("%Y-%m-%d %H:%M:%S"))
            )
            self.db_conn.commit()
            self.high_score = self.get_high_score()
        except Exception as e:
            print("Failed to save score:", e)

    def restart_game(self):
        """Reset all game state to start fresh from the bedroom."""
        self.game_state = "playing"
        self.current_room = "bedroom"
        self.bg_pixmap = self.bedroom_pixmap
        
        self.player_x = 1280.0 * 1.5 / 2.0
        self.player_y = 720.0 * 1.5 * (600.0 / 720.0)
        self.velocity_y = 0.0
        self.facing_right = True
        self.is_moving = False
        self.was_moving = False
        self.was_on_ground = True
        self.landing_timer = 0
        self.current_frame = 0
        self.frame_counter = 0.0
        
        self.trigger_blink = False
        self.is_blinking = False
        self.eyelid_progress = 0.0
        self.eyes_closed_held = False
        self.blink_cooldown = 0
        self.blink_frame_counter = 0.0
        
        self.flashlight_active = False
        self.flashlight_equip_progress = 0.0
        self.flashlight_display_angle = 0.0
        
        self.them_list.clear()
        self.them_spawn_timer = 120
        self.blue_static_intensity = 0.0
        self.proto_shake_timer = 0
        
        self.proto2_visible = False
        self.proto2_spawn_timer = 240
        self.proto2_state = "idle"
        self.proto2_frame = 0.0
        self.proto2_timer = 60
        self.proto2_facing_right = True
        
        if hasattr(self, 'particles'):
            self.particles.clear()
        
        self.survival_frames = 0
        self.enemies_killed = 0
        self.score_saved = False
        
        for key in self.keys:
            self.keys[key] = False

    def update_game(self):
        if getattr(self, 'game_state', 'playing') == "blackout":
            self.blackout_timer -= 1
            if self.blackout_timer <= 0:
                self.game_state = "game_over"
                self.save_score()
            self.update()
            return
            
        if getattr(self, 'game_state', 'playing') == "game_over":
            if self.trigger_blink:
                self.trigger_blink = False
                self.restart_game()
            else:
                self.trigger_blink = False
            self.update()
            return

        real_eyes_closed = getattr(self.blink_detector, 'is_eye_closed', False) if hasattr(self, 'blink_detector') else False
        
        if getattr(self, 'game_state', 'playing') == "title":
            camera_ready = getattr(self.blink_detector, 'camera_ready', False) if hasattr(self, 'blink_detector') else False
            
            if self.trigger_blink and camera_ready:
                self.is_blinking = True
                self.trigger_blink = False
            else:
                self.trigger_blink = False
            
            if self.is_blinking:
                self.eyelid_progress = min(1.0, self.eyelid_progress + 0.15)
                if self.eyelid_progress >= 1.0:
                    if getattr(self, 'title_blink_count', 0) >= 1:
                        self.game_state = "playing"
                        self.current_frame = 2
                        self.frame_counter = 0.0
                    elif not real_eyes_closed:
                        self.is_blinking = False
            else:
                if real_eyes_closed:
                    self.eyelid_progress = min(1.0, self.eyelid_progress + 0.15)
                else:
                    self.eyelid_progress = max(0.0, self.eyelid_progress - 0.15)
                    
            self.update()
            return
            
        if getattr(self, 'game_state', 'playing') == "playing" and getattr(self, 'current_room', 'bedroom') != "bedroom":
            self.survival_frames += 1
        
        if getattr(self, 'current_room', 'bedroom') == "bedroom":
            self.bg_scale = 1.5
            self.scaled_height = int(self.height() * self.bg_scale)
            self.scaled_width = int(self.width() * self.bg_scale)
        else:
            self.bg_scale = 1.2
            self.scaled_height = int(self.height() * self.bg_scale)
            self.scaled_width = int(self.scaled_height * (2730.0 / 1205.0))
            
        self.world_width = self.scaled_width
        self.ground_y = self.scaled_height * (600.0 / 720.0)

        dx = 0

        if self.keys[Qt.Key_Q]:
            dx -= self.player_speed
            self.facing_right = False
            self.is_moving = True
        elif self.keys[Qt.Key_D]:
            dx += self.player_speed
            self.facing_right = True
            self.is_moving = True
        else:
            self.is_moving = False


        on_ground = (self.player_y >= self.ground_y)
        if self.keys[Qt.Key_Space] and on_ground and not getattr(self, 'is_jumping', False):
            self.velocity_y = self.jump_strength
            self.is_jumping = True
            
        if on_ground and not self.keys[Qt.Key_Space]:
            self.is_jumping = False

        if not on_ground:
            current_gravity = self.gravity
            
            if self.velocity_y < 0 and not self.keys[Qt.Key_Space]:
                current_gravity *= 1.6
                
            if abs(self.velocity_y) < 2.5:
                current_gravity *= 0.4
                
            self.velocity_y += current_gravity
            
        self.player_y += self.velocity_y
        
        if self.player_y >= self.ground_y:
            self.player_y = self.ground_y
            self.velocity_y = 0.0

        self.player_x += dx

        world_width = self.world_width
        
        if getattr(self, 'current_room', 'bedroom') == "corridor":
            if self.player_x > world_width:
                self.player_x -= world_width
            elif self.player_x < 0:
                self.player_x += world_width
        else:
            if self.player_x > world_width:
                self.player_x = world_width
            elif self.player_x < 0:
                self.player_x = 0

        just_landed = (on_ground and not self.was_on_ground)
        if just_landed:
            self.landing_timer = 6
            
        if on_ground != self.was_on_ground or (on_ground and self.is_moving != self.was_moving):
            self.current_frame = 0
            self.frame_counter = 0.0
        self.was_moving = self.is_moving
        self.was_on_ground = on_ground
        
        if self.landing_timer > 0:
            self.landing_timer -= 1

        if not on_ground:
            active_jump_frames = self.jump_walk_frames_right if self.is_moving else self.jump_straight_frames_right
            max_idx = len(active_jump_frames) - 1 if active_jump_frames else 0
            
            aerial_max_idx = max(0, max_idx - 1)
            
            is_straight = not self.is_moving
            
            if is_straight:
                if self.velocity_y < -5.0:
                    self.current_frame = 0
                elif self.velocity_y < -1.0:
                    self.current_frame = 1
                elif self.velocity_y < 2.0:
                    self.current_frame = 2
                else:
                    self.current_frame = 3
            else:
                if self.velocity_y < -2.0:
                    self.current_frame = 0
                elif self.velocity_y < 0.5:
                    self.current_frame = 1
                elif self.velocity_y < 3.5:
                    self.current_frame = 2
                else:
                    self.current_frame = 3
                    
            if self.current_frame > aerial_max_idx:
                self.current_frame = aerial_max_idx
        else:
            if self.blink_cooldown > 0:
                self.blink_cooldown -= 1
            
            if self.trigger_blink:
                self.trigger_blink = False
                if not self.is_blinking and not self.eyes_closed_held and self.blink_cooldown <= 0:
                    self.is_blinking = True
                    self.current_frame = 0
                    self.frame_counter = 0.0
                    self.blink_cooldown = self.blink_cooldown_max

            if getattr(self, 'is_blinking', False):
                if self.current_frame == 0:
                    blink_speed = 0.15
                    self.frame_counter += blink_speed
                    if self.frame_counter >= 1.0:
                        self.frame_counter = 0.0
                        self.current_frame = 1
                    self.eyelid_progress = self.frame_counter
                    
                elif self.current_frame == 1:
                    self.eyelid_progress = 1.0
                    if real_eyes_closed:
                        self.eyes_closed_held = True
                    else:
                        self.eyes_closed_held = False
                        self.current_frame = 2
                        self.frame_counter = 0.0
                        
                elif self.current_frame == 2:
                    blink_speed = 0.15
                    self.frame_counter += blink_speed
                    self.eyelid_progress = 1.0 - self.frame_counter
                    if self.frame_counter >= 1.0:
                        self.is_blinking = False
                        self.eyes_closed_held = False
                        self.eyelid_progress = 0.0
                        self.current_frame = 0
                        self.frame_counter = 0.0
                        
            elif self.eyes_closed_held:
                if not real_eyes_closed:
                    self.eyes_closed_held = False
                    self.eyelid_progress = 0.0
            else:
                if real_eyes_closed:
                    self.is_blinking = True
                    self.current_frame = 0
                    self.frame_counter = 0.0
                else:
                    if self.eyelid_progress > 0:
                        self.eyelid_progress = max(0.0, self.eyelid_progress - 0.15)
                        
                    current_speed = self.walk_animation_speed if self.is_moving else self.idle_animation_speed
                    
                    self.frame_counter += current_speed
                    if self.frame_counter >= 1.0:
                        self.frame_counter -= 1.0
                        self.current_frame += 1

        if not on_ground and self.trigger_blink:
            self.trigger_blink = False

        if not hasattr(self, 'blue_static_intensity'):
            self.blue_static_intensity = 0.0

        import random
        if hasattr(self, 'proto_frames_right') and self.proto_frames_right and getattr(self, 'current_room', 'bedroom') == "corridor":
            if len(self.them_list) < self.them_max:
                self.them_spawn_timer -= 1
                if self.them_spawn_timer <= 0:
                    side = random.choice([-1, 1])
                    spawn_x = self.player_x + side * (world_width / 2.0) * random.uniform(0.4, 0.8)
                    if spawn_x > world_width:
                        spawn_x -= world_width
                    elif spawn_x < 0:
                        spawn_x += world_width
                    self.them_list.append({
                        "x": spawn_x,
                        "state": "idle",
                        "frame": 0.0,
                        "timer": random.randint(30, 90),
                        "facing_right": side < 0,
                        "health": 100.0,
                        "eyes_closed_timer": 0,
                        "shake_timer": 0,
                    })
                    self.them_spawn_timer = self.them_spawn_cooldown_base + random.randint(60, 180)

            them_to_remove = []
            any_close_and_looking = False
            for t in self.them_list:
                rel_x = t["x"] - self.player_x
                if rel_x > world_width / 2.0:
                    rel_x -= world_width
                elif rel_x < -world_width / 2.0:
                    rel_x += world_width
                dist = abs(rel_x)

                is_looking_at_player = False
                if rel_x > 0 and not t["facing_right"]:
                    is_looking_at_player = True
                elif rel_x < 0 and t["facing_right"]:
                    is_looking_at_player = True

                if real_eyes_closed:
                    t["state"] = "idle"
                    t["eyes_closed_timer"] += 1
                    if t["eyes_closed_timer"] >= 120:
                        them_to_remove.append(t)
                        continue
                else:
                    t["eyes_closed_timer"] = 0
                    if dist < 400 and is_looking_at_player:
                        any_close_and_looking = True

                    t["timer"] -= 1

                    if dist < 450:
                        t["state"] = "idle"
                        t["frame"] = 1.0
                        t["shake_timer"] = 10
                    elif t["timer"] <= 0:
                        if t["state"] == "idle":
                            t["state"] = "walk"
                            t["timer"] = random.randint(60, 180)
                            t["facing_right"] = False if rel_x > 0 else True
                            if random.random() < 0.2:
                                t["facing_right"] = not t["facing_right"]
                        else:
                            t["state"] = "idle"
                            t["timer"] = random.randint(30, 90)

                    if t["state"] == "walk":
                        old_frame = int(t["frame"])
                        t["frame"] += 0.02
                        new_frame = int(t["frame"])

                        if new_frame > old_frame:
                            speed = 120.0
                            if t["facing_right"]:
                                t["x"] += speed
                            else:
                                t["x"] -= speed
                            t["shake_timer"] = 15
                    elif dist >= 450:
                        t["frame"] = 0.0

                    t["shake_timer"] = max(0, t["shake_timer"] - 1)

                    if getattr(self, 'flashlight_active', False) and getattr(self, 'flashlight_equip_progress', 0.0) > 0.5:
                        if dist < 450:
                            if abs(getattr(self, 'flashlight_display_angle', 0.0)) < 45.0:
                                if (rel_x > 0 and self.facing_right) or (rel_x < 0 and not self.facing_right):
                                    t["health"] -= 1.5
                                    t["shake_timer"] = 5
                                    t["state"] = "idle"
                                    t["frame"] = 2.0

                                    if t["health"] <= 0:
                                        if not hasattr(self, 'particles'):
                                            self.particles = []
                                        for _ in range(40):
                                            self.particles.append({
                                                "x": t["x"],
                                                "y": self.ground_y - 100,
                                                "vx": random.uniform(-10, 10),
                                                "vy": random.uniform(-10, 2),
                                                "life": random.randint(30, 60),
                                                "color": QColor(10, 10, 10)
                                            })
                                        self.enemies_killed += 1
                                        them_to_remove.append(t)
                                        continue

                if t["x"] > world_width:
                    t["x"] -= world_width
                elif t["x"] < 0:
                    t["x"] += world_width

            for t in them_to_remove:
                if t in self.them_list:
                    self.them_list.remove(t)

            if real_eyes_closed:
                self.blue_static_intensity = max(0.0, self.blue_static_intensity - 0.02)
            elif any_close_and_looking:
                self.blue_static_intensity = min(1.0, self.blue_static_intensity + 0.015)
                if self.blue_static_intensity >= 1.0:
                    self.game_state = "blackout"
                    self.blackout_timer = 90
            else:
                self.blue_static_intensity = max(0.0, self.blue_static_intensity - 0.02)
        else:
            self.them_list.clear()
            self.blue_static_intensity = 0.0

        if not hasattr(self, 'proto2_visible'):
            self.proto2_visible = False
            self.proto2_spawn_timer = 240
            self.proto2_eyes_closed_timer = 0
            self.proto2_x = 1280.0 * 1.5 / 2.0 - 400.0
            self.proto2_state = "idle"
            self.proto2_frame = 0.0
            self.proto2_timer = 60
            self.proto2_facing_right = True

        if hasattr(self, 'proto2_frames_right') and self.proto2_frames_right and getattr(self, 'current_room', 'bedroom') == "corridor":
            if not self.proto2_visible:
                self.proto2_spawn_timer -= 1
                if self.proto2_spawn_timer <= 0:
                    self.proto2_visible = True
                    self.proto2_x = self.player_x - world_width / 2.0
                    if self.proto2_x < 0:
                        self.proto2_x += world_width
            else:
                rel_x = self.proto2_x - self.player_x
                if rel_x > world_width / 2.0:
                    rel_x -= world_width
                elif rel_x < -world_width / 2.0:
                    rel_x += world_width

                if self.eyelid_progress >= 0.8:
                    self.proto2_state = "idle"
                    self.proto2_visible = False
                    self.proto2_spawn_timer = 600
                else:
                    self.proto2_timer -= 1
                    
                    if self.proto2_timer <= 0:
                        if self.proto2_state == "idle":
                            self.proto2_state = "walk"
                            self.proto2_timer = random.randint(40, 120)
                            self.proto2_facing_right = False if rel_x > 0 else True
                        else:
                            self.proto2_state = "idle"
                            self.proto2_timer = random.randint(15, 50)
                            
                    if self.proto2_state == "walk":
                        old_frame = int(self.proto2_frame)
                        self.proto2_frame += 0.04
                        new_frame = int(self.proto2_frame)
                        
                        if new_frame > old_frame:
                            speed = 180.0
                            if self.proto2_facing_right:
                                self.proto2_x += speed
                            else:
                                self.proto2_x -= speed
                            self.proto_shake_timer = 15
                    else:
                        self.proto2_frame += 0.08

                    if abs(rel_x) < 80:
                        self.game_state = "blackout"
                        self.blackout_timer = 90

            if self.proto2_x > world_width:
                self.proto2_x -= world_width
            elif self.proto2_x < 0:
                self.proto2_x += world_width
        else:
            self.proto2_visible = False

        if hasattr(self, 'particles'):
            new_particles = []
            for p in self.particles:
                p['x'] += p['vx']
                p['vy'] += 0.5
                p['y'] += p['vy']
                p['life'] -= 1
                if p['life'] > 0:
                    new_particles.append(p)
            self.particles = new_particles

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        
        if getattr(self, 'game_state', 'playing') == "title":
            if hasattr(self, 'title_pixmap') and not self.title_pixmap.isNull():
                scaled_title = self.title_pixmap.scaled(self.width(), self.height(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                painter.drawPixmap(0, 0, scaled_title)
            else:
                painter.fillRect(self.rect(), Qt.black)
            
            if getattr(self, 'eyelid_progress', 0.0) > 0.01:
                half_h = int(self.height() / 2.0 * self.eyelid_progress)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(0, 0, 0))
                painter.drawRect(0, 0, self.width(), half_h)
                painter.drawRect(0, self.height() - half_h, self.width(), half_h)
            painter.end()
            return

        if getattr(self, 'game_state', 'playing') == "blackout":
            painter.fillRect(self.rect(), Qt.black)
            painter.end()
            return
            
        if getattr(self, 'game_state', 'playing') == "game_over":
            if hasattr(self, 'game_over_pixmap') and not self.game_over_pixmap.isNull():
                scaled_go = self.game_over_pixmap.scaled(self.width(), self.height(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                painter.drawPixmap(0, 0, scaled_go)
            else:
                painter.fillRect(self.rect(), Qt.black)
                painter.setPen(Qt.red)
                go_font = QFont(getattr(self, 'custom_font_family', 'Arial'), 48)
                go_font.setBold(True)
                painter.setFont(go_font)
                painter.drawText(self.rect(), Qt.AlignCenter, "GAME OVER")
            
            score_font = QFont(getattr(self, 'custom_font_family', 'Arial'), 24)
            score_font.setBold(True)
            painter.setFont(score_font)
            painter.setPen(Qt.yellow)
            survival_secs = getattr(self, 'survival_frames', 0) / 60.0
            kills = getattr(self, 'enemies_killed', 0)
            final_score = int(survival_secs * 10) + (kills * 100)
            
            text_rect = self.rect().adjusted(0, 0, 0, -50)
            score_text = f"Score: {final_score}   |   High Score: {getattr(self, 'high_score', 0)}\n\nBlink to Restart"
            painter.drawText(text_rect, Qt.AlignBottom | Qt.AlignHCenter, score_text)
            
            painter.end()
            return
            

            
        scaled_width = getattr(self, 'scaled_width', int(self.width() * 1.5))
        scaled_height = getattr(self, 'scaled_height', int(self.height() * 1.5))
        
        camera_x = self.player_x - self.width() / 2.0
        if getattr(self, 'current_room', 'bedroom') == "bedroom":
            if camera_x < 0:
                camera_x = 0
            elif camera_x > scaled_width - self.width():
                camera_x = scaled_width - self.width()
            
        camera_y = self.player_y - self.height() / 2.0
        if camera_y < 0:
            camera_y = 0
        elif camera_y > scaled_height - self.height():
            camera_y = scaled_height - self.height()

        if hasattr(self, 'bg_pixmap') and not self.bg_pixmap.isNull():
            scaled_bg = self.bg_pixmap.scaled(scaled_width, scaled_height, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            
            if getattr(self, 'current_room', 'bedroom') == "corridor":
                base_x = -(camera_x % scaled_width)
                
                painter.drawPixmap(int(base_x), int(-camera_y), scaled_bg)
                painter.drawPixmap(int(base_x + scaled_width), int(-camera_y), scaled_bg)
                if base_x > 0:
                    painter.drawPixmap(int(base_x - scaled_width), int(-camera_y), scaled_bg)
            else:
                painter.drawPixmap(0, 0, scaled_bg, int(camera_x), int(camera_y), self.width(), self.height())
        else:
            painter.fillRect(self.rect(), QColor(40, 40, 45))


        frames = []
        on_ground = (self.player_y >= self.ground_y)
        is_landing = getattr(self, 'landing_timer', 0) > 0
        
        screen_player_x = self.player_x - camera_x
        screen_player_y = self.player_y - camera_y
        
        scale_factor = 1.0
        
        if not on_ground or is_landing:
            if self.is_moving and self.jump_walk_frames_right:
                frames = self.jump_walk_frames_right if self.facing_right else self.jump_walk_frames_left
            elif not self.is_moving and self.jump_straight_frames_right:
                frames = self.jump_straight_frames_right if self.facing_right else self.jump_straight_frames_left
        elif getattr(self, 'is_blinking', False) and hasattr(self, 'blink_frames_right') and self.blink_frames_right:
            frames = self.blink_frames_right if self.facing_right else self.blink_frames_left
        elif self.is_moving and on_ground and self.walk_frames_right:
            frames = self.walk_frames_right if self.facing_right else self.walk_frames_left
        elif self.idle_frames_right:
            frames = self.idle_frames_right if self.facing_right else self.idle_frames_left
        elif self.walk_frames_right:
            frames = self.walk_frames_right if self.facing_right else self.walk_frames_left

        if frames:
            if is_landing:
                idx = len(frames) - 1
            else:
                idx = self.current_frame % len(frames)
            current_pixmap = frames[idx]
            
            painter.save()
            painter.translate(screen_player_x, screen_player_y)
            painter.scale(scale_factor, scale_factor)
            
            draw_x = int(-current_pixmap.width() / 2)
            draw_y = int(-current_pixmap.height())
            
            painter.drawPixmap(draw_x, draw_y, current_pixmap)
            painter.restore()
            
            has_flashlight = hasattr(self, 'flashlight_pixmap') and not self.flashlight_pixmap.isNull()
            fl_active = getattr(self, 'flashlight_active', False)
            
            if fl_active:
                self.flashlight_equip_progress = min(1.0, self.flashlight_equip_progress + 0.05)
            else:
                self.flashlight_equip_progress = max(0.0, self.flashlight_equip_progress - 0.05)
            
            if has_flashlight and self.flashlight_equip_progress > 0.01:
                target = getattr(self, 'flashlight_target_angle', 0.0)
                current = getattr(self, 'flashlight_display_angle', 0.0)
                speed = 3.0
                if current < target:
                    self.flashlight_display_angle = min(current + speed, target)
                elif current > target:
                    self.flashlight_display_angle = max(current - speed, target)
                
                angle = self.flashlight_display_angle
                qt_angle = -angle
                
                hand_offset_x_mag = 15 
                hand_offset_y_mag = 70 
                
                equip_slide = (1.0 - self.flashlight_equip_progress) * 40

                hand_offset_x = hand_offset_x_mag if self.facing_right else -hand_offset_x_mag
                
                hand_x = int(screen_player_x + hand_offset_x * scale_factor)
                hand_y = int(screen_player_y - hand_offset_y_mag * scale_factor + equip_slide * scale_factor)
                
                painter.save()
                painter.setOpacity(self.flashlight_equip_progress)
                painter.translate(hand_x, hand_y)
                painter.scale(scale_factor, scale_factor)
                
                if self.facing_right:
                    painter.rotate(qt_angle)
                else:
                    painter.scale(-1, 1)
                    painter.rotate(qt_angle)
                
                fh_w = self.flashlight_pixmap.width()
                fh_h = self.flashlight_pixmap.height()
                painter.drawPixmap(0, -fh_h // 2, self.flashlight_pixmap)
                
                cone_length = 350
                cone_spread = 80
                
                tip_x = fh_w
                tip_y = 0
                
                gradient = QLinearGradient(tip_x, tip_y, tip_x + cone_length, tip_y)
                gradient.setColorAt(0.0, QColor(255, 240, 180, 100))
                gradient.setColorAt(0.3, QColor(255, 240, 180, 50))
                gradient.setColorAt(1.0, QColor(255, 240, 180, 0))
                
                cone_polygon = QPolygonF([
                    QPointF(tip_x, tip_y),
                    QPointF(tip_x + cone_length, tip_y - cone_spread),
                    QPointF(tip_x + cone_length, tip_y + cone_spread),
                ])
                
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(gradient))
                painter.drawPolygon(cone_polygon)
                
                painter.restore()
        else:
            painter.setBrush(Qt.red)
            painter.drawRect(int(screen_player_x - 25), int(screen_player_y - 50), 50, 50)

        font = QFont(getattr(self, 'custom_font_family', 'Arial'), 20)
        font.setBold(True)
        painter.setFont(font)
        
        prompt_text = ""
        corridor_door_x = self.scaled_width * 2.0 / 3.0 if hasattr(self, 'scaled_width') else 800
        
        if self.current_room == "bedroom" and self.player_x > self.scaled_width - 300:
            prompt_text = "(E)"
        elif self.current_room == "corridor":
            rel_door_x = corridor_door_x - self.player_x
            if rel_door_x > self.scaled_width / 2.0:
                rel_door_x -= self.scaled_width
            elif rel_door_x < -self.scaled_width / 2.0:
                rel_door_x += self.scaled_width
                
            if abs(rel_door_x) < 250:
                prompt_text = "(E)"
            
        if prompt_text:
            text_x = int(screen_player_x - 20)
            text_y = int(screen_player_y - 200)
            
            painter.setBrush(QColor(0, 0, 0, 150))
            painter.setPen(Qt.NoPen)
            painter.drawRect(text_x - 10, text_y - 30, 60, 40)
            
            painter.setPen(QPen(Qt.yellow, 2))
            painter.drawText(text_x, text_y, prompt_text)

        if hasattr(self, 'them_list') and hasattr(self, 'proto_frames_right') and self.proto_frames_right:
            for t in self.them_list:
                frames = self.proto_frames_right if t["facing_right"] else self.proto_frames_left
                idx = int(t["frame"]) % len(frames)
                proto_pixmap = frames[idx]
                
                if getattr(self, 'current_room', 'bedroom') == "corridor":
                    rel_x = t["x"] - self.player_x
                    if rel_x > scaled_width / 2.0:
                        rel_x -= scaled_width
                    elif rel_x < -scaled_width / 2.0:
                        rel_x += scaled_width
                    screen_proto_x = (self.width() / 2.0) + rel_x
                else:
                    screen_proto_x = t["x"] - camera_x
                    
                screen_proto_y = self.ground_y - camera_y
                
                proto_scale = 1.5
                scaled_proto = proto_pixmap.scaledToHeight(int(proto_pixmap.height() * proto_scale), Qt.SmoothTransformation)
                
                draw_x = int(screen_proto_x - scaled_proto.width() / 2)
                draw_y = int(screen_proto_y - scaled_proto.height())
                
                if t.get("shake_timer", 0) > 0:
                    import random
                    draw_x += random.randint(-4, 4)
                    draw_y += random.randint(-4, 4)
                
                painter.drawPixmap(draw_x, draw_y, scaled_proto)

        if getattr(self, 'proto2_visible', False) and hasattr(self, 'proto2_frames_right') and self.proto2_frames_right:
            frames = self.proto2_frames_right if self.proto2_facing_right else self.proto2_frames_left
            idx = int(self.proto2_frame) % len(frames)
            proto2_pixmap = frames[idx]
            
            if getattr(self, 'current_room', 'bedroom') == "corridor":
                rel_x = self.proto2_x - self.player_x
                if rel_x > scaled_width / 2.0:
                    rel_x -= scaled_width
                elif rel_x < -scaled_width / 2.0:
                    rel_x += scaled_width
                screen_proto2_x = (self.width() / 2.0) + rel_x
            else:
                screen_proto2_x = self.proto2_x - camera_x
                
            screen_proto2_y = self.ground_y - camera_y
            
            proto2_scale = 1.8
            scaled_proto2 = proto2_pixmap.scaledToHeight(int(proto2_pixmap.height() * proto2_scale), Qt.SmoothTransformation)
            
            draw_x = int(screen_proto2_x - scaled_proto2.width() / 2)
            draw_y = int(screen_proto2_y - scaled_proto2.height())
            
            painter.drawPixmap(draw_x, draw_y, scaled_proto2)

        if hasattr(self, 'particles') and self.particles:
            painter.save()
            for p in self.particles:
                screen_px = p['x'] - camera_x
                if getattr(self, 'current_room', 'bedroom') == "corridor":
                    rel_px = p['x'] - self.player_x
                    if rel_px > scaled_width / 2.0: rel_px -= scaled_width
                    elif rel_px < -scaled_width / 2.0: rel_px += scaled_width
                    screen_px = (self.width() / 2.0) + rel_px
                    
                screen_py = p['y'] - camera_y
                
                painter.setPen(Qt.NoPen)
                alpha = int(255 * (p['life'] / 60.0))
                c = p['color']
                painter.setBrush(QColor(c.red(), c.green(), c.blue(), alpha))
                painter.drawRect(int(screen_px), int(screen_py), 6, 6)
            painter.restore()

        intensity = getattr(self, 'blue_static_intensity', 0.0)
        if intensity > 0.0:
            painter.save()
            import random
            jitter = random.uniform(0.8, 1.0)
            overlay_alpha = int(100 * intensity * jitter)
            painter.setBrush(QColor(100, 150, 255, overlay_alpha))
            painter.setPen(Qt.NoPen)
            painter.drawRect(self.rect())
            
            if intensity > 0.3:
                painter.setPen(QColor(255, 255, 255, int(50 * intensity)))
                for _ in range(int(100 * intensity)):
                    nx = random.randint(0, self.width())
                    ny = random.randint(0, self.height())
                    painter.drawPoint(nx, ny)
                    painter.drawLine(nx, ny, nx + random.randint(10, 50), ny)
            painter.restore()

        if self.eyelid_progress > 0.01:
            half_h = int(self.height() / 2.0 * self.eyelid_progress)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 0, 0))
            painter.drawRect(0, 0, self.width(), half_h)
            painter.drawRect(0, self.height() - half_h, self.width(), half_h)
            
            if self.eyelid_progress < 0.95:
                edge_color = QColor(0, 0, 0, 180)
                painter.setBrush(edge_color)
                painter.drawEllipse(0, half_h - 30, self.width(), 60)
                painter.drawEllipse(0, self.height() - half_h - 30, self.width(), 60)

        if getattr(self, 'game_state', 'playing') in ["playing", "blackout"]:
            score_font = QFont(getattr(self, 'custom_font_family', 'Arial'), 20)
            score_font.setBold(True)
            painter.setFont(score_font)
            
            survival_secs = getattr(self, 'survival_frames', 0) / 60.0
            kills = getattr(self, 'enemies_killed', 0)
            current_score = int(survival_secs * 10) + (kills * 100)
            score_text = f"Score: {current_score} | High Score: {getattr(self, 'high_score', 0)}"
            
            painter.setPen(QColor(0, 0, 0, 180))
            painter.drawText(22, 42, score_text)
            painter.setPen(Qt.yellow)
            painter.drawText(20, 40, score_text)

        painter.end()

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() in self.keys:
            self.keys[event.key()] = True
            
        if event.key() == Qt.Key_E:
            if self.current_room == "bedroom" and getattr(self, 'scaled_width', 0) > 0:
                if self.player_x > self.scaled_width - 300:
                    self.current_room = "corridor"
                    self.bg_pixmap = self.corridor_pixmap
                    self.them_list.clear()
                    self.them_spawn_timer = 120
                    self.blue_static_intensity = 0.0
                    new_scaled_height = int(self.height() * 1.2)
                    new_scaled_width = int(new_scaled_height * (2730.0 / 1205.0))
                    self.player_x = new_scaled_width * 2.0 / 3.0
            elif self.current_room == "corridor" and getattr(self, 'scaled_width', 0) > 0:
                corridor_door_x = self.scaled_width * 2.0 / 3.0
                rel_door_x = corridor_door_x - self.player_x
                if rel_door_x > self.scaled_width / 2.0:
                    rel_door_x -= self.scaled_width
                elif rel_door_x < -self.scaled_width / 2.0:
                    rel_door_x += self.scaled_width
                    
                if abs(rel_door_x) < 250:
                    self.current_room = "bedroom"
                    self.bg_pixmap = self.bedroom_pixmap
                    new_scaled_width = int(self.width() * 1.5)
                    self.player_x = new_scaled_width - 250

    def keyReleaseEvent(self, event: QKeyEvent):
        if event.isAutoRepeat():
            return
        if event.key() in self.keys:
            self.keys[event.key()] = False

    def closeEvent(self, event):
        self.save_score()
        if hasattr(self, 'blink_detector'):
            self.blink_detector.stop()
        super().closeEvent(event)

if __name__ == "__main__":
    import time
    app = QApplication(sys.argv)
    
    print("Starting camera and AI models...")
    window = GameWidget()
    
    print("Ready! Launching game...")
    
    window.show()
    sys.exit(app.exec())
