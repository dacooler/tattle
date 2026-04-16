
#   Hello World server in Python
#   Binds REP socket to tcp://*:5555
#   Expects b"Hello" from client, replies with b"World"
#
import signal
import time
import zmq

signal.signal(signal.SIGINT, signal.SIG_DFL)
context = zmq.Context()
socket = context.socket(zmq.SUB)
socket.setsockopt_string(zmq.SUBSCRIBE, "")
socket.connect("tcp://10.241.193.216:5555")

while True:
    #  Wait for next request from client
    message = socket.recv_multipart()
    print(f"Received request: {message}")
    time.sleep(1)
