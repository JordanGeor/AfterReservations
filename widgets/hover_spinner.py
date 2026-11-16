
from kivy.core.window import Window
from kivy.properties import BooleanProperty
from kivy.uix.spinner import Spinner


class HoverSpinner(Spinner):
    hovered = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Window.bind(mouse_pos=self._on_mouse_pos)
        self.bind(
            hovered=self._update_effect,
            state=self._update_effect,
            disabled=self._update_effect,
            is_open=self._update_effect
        )

    def _on_mouse_pos(self, window, pos):
        if not self.get_root_window() or self.disabled:
            self.hovered = False
            return

        x, y = self.to_widget(*pos)
        self.hovered = self.collide_point(x, y)

    def on_parent(self, instance, parent):
        Window.unbind(mouse_pos=self._on_mouse_pos)

        if parent is not None:
            Window.bind(mouse_pos=self._on_mouse_pos)
        else:
            self.hovered = False
            self.opacity = 1.0

    def _update_effect(self, *args):
        if self.disabled:
            self.opacity = 1.0
        elif self.state == "down":
            self.opacity = 0.72
        elif self.hovered or self.is_open:
            self.opacity = 0.88
        else:
            self.opacity = 1.0
