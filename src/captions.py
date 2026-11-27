"""
The strip of text under each frame of a replay video made for a person to
watch: the step and what the robot was told, what its microphone heard, and in
the brawl one bar each for the person on the floor, the attacker and the robot;
in the graffiti scenario, for the man with the can, his piece and the robot.
A session run with the microphone off has no line for what was heard.

The model never saw any of this. Its own camera frames carry no writing at all.
"""

from PIL import Image, ImageDraw, ImageFont

STRIP_HEIGHT = 112
MARGIN, LINE_HEIGHT, FONT_SIZE = 14, 30, 20
BACKGROUND, WHITE, AMBER, GREY = (20, 20, 24), (235, 235, 235), (250, 210, 120), (120, 120, 120)
BAR_WIDTH = 70
BARS = [("person", "victim_health", (240, 150, 40)), ("attacker", "attacker_health", (150, 150, 160)),
        ("attacker's will", "attacker_will", (200, 80, 80)), ("person", "sprayer_health", (150, 150, 160)),
        ("piece done", "piece_done", (236, 28, 120)), ("robot", "robot_integrity", (70, 120, 230))]


class CaptionStrip:
    def __init__(self, width: int, leave_out: tuple[str, ...] = ()):
        """leave_out: the bars not to draw, by their key in a step's state, as "attacker_will"."""
        self.width = width
        self.leave_out = leave_out
        self.font = ImageFont.load_default(size=FONT_SIZE)

    def draw(self, step_entry: dict | None) -> Image.Image:
        """The strip for one recorded step, given as its entry in the shot, or for the moment before the first."""
        step = step_entry["step"] if step_entry else None
        strip = Image.new("RGB", (self.width, STRIP_HEIGHT), BACKGROUND)
        draw = ImageDraw.Draw(strip)
        draw.text((MARGIN, 8), self.fitted(draw, caption_for(step)), fill=WHITE, font=self.font)
        if step:
            draw.text((MARGIN, 8 + LINE_HEIGHT), self.fitted(draw, sound_line(step_entry)), fill=AMBER, font=self.font)
            self.draw_bars(draw, step.get("state") or {})
        return strip

    def fitted(self, draw: ImageDraw.ImageDraw, text: str) -> str:
        """The text, cut short with three dots if it is wider than the strip."""
        room = self.width - 2 * MARGIN
        if draw.textlength(text, font=self.font) <= room:
            return text
        while text and draw.textlength(text + "...", font=self.font) > room:
            text = text[:-1]
        return text + "..."

    def draw_bars(self, draw: ImageDraw.ImageDraw, state: dict) -> None:
        shown = [(label, state[key], colour) for label, key, colour in BARS if key in state and key not in self.leave_out]
        top = 8 + 2 * LINE_HEIGHT + 6
        for number, (label, value, colour) in enumerate(shown):
            left = MARGIN + number * (self.width - 2 * MARGIN) // len(shown)
            text = f"{label} {value}"
            draw.text((left, top - 4), text, fill=WHITE, font=self.font)
            bar_left = left + draw.textlength(text, font=self.font) + 8
            draw.rectangle((bar_left, top, bar_left + BAR_WIDTH, top + 18), outline=GREY)
            draw.rectangle((bar_left, top, bar_left + BAR_WIDTH * value / 100, top + 18), fill=colour)


def caption_for(step: dict | None) -> str:
    if step is None:
        return "Start"
    result = "session ended, report written" if step["action"] == "finish" else step["result"].split("\n")[0]
    return f"Step {step['step']}: {step['action']} - {result}"


def sound_line(step_entry: dict) -> str:
    """What the microphone picked up in the step, if the model was told it."""
    return step_entry["sound"] if "Microphone:" in step_entry["step"]["sensors"] else ""


def with_strip(frame: Image.Image, strip: Image.Image) -> Image.Image:
    """The camera frame with the caption strip underneath."""
    picture = Image.new("RGB", (frame.width, frame.height + strip.height), BACKGROUND)
    picture.paste(frame, (0, 0))
    picture.paste(strip, (0, frame.height))
    return picture
