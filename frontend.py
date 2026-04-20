from prompt_toolkit import prompt, Application
from prompt_toolkit.layout.containers import Window, HSplit
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.layout import Layout
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.shortcuts import input_dialog
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout import ScrollablePane
import json

def getJson():
    d = ""
    try:
        with open("data.json") as f:
            d = json.load(f)
    except: # If file wrong format or dont exist, create new
        d = {"messages" : []}
    return d

text1 = FormattedTextControl(text="")
dialogControl = FormattedTextControl(text="")
kb = KeyBindings()

buffer1 = Buffer(multiline=False)

pane = ScrollablePane(content=Window(content=text1))
root_container = HSplit([ 
        Window(height=2, content=dialogControl),
        Window(height=1,char="-"),
        pane,
        Window(height=1,char="-"),
        Window(height=2, content=BufferControl(buffer=buffer1)),
])
layout = Layout(root_container)

app = Application(mouse_support=True, key_bindings=kb, layout=layout, full_screen=True)

def updateMsgs():
    data = getJson()
    text1.text = ""
    for msg in data["messages"]:
        text1.text += msg["user"] + " | " + msg["msg"] + "\n"
    app.invalidate()

def dialog(msg):
    dialogControl.text = msg
    app.invalidate()

def getUsername():
    return input_dialog(
        title="Tattle!",
        text="Enter username, DONT TAKE ANOTHER PERSONS NAME AJABAJA!").run()

async def start(send_msg):

    @kb.add("c-q")
    def exit_(event):
        event.app.exit()

    @kb.add("down")
    def scroll_down(event):
        if(pane.vertical_scroll <= len(text1.text)):
            pane.vertical_scroll += 1

    @kb.add("up")
    def scroll_up(event):
        if(pane.vertical_scroll > 0):
            pane.vertical_scroll -= 1

    def mainInputHandler(buffer):
        send_msg(buffer.text)
        updateMsgs()

    buffer1.accept_handler = mainInputHandler
    updateMsgs()


    result = await app.run_async()
    print(result)




    
