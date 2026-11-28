# Libraries
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, render_template, request, redirect, url_for

# Logging Format
logging_format = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

# HTTP Logger
http_logger = logging.getLogger('HTTP Logger')
http_logger.setLevel(logging.INFO)
http_handler = RotatingFileHandler('http_audits.log', maxBytes=2000, backupCount=5)
http_handler.setFormatter(logging_format)
http_logger.addHandler(http_handler)


# Baseline honeypot
def web_honeypot(input_username='admin', input_password='password'):
    app = Flask(__name__)
    
    @app.route('/')
    
    def index():
        return render_template('wp-admin.html')  # Render the wordpress login page
    
    @app.route('/wp-admin-login', methods=['POST'])
    
    def login():
        username = request.form['username']
        password = request.form['password']
        
        ip_address = request.remote_addr  # Get the client's IP address
        
        http_logger.info(f'Client with IP address: {ip_address} attempted login with Username: {username}, Password: {password}')  # Log the attempt
        
        if username == input_username and password == input_password:
            return 'LOL!'
        else:
            return 'Invalid credentials. Please try again.'
        
    return app

def run_web_honeypot(address='127.0.0.1', port=5000, input_username='admin', input_password='password'):
    app = web_honeypot(input_username, input_password)
    app.run(host=address, port=port, debug=False)

if __name__ == '__main__':
    run_web_honeypot()