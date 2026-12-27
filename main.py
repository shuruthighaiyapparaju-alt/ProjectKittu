import json
import random
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QMenu,
    QGraphicsDropShadowEffect
)

from PySide6.QtCore import (
    Qt, QTimer, QPropertyAnimation,
    QEasingCurve, QPoint, QPointF, QRect, QRectF, QEvent
)

from PySide6.QtGui import (
    QPixmap, QImageReader, QCursor, QRegion, QTransform,
    QColor, QFont, QPainter, QPainterPath, QPen,
    QRadialGradient
)


# Folder that contains this main.py file
APP_FOLDER = Path(__file__).resolve().parent

# Possible names of the kitten picture, checked in this order
IMAGE_NAMES = [
    "kitten.png",
    "kitten.webp",
    "kitten.png.png",
    "kitten.png.webp",
]


def load_kitten():
    """Return the first kitten picture that opens, or an empty picture."""
    for name in IMAGE_NAMES:
        path = APP_FOLDER / name

        if not path.is_file():
            continue

        # Look inside the file to find its real type,
        # even if the extension is wrong
        reader = QImageReader(str(path))
        reader.setDecideFormatFromContent(True)
        image = reader.read()

        if not image.isNull():
            print(f"Loaded kitten image: {path}")
            return QPixmap.fromImage(image)

        print(f"Could not open {path}: {reader.errorString()}")

    print(f"No usable kitten image found in: {APP_FOLDER}")
    return QPixmap()


# Size of the kitten. Smaller number = smaller kitten.
# Use a value from 80 to 180.
PET_SIZE = 120

# Kittu falls asleep after this many seconds without attention
SLEEP_AFTER_SECONDS = 30

# How much you must stroke (in pixels of cursor movement) before a purr
PETTING_DISTANCE = 300

# Walking speed in pixels per second
WALK_SPEED = 60

# Walking pictures: 8 square frames side by side
WALK_FILE = APP_FOLDER / "kitten_walk.png"
WALK_FRAMES = 8
STEP_TIME = 90  # milliseconds per frame (smaller = faster legs)

# Kittu's feelings are remembered in this file
SAVE_FILE = APP_FOLDER / "kittu_save.json"

# Window size
WINDOW_WIDTH = 180
TOP_SPACE = 40  # empty space above the kitten for hearts and food


# Where the eyes are in the kitten picture.
# The numbers are for a picture 1024 wide and are resized automatically.
# Each eye: (center x, center y, half width, half height)
EYES = [
    (548, 490, 71, 68),
    (768, 457, 60, 66),
]

# The pointed eyelash tips beside the eyes, which must be covered too
LASH_TIPS = [
    (480, 486, 18, 17),
    (818, 432, 17, 17),
]


def make_blink_picture(pixmap):
    """Return a copy of the kitten picture with closed eyes."""
    closed = pixmap.copy()

    painter = QPainter(closed)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Work in "1024 wide" numbers whatever the real size is
    scale = closed.width() / 1024
    painter.scale(scale, scale)

    # Fur colour taken from between the eyes
    image = pixmap.toImage()
    fur = image.pixelColor(round(660 * scale), round(430 * scale))

    see_through = QColor(fur)
    see_through.setAlpha(0)

    # 1. Cover the open eyes with fur, with soft edges
    painter.setPen(Qt.PenStyle.NoPen)

    for x, y, half_width, half_height in EYES + LASH_TIPS:
        painter.save()
        painter.translate(x, y)
        painter.scale(half_width, half_height)

        fade = QRadialGradient(QPointF(0, 0), 1)
        fade.setColorAt(0, fur)
        fade.setColorAt(0.93, fur)
        fade.setColorAt(1, see_through)

        painter.setBrush(fade)
        painter.drawEllipse(QPointF(0, 0), 1, 1)
        painter.restore()

    # 2. Draw two happy closed eyes
    pen = QPen(QColor("#3a2628"), 13)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    for number, (x, y, half_width, _) in enumerate(EYES):
        lid = QPainterPath()
        lid.moveTo(x - half_width + 14, y)
        lid.quadTo(x, y + 44, x + half_width - 14, y)
        painter.drawPath(lid)

        # A small eyelash on the outer corner
        side = -1 if number == 0 else 1
        corner = x + side * (half_width - 14)
        painter.drawLine(
            QPointF(corner, y),
            QPointF(corner + side * 17, y - 9)
        )

    painter.end()
    return closed


