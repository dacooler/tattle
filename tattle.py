
#   Hello World server in Python
#   Binds REP socket to tcp://*:5555
#   Expects b"Hello" from client, replies with b"World"

import socket
import signal
import time
import zmq
import zmq.asyncio
import asyncio
from asyncio import WindowsSelectorEventLoopPolicy
from zeroconf import Zeroconf, ServiceInfo, ServiceBrowser

signal.signal(signal.SIGINT, signal.SIG_DFL)    
asyncio.set_event_loop_policy(WindowsSelectorEventLoopPolicy())

context = zmq.asyncio.Context()

subscriptions = []
rcv_sockets = []

SERVICE_TYPE = "tattle.local."
CHAT_PORT = 5555
USERNAME = "Milk"   # change per peer

connected_endpoints = set()

def get_local_ip():
    # Simple way to get your LAN IP
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()
        
MY_IP = get_local_ip()
MY_SERVICE_NAME = f"{USERNAME}.{SERVICE_TYPE}"

# Socket for Publisher
snd_socket = context.socket(zmq.PUB)
snd_socket.bind("tcp://*:5555")


async def connect_to_peer(ip, port):
    endpoint = f"tcp://{ip}:{port}"

    # Skip self and duplicates
    if ip == MY_IP or endpoint in connected_endpoints:
        return

    sock = context.socket(zmq.SUB)
    sock.setsockopt_string(zmq.SUBSCRIBE, "")
    sock.connect(endpoint)

    connected_endpoints.add(endpoint)
    rcv_sockets.append(sock)

    print(f"Connected to peer at {endpoint}")

    asyncio.create_task(receive_message(sock))

async def receive_message(socket):
    while True:
        message = await socket.recv_string()
        print ("\nUser said: " + message)
        
async def send_messages():
    while True:
        message = await asyncio.to_thread(input, "> ")
        await snd_socket.send_string(message)

async def main():
    # recv_tasks = [receive_message(socket) for socket in rcv_sockets]

    # await asyncio.gather(
    #     send_messages(),
    #     *recv_tasks
    # )
    
    loop = asyncio.get_running_loop()

    zc = Zeroconf()

    info = ServiceInfo(
        SERVICE_TYPE,
        MY_SERVICE_NAME,
        addresses=[socket.inet_aton(MY_IP)],
        port=CHAT_PORT,
        properties={"user": USERNAME},
        server=f"{USERNAME}.local.",
    )

    zc.register_service(info)

    listener = PeerListener(zc, loop)
    browser = ServiceBrowser(zc, SERVICE_TYPE, listener)

    try:
        await send_messages()
    finally:
        for sock in rcv_sockets:
            sock.close()
        snd_socket.close()
        zc.unregister_service(info)
        zc.close()
        context.term()

asyncio.run(main())

# while True:
#     #  Wait for next request from client
#     message = socket.recv_multipart()
#     print(f"Received request: {message}")
#     time.sleep(1)

class PeerListener:
    def __init__(self, zc, loop):
        self.zc = zc
        self.loop = loop

    def add_service(self, zeroconf, service_type, name):
        if name == MY_SERVICE_NAME:
            return

        info = zeroconf.get_service_info(service_type, name)
        if not info:
            return

        addresses = info.parsed_addresses()
        if not addresses:
            return

        ip = addresses[0]
        port = info.port

        self.loop.call_soon_threadsafe(
            lambda: asyncio.create_task(connect_to_peer(ip, port))
        )

    def remove_service(self, zeroconf, service_type, name):
        print(f"Service removed: {name}")

    def update_service(self, zeroconf, service_type, name):
        pass