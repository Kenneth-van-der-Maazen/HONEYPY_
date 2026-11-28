# Libraries
import argparse
from ssh_honeypot import *
from web_honeypot import *

# Parse Arguments
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Start the SSH honeypot.')
    
    parser.add_argument('-a', '--address', type=str, default='127.0.0.1', help='IP address to bind the honeypot (default: 127.0.0.1)')
    parser.add_argument('-p', '--port', type=int, default=2223, help='Port to bind the honeypot (default: 2223)')
    parser.add_argument('-u', '--username', type=str, default=None, help='Username for authentication (default: None, accepts any username)')
    parser.add_argument('-pw', '--password', type=str, default=None, help='Password for authentication (default: None, accepts any password)')
    
    parser.add_argument('-s', '--ssh', action='store_true', help='Enable SSH honeypot (default: enabled)')
    parser.add_argument('-w', '--http', action='store_true', help='Enable HTTP WordPress honeypot (default: disabled)')
    
    args = parser.parse_args()
    
    try:
        if args.ssh:
            print(f'[-] Running SSH Honeypot...')
            honeypot(args.address, args.port, args.username, args.password)  # Start the honeypot with specified username and password
            
            if not args.username:
                username = None
            if not args.password:
                password = None
                
        elif args.http:
            print(f'[-] Running HTTP WordPress Honeypot...')
            if not args.username:
                args.username = 'admin'
            if not args.password:
                args.password = 'password'
            print(f'[-] Running HTTP Honeypot on {args.address}:{args.port} with Username: {args.username} and Password: {args.password}')
            run_web_honeypot(args.address, args.port, args.username, args.password)  # Start the HTTP honeypot with specified username and password
            
        else:
            print('[!] No honeypot type specified. Use -s for SSH or -w for HTTP.')
            
    except KeyboardInterrupt:
        print('\n[-] Honeypot stopped by user.')        
    except Exception as error:
        print('[!] Error starting the honeypot: {error}')