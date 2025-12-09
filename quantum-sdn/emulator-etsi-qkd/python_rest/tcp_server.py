import socket
import json
import xml.etree.ElementTree as ET
import re
import struct
import subprocess

HOST = '0.0.0.0'
PORT = 5055
CONFIG_XML = 'config_snapshot.xml'

SIGNATURE_TX_HOST = '10.200.101.1'
SIGNATURE_TX_PORT = 8282

SIGNATURE_RX_HOST = ''
SIGNATURE_RX_PORT = ''

QKDNODE_TX_NAME = 'DORIS'
QKDNODE_TX_HOST = '10.79.1.226'
QKDNODE_TX_PORT = 6341

QKDNODE_RX_NAME = 'FIONA'
QKDNODE_RX_HOST = '10.79.1.115'
QKDNODE_RX_PORT = 6341

COMMAND_SET = 'set_attribute'
COMMAND_GET = 'get_attribute'
COMMAND_CONNECT = 'Connect from external'
COMMAND_DISCONNECT = 'Disconnect'
COMMAND_START = 'Start from external'
COMMAND_STOP = 'Stop from external'


def log(msg):
    print(msg)
    with open("event_log.txt", "a", encoding="utf-8") as f:
        f.write(msg + '\n')

# Function to send the signaure to the authorization server
def forward_signature(auth_sign):  ### <-- added
    try:  ### <-- added
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as forward_sock:  ### <-- added
            #connect to server
            forward_sock.connect((SIGNATURE_HOST, SIGNATURE_PORT))  ### <-- added
            
            #send the signature
            forward_sock.sendall(str(auth_sign).encode())  ### <-- added
            log(f"Signature sent to external server: {auth_sign}")  ### <-- added
            
            response = forward_sock.recv(1024).decode('utf-8')  ### <-- added
            log(f"Response from external server: {response}")  ### <-- added

    except Exception as e:  ### <-- added
        log(f"Failed to forward auth_sign: {e}")  ### <-- added
        
# Function to send the CONNECT command to the QKD node
def forward_qkd_connect():  

    json_msg = json.dumps({'command': COMMAND_CONNECT, 'attribute': 'IP', 'value': QKDNODE_RX_HOST})

    try:  
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as forward_sock: 
            # CONNECT to server
            forward_sock.connect((QKDNODE_TX_HOST, QKDNODE_TX_PORT))
            
            # TRANSMISSION
            # Length of the message to be sent:
            forward_sock.sendall(struct.pack('>I',len(json_msg)))
            # The real message:
            forward_sock.sendall(str(json_msg).encode())
            
            log(f"Message sent to QKD TX node: {json_msg}")
  
    except Exception as e:  
        log(f"Failed to forward_qkd_connect: {e}")

# Function to send the DISCONNECT command to the QKD node
def forward_qkd_disconnect():  
    
    json_msg = json.dumps({'command': COMMAND_DISCONNECT, 'attribute': '', 'value': ''})

    try:  
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as forward_sock: 
            # CONNECT to server
            forward_sock.connect((QKDNODE_TX_HOST, QKDNODE_TX_PORT))
            
            # TRANSMISSION
            # Length of the message to be sent:
            forward_sock.sendall(struct.pack('>I',len(json_msg)))
            # The real message:
            forward_sock.sendall(str(json_msg).encode())
            
            log(f"Message sent to QKD TX node: {json_msg}")
  
    except Exception as e:  
        log(f"Failed to forward_qkd_disconnect: {e}")  ### <-- added

# Function to send the START key geneation command to the QKD node
def forward_qkd_start():  

    json_msg = json.dumps({'command': COMMAND_START, 'attribute': '', 'value': ''})

    try:  
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as forward_sock: 
            # CONNECT to server
            forward_sock.connect((QKDNODE_TX_HOST, QKDNODE_TX_PORT))
            
            # TRANSMISSION
            # Length of the message to be sent:
            forward_sock.sendall(struct.pack('>I',len(json_msg)))
            # The real message:
            forward_sock.sendall(str(json_msg).encode())
            
            log(f"Message sent to QKD TX node: {json_msg}")
  
    except Exception as e:  
        log(f"Failed to forward_qkd_start: {e}") 

# Function to send the STOP key geneation command to the QKD node
def forward_qkd_stop():  ### <-- added
    json_msg = json.dumps({'command': COMMAND_STOP, 'attribute': '', 'value': ''})

    try:  
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as forward_sock: 
            # CONNECT to server
            forward_sock.connect((QKDNODE_TX_HOST, QKDNODE_TX_PORT))
            
            # TRANSMISSION
            # Length of the message to be sent:
            forward_sock.sendall(struct.pack('>I',len(json_msg)))
            # The real message:
            forward_sock.sendall(str(json_msg).encode())
            
            log(f"Message sent to QKD TX node: {json_msg}")
  
    except Exception as e:  
        log(f"Failed to forward_qkd_stop: {e}")  

# ----------------------------------        
# --- Main code with logic implementation
# ----------------------------------
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen()
    log(f"Listening on {HOST}:{PORT}")
    log(f"Forwarding to {QKDNODE_TX_NAME}:{QKDNODE_TX_HOST}:{QKDNODE_TX_PORT}")

    while True:
        conn, addr = s.accept()
        with conn:
            data = conn.recv(1024).decode('utf-8').strip()
            log(f"Raw data: {repr(data)}")

            if not data:
                log("Empty message received")
                continue

            try:
                parsed = json.loads(data)
                param = parsed.get("parameter_name", "<unknown>")
                old = parsed.get("old_value", "<none>")
                new = parsed.get("new_value", "<none>")
                log(f"Change detected:\nParameter: {param}\nOld: {old}\nNew: {new}")
                
                #Refresh the XML file with details about the node configuration
                subprocess.run("./get_snapshot.sh")
                
                #Parse the change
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
                            auth_sign = link.find('n:qkdl_auth_sign', ns)
                            role = link.find('n:phys_qkd_role', ns)
                            att = link.find('n:phys_channel_att', ns)
                            local = link.find('n:qkdl_local/n:qkdn_id', ns)
                            remote = link.find('n:qkdl_remote/n:qkdn_id', ns)
                            status = link.find('n:qkdl_status', ns)
                            enable = link.find('n:qkdl_enable', ns)
                            auth_status = link.find('n:qkdl_auth_status', ns)

                            log(f"Link Update Detected:\n"
                                f"ID: {qkdl_id}\n"
                                f"qkdl_enable: {old} to {new}\n"
                                f"Role: {(role.text if role is not None else '<n/a>')}\n"
                                f"Attenuation: {(att.text if att is not None else '<n/a>')} dB\n"
                                f"Local Node: {(local.text if local is not None else '<n/a>')} to Remote: {(remote.text if remote is not None else '<n/a>')}\n"
                                f"Status: {(status.text if status is not None else '<n/a>')} | Auth: {(auth_status.text if auth_status is not None else '<n/a>')}\n"
                                f"Signature: {(auth_sign.text if auth_sign is not None else '<n/a>')}")
                              
                            if "qkdl_enable" in param:
                                log(f"[WARNING] the enable status changed {param}")
                                
                                if new == "true":
                                    if auth_sign is not None:
                                        forward_qkd_connect()
                                        
                                if new == "false":
                                    log(f"[WARNING] nothing to do")

                        else:
                            log(f"No link found with ID {qkdl_id} in snapshot.")

                    except Exception as e:
                        log(f"Failed to parse XML: {e}")

                else:
                    log("Could not extract qkdl_id from parameter.")

            except json.JSONDecodeError as e:
                log(f"Failed to parse JSON: {e}")




