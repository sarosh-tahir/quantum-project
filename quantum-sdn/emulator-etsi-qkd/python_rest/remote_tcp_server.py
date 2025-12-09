import socket
import json
import re
import xml.etree.ElementTree as ET

HOST = '0.0.0.0'
PORT = 5055
CONFIG_XML = 'config_snapshot.xml'
REMOTE_IP = '10.200.101.1'
REMOTE_PORT = 8282

def log(msg):
    print(msg)
    with open("event_log.txt", "a", encoding="utf-8") as f:
        f.write(msg + '\n')

def forward_to_remote_server(message, ip=REMOTE_IP, port=REMOTE_PORT):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.connect((ip, port))
            sock.sendall(message.encode('utf-8'))
            log("Forwarded auth signature to remote server.")
    except Exception as e:
        log(f"Failed to forward message: {e}")

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.bind((HOST, PORT))
    s.listen()
    log(f"Listening on {HOST}:{PORT}")

    while True:
        conn, addr = s.accept()
        with conn:
            data = conn.recv(1024).decode('utf-8').strip()
            log(f"Raw data: {data}")

            if not data:
                log("Empty message received")
                continue

            try:
                parsed = json.loads(data)
                param = parsed.get("parameter_name", "<unknown>")
                old = parsed.get("old_value", "<none>")
                new = parsed.get("new_value", "<none>")

                log(f"Change detected:\n  Parameter: {param}\n  Old: {old}\n  New: {new}")

                match = re.search(r"qkd_link\[qkdl_id='([^']+)'\]", param)
                if match:
                    qkdl_id = match.group(1)

                    try:
                        tree = ET.parse(CONFIG_XML)
                        root = tree.getroot()
                        ns = {'n': 'urn:etsi:qkd:yang:etsi-qkd-node'}
                        xpath = f".//n:qkd_link[n:qkdl_id='{qkdl_id}']"
                        link = root.find(xpath, ns)

                        if link is not None:
                            auth_sign = link.findtext('n:qkdl_auth_sign', default="<n/a>", namespaces=ns)
                            role = link.findtext('n:phys_qkd_role', default="<n/a>", namespaces=ns)
                            att = link.findtext('n:phys_channel_att', default="<n/a>", namespaces=ns)
                            local = link.findtext('n:qkdl_local/n:qkdn_id', default="<n/a>", namespaces=ns)
                            remote = link.findtext('n:qkdl_remote/n:qkdn_id', default="<n/a>", namespaces=ns)
                            status = link.findtext('n:qkdl_status', default="<n/a>", namespaces=ns)
                            auth_status = link.findtext('n:qkdl_auth_status', default="<n/a>", namespaces=ns)

                            log("Link Details:")
                            log(f"  ID: {qkdl_id}")
                            log(f"  qkdl_enable: {old} -> {new}")
                            log(f"  Role: {role}")
                            log(f"  Attenuation: {att} dB")
                            log(f"  Local Node: {local}")
                            log(f"  Remote Node: {remote}")
                            log(f"  Status: {status}")
                            log(f"  Auth Status: {auth_status}")
                            log(f"  Auth Signature: {auth_sign}")

                            # Forward only signature to remote server
                            forward_to_remote_server(auth_sign)
                        else:
                            log(f"No link found with ID {qkdl_id} in XML.")
                    except Exception as e:
                        log(f"XML parsing error: {e}")
                else:
                    log("Could not extract qkdl_id from parameter.")

            except json.JSONDecodeError as e:
                log(f"JSON parse error: {e}")     
