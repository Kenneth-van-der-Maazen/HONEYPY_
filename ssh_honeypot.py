# Libraries
import logging
from logging.handlers import RotatingFileHandler
import threading
import paramiko
import socket

# Constants
logging_format = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')   # Define the logging format for log messages
SSH_BANNER = 'SSH-2.0-OpenSSH_7.4'                  # Fake SSH banner to present to clients
#host_key = 'server.key'                            # !! SECRET !! Load the server's host key from a file (ensure this file exists and contains a valid RSA key)
host_key = paramiko.RSAKey(filename='server.key')   # Load the server's host key from a file (ensure this file exists and contains a valid RSA key)

# Loggers & Logging Files
funnel_logger = logging.getLogger('funnel_logger')                                  # Capture IP addresses and connection attempts
funnel_logger.setLevel(logging.INFO)                                                # Provide logging level
funnel_handler = RotatingFileHandler('audits.log', maxBytes=5_000_000, backupCount=5)    # Create a rotating file handler
funnel_handler.setFormatter(logging_format)                                         # Set the logging format
funnel_logger.addHandler(funnel_handler)                                            # Add the handler to the logger

creds_logger = logging.getLogger('creds_logger')                                    # Capture usernames, passwords and commands entered
creds_logger.setLevel(logging.INFO)                                                 # Provide logging level
creds_handler = RotatingFileHandler('ssh_audits.log', maxBytes=5_000_000, backupCount=5) # Create a rotating file handler
creds_handler.setFormatter(logging_format)                                          # Set the logging format
creds_logger.addHandler(creds_handler)                                              # Add the handler to the logger


# Emulated Shell
def emulated_shell(channel, client_ip):
    channel.send('ultegra-2-EU$ ')          # Send fake shell prompt
    command = b''                           # Buffer for user input
    
    while True:
        char = channel.recv(1)              # Read one byte from the client

        if not char:                        # Client disconnected
            if command:
                creds_logger.info(f'Client {client_ip} typed command: ' + f'{command.decode(errors="replace")}')   # Log the command typed by the client
            creds_logger.info(f'Client {client_ip} disconnected.')   # Log the disconnection
            channel.close()                 # Close the channel
            break
            
        if char in (b'\x7f', b'\x08'):      # Backspace / Delete
            if command:
                command = command[:-1]      # Remove last character from command buffer
                channel.send(b'\b \b')      # Erase character on the client's screen
            continue
        
        if char == b'\x03':                   # Ctrl+C: cancel current line
            creds_logger.info(f'Client {client_ip} pressed Ctrl+C (line: {command.decode(errors="replace")})')   # Log the Ctrl+C event
            command = b''                    # Clear the command buffer
            channel.send(b'^C\r\nultegra-2-EU$ ')  # Send a new prompt
            continue
        
        if char == b'\x04':                   # Ctrl+D: end of transmission
            creds_logger.info(f'Client {client_ip} pressed Ctrl+D (line: {command.decode(errors="replace")})')   # Log the Ctrl+D event
            channel.send(b'\r\nlogout\r\n')  # Send a goodbye message
            channel.close()                     # Close the channel
            break
        
        channel.send(char)              # Echo the character back
        
        if char != b'\r':
            command += char
            continue
        
        cmd = command.strip()
        creds_logger.info(f'Client {client_ip} executed command: {cmd.decode(errors="replace")}')
        
        if cmd == b'exit':
            channel.send(b'\r\nGoodbye!\r\n')           # Fake logout message
            channel.close()
            break
        elif cmd == b'':
            response = b'\r\n'                          # Empty line: just a new prompt
        elif cmd == b'pwd':
            response = b'\r\n/usr/local\r\n'            # Fake working directory
        elif cmd == b'whoami':
            response = b'\r\nKenneth\r\n'               # Fake username
        elif cmd == b'ls':
            response = b'\r\nultegra2.conf\r\n'         # Fake file listing
        elif cmd == b'cat ultegra2.conf':
            response = b'\r\nusername: admin\r\npassword: admin123\r\n'  # Bait: fake file content
        else:
            response = b'\r\n' + cmd + b': command not found\r\n'
        
        channel.send(response)              # Send the response back to the client
        channel.send(b'ultegra-2-EU$ ')     # Send fake shell prompt again
        command = b''                       # Reset command buffer for next input

