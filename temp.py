import signal
import socket
import asyncio
import zmq
import zmq.asyncio
import json

from datetime import datetime, timezone

from zeroconf import ServiceInfo
from zeroconf.asyncio import AsyncZeroconf, AsyncServiceBrowser

signal.signal(signal.SIGINT, signal.SIG_DFL)

SERVICE_TYPE = "_p2pchat._tcp.local."
CHAT_PORT = 5555
USERNAME = input("Enter unique username: ")  # make sure unique for everyone, this is just temporary

context = zmq.asyncio.Context()
snd_socket = context.socket(zmq.PUB)
snd_socket.bind(f"tcp://*:{CHAT_PORT}")

rcv_sockets = []
connected_endpoints = set()

def add_msg_to_file(msg):
    # Read and change saved messages
    try:
        with open('data.json', 'r') as f:
            data = json.load(f)
    except: # If file wrong format or dont exist, create new
        data = {"messages" : []}
    
    data["messages"].append(msg)
    data["messages"].sort(key=lambda msg: datetime.fromisoformat(msg["time"]))

    # Write back to file 
    with open('data.json', 'w') as f:
        json.dump(data, f, indent=4)




def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()


MY_IP = get_local_ip()
MY_SERVICE_NAME = f"{USERNAME}.{SERVICE_TYPE}"


async def receive_message(sock):
    while True:
        data = await sock.recv_json()
        user = data["user"]
        msg = data["msg"]
        print(f"\n[RECV] {user} : {msg}")
        add_msg_to_file(data)


async def connect_to_peer(ip, port):
    endpoint = f"tcp://{ip}:{port}"

    # avoid connecting to self or reconnecting to the same endpoint
    if ip == MY_IP or endpoint in connected_endpoints:
        return

    sock = context.socket(zmq.SUB)
    sock.setsockopt_string(zmq.SUBSCRIBE, "")
    sock.connect(endpoint)

    connected_endpoints.add(endpoint)
    rcv_sockets.append(sock)

    print(f"Connected to {endpoint}")
    asyncio.create_task(receive_message(sock))


async def send_messages():
    while True:
        message = {
            "user" : USERNAME,
            "time" : datetime.now(timezone.utc).isoformat(),
            "group" : "",
            "msg" : await asyncio.to_thread(input, "> ")
        }
        add_msg_to_file(message)
        await snd_socket.send_json(message)


class PeerListener:
    def __init__(self, aiozc):
        self.aiozc = aiozc

    def add_service(self, zc, service_type, name):
        # schedule async lookup of the service info
        asyncio.create_task(self._add_service_async(service_type, name))

    async def _add_service_async(self, service_type, name):
        if name == MY_SERVICE_NAME:
            return

        info = await self.aiozc.async_get_service_info(service_type, name)
        if not info:
            return

        addresses = info.parsed_addresses()
        if not addresses:
            return

        ip = addresses[0]
        port = info.port

        await connect_to_peer(ip, port)

    def update_service(self, zc, service_type, name):
        pass

    def remove_service(self, zc, service_type, name):
        print(f"Service removed: {name}")


async def main():
    aiozc = AsyncZeroconf()

    info = ServiceInfo(
        SERVICE_TYPE,
        MY_SERVICE_NAME,
        addresses=[socket.inet_aton(MY_IP)],
        port=CHAT_PORT,
        properties={"user": USERNAME},
        server=f"{USERNAME}.local.",
    )

    await aiozc.async_register_service(info)

    listener = PeerListener(aiozc)
    browser = AsyncServiceBrowser(aiozc.zeroconf, SERVICE_TYPE, listener)

    try:
        await send_messages()
    finally:
        await browser.async_cancel()
        await aiozc.async_unregister_service(info)
        await aiozc.async_close()

        for sock in rcv_sockets:
            sock.close()
        snd_socket.close()
        context.term()


asyncio.run(main())