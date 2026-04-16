
#   Hello World server in Python
#   Binds REP socket to tcp://*:5555
#   Expects b"Hello" from client, replies with b"World"
#
import signal
import time
import zmq
import zmq.asyncio
import asyncio

signal.signal(signal.SIGINT, signal.SIG_DFL)

context = zmq.asyncio.Context()

rcv_socket = context.socket(zmq.SUB)
rcv_socket.setsockopt_string(zmq.SUBSCRIBE, "")
rcv_socket.connect("tcp://10.241.193.216:5555")

snd_socket = context.socket(zmq.PUB)
snd_socket.bind("tcp://*:5555")

async def receive_messages():
    while True:
        message = await rcv_socket.recv_string()
        print ("User said: " + message)
        
async def send_messages():
    while True:
        message = await asyncio.to_thread(input, "> ")
        await snd_socket.send_string(message)

async def main():
    await asyncio.gather(
        receive_messages(),
        send_messages()
    )
    
asyncio.run(main())

# while True:
#     #  Wait for next request from client
#     message = socket.recv_multipart()
#     print(f"Received request: {message}")
#     time.sleep(1)
