
from kivy.core.window import Window
from kivy.properties import BooleanProperty
from kivy.uix.button import Button


class HoverButton(Button):
    hovered = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        Window.bind(mouse_pos=self._on_mouse_pos)

    def _on_mouse_pos(self, window, pos):
        if not self.get_root_window() or self.disabled:
            self.hovered = False
            return

        x, y = self.to_widget(*pos)
        self.hovered = self.collide_point(x, y)

    def on_parent(self, instance, parent):
        if parent is None:
            Window.unbind(mouse_pos=self._on_mouse_pos)
            self.hovered = False
        else:
            Window.unbind(mouse_pos=self._on_mouse_pos)
            Window.bind(mouse_pos=self._on_mouse_pos)

    def on_hovered(self, instance, value):
        self.opacity = 0.88 if value else 1.0

    def on_disabled(self, instance, value):
        if value:
            self.hovered = False
            self.opacity = 1.0

    def on_press(self):
        self.opacity = 0.72

    def on_release(self):
        self.opacity = 0.88 if self.hovered else 1.0
