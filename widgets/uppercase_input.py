from kivy.uix.textinput import TextInput


class UppercaseTextInput(TextInput):

    def insert_text(self, substring, from_undo=False):
        return super().insert_text(
            substring.upper(),
            from_undo=from_undo
        )