import asyncio

from prompt_toolkit import prompt, Application, HTML
from prompt_toolkit.layout.containers import Window, HSplit, FloatContainer, Float
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.widgets import TextArea, Dialog, Button, Label
from prompt_toolkit.layout.layout import Layout
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.shortcuts import input_dialog
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout import ScrollablePane
from prompt_toolkit.application import create_app_session
import json

def getJson():
    d = ""
    try:
        with open("data.json") as f:
            d = json.load(f)
    except: # If file wrong format or dont exist, create new
        d = {"messages" : []}
    return d

class Frontend:

    def __init__(self, backend):
        self.backend = backend
        self.text1 = FormattedTextControl(text="")
        self.dialogControl = FormattedTextControl(text="")
        self.dialogScroll = ScrollablePane(height=4, content=Window(content=self.dialogControl))
        self.kb = KeyBindings()
        name = ""

        self.buffer1 = Buffer(multiline=False)
        self.mainBuffer = BufferControl(buffer=self.buffer1)

        self.pane = ScrollablePane(content=Window(content=self.text1))
        layoutmain = HSplit([ 
                self.dialogScroll,
                Window(height=1,char="-"),
                self.pane,
                Window(height=1,char="-"),
                Window(height=2, content=self.mainBuffer),
        ])
        self.root_container = FloatContainer(content=layoutmain, floats=[])
        self.layout = Layout(self.root_container)

        self.app = Application(mouse_support=True, key_bindings=self.kb, layout=self.layout, full_screen=True)
        self.rows = 0

    def updateMsgs(self):
        colors = ["ansired", "ansiblue", "yellow", "green", "brown", "cyan", "pink", "limegreen", "purple"]
        data = getJson()
        self.text1.text = ""
        self.dialog("WELCOME TO TATTLE")
        text = ""
        rows = 0
        for msg in data["messages"]:
            color = colors[ord(msg["user"][-1])%len(colors)]
            text += "[" + msg["time"][11:16] + "] "  + "<" + color + ">" + msg["user"] + ": </" + color + ">" + msg["msg"] + "\n"
            for row in msg["msg"].split("\n"):
                rows += 1
        for i in range(rows - self.rows):
            self.scroll_down_one_step()
        self.rows = rows
        self.text1.text = HTML(text)
        self.app.invalidate()

    def scroll_down_one_step(self):
        if(self.pane.vertical_scroll <= self.rows - 3):
            self.pane.vertical_scroll += 1

    def scroll_up_one_step(self):
        if(self.pane.vertical_scroll > 0):
            self.pane.vertical_scroll -= 1

    def dialog(self, msg):
        self.dialogControl.text += msg + "\n"
        self.app.invalidate()

    def getUsername(self):
        self.name = input_dialog(
            title="Tattle!",
            text="Enter username, DONT TAKE ANOTHER PERSONS NAME AJABAJA!").run(in_thread=True)
        return self.name


    def get_other_ip(self):
        input_field = TextArea(height=1)

        def accept_text(buffer):
            text = buffer.text.strip()

            if self.root_container.floats:
                self.root_container.floats.pop()
            self.layout.focus(self.mainBuffer)

            asyncio.get_event_loop().call_soon(
                lambda: asyncio.create_task(self.backend.add_ip(text))
            )

            return True

        input_field.buffer.accept_handler = accept_text

        dialog = Dialog(
            title="Manual connection",
            body=input_field,
            buttons=[
                Button(text="OK", handler=lambda: accept_text(input_field.buffer)),
                Button(text="Cancel", handler=lambda: self.root_container.floats.pop())
            ],
            width=60,
        )

        self.layout.focus(dialog)
        self.root_container.floats.append(Float(content=dialog))

    async def start(self):

        @self.kb.add("c-c")
        def exit_(event):
            event.app.exit()

        @self.kb.add("!")
        def get_other_ip_(event):
            self.get_other_ip()

        @self.kb.add("down")
        def scroll_down(event):
            self.scroll_down_one_step()

        @self.kb.add("up")
        def scroll_up(event):
            self.scroll_up_one_step()

        @self.kb.add("c-up")
        def scroll_dia_up(event):
            if self.dialogScroll.vertical_scroll > 0:
                self.dialogScroll.vertical_scroll -= 1

        @self.kb.add("c-down")
        def scroll_dia_down(event):
            self.dialogScroll.vertical_scroll += 1

        def mainInputHandler(buffer):
            self.backend.send_message(buffer.text)
            self.updateMsgs()

        self.buffer1.accept_handler = mainInputHandler
        self.updateMsgs()
        for i in range(self.rows):
            self.scroll_down_one_step()


        result = await self.app.run_async()




    
