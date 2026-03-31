# ultimate_notes_device.py
import json, os
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.graphics import Color, RoundedRectangle
from kivy.animation import Animation

DATA_FILE = "data.json"
MAX_NOTES = 200

# ---------- DEVICE ID ----------
def get_device_id():
    if os.path.exists("device.id"):
        with open("device.id", "r") as f:
            return f.read()

    new_id = str(os.urandom(8))
    with open("device.id", "w") as f:
        f.write(new_id)

    return new_id

# ---------- DATA ----------
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w") as f:
        json.dump([], f)

def load_notes():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_notes(notes):
    with open(DATA_FILE, "w") as f:
        json.dump(notes, f, indent=4)

# ---------- NOTE CARD ----------
class NoteCard(BoxLayout):
    def __init__(self, app, note, index, **kwargs):
        super().__init__(orientation="vertical", size_hint_y=None, height=130,
                         padding=12, spacing=6, opacity=0, **kwargs)
        self.app = app
        self.index = index

        with self.canvas.before:
            Color(0.15,0.15,0.18,1)
            self.rect = RoundedRectangle(radius=[20])

        self.bind(pos=self.update_rect, size=self.update_rect)

        self.label = Label(
            text=note["text"],
            color=(1,1,1,1),
            halign="left",
            valign="top"
        )
        self.label.bind(size=self.label.setter("text_size"))
        self.add_widget(self.label)

        btn_layout = BoxLayout(size_hint_y=None, height=35, spacing=5)

        edit_btn = Button(text="✏")
        edit_btn.bind(on_press=lambda x: app.edit_note(index))

        delete_btn = Button(text="🗑")
        delete_btn.bind(on_press=lambda x: app.confirm_delete(index))

        pin_btn = Button(text="📌" if not note["pinned"] else "📍")
        pin_btn.bind(on_press=lambda x: app.toggle_pin(index))

        btn_layout.add_widget(edit_btn)
        btn_layout.add_widget(delete_btn)
        btn_layout.add_widget(pin_btn)

        self.add_widget(btn_layout)

        Animation(opacity=1, duration=0.25).start(self)

    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size

# ---------- MAIN APP ----------
class NotesApp(App):
    def build(self):
        self.device_id = get_device_id()
        self.notes = load_notes()

        root = BoxLayout(orientation="horizontal")

        # Sidebar
        self.sidebar = BoxLayout(orientation="vertical", size_hint_x=0.25, padding=10, spacing=10)
        with self.sidebar.canvas.before:
            Color(0.08,0.08,0.1,1)
            self.side_rect = RoundedRectangle()

        self.sidebar.bind(pos=self.update_rect, size=self.update_rect)

        self.note_list = GridLayout(cols=1, size_hint_y=None, spacing=5)
        self.note_list.bind(minimum_height=self.note_list.setter('height'))

        scroll_side = ScrollView()
        scroll_side.add_widget(self.note_list)

        self.sidebar.add_widget(Label(text="Notes", color=(1,1,1,1), size_hint_y=None, height=30))
        self.sidebar.add_widget(scroll_side)

        # Main area
        main = BoxLayout(orientation="vertical", padding=10, spacing=10)

        self.search = TextInput(hint_text="Search...", size_hint_y=None, height=40)
        self.search.bind(text=self.refresh_notes)

        self.input = TextInput(hint_text="Write note...", size_hint_y=0.3)

        add_btn = Button(text="Add Note", size_hint_y=None, height=40)
        add_btn.bind(on_press=self.add_note)

        self.grid = GridLayout(cols=2, spacing=10, size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter('height'))

        scroll = ScrollView()
        scroll.add_widget(self.grid)

        main.add_widget(self.search)
        main.add_widget(self.input)
        main.add_widget(add_btn)
        main.add_widget(scroll)

        root.add_widget(self.sidebar)
        root.add_widget(main)

        self.refresh_notes()
        return root

    def update_rect(self, instance, value):
        self.side_rect.pos = instance.pos
        self.side_rect.size = instance.size

    # ---------- FUNCTIONS ----------
    def refresh_notes(self, *args):
        self.grid.clear_widgets()
        self.note_list.clear_widgets()

        query = self.search.text.lower()

        # FILTER BY DEVICE
        filtered = [n for n in self.notes if n.get("device_id") == self.device_id]
        sorted_notes = sorted(filtered, key=lambda x: not x["pinned"])

        for i, note in enumerate(sorted_notes):
            if query in note["text"].lower():
                self.grid.add_widget(NoteCard(self, note, i))

                btn = Button(text=note["text"][:20], size_hint_y=None, height=40)
                btn.bind(on_press=lambda x, idx=i: self.load_note(idx))

                # RIGHT CLICK DELETE
                def on_right_click(widget, touch, idx=i):
                    if touch.button == "right" and widget.collide_point(*touch.pos):
                        self.confirm_delete(idx)
                        return True
                    return False

                btn.bind(on_touch_down=on_right_click)

                self.note_list.add_widget(btn)

    def add_note(self, instance):
        if len(self.notes) >= MAX_NOTES:
            self.show_popup("Limit", "You have reached the limit delete some notes for space")
            return

        text = self.input.text.strip()
        if text:
            self.notes.append({
                "device_id": self.device_id,
                "text": text,
                "pinned": False
            })
            save_notes(self.notes)
            self.input.text = ""
            self.refresh_notes()

    def edit_note(self, index):
        filtered = [n for n in self.notes if n.get("device_id") == self.device_id]
        note = filtered[index]
        self.input.text = note["text"]
        self.notes.remove(note)
        save_notes(self.notes)
        self.refresh_notes()

    def delete_note(self, index):
        filtered = [n for n in self.notes if n.get("device_id") == self.device_id]
        self.notes.remove(filtered[index])
        save_notes(self.notes)
        self.refresh_notes()

    def toggle_pin(self, index):
        filtered = [n for n in self.notes if n.get("device_id") == self.device_id]
        filtered[index]["pinned"] = not filtered[index]["pinned"]
        save_notes(self.notes)
        self.refresh_notes()

    def load_note(self, index):
        filtered = [n for n in self.notes if n.get("device_id") == self.device_id]
        self.input.text = filtered[index]["text"]

    def confirm_delete(self, index):
        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        content.add_widget(Label(text="Delete this note?"))

        btns = BoxLayout(size_hint_y=None, height=40)
        yes = Button(text="Yes")
        no = Button(text="No")

        btns.add_widget(yes)
        btns.add_widget(no)
        content.add_widget(btns)

        popup = Popup(title="Confirm", content=content, size_hint=(0.5,0.3))

        yes.bind(on_press=lambda x: self.delete_note(index) or popup.dismiss())
        no.bind(on_press=popup.dismiss)

        popup.open()

    def show_popup(self, title, msg):
        box = BoxLayout(orientation="vertical")
        box.add_widget(Label(text=msg))
        btn = Button(text="OK", size_hint_y=None, height=40)
        popup = Popup(title=title, content=box, size_hint=(0.5,0.3))
        btn.bind(on_press=popup.dismiss)
        box.add_widget(btn)
        popup.open()

# ---------- RUN ----------
if __name__ == "__main__":
    NotesApp().run()