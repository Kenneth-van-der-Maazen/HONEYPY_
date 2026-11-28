HONEYPY_ 
Python Honeypot Project
Kenneth van der Maazen
-----------------------------------------------
TO-DO:
- Datum toevoegen aan logs
- OS type toevoegen aan logs
- Keyboard shortcuts werkend in terminal
-----------------------------------------------
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install paramiko
python .\ssh_honeypot.py

ssh-keygen -t rsa -b 2048 -f server.keygen
-----------------------------------------------
Overview

* Honeypot Overview
* Dev Environment
* HONEYPY Breakdown:
    - SSH Honeypot
    - Argument Parser
    - HTTP Honeypot

    - Putting it all together
* Deploy HONEYPY

-----------------------------------------------
> Development Environtment

Python 3.11+
Visual Studio Code IDE
Windows 11

---------------------------------------------
> Project Breakdown

HONEYPY_
    - SSH Honeypot
    - Argument Parser
    - HTTP Honeypot

-----------------------------------------------
