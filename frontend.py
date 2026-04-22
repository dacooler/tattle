from prompt_toolkit import prompt, Application, HTML
from prompt_toolkit.layout.containers import Window, HSplit
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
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

text1 = FormattedTextControl(text="")
dialogControl = FormattedTextControl(text="")
kb = KeyBindings()
name = ""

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
rows = 0
colors = ["ansired", "ansiblue", "yellow", "green", "brown", "cyan", "pink", "limegreen", "purple"]

def updateMsgs():
    data = getJson()
    text1.text = ""
    text = ""
    global rows
    global name
    rows = 0
    for msg in data["messages"]:
        color = colors[ord(msg["user"][-1])%len(colors)]
        text += "<" + color + ">" + msg["user"] + ": </" + color + ">" + msg["msg"] + "\n"
        rows += 1
    text1.text = HTML(text)
    app.invalidate()

def scroll_down_one_step():
    if(pane.vertical_scroll <= rows - 3):
        pane.vertical_scroll += 1

def scroll_up_one_step():
    if(pane.vertical_scroll > 0):
        pane.vertical_scroll -= 1

def dialog(msg):
    dialogControl.text = msg
    app.invalidate()

def getUsername():
    global name
    name = input_dialog(
        title="Tattle!",
        text="Enter username, DONT TAKE ANOTHER PERSONS NAME AJABAJA!").run()
    return name

def get_other_ip():
    with create_app_session():
        ip = input_dialog(
            title="Manual connection",
            text="Enter your friends IP"
        ).run(in_thread=True)
    return ip

async def start(send_msg):

    @kb.add("c-q")
    def exit_(event):
        event.app.exit()

    @kb.add("!")
    def get_other_ip_(event):
        get_other_ip()

    @kb.add("down")
    def scroll_down(event):
        scroll_down_one_step()

    @kb.add("up")
    def scroll_up(event):
        scroll_up_one_step()

    def mainInputHandler(buffer):
        send_msg(buffer.text)
        updateMsgs()

    buffer1.accept_handler = mainInputHandler
    updateMsgs()
    for i in range(rows):
        scroll_down_one_step()


    result = await app.run_async()




    
