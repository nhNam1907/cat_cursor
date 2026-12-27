"""A click-through desktop cat cursor for Windows.

Run with: python cursor_cat.py
Quit from anywhere with: Ctrl+Shift+Q
Toggle Playground with: Ctrl+Shift+P
"""

from __future__ import annotations

import ctypes
import math
import time
import tkinter as tk
from collections import deque
from dataclasses import dataclass
from enum import Enum
from ctypes import wintypes
from typing import Callable


TRANSPARENT = "#00ff00"
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
MONITOR_DEFAULTTONEAREST = 2
GWL_EXSTYLE = -20
GWLP_WNDPROC = -4
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
LWA_COLORKEY = 0x00000001
WH_MOUSE_LL = 14
HC_ACTION = 0
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
WM_MOUSEWHEEL = 0x020A
WM_NCHITTEST = 0x0084
HTTRANSPARENT = -1
GA_ROOT = 2
HWND_TOPMOST = -1
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040
VK_CONTROL = 0x11
VK_SHIFT = 0x10
VK_Q = 0x51
VK_P = 0x50

CLICK_DURATION = 0.22
SCROLL_DURATION = 0.32
DRAG_DISTANCE = 12.0
WALK_SPEED = 110.0
RUN_SPEED = 780.0


class Point(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", Point),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wintypes.DWORD),
    ]


user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32.GetCursorPos.argtypes = [ctypes.POINTER(Point)]
user32.GetCursorPos.restype = wintypes.BOOL
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.MonitorFromPoint.argtypes = [Point, wintypes.DWORD]
user32.MonitorFromPoint.restype = wintypes.HMONITOR
user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]
user32.GetMonitorInfoW.restype = wintypes.BOOL
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND
user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
user32.SetWindowPos.restype = wintypes.BOOL
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

# The pointer position and overlay use the same physical-pixel coordinate space.
try:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except AttributeError:
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
    except OSError:
        user32.SetProcessDPIAware()


class CatState(str, Enum):
    IDLE = "idle"
    WALK = "walk"
    RUN = "run"
    SIT = "sit"
    LOADING = "loading"
    LIE_DOWN = "lie_down"
    SLEEP = "sleep"
    WAKE_UP = "wake_up"
    LEFT_PAW = "left_paw"
    RIGHT_PAW = "right_paw"
    BOTH_PAWS = "both_paws"
    SPIN_FALL = "spin_fall"
    PURR = "purr"
    STRETCH = "stretch"
    MEOW = "meow"
    ROLL = "roll"

    # These direct desktop-input states remain available alongside the 16 authored
    # animation states, preserving the MVP click, scroll, and drag responses.
    CLICK = "click"
    SCROLL = "scroll"
    DRAG = "drag"


class CatSkin(str, Enum):
    BLACK = "black"
    ORANGE = "orange"


@dataclass(frozen=True)
class CatPalette:
    label: str
    body: str
    belly: str
    tail: str
    outline: str
    inner_ear: str
    muzzle: str
    stripe: str
    eye: str
    pupil: str
    eye_shine: str
    nose: str
    whisker: str
    highlight: str
    paw_detail: str
    shadow: str
    has_stripes: bool


CAT_SKINS: dict[CatSkin, CatPalette] = {
    CatSkin.BLACK: CatPalette(
        label="Black cat",
        # Sampled from the black sticker-cat references: warm yellow eyes over
        # a blue-charcoal coat and a crisp ivory die-cut edge.
        body="#111217",
        belly="#111217",
        tail="#0d0e13",
        outline="#fcfcfd",
        inner_ear="#615960",
        muzzle="#111217",
        stripe="#111217",
        eye="#f7c84b",
        pupil="#141419",
        eye_shine="#fff9df",
        nose="#605b63",
        whisker="#666570",
        highlight="#30323b",
        paw_detail="#5a5962",
        shadow="#cdd1d5",
        has_stripes=False,
    ),
    CatSkin.ORANGE: CatPalette(
        label="Orange cat",
        body="#ef9637",
        belly="#ef9637",
        tail="#c85c26",
        outline="#fff4df",
        inner_ear="#b95f48",
        muzzle="#ef9637",
        stripe="#b54d24",
        eye="#38271d",
        pupil="#f7ce6d",
        eye_shine="#38271d",
        nose="#ef9637",
        whisker="#fff2d9",
        highlight="#d8752f",
        paw_detail="#a94a29",
        shadow="#d8d0c5",
        has_stripes=True,
    ),
}


def cat_palette(skin: CatSkin) -> CatPalette:
    """Return the complete original color treatment for one cat skin."""
    return CAT_SKINS[skin]


class Direction(Enum):
    EAST = (1, 0)
    SOUTH_EAST = (1, 1)
    SOUTH = (0, 1)
    SOUTH_WEST = (-1, 1)
    WEST = (-1, 0)
    NORTH_WEST = (-1, -1)
    NORTH = (0, -1)
    NORTH_EAST = (1, -1)

    @property
    def vector(self) -> tuple[float, float]:
        x, y = self.value
        length = math.hypot(x, y)
        return x / length, y / length

    def upright_facing(self, fallback: "Direction") -> "Direction":
        """Choose the left/right side profile while movement still uses eight headings."""
        motion_x, _ = self.value
        if motion_x > 0:
            return Direction.EAST
        if motion_x < 0:
            return Direction.WEST
        return fallback if fallback in {Direction.EAST, Direction.WEST} else Direction.EAST

    @classmethod
    def from_motion(cls, delta_x: float, delta_y: float, fallback: "Direction") -> "Direction":
        if math.hypot(delta_x, delta_y) < 0.4:
            return fallback
        angle = math.atan2(delta_y, delta_x)
        directions = tuple(cls)
        index = round(angle / (math.pi / 4)) % len(directions)
        return directions[index]


@dataclass(frozen=True)
class SpriteFrame:
    """One original vector-sprite pose, shared by every direction through rotation."""

    bob: float
    paw_a: float
    paw_b: float
    lift_a: float
    lift_b: float
    tail: float
    squash: float = 0.0
    head: float = 0.0
    effect: float = 0.0

    @staticmethod
    def blend(start: "SpriteFrame", end: "SpriteFrame", amount: float) -> "SpriteFrame":
        """Interpolate sprite poses so legs do not snap between authored frames."""
        def lerp(first: float, second: float) -> float:
            return first + (second - first) * amount

        return SpriteFrame(
            bob=lerp(start.bob, end.bob),
            paw_a=lerp(start.paw_a, end.paw_a),
            paw_b=lerp(start.paw_b, end.paw_b),
            lift_a=lerp(start.lift_a, end.lift_a),
            lift_b=lerp(start.lift_b, end.lift_b),
            tail=lerp(start.tail, end.tail),
            squash=lerp(start.squash, end.squash),
            head=lerp(start.head, end.head),
            effect=lerp(start.effect, end.effect),
        )