# SSH Server + Sockets
class Server(paramiko.ServerInterface):         # Fake SSH server built on Paramiko
    """ 
    A fake SSH server that accepts connections and logs credentials and commands.
    """
    
    def __init__(self, client_ip, input_username=None, input_password=None):
        self.event = threading.Event()              # Signals when a shell is requested (was missing)
        self.client_ip = client_ip                  # IP address of the connecting client
        self.input_username = input_username        # Expected username (None = accept any)
        self.input_password = input_password        # Expected password (None = accept any)
        
    def check_channel_request(self, kind: str, chanid: int) -> int:
        if kind == 'session':                                       # Only allow session channels
            return paramiko.OPEN_SUCCEEDED                          # Accept the channel
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED     # Reject other channel types
    
    def get_allowed_auths(self, username):
        return 'password'                   # Only allow password authentication
    
    def check_auth_password(self, username, password):
        funnel_logger.info(f'Client {self.client_ip} attempted login with ' + f'username: {username}, ' + f'password: {password}')   # Log the attempted credentials
        creds_logger.info(f'Client {self.client_ip} attempted login with Username: {username}, Password: {password}')                # Log the attempted credentials
        if self.input_username is not None and self.input_password is not None:
            if username == self.input_username and password == self.input_password:     # Credentials match
                return paramiko.AUTH_SUCCESSFUL                                         # Let the client in
            else:
                return paramiko.AUTH_FAILED                                             # Wrong credentials
        else:
            return paramiko.AUTH_SUCCESSFUL                                             # No credentials set: accept everyone
        
    def check_channel_shell_request(self, channel):
        self.event.set()            # Signal that the shell can start
        return True                 # Allow the shell
    
    def check_channel_pty_request(self, channel, term, width, height, pixelwidth, pixelheight, modes):
        return True                 # Allow a pseudo-terminal (needed for interactive shell)
    
    def check_channel_exec_request(self, channel, command):
        command = str(command)      # Convert received command to a string
        return True                 # Accept the command

def client_handle(client, addr, username, password):
    client_ip = addr[0]                                     # Get the IP address of the client
    print(f'{client_ip} has connected to the server.')      # Log the connection
    transport = None                                        # So finally can always check if transport is None before closing it
    
    try:
        transport = paramiko.Transport(client)        # Wrap the client socket in an SSH transport
        transport.local_version = SSH_BANNER          # Set the fake SSH banner to present to the client
        server = Server(client_ip=client_ip, input_username=username, input_password=password)        # Create a server instance for this client
        
        transport.add_server_key(host_key)           # Add the server's host key to the transport
        transport.start_server(server=server)        # Start the SSH server
        
        channel = transport.accept(100)              # Wait for a channel to be opened (timeout after 100 seconds)
        if channel is None:
            print('No channel was opened. Closing connection.')
            return                                  # Stop here; finally still runs
            
        server.event.wait(10)                        # Wait for the shell request (timeout after 10 seconds)
            
        standard_banner = 'Welcome to Ubuntu 22.04.1 LTS (GNU/Linux 5.15.0-67-generic x86_64)\r\n\r\n'
                              
        channel.send(standard_banner)               # Send a fake Ubuntu login banner to the client
        emulated_shell(channel, client_ip)          # Start the emulated shell for this client
        
    except Exception as error:
        print(error)
        print('Error during SSH session handling.')
    finally:
        try:
            transport.close()                        # Close the transport (SSH connection)
        except Exception as error:
            print(error)
        client.close()                               # Close the client socket

# Provision SSH-based Honeypot
def honeypot(address, port, username, password):
    
    socks = socket.socket(socket.AF_INET, socket.SOCK_STREAM)       # Create a TCP socket
    socks.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)     # Allow reuse of the address
    socks.bind((address, port))                                     # Bind the socket to the specified address and port
    
    socks.listen(100)                                               # Start listening for incoming connections (Max backlog of 100)
    print(f'SSH server is listening on {address}:{port}...')        # Log that the server is ready

    try:
        while True:
            try:
                client, addr = socks.accept()
                ssh_honeypot_thread = threading.Thread(target=client_handle, args=(client, addr, username, password), daemon=True)  # Create a new thread for the client
                ssh_honeypot_thread.start()     # Start the thread to handle the client connection
            except Exception as error:
                print(error)
    finally:
        socks.close()                       # Close the listening socket when done

if __name__ == "__main__":
    honeypot('127.0.0.1', 2223, username=None, password=None)     # Start the honeypot on localhost, port 2223, with specified username and password