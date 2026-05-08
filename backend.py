import signal
import socket
import asyncio
import zmq
import zmq.asyncio
import json
import asyncio
import os
import time as toodeloo

from datetime import datetime, timezone, timedelta

from zeroconf import ServiceInfo
from zeroconf.asyncio import AsyncZeroconf, AsyncServiceBrowser
if os.environ.get('OS', '') == 'Windows_NT':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

SERVICE_TYPE = "_p2pchat._tcp.local."

class Backend:
    def __init__(self, port):
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        self.port = port
        self.context = zmq.asyncio.Context()
        self.send_socket = self.context.socket(zmq.PUB)
        self.send_socket.bind(f"tcp://*:{port}")

        self.receiving_sockets = []
        self.connected_endpoints = [] 

        self.sync_socket = self.context.socket(zmq.REP)
        self.sync_socket.bind(f"tcp://*:4444")
        
        self.offset = None
        self.time_sync_index = 0




    async def start(self):
        self.azonf = AsyncZeroconf()
        SERVICE_NAME = f"{self.username}.{SERVICE_TYPE}"
        self.ip = self.get_local_ip()
        self.startTime = datetime.now(timezone.utc)
        self.otherRankings = []

        self.info = ServiceInfo(
            SERVICE_TYPE,
            SERVICE_NAME,
            addresses=[socket.inet_aton(self.ip)],
            port=self.port,
            properties={"user": self.username},
            server=f"{self.username}.local.",
        )

        await self.azonf.async_register_service(self.info)

        self.listener = PeerListener(self.azonf, SERVICE_NAME, self)
        self.browser = AsyncServiceBrowser(self.azonf.zeroconf, SERVICE_TYPE, self.listener)

        self.dialog("Listening for history sync responses")
        asyncio.create_task(self.receive_message(self.sync_socket))
        
        self.dialog("Looking for peers")
        asyncio.create_task(self.wait_for_peers())



    async def wait_for_peers(self):
        while (len(self.connected_endpoints) == 0):
            await asyncio.sleep(0.1)
            
        self.dialog(f"Connected to {len(self.connected_endpoints)} peer(s)")    
        await asyncio.sleep(1.0)
        self.broadcast_history()
        self.get_time_sync()


    async def shutdown(self):
        await self.browser.async_cancel()
        await self.azonf.async_unregister_service(self.info)
        await self.azonf.async_close()
        for socket in self.receiving_sockets:
            socket.close()
        self.send_socket.close()
        self.context.term()

    def set_username(self, username):
        self.username = username

    def set_update_msg(self, updateMsg):
        self.updateMsgs = updateMsg

    def set_dialog(self, dialog):
        self.dialog = dialog 

    async def add_ip(self, ip):
        # split_index = ip_port.find(':')
        # if split_index == -1:
        #     return
        # ip = ip_port[:split_index]
        # port = ip_port[split_index+1:]
        # print("ip: " + ip + " port: " + port)
        await self.connect_to_peer(ip, self.port, "")
                    
    def add_msg_to_file(self, msg):
        data = self.load_history()
        
        data["messages"].append(msg)
        data["messages"].sort(key=lambda msg: datetime.fromisoformat(msg["time"]))

        # Write back to file 
        with open('data.json', 'w') as f:
            json.dump(data, f, indent=4)
        self.updateMsgs()

    def get_local_ip(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
        finally:
            s.close()




    async def receive_message(self, socket):
        while True:
            data = await socket.recv_json()
            type = data["type"]
            match type:
                case "msg":
                    self.add_msg_to_file(data)
                case "sync":
                    self.dialog(f"recieved sync data ({len(data['msg'])} messages)")
                    self.check_new_history(data["msg"], data["ip"])
                case "sync_resp":
                    self.dialog("recieved sync_response data")
                    new_msgs = self.find_new_data(data["msg"], self.load_history()["messages"])
                    self.merge_data(new_msgs)
                case "time_sync_req":
                    self.dialog("recieved time_sync request data")
                    self.reply_time_sync(data)
                case "time_sync_resp":
                    self.dialog("recieved time_sync response data")
                    socket.close() # close the sync response socket after receiving the response
                    self.handle_time_sync_response(data)
                    return

    async def connect_to_peer(self, ip, port, username):
        endpoint = {
            "ip" : ip,
            "port" : port,
            "url" : f"tcp://{ip}:{port}"
        }
        
        url = endpoint["url"]

        # avoid connecting to self or reconnecting to the same endpoint
        if ip == self.ip or endpoint in self.connected_endpoints:
            return

        socket = self.context.socket(zmq.SUB)
        socket.setsockopt_string(zmq.SUBSCRIBE, "")
        socket.connect(url)

        self.connected_endpoints.append(endpoint)
        self.receiving_sockets.append(socket)

        self.dialog(f"Connected to: {username} ({url})")
        asyncio.create_task(self.receive_message(socket))



    async def send_message(self, msg):
        if not self.receiving_sockets and self.offset is None:
            msg_time = datetime.now(timezone.utc).isoformat()
        else:
            while self.offset is None:
                await asyncio.sleep(0.1)
            msg_time = (datetime.now(timezone.utc) + timedelta(seconds=self.offset)).isoformat()
        message = {
            "user" : self.username,
            "time" : msg_time,
            "group" : "",
            "msg" : msg,
            "type" : "msg"
        }
        self.add_msg_to_file(message)
        self.send_socket.send_json(message)

    def broadcast_history(self):
        data = self.load_history()
        message = {
            "user" : self.username,
            "time" : datetime.now(timezone.utc).isoformat(),
            "group" : "",
            "msg" : data["messages"],
            "type" : "sync",
            "ip" : self.ip
        }
        self.send_socket.send_json(message)

    def check_new_history(self, msgs, ip):        
        data = self.load_history() ["messages"]
        
        new_msgs = self.find_new_data(msgs, data)
        
        others_new_msgs = self.find_new_data(data, msgs)
        
        if not others_new_msgs:
            self.dialog("No new messages found in sync data for other peer")
        else:
            self.dialog(f"Found {len(others_new_msgs)} new messages in sync data for other peer, sending them back")
            self.send_history(others_new_msgs, ip)
            
        if new_msgs:
            self.merge_data(new_msgs)
            
    def load_history(self):
        try:
            with open('data.json', 'r') as f:
                data = json.load(f)
        except:
            data = {"messages" : []}
        return data
    
    def send_history(self, msgs, ip):
        message = {
            "user" : self.username,
            "time" : datetime.now(timezone.utc).isoformat(),
            "group" : "",
            "msg" : msgs,
            "type" : "sync_resp",
        }
        sync_resp_socket = self.context.socket(zmq.REQ)
        sync_resp_socket.connect(f"tcp://{ip}:4444")
        self.dialog(f"Sending {len(msgs)} messages in sync response")
        sync_resp_socket.send_json(message)
        sync_resp_socket.close()
    
    def get_time_sync(self):
        message = {
            "user" : self.username,
            "type" : "time_sync_req",
            "since_started" : self.startTime.isoformat()}
        if self.time_sync_index > len(self.connected_endpoints):
            if len(self.otherRankings) <= 0:
                return
            highest_ranking = min(self.otherRankings)
            if self.startTime < highest_ranking:
                self.offset = 0
                self.dialog("Me have highest ranking")
                return

        client = self.connected_endpoints[self.time_sync_index % len(self.connected_endpoints)]
        ip = client["ip"]
        
        self.sync_resp_socket = self.context.socket(zmq.REQ)
        self.sync_resp_socket.connect(f"tcp://{ip}:4444")
        self.timeSyncSent = datetime.now()
        self.sync_resp_socket.send_json(message)
        asyncio.create_task(self.receive_message(self.sync_resp_socket))
        
    def reply_time_sync(self, data):
        self.otherRankings.append(datetime.fromisoformat(data["since_started"]))
        if self.offset is None:
            time = "unsynced"
        else:
            time = (datetime.now(timezone.utc) + timedelta(seconds=self.offset)).isoformat()
        message = {
            "user" : self.username,
            "time" : time,
            "type" : "time_sync_resp",
        }
        self.sync_socket.send_json(message)
        self.dialog("sent tiem sync data")

        
    def handle_time_sync_response(self, data):
        if data["time"] == "unsynced":
            self.dialog(f"Peer {data['user']} is unsynced, cannot calculate time offset")
            self.time_sync_index += 1
            self.get_time_sync()
            return

        
        rtt = datetime.now() - self.timeSyncSent 
        peer_time = datetime.fromisoformat(data["time"])
        local_time = datetime.now(timezone.utc)
        self.offset = ((peer_time - local_time) + rtt / 2).total_seconds()
        self.dialog(f"Time offset set to {self.offset} seconds based on response from {data['user']}")
        
    def find_new_data(self, new_data, old_data):
        new_msgs = []
        for msg in new_data:
            if msg not in old_data:
                new_msgs.append(msg)
        return new_msgs

    def merge_data(self, data):
        for msg in data:
            self.add_msg_to_file(msg)


class PeerListener:
    def __init__(self, azonf, service_name, backend):
        self.service_name = service_name
        self.azonf = azonf
        self.backend = backend

    def add_service(self, zc, service_type, name):
        # schedule async lookup of the service info
        asyncio.create_task(self._add_service_async(service_type, name))

    async def _add_service_async(self, service_type, name):
        if name == self.service_name:
            return

        info = await self.azonf.async_get_service_info(service_type, name)
        if not info:
            return

        addresses = info.parsed_addresses()
        if not addresses:
            return
        
        ip = addresses[0]
        port = info.port
        username = info.properties[b"user"].decode("utf-8")
        

        await self.backend.connect_to_peer(ip, port, username)

    def update_service(self, zc, service_type, name):
        pass

    def remove_service(self, zc, service_type, name):
        self.backend.dialog(f"Service removed: {name}")

