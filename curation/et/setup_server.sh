# one script to setup everything on BOE devbox

# # before running this script, first install python through miniconda
# sudo -i
# wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
# bash Miniconda3-latest-Linux-x86_64.sh
# # then follow the instructions to install miniconda and reply yes to all questions, then restart the terminal

sudo -i

# then install the dependencies
pip install -r requirements.txt
# then install the docker
apt-get update
apt-get install docker.io htop

### specific to BOE devbox below

# Create a systemd directory for Docker service
mkdir -p /etc/systemd/system/docker.service.d

# Create a proxy configuration file
cat > /etc/systemd/system/docker.service.d/http-proxy.conf << 'EOF'
[Service]
Environment="HTTP_PROXY=__masked_for_sensitive_information__"
Environment="HTTPS_PROXY=__masked_for_sensitive_information__"
Environment="NO_PROXY=localhost,127.0.0.1"
EOF

# Reload systemd daemon
systemctl daemon-reload

# Restart Docker service
systemctl restart docker

### specific to BOE devbox above


docker pull rynge/einsteintoolkit
# start a container named ET at background and copy /opt/Cactus to the repository dir
docker run -d --name ET -v /opt/Cactus:/opt/Cactus rynge/einsteintoolkit
docker cp ET:/opt/Cactus .
cp ThornList Cactus/configs/sim/ThornList