import zmq
import signal

context = zmq.Context()
signal.signal(signal.SIGINT, signal.SIG_DFL)

print("Connecting to other client")
socket = context.socket(zmq.PUB)
socket.bind("tcp://*:5555")

print("Write your message: ")
message = input()

socket.send_string(message)

exit()

message = socket.recv()
print(f"Received reply { message } [ {message} ]")