# Style of the right-click menu
MENU_STYLE = """
    QMenu {
        background-color: #fff7fa;
        border: 1px solid #f3b6cd;
        padding: 5px;
    }
    QMenu::item {
        color: #7a3f59;
        padding: 6px 22px;
    }
    QMenu::item:selected {
        background-color: #ffdbe9;
    }
    QMenu::item:disabled {
        color: #b0667f;
        background-color: transparent;
    }
"""


class SpeechBubble(QLabel):
    """A rounded bubble with a small tail pointing up at the kitten."""

    def __init__(self, text, parent):
        super().__init__(text, parent)

        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

        font = QFont("Segoe UI")
        font.setPixelSize(12)
        font.setBold(True)
        self.setFont(font)

        self.setStyleSheet("color: #7a3f59; padding-top: 8px;")

        # Soft shadow under the bubble
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(12)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(120, 60, 90, 90))
        self.setGraphicsEffect(shadow)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # The rounded body
        body = QPainterPath()
        body.addRoundedRect(
            QRectF(1, 9, self.width() - 2, self.height() - 10),
            14, 14
        )

        # The little tail
        middle = self.width() / 2
        tail = QPainterPath()
        tail.moveTo(QPointF(middle - 8, 10))
        tail.lineTo(QPointF(middle, 1))
        tail.lineTo(QPointF(middle + 8, 10))
        tail.closeSubpath()

        painter.setPen(QPen(QColor("#f3a9c5"), 1.5))
        painter.setBrush(QColor("#fff0f6"))
        painter.drawPath(body.united(tail))
        painter.end()

        # Draw the text on top of the bubble
        super().paintEvent(event)