# Frame data is deliberately separate from rendering. This is the runtime sprite sheet:
# each sequence is an original set of reusable poses, then rotated into eight directions.
SPRITE_SHEET: dict[CatState, tuple[SpriteFrame, ...]] = {
    CatState.IDLE: (
        SpriteFrame(0, 0, 0, 0, 0, -4),
        SpriteFrame(-1, 1, -1, 0, 0, 3, head=-1),
        SpriteFrame(0, 0, 0, 0, 0, 6),
        SpriteFrame(1, -1, 1, 0, 0, 1, head=1),
    ),
    CatState.WALK: (
        SpriteFrame(-2, -7, 6, 0, 5, -9),
        SpriteFrame(0, -3, 3, 2, 3, -3),
        SpriteFrame(2, 5, -7, 6, 0, 8),
        SpriteFrame(0, 7, -5, 4, 1, 4),
        SpriteFrame(-2, 5, -7, 0, 6, -7),
        SpriteFrame(0, 1, -2, 1, 3, -2),
        SpriteFrame(2, -7, 6, 6, 0, 9),
        SpriteFrame(0, -5, 7, 3, 2, 3),
    ),
    CatState.RUN: (
        SpriteFrame(-4, -12, 10, 0, 9, -14, squash=3),
        SpriteFrame(0, -6, 5, 4, 5, -6, squash=1),
        SpriteFrame(4, 10, -12, 11, 0, 13, squash=4),
        SpriteFrame(0, 12, -8, 6, 2, 7, squash=2),
        SpriteFrame(-4, 9, -12, 0, 11, -13, squash=3),
        SpriteFrame(0, 3, -4, 3, 5, -5, squash=1),
        SpriteFrame(4, -12, 10, 11, 0, 14, squash=4),
        SpriteFrame(0, -8, 12, 5, 4, 6, squash=2),
    ),
    CatState.SIT: (
        SpriteFrame(0, 0, 0, 0, 0, -4),
        SpriteFrame(-1, 1, -1, 0, 0, 2, head=-1),
        SpriteFrame(0, 0, 0, 0, 0, 4),
        SpriteFrame(1, -1, 1, 0, 0, 0, head=1),
    ),
    CatState.LOADING: (
        SpriteFrame(-1, -3, 3, 1, 1, -13, head=-2, effect=0.2),
        SpriteFrame(0, 4, -4, 2, 2, 12, head=1, effect=0.65),
        SpriteFrame(1, -2, 2, 4, 0, -8, head=2, effect=1),
        SpriteFrame(0, 3, -3, 0, 4, 10, head=-1, effect=0.6),
    ),
    CatState.LIE_DOWN: (
        SpriteFrame(1, 0, 0, 0, 0, -2, squash=5, head=5),
        SpriteFrame(0, 1, -1, 0, 0, 3, squash=4, head=4),
        SpriteFrame(1, 0, 0, 0, 0, 5, squash=5, head=5),
        SpriteFrame(0, -1, 1, 0, 0, 1, squash=4, head=4),
    ),
    CatState.SLEEP: (
        SpriteFrame(1, 0, 0, 0, 0, -3, squash=6, head=8, effect=0.2),
        SpriteFrame(0, 0, 0, 0, 0, 2, squash=5, head=7, effect=0.5),
        SpriteFrame(1, 0, 0, 0, 0, 4, squash=6, head=8, effect=1),
        SpriteFrame(0, 0, 0, 0, 0, 0, squash=5, head=7, effect=0.5),
    ),
    CatState.WAKE_UP: (
        SpriteFrame(5, 0, 0, 4, 4, -9, squash=5, head=9, effect=1),
        SpriteFrame(-3, -4, 4, 5, 5, 8, squash=2, head=-2, effect=0.65),
        SpriteFrame(1, 1, -1, 1, 1, -2, head=1, effect=0.2),
        SpriteFrame(0, 0, 0, 0, 0, 0),
    ),
    CatState.LEFT_PAW: (
        SpriteFrame(0, 0, 0, 0, 0, -2),
        SpriteFrame(-1, 5, 0, 15, 0, 3, head=-1, effect=1),
        SpriteFrame(0, -2, 0, 7, 0, 1, effect=0.5),
        SpriteFrame(0, 0, 0, 0, 0, 0),
    ),
    CatState.RIGHT_PAW: (
        SpriteFrame(0, 0, 0, 0, 0, -2),
        SpriteFrame(-1, 0, 5, 0, 15, 3, head=-1, effect=1),
        SpriteFrame(0, 0, -2, 0, 7, 1, effect=0.5),
        SpriteFrame(0, 0, 0, 0, 0, 0),
    ),
    CatState.BOTH_PAWS: (
        SpriteFrame(1, 2, -2, 8, 8, -5, squash=2, effect=0.2),
        SpriteFrame(-1, 7, -7, 19, 19, 6, effect=1),
        SpriteFrame(1, -3, 3, 11, 11, -4, effect=0.6),
        SpriteFrame(0, 0, 0, 5, 5, 1, effect=0.3),
    ),
    CatState.SPIN_FALL: (
        SpriteFrame(-4, -9, 9, 8, 8, -15, squash=6, head=-7, effect=0.2),
        SpriteFrame(5, 10, -10, 16, 16, 14, squash=8, head=8, effect=1),
        SpriteFrame(2, 3, -3, 6, 6, -3, squash=4, head=3, effect=0.7),
        SpriteFrame(0, 0, 0, 0, 0, 0, effect=0.2),
    ),
    CatState.PURR: (
        SpriteFrame(0, 0, 0, 0, 0, -3, effect=0.2),
        SpriteFrame(-1, 1, -1, 0, 0, 3, head=-1, effect=1),
        SpriteFrame(1, -1, 1, 0, 0, -2, head=1, effect=0.7),
        SpriteFrame(0, 0, 0, 0, 0, 1, effect=0.4),
    ),
    CatState.STRETCH: (
        SpriteFrame(1, -2, 2, 1, 1, -6, squash=1),
        SpriteFrame(-2, -8, 8, 0, 0, 9, squash=-3, head=8, effect=1),
        SpriteFrame(0, -4, 4, 0, 0, 4, squash=-2, head=5, effect=0.65),
        SpriteFrame(0, 0, 0, 0, 0, 0),
    ),
    CatState.MEOW: (
        SpriteFrame(0, 0, 0, 0, 0, -3, head=-2, effect=0.2),
        SpriteFrame(-1, 0, 0, 0, 0, 4, head=-10, effect=1),
        SpriteFrame(0, 0, 0, 0, 0, 1, head=-5, effect=0.65),
        SpriteFrame(0, 0, 0, 0, 0, 0),
    ),
    CatState.ROLL: (
        SpriteFrame(4, 7, -7, 13, 13, -10, squash=8, head=8, effect=0.2),
        SpriteFrame(1, -6, 6, 17, 17, 12, squash=9, head=-5, effect=1),
        SpriteFrame(4, 4, -4, 10, 10, -6, squash=7, head=5, effect=0.7),
        SpriteFrame(0, 0, 0, 0, 0, 0),
    ),
    CatState.CLICK: (
        SpriteFrame(0, 0, 0, 0, 0, -2),
        SpriteFrame(3, 2, -2, 9, 9, 4, squash=3, head=4, effect=1),
        SpriteFrame(1, 1, -1, 5, 5, 7, squash=1, head=2, effect=0.55),
        SpriteFrame(0, 0, 0, 0, 0, 1),
    ),
    CatState.SCROLL: (
        SpriteFrame(-1, -2, 2, 1, 1, -8, effect=0.2),
        SpriteFrame(1, 3, -3, 3, 1, 8, effect=1),
        SpriteFrame(-1, -3, 3, 1, 3, -7, effect=0.65),
        SpriteFrame(0, 1, -1, 0, 0, 2, effect=0.35),
    ),
    CatState.DRAG: (
        SpriteFrame(-2, -5, 4, 0, 5, -10, squash=2),
        SpriteFrame(1, -2, 2, 2, 4, -2, squash=1),
        SpriteFrame(3, 5, -6, 7, 0, 10, squash=3),
        SpriteFrame(0, 6, -4, 3, 2, 4, squash=2),
        SpriteFrame(-2, 4, -6, 0, 7, -9, squash=2),
        SpriteFrame(0, 1, -2, 2, 3, -2, squash=1),
    ),
}

SPRITE_FPS = {
    CatState.IDLE: 3.0,
    CatState.WALK: 10.0,
    CatState.RUN: 15.0,
    CatState.SIT: 3.0,
    CatState.LOADING: 8.0,
    CatState.LIE_DOWN: 2.5,
    CatState.SLEEP: 2.0,
    CatState.WAKE_UP: 10.0,
    CatState.LEFT_PAW: 12.0,
    CatState.RIGHT_PAW: 12.0,
    CatState.BOTH_PAWS: 12.0,
    CatState.SPIN_FALL: 14.0,
    CatState.PURR: 6.0,
    CatState.STRETCH: 9.0,
    CatState.MEOW: 10.0,
    CatState.ROLL: 10.0,
    CatState.CLICK: 15.0,
    CatState.SCROLL: 12.0,
    CatState.DRAG: 12.0,
}

PLAYGROUND_STATES: tuple[CatState, ...] = (
    CatState.IDLE,
    CatState.WALK,
    CatState.RUN,
    CatState.SIT,
    CatState.LOADING,
    CatState.LIE_DOWN,
    CatState.SLEEP,
    CatState.WAKE_UP,
    CatState.LEFT_PAW,
    CatState.RIGHT_PAW,
    CatState.BOTH_PAWS,
    CatState.SPIN_FALL,
    CatState.PURR,
    CatState.STRETCH,
    CatState.MEOW,
    CatState.ROLL,
)

PLAYGROUND_STATE_ROWS: tuple[tuple[CatState, ...], ...] = (
    PLAYGROUND_STATES[:7],
    PLAYGROUND_STATES[7:11],
    PLAYGROUND_STATES[11:],
)


class SpriteAnimator:
    """Selects one frame from an action sequence without coupling it to drawing."""

    def __init__(self) -> None:
        self.state = CatState.IDLE
        self.elapsed = 0.0
        self.frame_index = 0

    def advance(self, state: CatState, elapsed: float) -> SpriteFrame:
        if state != self.state:
            self.state = state
            self.elapsed = 0.0
        else:
            self.elapsed += elapsed
        frames = SPRITE_SHEET[state]
        position = self.elapsed * SPRITE_FPS[state]
        self.frame_index = int(position) % len(frames)
        next_index = (self.frame_index + 1) % len(frames)
        # Smoothly bridge original key poses at the refresh rate of the display.
        return SpriteFrame.blend(frames[self.frame_index], frames[next_index], position % 1.0)


@dataclass(frozen=True)
class MouseEvent:
    kind: str
    timestamp: float
    delta: int = 0


