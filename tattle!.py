
#   Hello World server in Python
#   Binds REP socket to tcp://*:5555
#   Expects b"Hello" from client, replies with b"World"

import signal
import time
import zmq
import zmq.asyncio
import asyncio
from asyncio import WindowsSelectorEventLoopPolicy

signal.signal(signal.SIGINT, signal.SIG_DFL)    
asyncio.set_event_loop_policy(WindowsSelectorEventLoopPolicy())

context = zmq.asyncio.Context()

subscriptions = ["10.53.61.251", "10.53.61.125"]
rcv_sockets = []

for sub in subscriptions:
    # Socket for Subscriber
    rcv_socket = context.socket(zmq.SUB)
    rcv_socket.setsockopt_string(zmq.SUBSCRIBE, "")
    rcv_socket.connect(f"tcp://{ sub }:5555")
    rcv_sockets.append(rcv_socket)

# Socket for Publisher
snd_socket = context.socket(zmq.PUB)
snd_socket.bind("tcp://*:5555")

async def receive_message(socket):
    while True:
        message = await socket.recv_string()
        print ("Length of message: " + len(message))
        print ("\nUser said: " + message)
        
async def send_messages():
    while True:
        message = await asyncio.to_thread(input, "> ")
        print ("Length of message: " + len(message))
        await snd_socket.send_string(message)

async def main():
    recv_tasks = [receive_message(socket) for socket in rcv_sockets]

    await asyncio.gather(
        send_messages(),
        *recv_tasks
    )

asyncio.run(main())

# while True:
#     #  Wait for next request from client
#     message = socket.recv_multipart()
#     print(f"Received request: {message}")
#     time.sleep(1)