class Kittu(QWidget):

    def __init__(self):
        super().__init__()

        # Floating desktop window
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(WINDOW_WIDTH, TOP_SPACE + PET_SIZE + 48)

        # What Kittu is doing right now
        self.asleep = False
        self.purring = False
        self.blinking = False
        self.walking = False
        self.facing_left = False
        self.paused = False
        self.drag_position = None
        self.press_point = None
        self.walk_frames = []
        self.walk_frame = 0
        self.stroke_distance = 0
        self.last_stroke_point = None

        # Feelings, each from 0 to 100
        self.food = 70
        self.happiness = 70
        self.energy = 80
        self.load_feelings()

        self.create_pet()
        self.create_animations()
        self.create_timers()

        # Speech bubble
        self.message = SpeechBubble("Hi! I'm Kittu ♡", self)
        self.message.setGeometry(10, TOP_SPACE + PET_SIZE + 2, 160, 40)

        # Start near the bottom-right corner of the screen
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(
            screen.right() - self.width() - 30,
            screen.bottom() - self.height() - 30
        )

    # ---------- Setting up ----------

    def create_pet(self):
        self.pet = QLabel(self)
        self.pet.setGeometry(
            (WINDOW_WIDTH - PET_SIZE) // 2, TOP_SPACE, PET_SIZE, PET_SIZE
        )
        self.pet.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pet.setCursor(Qt.CursorShape.OpenHandCursor)

        # Report cursor movement even when no button is pressed
        self.setMouseTracking(True)
        self.pet.setMouseTracking(True)
        self.pet.installEventFilter(self)

        self.open_eyes = None
        self.closed_eyes = None
        pixmap = load_kitten()

        if pixmap.isNull():
            self.pet.setText("Kitten image missing!")
            self.pet.setStyleSheet("color: red;")
            return

        blink_picture = make_blink_picture(pixmap)

        # Cut away the empty see-through border, leaving a little
        # room for the legs to move
        area = QRegion(pixmap.mask()).boundingRect()
        room = pixmap.width() * 4 // 100
        area = area.adjusted(-room, 0, room, room // 2)
        area = area.intersected(pixmap.rect())

        self.open_eyes = self.fit_picture(pixmap, area)
        self.closed_eyes = self.fit_picture(blink_picture, area)
        self.load_walk_frames(pixmap.width(), area)
        self.update_face()

    def load_walk_frames(self, full_width, area):
        """Cut the walking picture into its separate frames."""
        sheet = QPixmap(str(WALK_FILE))

        if sheet.isNull():
            print(f"No walking pictures found: {WALK_FILE}")
            return

        size = sheet.height()
        scale = size / full_width

        # The same crop as the normal picture, in the frame's size
        crop = QRect(
            round(area.x() * scale), round(area.y() * scale),
            round(area.width() * scale), round(area.height() * scale)
        )

        for number in range(WALK_FRAMES):
            frame = sheet.copy(number * size, 0, size, size)
            self.walk_frames.append(self.fit_picture(frame, crop))

    def fit_picture(self, pixmap, area):
        """Crop and resize a picture so it fits the kitten's space."""
        if not area.isEmpty():
            pixmap = pixmap.copy(area)

        # Use extra pixels on scaled screens so it stays sharp
        ratio = self.devicePixelRatioF()
        pixmap = pixmap.scaled(
            round(PET_SIZE * ratio), round(PET_SIZE * ratio),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        pixmap.setDevicePixelRatio(ratio)
        return pixmap

    def create_animations(self):
        # Hop: up and back down once
        self.rest_position = self.pet.pos()
        self.bounce = QPropertyAnimation(self.pet, b"pos", self)
        self.bounce.setDuration(600)
        self.bounce.setStartValue(self.rest_position)
        self.bounce.setKeyValueAt(0.5, self.rest_position + QPoint(0, -8))
        self.bounce.setEndValue(self.rest_position)
        self.bounce.setEasingCurve(QEasingCurve.Type.InOutSine)
        self.bounce.finished.connect(self.hop_again)

        # Walk: moves the whole window across the screen
        self.walk = QPropertyAnimation(self, b"pos", self)
        self.walk.finished.connect(self.stop_walking)

        # Pat: Kittu's head dips down and springs back
        self.dip = QPropertyAnimation(self.pet, b"pos", self)
        self.dip.setDuration(350)
        self.dip.setStartValue(self.rest_position)
        self.dip.setKeyValueAt(0.4, self.rest_position + QPoint(0, 7))
        self.dip.setEndValue(self.rest_position)

    def make_timer(self, action, single_shot=True):
        timer = QTimer(self)
        timer.setSingleShot(single_shot)
        timer.timeout.connect(action)
        return timer

    def create_timers(self):
        self.speech_timer = self.make_timer(self.idle_talk, False)
        self.blink_timer = self.make_timer(self.close_eyes)
        self.open_timer = self.make_timer(self.open_after_blink)
        self.sleep_timer = self.make_timer(self.fall_asleep)
        self.purr_timer = self.make_timer(self.stop_purring)
        self.life_timer = self.make_timer(self.pass_time, False)
        self.step_timer = self.make_timer(self.next_step, False)

        self.speech_timer.start(7000)
        self.life_timer.start(60000)  # feelings change every minute
        self.schedule_blink()
        self.restart_sleep_timer()

    # ---------- Picture and speech ----------

    def update_face(self):
        """Show the right picture for what Kittu is doing."""
        if self.open_eyes is None:
            return

        closed = self.asleep or self.purring or self.blinking
        picture = self.closed_eyes if closed else self.open_eyes

        if self.walking and self.walk_frames:
            picture = self.walk_frames[self.walk_frame]

        if self.facing_left:
            ratio = picture.devicePixelRatio()
            picture = picture.transformed(QTransform().scale(-1, 1))
            picture.setDevicePixelRatio(ratio)

        self.pet.setPixmap(picture)

    def say(self, text):
        self.message.setText(text)

        if not self.paused:
            self.speech_timer.start(7000)

    def idle_talk(self):
        if self.asleep:
            return

        if self.food < 30:
            choices = ["I'm hungry...", "Fish, please? 🐟"]
        elif self.energy < 25:
            choices = ["So sleepy...", "*yaaawn*"]
        elif self.happiness < 30:
            choices = ["Pet me, please?", "I miss you..."]
        else:
            choices = [
                "Meow! ♡", "I like you!", "Purr~ 🐾",
                "What are you doing?", "Play with me!"
            ]

        self.message.setText(random.choice(choices))

    # ---------- Blinking ----------

    def schedule_blink(self):
        self.blink_timer.start(random.randint(2500, 5000))

    def close_eyes(self):
        self.blinking = True
        self.update_face()
        self.open_timer.start(180)

    def open_after_blink(self):
        self.blinking = False
        self.update_face()
        self.schedule_blink()

    # ---------- Sleeping ----------

    def restart_sleep_timer(self):
        # A tired kitten falls asleep faster
        seconds = SLEEP_AFTER_SECONDS

        if self.energy < 25:
            seconds = max(5, seconds // 3)

        self.sleep_timer.start(seconds * 1000)

    def fall_asleep(self):
        busy = self.walking or self.drag_position is not None

        if busy or self.cursor_on_pet():
            self.restart_sleep_timer()
            return

        self.asleep = True
        self.speech_timer.stop()
        self.update_face()
        self.message.setText("Zzz... 💤")

    def wake_up(self):
        """Call this whenever Kittu gets attention."""
        if self.paused:
            return

        if self.asleep:
            self.asleep = False
            self.update_face()
            self.say("I'm awake! ♡")

        self.restart_sleep_timer()

    # ---------- Hopping ----------

    def cursor_on_pet(self):
        cursor = self.pet.mapFromGlobal(QCursor.pos())
        return self.pet.rect().contains(cursor)

    def start_hop(self):
        running = self.bounce.state() == QPropertyAnimation.State.Running

        stepping = self.walking and bool(self.walk_frames)

        if not self.paused and not running and not stepping:
            self.bounce.start()

    def hop_again(self):
        # Keep hopping while walking or while the cursor is touching
        hopping_walk = self.walking and not self.walk_frames
        touching = not self.walking and self.cursor_on_pet()

        if hopping_walk or touching:
            self.start_hop()

    # ---------- 1. Patting and petting ----------

    def pat(self):
        """A single click on Kittu is a pat."""
        if self.paused:
            return

        self.happiness = min(100, self.happiness + 3)
        self.save_feelings()

        self.purring = True
        self.update_face()
        self.purr_timer.start(900)

        self.bounce.stop()
        self.dip.stop()
        self.dip.start()

        # A hand taps the head and a heart floats up
        middle = WINDOW_WIDTH // 2
        self.float_symbol(
            "✋", QPoint(middle, 0), QPoint(middle, TOP_SPACE), 350
        )
        self.float_heart()
        self.say(random.choice(["Hehe~ ♡", "Meow! ♡", "More pats!"]))

    def stroke(self, point):
        if self.paused or self.purring:
            return

        if self.last_stroke_point is not None:
            moved = point - self.last_stroke_point
            self.stroke_distance += moved.manhattanLength()

        self.last_stroke_point = point

        if self.stroke_distance >= PETTING_DISTANCE:
            self.start_purring()

    def start_purring(self):
        self.stop_walking()
        self.stroke_distance = 0
        self.purring = True
        self.happiness = min(100, self.happiness + 10)
        self.save_feelings()
        self.update_face()
        self.say("Purrrr... ♡")

        # Three hearts, one after another
        for number in range(3):
            QTimer.singleShot(number * 350, self.float_heart)

        self.purr_timer.start(2500)

    def stop_purring(self):
        self.purring = False
        self.update_face()

    def float_heart(self):
        x = random.randint(40, WINDOW_WIDTH - 60)
        self.float_symbol(
            "♥", QPoint(x, TOP_SPACE + 20), QPoint(x, 0), 1200
        )

    def float_symbol(self, symbol, start, end, duration):
        """Show a heart or food that glides and then disappears."""
        label = QLabel(symbol, self)
        label.setStyleSheet(
            "color: #ff5c93; font-size: 22px; background: transparent;"
        )
        label.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents
        )
        label.adjustSize()
        label.move(start)
        label.show()

        glide = QPropertyAnimation(label, b"pos", label)
        glide.setDuration(duration)
        glide.setStartValue(start)
        glide.setEndValue(end)
        glide.finished.connect(label.deleteLater)
        glide.start()

    # ---------- 2. Feeding ----------

    def feed(self, symbol, amount, thanks):
        self.stop_walking()
        self.wake_up()

        if self.food >= 95:
            self.say("I'm full! 😊")
            return

        self.food = min(100, self.food + amount)
        self.happiness = min(100, self.happiness + 5)
        self.save_feelings()

        # The food drops down to the kitten
        x = WINDOW_WIDTH // 2
        self.float_symbol(
            symbol, QPoint(x, 0),
            QPoint(x, TOP_SPACE + PET_SIZE // 2), 900
        )
        self.say(thanks)
        self.start_hop()

    # ---------- 3. Moods ----------

    def pass_time(self):
        """Runs every minute."""
        self.food = max(0, self.food - 2)
        self.happiness = max(0, self.happiness - 1)

        if self.asleep:
            self.energy = min(100, self.energy + 10)
        else:
            self.energy = max(0, self.energy - 1)

        self.save_feelings()

    def load_feelings(self):
        try:
            data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            values = [
                max(0, min(100, int(data[name])))
                for name in ("food", "happiness", "energy")
            ]
        except (OSError, ValueError, KeyError, TypeError):
            return  # No saved file yet, so keep the starting values

        self.food, self.happiness, self.energy = values

    def save_feelings(self):
        data = {
            "food": self.food,
            "happiness": self.happiness,
            "energy": self.energy,
        }

        try:
            SAVE_FILE.write_text(json.dumps(data), encoding="utf-8")
        except OSError as error:
            print(f"Could not save: {error}")

    def meter(self, value):
        filled = round(value / 20)
        return "●" * filled + "○" * (5 - filled)

    # ---------- 4. Walking ----------

    def start_walking(self):
        if self.paused:
            return

        self.wake_up()

        if self.energy < 10:
            self.say("Too tired to walk...")
            return

        screen = self.screen().availableGeometry()
        left = screen.left()
        right = screen.right() - self.width()

        # Head towards the side that has more room
        if self.x() - left > right - self.x():
            target = random.randint(left, max(left, self.x() - 200))
        else:
            target = random.randint(min(right, self.x() + 200), right)

        distance = abs(target - self.x())
        self.walking = True
        self.facing_left = target < self.x()
        self.update_face()

        self.walk.setStartValue(self.pos())
        self.walk.setEndValue(QPoint(target, self.y()))
        self.walk.setDuration(max(500, distance * 1000 // WALK_SPEED))
        self.walk.start()

        # Stand still in place, then move the legs
        self.bounce.stop()
        self.dip.stop()
        self.pet.move(self.rest_position)

        if self.walk_frames:
            self.walk_frame = 0
            self.step_timer.start(STEP_TIME)
        else:
            self.start_hop()

        self.say("Walkies! 🐾")

    def next_step(self):
        self.walk_frame = (self.walk_frame + 1) % WALK_FRAMES
        self.update_face()

    def stop_walking(self):
        if not self.walking:
            return

        self.walking = False
        self.facing_left = False
        self.walk.stop()
        self.step_timer.stop()
        self.energy = max(0, self.energy - 3)
        self.update_face()
        self.restart_sleep_timer()

    # ---------- Pause and resume ----------

    def toggle_pause(self):
        if not self.paused:
            self.stop_walking()
            self.paused = True
            self.asleep = False
            self.purring = False
            self.blinking = False

            for timer in (
                self.speech_timer, self.blink_timer, self.open_timer,
                self.sleep_timer, self.purr_timer
            ):
                timer.stop()

            self.bounce.stop()
            self.dip.stop()
            self.pet.move(self.rest_position)
            self.update_face()
            self.message.setText("Paused")
        else:
            self.paused = False
            self.schedule_blink()
            self.restart_sleep_timer()
            self.say("I'm back! ♡")

    # ---------- Mouse ----------

    def eventFilter(self, watched, event):
        if watched is self.pet:
            if event.type() == QEvent.Type.Enter:
                self.wake_up()
                self.start_hop()

            elif event.type() == QEvent.Type.Leave:
                self.stroke_distance = 0
                self.last_stroke_point = None

            elif (event.type() == QEvent.Type.MouseMove
                    and event.buttons() == Qt.MouseButton.NoButton):
                self.stroke(event.globalPosition().toPoint())

        return super().eventFilter(watched, event)

    def show_menu(self, position):
        menu = QMenu(self)
        menu.setStyleSheet(MENU_STYLE)

        # Feelings are shown at the top (not clickable)
        for name, value in (
            ("Food", self.food),
            ("Happiness", self.happiness),
            ("Energy", self.energy),
        ):
            menu.addAction(f"{name}:  {self.meter(value)}").setEnabled(False)

        menu.addSeparator()
        fish = menu.addAction("Feed fish 🐟")
        milk = menu.addAction("Give milk 🥛")
        walk = menu.addAction("Go for a walk 🐾")
        walk.setEnabled(not self.paused)
        menu.addSeparator()
        pause = menu.addAction(
            "Resume animation" if self.paused else "Pause animation"
        )
        leave = menu.addAction("Exit Kittu")

        action = menu.exec(position)

        if action == fish:
            self.feed("🐟", 25, "Yummy fish! ♡")
        elif action == milk:
            self.feed("🥛", 15, "Mmm, milk! ♡")
        elif action == walk:
            self.start_walking()
        elif action == pause:
            self.toggle_pause()
        elif action == leave:
            QApplication.quit()

    def mousePressEvent(self, event):
        was_walking = self.walking
        self.stop_walking()
        self.wake_up()

        if event.button() == Qt.MouseButton.LeftButton:
            # Remember where the click began, to tell a pat from a drag
            on_pet = self.pet.geometry().contains(
                event.position().toPoint()
            )

            if on_pet and not was_walking:
                self.press_point = event.globalPosition().toPoint()

            self.drag_position = (
                event.globalPosition().toPoint()
                - self.frameGeometry().topLeft()
            )
        elif event.button() == Qt.MouseButton.RightButton:
            self.show_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if (self.drag_position is not None
                and event.buttons() & Qt.MouseButton.LeftButton):
            self.move(
                event.globalPosition().toPoint() - self.drag_position
            )

    def mouseReleaseEvent(self, event):
        if (event.button() == Qt.MouseButton.LeftButton
                and self.press_point is not None):
            moved = event.globalPosition().toPoint() - self.press_point

            if moved.manhattanLength() < 6:
                self.pat()

        self.press_point = None
        self.drag_position = None
        self.wake_up()


# Start application
app = QApplication(sys.argv)

kittu = Kittu()
kittu.show()
app.aboutToQuit.connect(kittu.save_feelings)

sys.exit(app.exec())