class AnimationController:
    """Converts pointer movement and mouse events into one visible cat state."""

    def __init__(self) -> None:
        self.pointer_x = 0.0
        self.pointer_y = 0.0
        self.last_pointer_at = time.perf_counter()
        self.last_update_at = self.last_pointer_at
        self.last_movement_at = self.last_pointer_at
        self.speed = 0.0
        self.action = CatState.IDLE
        self.action_until = 0.0
        self.drag_origin: tuple[float, float] | None = None
        self.pressed_buttons: set[str] = set()
        self.dragging = False
        self.scroll_direction = 1

    def observe_pointer(self, x: float, y: float, now: float) -> None:
        elapsed = max(now - self.last_pointer_at, 0.001)
        distance = math.hypot(x - self.pointer_x, y - self.pointer_y)
        if distance > 0.05:
            instantaneous_speed = min(3000.0, distance / elapsed)
            self.speed = self.speed * 0.35 + instantaneous_speed * 0.65
            self.last_movement_at = now
        self.pointer_x, self.pointer_y = x, y
        self.last_pointer_at = now

        if self.pressed_buttons and self.drag_origin is not None:
            self.dragging = self.dragging or math.dist((x, y), self.drag_origin) >= DRAG_DISTANCE

    def feed(self, event: MouseEvent) -> None:
        if event.kind.endswith("_down"):
            button = event.kind.removesuffix("_down")
            self.pressed_buttons.add(button)
            self.drag_origin = (self.pointer_x, self.pointer_y)
            self.dragging = False
            self.action = CatState.CLICK
            self.action_until = event.timestamp + CLICK_DURATION
            return

        if event.kind.endswith("_up"):
            button = event.kind.removesuffix("_up")
            self.pressed_buttons.discard(button)
            if not self.pressed_buttons:
                self.dragging = False
                self.drag_origin = None
                self.action = CatState.CLICK
                self.action_until = event.timestamp + CLICK_DURATION * 0.55
            return

        if event.kind == "scroll":
            self.scroll_direction = 1 if event.delta >= 0 else -1
            self.action = CatState.SCROLL
            self.action_until = event.timestamp + SCROLL_DURATION

    def advance(self, now: float) -> None:
        elapsed = max(0.0, now - self.last_update_at)
        self.speed *= math.exp(-7.0 * elapsed)
        self.last_update_at = now

    def state(self, now: float, distance_to_cursor: float | None = None) -> CatState:
        if self.dragging:
            return CatState.DRAG
        if now < self.action_until:
            return self.action
        if distance_to_cursor is not None:
            if distance_to_cursor > 250.0:
                return CatState.RUN
            if distance_to_cursor > 40.0:
                return CatState.WALK
            resting_for = now - self.last_movement_at
            if resting_for >= 24.0:
                return CatState.SLEEP
            if resting_for >= 15.0:
                return CatState.LIE_DOWN
            if resting_for >= 10.0:
                return CatState.SIT
        if self.speed >= RUN_SPEED:
            return CatState.RUN
        if self.speed >= WALK_SPEED and now - self.last_movement_at < 0.20:
            return CatState.WALK
        return CatState.IDLE


MouseHookProc = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    ctypes.c_int,
    wintypes.WPARAM,
    wintypes.LPARAM,
)
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, MouseHookProc, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = ctypes.c_ssize_t
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.UnhookWindowsHookEx.restype = wintypes.BOOL
user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.DWORD, wintypes.BYTE, wintypes.DWORD]
user32.SetLayeredWindowAttributes.restype = wintypes.BOOL

WindowProc = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t,
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
)
if ctypes.sizeof(ctypes.c_void_p) == 8:
    get_window_long = user32.GetWindowLongPtrW
    set_window_long = user32.SetWindowLongPtrW
else:
    get_window_long = user32.GetWindowLongW
    set_window_long = user32.SetWindowLongW
get_window_long.argtypes = [wintypes.HWND, ctypes.c_int]
get_window_long.restype = ctypes.c_ssize_t
set_window_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
set_window_long.restype = ctypes.c_ssize_t
user32.CallWindowProcW.argtypes = [ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.CallWindowProcW.restype = ctypes.c_ssize_t


class GlobalMouseHook:
    """Observes mouse button and wheel events without consuming input or logging it."""

    def __init__(self) -> None:
        self.events: deque[MouseEvent] = deque(maxlen=32)
        self.hook: wintypes.HHOOK | None = None
        self.error: OSError | None = None
        self._callback = MouseHookProc(self._process)

    def _process(self, code: int, w_param: int, l_param: int) -> int:
        if code == HC_ACTION:
            kind = {
                WM_LBUTTONDOWN: "left_down",
                WM_LBUTTONUP: "left_up",
                WM_RBUTTONDOWN: "right_down",
                WM_RBUTTONUP: "right_up",
                WM_MBUTTONDOWN: "middle_down",
                WM_MBUTTONUP: "middle_up",
            }.get(w_param)
            if kind is not None:
                self.events.append(MouseEvent(kind, time.perf_counter()))
            elif w_param == WM_MOUSEWHEEL:
                data = ctypes.cast(l_param, ctypes.POINTER(MSLLHOOKSTRUCT)).contents.mouseData
                delta = ctypes.c_short((data >> 16) & 0xFFFF).value
                self.events.append(MouseEvent("scroll", time.perf_counter(), delta))
        return user32.CallNextHookEx(self.hook, code, w_param, l_param)

    def start(self) -> None:
        module = kernel32.GetModuleHandleW(None)
        self.hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self._callback, module, 0)
        if not self.hook:
            self.error = ctypes.WinError(ctypes.get_last_error())

    def drain(self) -> list[MouseEvent]:
        events = list(self.events)
        self.events.clear()
        return events

    def stop(self) -> None:
        if self.hook:
            user32.UnhookWindowsHookEx(self.hook)
            self.hook = None


def set_click_through(window: tk.Tk) -> None:
    """Make the transparent overlay ignore clicks and stay out of Alt+Tab."""
    hwnd = native_window_handle(window)
    existing = get_window_long(hwnd, GWL_EXSTYLE)
    required = WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
    if existing & required == required:
        return
    set_window_long(hwnd, GWL_EXSTYLE, existing | required)
    # Tk's transparent-color attribute is not reliable on every Windows compositor.
    # Reapply the same color key with the native layered-window API.
    color_key = 0x0000FF00  # COLORREF for #00ff00 (green).
    if not user32.SetLayeredWindowAttributes(hwnd, color_key, 0, LWA_COLORKEY):
        raise ctypes.WinError(ctypes.get_last_error())


def install_transparent_hit_test(window: tk.Tk) -> tuple[ctypes.c_ssize_t, WindowProc]:
    """Return HTTRANSPARENT from the overlay, so underlying apps receive every click."""
    hwnd = native_window_handle(window)
    previous_proc = get_window_long(hwnd, GWLP_WNDPROC)

    @WindowProc
    def window_proc(handle: int, message: int, w_param: int, l_param: int) -> int:
        if message == WM_NCHITTEST:
            return HTTRANSPARENT
        return user32.CallWindowProcW(previous_proc, handle, message, w_param, l_param)

    set_window_long(hwnd, GWLP_WNDPROC, ctypes.cast(window_proc, ctypes.c_void_p).value)
    return previous_proc, window_proc


def native_window_handle(window: tk.Tk) -> wintypes.HWND:
    """Tk exposes an inner HWND; Windows hit-testing happens on its top-level ancestor."""
    inner = window.winfo_id()
    return user32.GetAncestor(inner, GA_ROOT) or inner


