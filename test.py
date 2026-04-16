import zmq

context = zmq.Context()

#  Socket to talk to server
print("Connecting to hello world server...")
socket = context.socket(zmq.REQ)
socket.connect("http://coolinggrooling.online/index.php")

#  Do 10 requests, waiting each time for a response
for request in range(10):
    print(f"Sending request {request} ...")
    req = "GET / HTTP1.0\r\n\r\n"
    socket.send_string(req)

    #  Get the reply.
    message = socket.recv()
    print(f"Received reply {request} [ {message} ]")
