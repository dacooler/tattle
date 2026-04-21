import signal
import socket
import asyncio
import zmq
import zmq.asyncio
import json
from frontend import updateMsgs
from frontend import dialog
from frontend import getUsername

from datetime import datetime, timezone

from zeroconf import ServiceInfo
from zeroconf.asyncio import AsyncZeroconf, AsyncServiceBrowser

signal.signal(signal.SIGINT, signal.SIG_DFL)

SERVICE_TYPE = "_p2pchat._tcp.local."
PORT = 5555
USERNAME = getUsername()  # make sure unique for everyone, this is just temporary

context = zmq.asyncio.Context()
send_socket = context.socket(zmq.PUB)
send_socket.bind(f"tcp://*:{PORT}")

receiving_sockets = []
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
    updateMsgs()

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    finally:
        s.close()


IP = get_local_ip()
SERVICE_NAME = f"{USERNAME}.{SERVICE_TYPE}"


async def receive_message(socket):
    while True:
        data = await socket.recv_json()
        user = data["user"]
        msg = data["msg"]
        add_msg_to_file(data)

async def connect_to_peer(ip, port):
    endpoint = f"tcp://{ip}:{port}"

    # avoid connecting to self or reconnecting to the same endpoint
    if ip == IP or endpoint in connected_endpoints:
        return

    socket = context.socket(zmq.SUB)
    socket.setsockopt_string(zmq.SUBSCRIBE, "")
    socket.connect(endpoint)

    connected_endpoints.add(endpoint)
    receiving_sockets.append(socket)

    dialog(f"Connected to {endpoint}")
    asyncio.create_task(receive_message(sock))


def send_message(msg):
    message = {
        "user" : USERNAME,
        "time" : datetime.now(timezone.utc).isoformat(),
        "group" : "",
        "msg" : msg
    }
    add_msg_to_file(message)
    send_socket.send_json(message)


class PeerListener:
    def __init__(self, azonf):
        self.azonf = azonf

    def add_service(self, zc, service_type, name):
        # schedule async lookup of the service info
        asyncio.create_task(self._add_service_async(service_type, name))

    async def _add_service_async(self, service_type, name):
        if name == SERVICE_NAME:
            return

        info = await self.azonf.async_get_service_info(service_type, name)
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
        dialog(f"Service removed: {name}")

async def start():
    azonf = AsyncZeroconf()

    info = ServiceInfo(
        SERVICE_TYPE,
        SERVICE_NAME,
        addresses=[socket.inet_aton(IP)],
        port=PORT,
        properties={"user": USERNAME},
        server=f"{USERNAME}.local.",
    )

    await azonf.async_register_service(info)

    listener = PeerListener(azonf)
    browser = AsyncServiceBrowser(azonf.zeroconf, SERVICE_TYPE, listener)

    async def shutdown():
        await browser.async_cancel()
        await azonf.async_unregister_service(info)
        await azonf.async_close()
        for socket in receiving_sockets:
            socket.close()
        send_socket.close()
        context.term()

    return shutdown
