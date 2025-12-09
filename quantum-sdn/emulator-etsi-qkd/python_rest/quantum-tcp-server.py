import socket
import struct
import json

PORT = 7002  # Change to 7001 in sarosh-qkd1

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.bind(("0.0.0.0", PORT))
s.listen(1)
print(f"[INFO] QKD dummy TCP server listening on port {PORT}...")

while True:
    conn, addr = s.accept()
    print("[INFO] Connection from", addr)

    try:
        length_data = conn.recv(4)
        if not length_data:
            continue
        msg_len = struct.unpack('>I', length_data)[0]
        message = conn.recv(msg_len).decode()
        print("[RECV] Message:", message)

        reply = json.dumps({"status": "ok", "reply": "ACK from QKD"})
        conn.sendall(struct.pack('>I', len(reply)))
        conn.sendall(reply.encode())
    except Exception as e:
        print("[ERROR]", e)
    finally:
        conn.close()
