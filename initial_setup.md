#1 CREATE THE BASE FILES AND FOLDERS

my_responsive_site/
├── app.py                 # Your Python/Flask backend
├── templates/             # Where your HTML files live
│   ├── base.html          # The master layout (handles responsiveness)
│   └── index.html         # Your homepage
└── static/                # Where your CSS and images live
    └── css/
        └── style.css      # Custom styling tweaks

#2 CREATE A VIRTUAL ENVIRONMENT

python3 -m venv venv
sudo apt update && sudo apt install python3-venv


#3 INSTALL FLASK

source venv/bin/activate
pip install Flask


source venv/bin/activate
pip install python-dotenv
deactivate


#4 GET BOOTSTRAP CODE FOR RESPONSIVE

# 1. Download the Bootstrap CSS file into your static/css folder
curl -o static/css/bootstrap.min.css https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css

# 2. Download the Bootstrap JS file into your static/js folder (create the js folder first)
mkdir -p static/js
curl -o static/js/bootstrap.bundle.min.js https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js



#5 OPEN FIREWALL

ip route get 1.1.1.1 | awk '{print $7}'
sudo ufw allow 5050/tcp

#6 CREATE SERVICE

sudo nano /etc/systemd/system/boxingapp.service

# Reload the service configuration index
sudo systemctl daemon-reload

# Restart your web app
sudo systemctl restart boxingapp.service




sudo systemctl restart boxingapp.service
sudo systemctl status boxingapp.service