class CursorCat:
    """Draws a vector cat companion on the monitor that contains the pointer."""

    def __init__(self) -> None:
        self.skin = CatSkin.BLACK
        self.left = 0
        self.top = 0
        self.width = 1
        self.height = 1
        self.monitor: wintypes.HMONITOR | None = None
        self.window = tk.Tk()
        self.window.withdraw()
        self.window.title("Cursor Cat MVP")
        self.window.overrideredirect(True)
        self.window.configure(bg=TRANSPARENT)
        self.window.wm_attributes("-transparentcolor", TRANSPARENT)
        self.window.wm_attributes("-topmost", True)
        self.window.geometry("1x1+0+0")
        self.canvas = tk.Canvas(
            self.window,
            bg=TRANSPARENT,
            highlightthickness=0,
            bd=0,
            cursor="none",
        )
        self.canvas.pack(fill="both", expand=True)

        screen_x, screen_y = self.screen_pointer_position()
        self.move_to_pointer_monitor(screen_x, screen_y, snap_cat=False)
        pointer_x, pointer_y = self.local_pointer_position(screen_x, screen_y)
        self.animations = AnimationController()
        self.animations.observe_pointer(pointer_x, pointer_y, time.perf_counter())
        self.hook = GlobalMouseHook()
        self.hook.start()
        self.x = pointer_x - 42
        self.y = pointer_y + 30
        self.direction = Direction.EAST
        self.art_direction = Direction.EAST
        self.sprites = SpriteAnimator()
        self.last_frame = time.perf_counter()
        self.render_scale = 1.0
        self._playground_shortcut_was_down = False
        self.items: dict[str, int] = {}
        self.make_cat()

        self.window.deiconify()
        self.window.update_idletasks()
        self.window.wm_attributes("-transparentcolor", TRANSPARENT)
        set_click_through(self.window)
        self._original_window_proc, self._transparent_window_proc = install_transparent_hit_test(self.window)
        self.playground = PlaygroundWindow(self.window, self.set_skin)
        self.playground.show()
        self.tick()

    def screen_pointer_position(self) -> tuple[float, float]:
        point = Point()
        if not user32.GetCursorPos(ctypes.byref(point)):
            raise ctypes.WinError(ctypes.get_last_error())
        return float(point.x), float(point.y)

    def local_pointer_position(self, screen_x: float, screen_y: float) -> tuple[float, float]:
        return screen_x - self.left, screen_y - self.top

    def move_to_pointer_monitor(self, screen_x: float, screen_y: float, snap_cat: bool) -> bool:
        """Use one small overlay per active monitor position, avoiding virtual-desktop gaps."""
        monitor = user32.MonitorFromPoint(Point(int(screen_x), int(screen_y)), MONITOR_DEFAULTTONEAREST)
        if monitor == self.monitor:
            return False
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        rect = info.rcMonitor
        self.monitor = monitor
        self.left, self.top = rect.left, rect.top
        self.width, self.height = rect.right - rect.left, rect.bottom - rect.top
        self.window.geometry(f"{self.width}x{self.height}{self.left:+d}{self.top:+d}")
        self.window.update_idletasks()
        if snap_cat:
            pointer_x, pointer_y = self.local_pointer_position(screen_x, screen_y)
            direction_x, direction_y = self.direction.vector
            self.x = pointer_x - direction_x * 62
            self.y = pointer_y + 44
            self.animations.pointer_x = pointer_x
            self.animations.pointer_y = pointer_y
            self.animations.speed = 0.0
            self.animations.last_pointer_at = time.perf_counter()
        return True

    def make_cat(self) -> None:
        c = self.canvas
        palette = cat_palette(self.skin)
        self.items["shadow"] = c.create_polygon(0, 0, 0, 0, fill=palette.shadow, outline="", smooth=True)
        self.items["shadow_dot"] = c.create_oval(0, 0, 0, 0, fill=palette.shadow, outline="")
        self.items["drag_string"] = c.create_line(0, 0, 0, 0, fill="#daa73a", width=2, smooth=True)
        self.items["yarn"] = c.create_oval(0, 0, 0, 0, fill="#efbb37", outline="#b77f18", width=2)
        self.items["yarn_a"] = c.create_line(0, 0, 0, 0, fill="#fff0a8", width=1, smooth=True)
        self.items["yarn_b"] = c.create_line(0, 0, 0, 0, fill="#fff0a8", width=1, smooth=True)
        # The tail and legs are drawn in two passes: a white sticker contour
        # first, then the colored fill.  It keeps the mascot visible above any
        # desktop wallpaper without relying on a rectangular background.
        self.items["tail_outline"] = c.create_line(0, 0, 0, 0, fill=palette.outline, width=11, smooth=True, splinesteps=18, capstyle=tk.ROUND)
        self.items["tail"] = c.create_line(0, 0, 0, 0, fill=palette.tail, width=6, smooth=True, splinesteps=18, capstyle=tk.ROUND)
        for leg in range(4):
            self.items[f"leg_outline{leg}"] = c.create_line(0, 0, 0, 0, fill=palette.outline, width=12, smooth=True, capstyle=tk.ROUND)
            self.items[f"leg{leg}"] = c.create_line(0, 0, 0, 0, fill=palette.body, width=7, smooth=True, capstyle=tk.ROUND)
        self.items["body_outline"] = c.create_polygon(0, 0, 0, 0, fill=palette.outline, outline="", smooth=True)
        self.items["body"] = c.create_polygon(0, 0, 0, 0, fill=palette.body, outline="", smooth=True)
        # A body underlay supplies one continuous outer sticker edge.  Keeping it
        # behind the legs prevents a white line from cutting through the torso.
        c.tag_lower(self.items["body_outline"], self.items["leg_outline0"])
        self.items["belly"] = c.create_polygon(0, 0, 0, 0, fill=palette.belly, outline="", smooth=True)
        # These fine graphite contours are the only interior body treatment in
        # the source art; they make the near-black silhouette legible at 1x.
        self.items["back_highlight"] = c.create_line(0, 0, 0, 0, fill=palette.highlight, width=2, smooth=True, splinesteps=12, capstyle=tk.ROUND)
        self.items["chest_highlight"] = c.create_line(0, 0, 0, 0, fill=palette.highlight, width=2, smooth=True, splinesteps=12, capstyle=tk.ROUND)
        for stripe in range(3):
            self.items[f"stripe{stripe}"] = c.create_line(0, 0, 0, 0, fill=palette.stripe, width=3, capstyle=tk.ROUND)
        self.items["head"] = c.create_polygon(0, 0, 0, 0, fill=palette.body, outline=palette.outline, width=3, smooth=True)
        self.items["ear_back"] = c.create_polygon(0, 0, 0, 0, 0, 0, fill=palette.body, outline=palette.outline, width=3)
        self.items["ear_front"] = c.create_polygon(0, 0, 0, 0, 0, 0, fill=palette.body, outline=palette.outline, width=3)
        self.items["ear_back_inner"] = c.create_polygon(0, 0, 0, 0, 0, 0, fill=palette.inner_ear, outline="")
        self.items["ear_front_inner"] = c.create_polygon(0, 0, 0, 0, 0, 0, fill=palette.inner_ear, outline="")
        self.items["muzzle"] = c.create_polygon(0, 0, 0, 0, fill=palette.muzzle, outline="", smooth=True)
        self.items["eye"] = c.create_polygon(0, 0, 0, 0, fill=palette.eye, outline="", smooth=True)
        self.items["pupil"] = c.create_polygon(0, 0, 0, 0, fill=palette.pupil, outline="", smooth=True)
        self.items["eye_b"] = c.create_polygon(0, 0, 0, 0, fill=palette.eye, outline="", smooth=True)
        self.items["pupil_b"] = c.create_polygon(0, 0, 0, 0, fill=palette.pupil, outline="", smooth=True)
        self.items["eye_shine"] = c.create_polygon(0, 0, 0, 0, fill=palette.eye_shine, outline="", smooth=True)
        self.items["eye_shine_b"] = c.create_polygon(0, 0, 0, 0, fill=palette.eye_shine, outline="", smooth=True)
        self.items["nose"] = c.create_polygon(0, 0, 0, 0, fill=palette.nose, outline="", smooth=True)
        self.items["face_line"] = c.create_line(0, 0, 0, 0, fill=palette.whisker, width=1, smooth=True, capstyle=tk.ROUND)
        for whisker in range(3):
            self.items[f"whisker{whisker}"] = c.create_line(0, 0, 0, 0, fill=palette.whisker, width=1, capstyle=tk.ROUND)
        for paw in range(4):
            self.items[f"paw{paw}"] = c.create_polygon(0, 0, 0, 0, fill=palette.body, outline=palette.outline, width=2, smooth=True)
        for toe in range(8):
            self.items[f"toe{toe}"] = c.create_line(0, 0, 0, 0, fill=palette.paw_detail, width=1, capstyle=tk.ROUND)
        for mark in range(2):
            self.items[f"step_mark{mark}"] = c.create_line(0, 0, 0, 0, fill="#dfb03d", width=2, capstyle=tk.ROUND)
        for wave in range(4):
            self.items[f"motion_wave{wave}"] = c.create_arc(0, 0, 0, 0, start=95, extent=150, style=tk.ARC, outline="#c5c5c1", width=2)
        for ray in range(3):
            self.items[f"click_ray{ray}"] = c.create_line(0, 0, 0, 0, fill="#efbb37", width=3, capstyle=tk.ROUND)
        for line in range(3):
            self.items[f"speed_line{line}"] = c.create_line(0, 0, 0, 0, fill="#b6b9bc", width=2, capstyle=tk.ROUND)
        self.items["scroll_mark"] = c.create_arc(0, 0, 0, 0, start=25, extent=260, style=tk.ARC, outline="#efbb37", width=3)
        self.items["sleep_mark"] = c.create_text(0, 0, text="z", fill="#f4c145", font=("Segoe UI", 14, "bold"))
        self.items["sleep_mark_b"] = c.create_text(0, 0, text="z", fill="#f4c145", font=("Segoe UI", 10, "bold"))
        self.items["happy_eye"] = c.create_arc(0, 0, 0, 0, start=200, extent=140, style=tk.ARC, outline=palette.eye, width=2)
        self.items["happy_eye_b"] = c.create_arc(0, 0, 0, 0, start=200, extent=140, style=tk.ARC, outline=palette.eye, width=2)
        self.items["mouth"] = c.create_polygon(0, 0, 0, 0, fill="#e89bae", outline="")
        self.items["heart"] = c.create_text(0, 0, text="♥", fill="#f4c145", font=("Segoe UI Symbol", 14, "bold"))
        self.items["music_note"] = c.create_text(0, 0, text="♪", fill="#f4c145", font=("Segoe UI Symbol", 16, "bold"))
        self.items["loading_dot"] = c.create_oval(0, 0, 0, 0, fill="#f4c145", outline="")
        self._set_markings_visibility(palette.has_stripes)
        # Playground uses the same vectors at a larger presentation scale.  Scale
        # the structural strokes as well so the white sticker edge stays bold.
        scale = getattr(self, "render_scale", 1.0)
        if scale != 1.0:
            stroke_widths = {
                "tail_outline": 11, "tail": 6, "body": 0, "head": 3,
                "ear_back": 3, "ear_front": 3, "face_line": 1,
                "back_highlight": 2, "chest_highlight": 2,
                "step_mark0": 2, "step_mark1": 2, "scroll_mark": 3,
                "happy_eye": 2, "happy_eye_b": 2,
            }
            for leg in range(4):
                stroke_widths[f"leg_outline{leg}"] = 12
                stroke_widths[f"leg{leg}"] = 7
                stroke_widths[f"paw{leg}"] = 2
            for stripe in range(3):
                stroke_widths[f"stripe{stripe}"] = 3
                stroke_widths[f"click_ray{stripe}"] = 3
                stroke_widths[f"speed_line{stripe}"] = 2
            for whisker in range(3):
                stroke_widths[f"whisker{whisker}"] = 1
            for toe in range(8):
                stroke_widths[f"toe{toe}"] = 1
            for wave in range(4):
                stroke_widths[f"motion_wave{wave}"] = 2
            for name, width in stroke_widths.items():
                if width:
                    c.itemconfigure(self.items[name], width=max(1, round(width * scale)))

    def _set_markings_visibility(self, visible: bool) -> None:
        for stripe in range(3):
            self.visible(f"stripe{stripe}", visible)

    def apply_skin(self, skin: CatSkin) -> None:
        """Recolor the existing original vector artwork without restarting animation."""
        self.skin = skin
        palette = cat_palette(skin)
        item_colors = {
            "tail_outline": {"fill": palette.outline},
            "tail": {"fill": palette.tail},
            "body_outline": {"fill": palette.outline},
            "body": {"fill": palette.body},
            "belly": {"fill": palette.belly},
            "shadow": {"fill": palette.shadow},
            "shadow_dot": {"fill": palette.shadow},
            "back_highlight": {"fill": palette.highlight},
            "chest_highlight": {"fill": palette.highlight},
            "head": {"fill": palette.body, "outline": palette.outline},
            "ear_back": {"fill": palette.body, "outline": palette.outline},
            "ear_front": {"fill": palette.body, "outline": palette.outline},
            "ear_back_inner": {"fill": palette.inner_ear},
            "ear_front_inner": {"fill": palette.inner_ear},
            "muzzle": {"fill": palette.muzzle},
            "eye": {"fill": palette.eye},
            "pupil": {"fill": palette.pupil},
            "eye_b": {"fill": palette.eye},
            "pupil_b": {"fill": palette.pupil},
            "eye_shine": {"fill": palette.eye_shine},
            "eye_shine_b": {"fill": palette.eye_shine},
            "nose": {"fill": palette.nose},
            "happy_eye": {"outline": palette.eye},
            "happy_eye_b": {"outline": palette.eye},
        }
        for paw in range(4):
            item_colors[f"paw{paw}"] = {"fill": palette.body, "outline": palette.outline}
            item_colors[f"leg_outline{paw}"] = {"fill": palette.outline}
            item_colors[f"leg{paw}"] = {"fill": palette.body}
        for toe in range(8):
            item_colors[f"toe{toe}"] = {"fill": palette.paw_detail}
        for stripe in range(3):
            item_colors[f"stripe{stripe}"] = {"fill": palette.stripe}
        item_colors["face_line"] = {"fill": palette.whisker}
        for whisker in range(3):
            item_colors[f"whisker{whisker}"] = {"fill": palette.whisker}
        for name, colors in item_colors.items():
            self.canvas.itemconfigure(self.items[name], **colors)
        self._set_markings_visibility(palette.has_stripes)

    def coords(self, name: str, values: list[float]) -> None:
        self.canvas.coords(self.items[name], *values)

    def visible(self, name: str, value: bool) -> None:
        self.canvas.itemconfigure(self.items[name], state=tk.NORMAL if value else tk.HIDDEN)

    def draw(self, state: CatState, speed: float, frame: SpriteFrame) -> None:
        """Render a side-profile cat, mirrored horizontally when it faces left."""
        facing_x, _ = self.art_direction.vector
        run = state == CatState.RUN
        clicking = state == CatState.CLICK
        scrolling = state == CatState.SCROLL
        dragging = state == CatState.DRAG
        body_shift = 5.0 if run else 2.5 if state in {CatState.WALK, CatState.DRAG} else 0.0
        body_y = -29 + (4.0 if clicking else 0.0) + frame.bob
        render_scale = getattr(self, "render_scale", 1.0)

        def p(local_x: float, local_y: float) -> tuple[float, float]:
            return (
                # A 180-degree rotation turns the cat upside down. Mirror its x axis
                # instead, which keeps the paws below the body in both directions.
                self.x + facing_x * local_x * render_scale,
                self.y + local_y * render_scale + frame.bob * render_scale,
            )

        def ellipse(name: str, center_x: float, center_y: float, radius_x: float, radius_y: float) -> None:
            points: list[float] = []
            for step in range(16):
                angle = math.tau * step / 16
                point_x, point_y = p(
                    center_x + math.cos(angle) * radius_x,
                    center_y + math.sin(angle) * radius_y,
                )
                points.extend((point_x, point_y))
            self.coords(name, points)

        # The desktop companion stays in a readable side profile. Movement uses the
        # eight-way cursor vector, while the artwork mirrors only left and right.
        ellipse("shadow", -5, 1, 41 + body_shift * 0.3, 5)
        self.visible("shadow", True)
        shadow_dot = p(-21 + (self.sprites.frame_index % 3) * 4, -1)
        self.coords("shadow_dot", [shadow_dot[0] - 2, shadow_dot[1] - 1, shadow_dot[0] + 2, shadow_dot[1] + 1])
        self.visible("shadow_dot", state in {CatState.WALK, CatState.RUN})
        seated_states = {
            CatState.SIT,
            CatState.LOADING,
            CatState.LEFT_PAW,
            CatState.RIGHT_PAW,
            CatState.BOTH_PAWS,
            CatState.PURR,
            CatState.MEOW,
        }
        lying_states = {CatState.LIE_DOWN, CatState.SLEEP, CatState.ROLL}
        sitting = state in seated_states
        lying = state in lying_states
        stretching = state == CatState.STRETCH

        # A large rounded head, compact torso, tall ears and hooked tail match
        # the proportions of the supplied black sticker-cat sheets.
        body_x = -9 - body_shift * 0.35
        body_center_y = -33 + (4.0 if clicking else 0.0) + frame.bob
        body_radius_x = 34 + body_shift * 0.3
        body_radius_y = 20 - frame.squash
        head_x = 24
        head_y = -61 + frame.head
        head_radius_x = 23
        head_radius_y = 21
        paw_positions = (-28, -10, 8, 25)
        leg_base_y = -29
        foot_base_y = -7
        tail_points = (
            (-34, -39),
            (-53, -54 - frame.tail * 0.18),
            (-55, -78 - frame.tail * 0.3),
            (-43, -88 - frame.tail * 0.25),
            (-33, -76 - frame.tail * 0.15),
        )

        if sitting:
            body_x, body_center_y = -8, -40 + frame.bob
            body_radius_x, body_radius_y = 24, 27 - frame.squash
            head_x, head_y = 18, -77 + frame.head
            head_radius_x, head_radius_y = 23, 21
            paw_positions, leg_base_y, foot_base_y = (-17, -5, 9, 21), -34, -7
            tail_points = ((-28, -43), (-48, -57 - frame.tail * 0.2), (-49, -82), (-34, -88), (-26, -69))
        elif lying:
            body_x, body_center_y = -7, -22 + frame.bob
            body_radius_x, body_radius_y = 40, 13 - frame.squash * 0.35
            head_x, head_y = 30, -39 + frame.head
            head_radius_x, head_radius_y = 19, 17
            paw_positions, leg_base_y, foot_base_y = (-27, -9, 12, 29), -17, -6
            tail_points = ((-39, -23), (-55, -34 - frame.tail * 0.14), (-58, -48), (-48, -52), (-38, -43))
        elif stretching:
            body_x, body_center_y = -8, -27 + frame.bob
            body_radius_x, body_radius_y = 43, 15 - frame.squash * 0.2
            head_x, head_y = 38, -38 + frame.head
            head_radius_x, head_radius_y = 18, 16
            paw_positions, leg_base_y, foot_base_y = (-31, -11, 15, 37), -20, -6
            tail_points = ((-42, -29), (-59, -45 - frame.tail * 0.2), (-64, -65), (-51, -67), (-40, -50))

        tail = [coordinate for point in tail_points for coordinate in p(*point)]
        self.coords("tail_outline", tail)
        self.coords("tail", tail)
        ellipse("body_outline", body_x, body_center_y, body_radius_x + 3.6, body_radius_y + 3.6)
        ellipse("body", body_x, body_center_y, body_radius_x, body_radius_y)
        ellipse("belly", body_x + 5, body_center_y + 2, 1, 1)
        self.coords(
            "back_highlight",
            [
                *p(body_x + body_radius_x - 8, body_center_y - 11),
                *p(body_x + body_radius_x - 2, body_center_y + 1),
                *p(body_x + body_radius_x - 8, body_center_y + 13),
            ],
        )
        self.coords(
            "chest_highlight",
            [
                *p(head_x - 10, head_y + 15),
                *p(head_x - 16, head_y + 24),
                *p(head_x - 14, head_y + 31),
            ],
        )
        ellipse("head", head_x, head_y, head_radius_x, head_radius_y)
        self.coords("ear_back", [*p(head_x - 18, head_y - 10), *p(head_x - 14, head_y - 37), *p(head_x + 2, head_y - 15)])
        self.coords("ear_front", [*p(head_x + 4, head_y - 15), *p(head_x + 16, head_y - 38), *p(head_x + 22, head_y - 5)])
        self.coords("ear_back_inner", [*p(head_x - 14, head_y - 13), *p(head_x - 12, head_y - 30), *p(head_x - 2, head_y - 16)])
        self.coords("ear_front_inner", [*p(head_x + 8, head_y - 17), *p(head_x + 15, head_y - 31), *p(head_x + 18, head_y - 9)])
        ellipse("muzzle", head_x + 20, head_y + 7, 1, 1)
        # Two bright almond-shaped eyes retain the expressive reference look
        # without changing the companion's left/right side-profile movement.
        ellipse("eye", head_x + 3, head_y - 3, 4.8, 6.2)
        ellipse("pupil", head_x + 3.7, head_y - 3, 2.0, 3.8)
        ellipse("eye_b", head_x + 15, head_y - 2, 5.0, 6.5)
        ellipse("pupil_b", head_x + 15.7, head_y - 2, 2.0, 4.0)
        ellipse("eye_shine", head_x + 1.4, head_y - 6.5, 1.2, 1.4)
        ellipse("eye_shine_b", head_x + 13.2, head_y - 5.8, 1.25, 1.45)
        ellipse("nose", head_x + 23, head_y + 6, 2.2, 1.4)
        for stripe, start, end in (
            (0, (head_x - 17, head_y - 14), (head_x - 10, head_y - 10)),
            (1, (head_x - 8, head_y - 20), (head_x - 3, head_y - 13)),
            (2, (head_x + 5, head_y - 20), (head_x + 8, head_y - 13)),
        ):
            self.coords(f"stripe{stripe}", [*p(*start), *p(*end)])
        self.coords("face_line", [*p(head_x + 23, head_y + 8), *p(head_x + 22, head_y + 12), *p(head_x + 18, head_y + 12), *p(head_x + 16, head_y + 10)])
        for whisker, end_y in enumerate((head_y, head_y + 7, head_y + 13)):
            self.coords(f"whisker{whisker}", [*p(head_x + 22, head_y + 6), *p(head_x + 39, end_y)])

        paw_offsets = (frame.paw_a, -frame.paw_a, frame.paw_b, -frame.paw_b)
        paw_lifts = (frame.lift_a, frame.lift_b, frame.lift_b, frame.lift_a)
        for index, paw_x in enumerate(paw_positions):
            lift = paw_lifts[index] + (7.0 if clicking and index >= 2 else 0.0)
            foot_x = paw_x + paw_offsets[index] * 0.45
            foot_y = foot_base_y - lift
            self.coords(f"leg_outline{index}", [*p(paw_x, leg_base_y), *p(foot_x, foot_y)])
            self.coords(f"leg{index}", [*p(paw_x, leg_base_y), *p(foot_x, foot_y)])
            ellipse(f"paw{index}", foot_x, foot_y, 7.0, 4.0)
            for toe, offset in enumerate((-2.5, 2.5)):
                toe_x = foot_x + offset
                self.coords(
                    f"toe{index * 2 + toe}",
                    [*p(toe_x, foot_y + 0.6), *p(toe_x - 0.8, foot_y + 2.5)],
                )
            self.visible(f"leg_outline{index}", state != CatState.SLEEP)
            self.visible(f"leg{index}", state != CatState.SLEEP)
            self.visible(f"paw{index}", state != CatState.SLEEP)
            self.visible(f"toe{index * 2}", state != CatState.SLEEP)
            self.visible(f"toe{index * 2 + 1}", state != CatState.SLEEP)

        moving = state in {CatState.WALK, CatState.RUN}
        for mark, paw_index in enumerate((0, 2)):
            foot_x = paw_positions[paw_index] + paw_offsets[paw_index] * 0.45
            foot_y = 0 - paw_lifts[paw_index] * 0.15
            start = p(foot_x - 7, foot_y)
            end = p(foot_x + 3, foot_y)
            self.coords(f"step_mark{mark}", [*start, *end])
            self.visible(f"step_mark{mark}", moving and paw_lifts[paw_index] < 2)

        wave_bounds = ((-58, -43, -40, -15), (35, -43, 53, -15))
        for wave, (left, top, right, bottom) in enumerate(wave_bounds):
            offset = (wave // 2) * 8
            first = p(left - offset, top)
            second = p(right - offset, bottom)
            self.coords(f"motion_wave{wave}", [min(first[0], second[0]), min(first[1], second[1]), max(first[0], second[0]), max(first[1], second[1])])
            self.canvas.itemconfigure(self.items[f"motion_wave{wave}"], start=95 if wave % 2 == 0 else 275)
            self.visible(f"motion_wave{wave}", state == CatState.PURR and frame.effect > 0.35)

        for line in range(3):
            start = p(-48 - line * 7, -40 + line * 10)
            end = p(-30 - line * 5, -40 + line * 10)
            self.coords(f"speed_line{line}", [*start, *end])
            self.visible(f"speed_line{line}", state == CatState.RUN and frame.effect < 0.85)

        for ray in range(3):
            start = p(40, -43 + frame.head)
            end = p(52 + frame.effect * 8, -50 + ray * 7 + frame.head)
            self.coords(f"click_ray{ray}", [*start, *end])
            self.visible(f"click_ray{ray}", state in {CatState.CLICK, CatState.SPIN_FALL} and frame.effect > 0)

        scroll_center = p(12, -70)
        self.coords(
            "scroll_mark",
            [scroll_center[0] - 17, scroll_center[1] - 17, scroll_center[0] + 17, scroll_center[1] + 17],
        )
        self.canvas.itemconfigure(self.items["scroll_mark"], start=35 if self.animations.scroll_direction > 0 else 215)
        self.visible("scroll_mark", scrolling and frame.effect > 0)
        sleep_position = p(head_x + 11, head_y - 25)
        self.coords("sleep_mark", [*sleep_position])
        sleep_position_b = p(head_x + 18, head_y - 34)
        self.coords("sleep_mark_b", [*sleep_position_b])
        sleeping = state == CatState.SLEEP
        self.visible("sleep_mark", sleeping and frame.effect > 0.35)
        self.visible("sleep_mark_b", sleeping and frame.effect > 0.7)

        happy = state in {CatState.PURR, CatState.LEFT_PAW, CatState.RIGHT_PAW, CatState.BOTH_PAWS, CatState.ROLL, CatState.STRETCH}
        happy_center = p(head_x + 3, head_y - 3)
        self.coords("happy_eye", [happy_center[0] - 5, happy_center[1] - 3, happy_center[0] + 5, happy_center[1] + 5])
        happy_center_b = p(head_x + 15, head_y - 2)
        self.coords("happy_eye_b", [happy_center_b[0] - 5, happy_center_b[1] - 3, happy_center_b[0] + 5, happy_center_b[1] + 5])
        self.visible("happy_eye", happy)
        self.visible("happy_eye_b", happy)
        self.visible("eye", not happy)
        self.visible("pupil", not happy)
        self.visible("eye_b", not happy)
        self.visible("pupil_b", not happy)
        self.visible("eye_shine", not happy)
        self.visible("eye_shine_b", not happy)

        mouth_center = p(head_x + 16, head_y + 6)
        self.coords("mouth", [*p(head_x + 13, head_y + 4), *p(head_x + 19, head_y + 4), *p(head_x + 16, head_y + 10)])
        self.visible("mouth", state == CatState.MEOW and frame.effect > 0.25)
        note_position = p(head_x + 27 + frame.effect * 4, head_y - 14)
        self.coords("music_note", [*note_position])
        self.visible("music_note", state == CatState.MEOW and frame.effect > 0.3)
        heart_position = p(head_x + 8, head_y - 31 - frame.effect * 8)
        self.coords("heart", [*heart_position])
        self.visible("heart", state in {CatState.PURR, CatState.LEFT_PAW, CatState.RIGHT_PAW, CatState.ROLL} and frame.effect > 0.45)

        orbit = self.sprites.elapsed * math.tau * 1.5
        loading_center = p(head_x + math.cos(orbit) * 26, head_y + math.sin(orbit) * 22)
        self.coords("loading_dot", [loading_center[0] - 4, loading_center[1] - 4, loading_center[0] + 4, loading_center[1] + 4])
        self.visible("loading_dot", state == CatState.LOADING)

        paw = p(27, -13)
        yarn_x = self.animations.pointer_x - facing_x * 20
        yarn_y = self.animations.pointer_y
        yarn_radius = 11
        self.coords("drag_string", [*paw, (paw[0] + yarn_x) / 2, paw[1] - 9, yarn_x, yarn_y])
        self.coords("yarn", [yarn_x - yarn_radius, yarn_y - yarn_radius, yarn_x + yarn_radius, yarn_y + yarn_radius])
        self.coords("yarn_a", [yarn_x - 8, yarn_y - 3, yarn_x, yarn_y - 9, yarn_x + 8, yarn_y - 3])
        self.coords("yarn_b", [yarn_x - 7, yarn_y + 4, yarn_x, yarn_y + 9, yarn_x + 7, yarn_y + 4])
        for name in ("drag_string", "yarn", "yarn_a", "yarn_b"):
            self.visible(name, dragging)
        # Keep the silhouette graphic, but preserve the ear, eye and nose accents
        # that make the redesigned cat read as the supplied character at a glance.
        for name in ("belly", "muzzle"):
            self.visible(name, False)
        self.visible("ear_back_inner", True)
        self.visible("ear_front_inner", True)
        self.visible("nose", True)
        self.visible("face_line", True)
        for whisker in range(3):
            self.visible(f"whisker{whisker}", True)

    @staticmethod
    def key_down(key: int) -> bool:
        return bool(user32.GetAsyncKeyState(key) & 0x8000)

    def quit_shortcut_pressed(self) -> bool:
        return self.key_down(VK_CONTROL) and self.key_down(VK_SHIFT) and self.key_down(VK_Q)

    def playground_shortcut_pressed(self) -> bool:
        return self.key_down(VK_CONTROL) and self.key_down(VK_SHIFT) and self.key_down(VK_P)

    def set_skin(self, skin: CatSkin) -> None:
        self.apply_skin(skin)

    def toggle_playground_if_requested(self) -> None:
        pressed = self.playground_shortcut_pressed()
        if pressed and not self._playground_shortcut_was_down:
            self.playground.toggle()
        self._playground_shortcut_was_down = pressed

    def tick(self) -> None:
        if self.quit_shortcut_pressed():
            self.close()
            return

        self.toggle_playground_if_requested()

        now = time.perf_counter()
        elapsed = min(now - self.last_frame, 0.05)
        self.last_frame = now
        for event in self.hook.drain():
            self.animations.feed(event)
        screen_x, screen_y = self.screen_pointer_position()
        self.move_to_pointer_monitor(screen_x, screen_y, snap_cat=True)
        pointer_x, pointer_y = self.local_pointer_position(screen_x, screen_y)
        horizontal_motion = pointer_x - self.animations.pointer_x
        vertical_motion = pointer_y - self.animations.pointer_y
        self.direction = Direction.from_motion(horizontal_motion, vertical_motion, self.direction)
        self.art_direction = self.direction.upright_facing(self.art_direction)
        self.animations.observe_pointer(pointer_x, pointer_y, now)
        self.animations.advance(now)

        direction_x, direction_y = self.direction.vector
        target_x = pointer_x - direction_x * 62
        target_y = pointer_y - direction_y * 62 + 24
        distance_to_target = math.dist((self.x, self.y), (target_x, target_y))
        state = self.animations.state(now, distance_to_target)
        # Exponential smoothing is stable even when Tk schedules one delayed frame.
        # It eliminates visible catch-up jumps from the old frame-rate-dependent lerp.
        follow_rate = 22.0 if state == CatState.RUN else 16.0
        follow = 1.0 - math.exp(-follow_rate * elapsed)
        self.x += (target_x - self.x) * follow
        self.y += (target_y - self.y) * follow
        frame = self.sprites.advance(state, elapsed)
        self.draw(state, self.animations.speed, frame)
        self.window.after(16, self.tick)

    def close(self) -> None:
        self.hook.stop()
        self.playground.destroy()
        self.window.destroy()

    def run(self) -> None:
        try:
            self.window.mainloop()
        finally:
            self.hook.stop()


@dataclass
class PreviewAnimationContext:
    """Only the render-time values needed by the shared cat artwork."""

    pointer_x: float = 0.0
    pointer_y: float = 0.0
    scroll_direction: int = 1


class PreviewCat:
    """A local renderer for Playground; it never installs hooks or reads cursor input."""

    # The preview deliberately shares artwork with the desktop cat, so every selected
    # action and skin is an accurate rendering of what will appear by the cursor.
    make_cat = CursorCat.make_cat
    apply_skin = CursorCat.apply_skin
    _set_markings_visibility = CursorCat._set_markings_visibility
    coords = CursorCat.coords
    visible = CursorCat.visible
    draw = CursorCat.draw

    def __init__(self, canvas: tk.Canvas, skin: CatSkin) -> None:
        self.canvas = canvas
        self.skin = skin
        self.items: dict[str, int] = {}
        self.animations = PreviewAnimationContext()
        self.sprites = SpriteAnimator()
        self.render_scale = 1.5
        self.x = 385.0
        self.y = 232.0
        self.direction = Direction.EAST
        self.art_direction = Direction.EAST
        self.make_cat()

class PlaygroundWindow:
    """A compact studio for the 16 authored states, sprite timing, and bone preview."""

    SURFACE = "#f5f5f3"
    CANVAS_SURFACE = "#e9e9e7"
    INK = "#1f2023"
    MUTED = "#72757a"
    ACCENT = "#f4c145"
    CONTROL = "#ffffff"
    SELECTED = "#1f2023"

    def __init__(self, root: tk.Tk, on_skin_changed: Callable[[CatSkin], None]) -> None:
        self.root = root
        self.on_skin_changed = on_skin_changed
        self.window = tk.Toplevel(root)
        self.window.withdraw()
        self.window.title("Cat cursor")
        self.window.configure(bg=self.SURFACE)
        self.window.resizable(False, False)
        self.window.geometry("850x740+80+80")
        self.window.minsize(850, 740)
        self.window.wm_attributes("-topmost", True)
        self.window.protocol("WM_DELETE_WINDOW", self.hide)

        self.skin = CatSkin.BLACK
        self.state = CatState.IDLE
        self.direction = Direction.EAST
        self.panel = "Playground"
        self.last_frame = time.perf_counter()
        self.playing = True
        self.playback_rate = 1.0
        self.show_bones = tk.BooleanVar(value=False)
        self.skin_buttons: dict[CatSkin, tk.Button] = {}
        self.state_buttons: dict[CatState, tk.Button] = {}
        self.direction_buttons: dict[Direction, tk.Button] = {}
        self.panel_buttons: dict[str, tk.Button] = {}
        self.status = tk.StringVar()
        self.frame_label = tk.StringVar()

        self._build_layout()
        self.preview = PreviewCat(self.preview_canvas, self.skin)
        self._refresh_controls()
        self.tick()

    def _build_layout(self) -> None:
        header = tk.Frame(self.window, bg=self.SURFACE)
        header.pack(fill="x", padx=30, pady=(20, 12))
        tk.Label(header, text="◕  Cat cursor", bg=self.SURFACE, fg=self.INK, font=("Bahnschrift", 16, "bold")).pack(side="left")
        tabs = tk.Frame(header, bg="#e8e8e5")
        tabs.pack(side="right")
        for panel in ("Playground", "Sprite sheet", "Mechanism"):
            button = self._button(tabs, panel, lambda choice=panel: self.switch_panel(choice), compact=True)
            button.pack(side="left", padx=1, pady=1)
            self.panel_buttons[panel] = button

        self.preview_canvas = tk.Canvas(self.window, width=790, height=292, bg=self.CANVAS_SURFACE, highlightthickness=0, bd=0)
        self.preview_canvas.pack(fill="x", padx=30)
        self.preview_canvas.create_line(35, 246, 755, 246, fill="#d4d5d2", width=1, tags="base")

        controls = tk.Frame(self.window, bg=self.SURFACE)
        controls.pack(fill="both", expand=True, padx=30, pady=(13, 20))
        tk.Label(controls, textvariable=self.status, bg=self.SURFACE, fg=self.MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 8))
        tk.Frame(controls, height=1, bg="#d7d8d5").pack(fill="x", pady=(0, 10))
        self._build_skin_controls(controls)
        self._build_state_controls(controls)
        self._build_bottom_controls(controls)

    def _button(self, parent: tk.Widget, label: str, command: Callable[[], None], width: int | None = None, compact: bool = False) -> tk.Button:
        return tk.Button(
            parent,
            text=label,
            command=command,
            width=width,
            bg=self.CONTROL,
            fg=self.INK,
            activebackground=self.ACCENT,
            activeforeground=self.INK,
            relief=tk.FLAT,
            bd=0,
            padx=8 if compact else 10,
            pady=5 if compact else 7,
            cursor="hand2",
            font=("Segoe UI", 8 if compact else 9, "bold"),
        )

    def _build_skin_controls(self, parent: tk.Widget) -> None:
        row = tk.Frame(parent, bg=self.SURFACE)
        row.pack(fill="x")
        tk.Label(row, text="Skin", bg=self.SURFACE, fg=self.INK, font=("Segoe UI", 9, "bold")).pack(side="left")
        for skin, label in ((CatSkin.BLACK, "Black cat"), (CatSkin.ORANGE, "Orange cat")):
            button = self._button(row, label, lambda selected=skin: self.select_skin(selected), compact=True)
            button.pack(side="left", padx=(12 if skin == CatSkin.BLACK else 5, 0))
            self.skin_buttons[skin] = button

    def _build_state_controls(self, parent: tk.Widget) -> None:
        labels = ("Movement & base", "Paw interactions", "Special actions")
        for title, states in zip(labels, PLAYGROUND_STATE_ROWS):
            row = tk.Frame(parent, bg=self.SURFACE)
            row.pack(fill="x", pady=(10, 0))
            tk.Label(row, text=title, width=17, anchor="w", bg=self.SURFACE, fg=self.MUTED, font=("Segoe UI", 8, "bold")).pack(side="left")
            for state in states:
                label = state.value.replace("_", " ").title()
                button = self._button(row, label, lambda selected=state: self.select_state(selected), compact=True)
                button.pack(side="left", padx=3)
                self.state_buttons[state] = button

    def _build_bottom_controls(self, parent: tk.Widget) -> None:
        row = tk.Frame(parent, bg=self.SURFACE)
        row.pack(fill="x", pady=(14, 0))
        compass = tk.Frame(row, bg=self.SURFACE)
        compass.pack(side="left")
        positions = (
            (Direction.NORTH_WEST, "↖", 0, 0), (Direction.NORTH, "↑", 0, 1), (Direction.NORTH_EAST, "↗", 0, 2),
            (Direction.WEST, "←", 1, 0), (Direction.EAST, "→", 1, 2),
            (Direction.SOUTH_WEST, "↙", 2, 0), (Direction.SOUTH, "↓", 2, 1), (Direction.SOUTH_EAST, "↘", 2, 2),
        )
        for direction, label, row_index, column_index in positions:
            button = self._button(compass, label, lambda selected=direction: self.select_direction(selected), width=2, compact=True)
            button.grid(row=row_index, column=column_index, padx=2, pady=2)
            self.direction_buttons[direction] = button
        tk.Label(compass, text="•", bg=self.SURFACE, fg="#b6b7b5", font=("Segoe UI", 11, "bold")).grid(row=1, column=1)

        timeline = tk.Frame(row, bg=self.SURFACE)
        timeline.pack(side="left", padx=22)
        controls = tk.Frame(timeline, bg=self.SURFACE)
        controls.pack(anchor="w")
        self._button(controls, "‹", lambda: self.step_frame(-1), width=2, compact=True).pack(side="left", padx=2)
        self.play_button = self._button(controls, "Pause", self.toggle_playback, compact=True)
        self.play_button.pack(side="left", padx=2)
        self._button(controls, "›", lambda: self.step_frame(1), width=2, compact=True).pack(side="left", padx=2)
        tk.Label(controls, textvariable=self.frame_label, bg=self.SURFACE, fg=self.MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(8, 0))
        self.timeline = tk.Scale(timeline, from_=0, to=100, orient="horizontal", length=255, showvalue=False, troughcolor="#d7d8d5", highlightthickness=0, bg=self.SURFACE, activebackground=self.ACCENT, command=self.scrub)
        self.timeline.pack(anchor="w", pady=(3, 0))
        rates = tk.Frame(timeline, bg=self.SURFACE)
        rates.pack(anchor="w", pady=(2, 0))
        for rate in (0.25, 0.5, 1.0):
            self._button(rates, f"{rate:g}x", lambda selected=rate: self.set_playback_rate(selected), compact=True).pack(side="left", padx=2)

        self.bones_button = self._button(row, "Show bones", self.toggle_bones, compact=True)
        self.bones_button.pack(side="right", pady=20)

    def _refresh_controls(self) -> None:
        direction_label = self.direction.name.replace("_", " ").title()
        self.status.set(f"{cat_palette(self.skin).label}  /  {self.state.value.replace('_', ' ').title()}  /  {direction_label}")
        for skin, button in self.skin_buttons.items():
            selected = skin == self.skin
            button.configure(bg=self.SELECTED if selected else self.CONTROL, fg="#ffffff" if selected else self.INK)
        for state, button in self.state_buttons.items():
            selected = state == self.state
            button.configure(bg=self.ACCENT if selected else self.CONTROL, fg=self.INK)
        for direction, button in self.direction_buttons.items():
            selected = direction == self.direction
            button.configure(bg=self.ACCENT if selected else self.CONTROL, fg=self.INK)
        for panel, button in self.panel_buttons.items():
            selected = panel == self.panel
            button.configure(bg=self.CONTROL if selected else "#e8e8e5", fg=self.INK)
        self.bones_button.configure(bg=self.ACCENT if self.show_bones.get() else self.CONTROL)
        self.play_button.configure(text="Pause" if self.playing else "Play")

    def select_skin(self, skin: CatSkin) -> None:
        self.skin = skin
        self.preview.apply_skin(skin)
        self.on_skin_changed(skin)
        self._refresh_controls()

    def select_state(self, state: CatState) -> None:
        self.state = state
        self.preview.sprites = SpriteAnimator()
        self.timeline.set(0)
        self._refresh_controls()

    def select_direction(self, direction: Direction) -> None:
        self.direction = direction
        self._refresh_controls()

    def switch_panel(self, panel: str) -> None:
        self.panel = panel
        if panel == "Mechanism":
            self.show_bones.set(True)
        self._refresh_controls()

    def toggle_bones(self) -> None:
        self.show_bones.set(not self.show_bones.get())
        self._refresh_controls()

    def set_playback_rate(self, rate: float) -> None:
        self.playback_rate = rate

    def toggle_playback(self) -> None:
        self.playing = not self.playing
        self._refresh_controls()

    def step_frame(self, amount: int) -> None:
        self.playing = False
        frame_count = len(SPRITE_SHEET[self.state])
        self.preview.sprites.elapsed = ((self.preview.sprites.frame_index + amount) % frame_count) / SPRITE_FPS[self.state]
        self._refresh_controls()

    def scrub(self, value: str) -> None:
        if not self.playing:
            self.preview.sprites.elapsed = float(value) / 100 * len(SPRITE_SHEET[self.state]) / SPRITE_FPS[self.state]

    def _draw_overlay(self) -> None:
        canvas = self.preview_canvas
        canvas.delete("studio_overlay")
        if self.panel == "Sprite sheet":
            canvas.create_text(28, 24, text="SPRITE SHEET · 128 × 128", anchor="w", fill=self.MUTED, font=("Segoe UI", 8, "bold"), tags="studio_overlay")
            frames = SPRITE_SHEET[self.state]
            for index in range(len(frames)):
                x = 50 + (index % 8) * 90
                y = 55 + (index // 8) * 92
                canvas.create_rectangle(x, y, x + 72, y + 72, outline="#d1d2d0", width=1, tags="studio_overlay")
                canvas.create_text(x + 36, y + 32, text=f"{index + 1:02}", fill=self.INK, font=("Bahnschrift", 12, "bold"), tags="studio_overlay")
                canvas.create_text(x + 36, y + 55, text=self.state.value, fill=self.MUTED, font=("Segoe UI", 7), tags="studio_overlay")
        elif self.panel == "Mechanism":
            canvas.create_text(28, 24, text="MECHANISM · JOINT PREVIEW", anchor="w", fill=self.MUTED, font=("Segoe UI", 8, "bold"), tags="studio_overlay")
        else:
            canvas.create_text(28, 24, text="LIVE PREVIEW", anchor="w", fill=self.MUTED, font=("Segoe UI", 8, "bold"), tags="studio_overlay")

        if not self.show_bones.get():
            return
        facing, _ = self.preview.art_direction.vector
        px, py = self.preview.x, self.preview.y
        def point(x: float, y: float) -> tuple[float, float]:
            return px + facing * x, py + y
        joints = [point(-7, -29), point(8, -38), point(22, -46), point(12, -67), point(34, -68), point(-20, -22), point(-20, -5), point(-7, -22), point(-7, -5), point(9, -22), point(9, -5), point(22, -22), point(22, -5)]
        links = ((0, 1), (1, 2), (2, 3), (2, 4), (0, 5), (5, 6), (0, 7), (7, 8), (1, 9), (9, 10), (1, 11), (11, 12))
        colors = ("#e886a7", "#e5c75b", "#72c7df", "#9b7ad1")
        for index, (start, end) in enumerate(links):
            canvas.create_line(*joints[start], *joints[end], fill=colors[index % len(colors)], width=2, tags="studio_overlay")
        for index, joint in enumerate(joints):
            color = colors[index % len(colors)]
            canvas.create_oval(joint[0] - 3, joint[1] - 3, joint[0] + 3, joint[1] + 3, fill=color, outline="#ffffff", width=1, tags="studio_overlay")

    def show(self) -> None:
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()

    def hide(self) -> None:
        self.window.withdraw()

    def toggle(self) -> None:
        if self.window.state() == "withdrawn":
            self.show()
        else:
            self.hide()

    def destroy(self) -> None:
        if self.window.winfo_exists():
            self.window.destroy()

    def tick(self) -> None:
        try:
            now = time.perf_counter()
            elapsed = min(now - self.last_frame, 0.05)
            self.last_frame = now
            self.preview.direction = self.direction
            self.preview.art_direction = self.direction.upright_facing(self.preview.art_direction)
            heading_x, heading_y = self.direction.vector
            self.preview.animations.pointer_x = self.preview.x + heading_x * 108
            self.preview.animations.pointer_y = self.preview.y + heading_y * 30
            speed = RUN_SPEED if self.state == CatState.RUN else WALK_SPEED * 2.0 if self.state == CatState.WALK else 0.0
            frame = self.preview.sprites.advance(self.state, elapsed * self.playback_rate if self.playing else 0.0)
            self.preview.draw(self.state, speed, frame)
            total = len(SPRITE_SHEET[self.state])
            self.frame_label.set(f"Frame {self.preview.sprites.frame_index + 1} of {total}")
            if self.playing:
                self.timeline.set(int(self.preview.sprites.frame_index / total * 100))
            self._draw_overlay()
            self.window.after(16, self.tick)
        except tk.TclError:
            return


if __name__ == "__main__":
    CursorCat().run()
