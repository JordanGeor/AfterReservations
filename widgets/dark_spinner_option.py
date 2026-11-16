
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.spinner import SpinnerOption


class DarkSpinnerOption(SpinnerOption):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.font_size = dp(16)
        self.bold = True
        self.color = (1, 1, 1, 1)
        self.height = dp(54)
        self.size_hint_y = None

        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)

        self._hovered = False

        with self.canvas.before:
            self._background_color = Color(
                0.16, 0.16, 0.18, 1
            )
            self._background_shape = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(12)]
            )

        self.bind(
            pos=self._update_background,
            size=self._update_background,
            state=self._update_state,
            disabled=self._update_state
        )

    def on_parent(self, instance, parent):
        Window.unbind(mouse_pos=self._on_mouse_pos)

        if parent is not None:
            Window.bind(mouse_pos=self._on_mouse_pos)
        else:
            self._hovered = False
            self._update_state()

    def _on_mouse_pos(self, window, pos):
        if not self.get_root_window() or self.disabled:
            hovered = False
        else:
            x, y = self.to_widget(*pos)
            hovered = self.collide_point(x, y)

        if hovered != self._hovered:
            self._hovered = hovered
            self._update_state()

    def _update_background(self, *args):
        self._background_shape.pos = self.pos
        self._background_shape.size = self.size

    def _update_state(self, *args):
        if self.disabled:
            self._background_color.rgba = (
                0.16, 0.16, 0.18, 1
            )
        elif self.state == "down":
            self._background_color.rgba = (
                0.28, 0.28, 0.32, 1
            )
        elif self._hovered:
            self._background_color.rgba = (
                0.22, 0.22, 0.25, 1
            )
        else:
            self._background_color.rgba = (
                0.16, 0.16, 0.18, 1
            )
