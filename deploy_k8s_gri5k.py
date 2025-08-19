import logging
from pathlib import Path

import enoslib as en

en.init_logging(level=logging.INFO)
en.check()

job_name = Path(__file__).name

conf = (
    en.G5kConf.from_settings(job_name=job_name, walltime="0:10:00")
    .add_machine(roles=["machine", "master"], cluster="ecotype", nodes=1)
    .add_machine(roles=["machine", "node"], cluster="ecotype", nodes=2)
)

# This will validate the configuration, but not reserve resources yet
provider = en.G5k(conf)

# Get actual resources
roles, networks = provider.init()
print(f"Roles: {roles}")

# Deactivate swap
# cmd1 = en.run_command("sudo-g5k swapoff -a", roles=roles["machine"])

# Install Docker 
cmd2 = en.run_command("sudo apt-get update", roles=roles["machine"])
cmd3 = en.run_command("sudo apt-get install ca-certificates curl", roles=roles["machine"])
cmd4 = en.run_command("sudo install -m 0755 -d /etc/apt/keyrings", roles=roles["machine"])
cmd5 = en.run_command("sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc", roles=roles["machine"])
cmd6 = en.run_command("sudo chmod a+r /etc/apt/keyrings/docker.asc", roles=roles["machine"])
cmd7 = en.run_command("echo 'deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(. /etc/os-release && echo '$VERSION_CODENAME') stable' | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null", roles=roles["machine"])
#check if the cmd7 was successful and stop if it failed
# for result in cmd7:
#     if result.status != 'OK':
#         print(f"Command failed on {result.host}: {result.payload['stderr']}")
#         provider.destroy()
#         exit(1)

cmd8 = en.run_command("sudo apt-get update", roles=roles["machine"])
cmd9 = en.run_command("sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin", roles=roles["machine"])
cmd10 = en.run_command("docker --version", roles=roles["machine"])

# Install cri-dockerd
cmd11 = en.run_command("curl -LO https://github.com/Mirantis/cri-dockerd/releases/download/v0.3.17/cri-dockerd_0.3.17.3-0.debian-bullseye_amd64.deb", roles=roles["machine"])
cmd12 = en.run_command("sudo dpkg -i cri-dockerd_0.3.17.3-0.debian-bullseye_amd64.deb", roles=roles["machine"])
cmd13 = en.run_command("sudo systemctl daemon-reload", roles=roles["machine"])

# Install kubeadm, kubelet and kubectl
cmd14 = en.run_command("sudo apt-get update", roles=roles["machine"])
cmd15 = en.run_command("sudo apt-get install -y apt-transport-https ca-certificates curl gpg", roles=roles["machine"])
cmd16 = en.run_command("curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.33/deb/Release.key | sudo gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg", roles=roles["machine"])
cmd17 = en.run_command("echo 'deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.33/deb/ /' | sudo tee /etc/apt/sources.list.d/kubernetes.list", roles=roles["machine"])
cmd17 = en.run_command("sudo apt-get update", roles=roles["machine"])
cmd17 = en.run_command("sudo apt-get install -y kubelet kubeadm kubectl", roles=roles["machine"])
cmd17 = en.run_command("sudo apt-mark hold kubelet kubeadm kubectl", roles=roles["machine"])
cmd17 = en.run_command("sudo systemctl enable --now kubelet", roles=roles["machine"])

cmd17 = en.run_command("sudo hostnamectl --static set-hostname master.k8s", roles=roles["master"])
cmd17 = en.run_command("sudo hostnamectl --static set-hostname node.k8s", roles=roles["node"])
cmd17 = en.run_command("", roles=roles["master"])
cmd17 = en.run_command("sudo kubeadm init --config kubeadm-config.yaml", roles=roles["master"])
cmd17 = en.run_command("mkdir -p $HOME/.kube", roles=roles["master"])
cmd17 = en.run_command("sudo cp -i /etc/kubernetes/admin.conf $HOME/.kube/config", roles=roles["master"])
cmd17 = en.run_command("sudo chown $(id -u):$(id -g) $HOME/.kube/config", roles=roles["master"])
cmd17 = en.run_command("", roles=roles["machine"])
cmd17 = en.run_command("", roles=roles["machine"])
cmd17 = en.run_command("", roles=roles["machine"])
cmd17 = en.run_command("", roles=roles["machine"])
cmd17 = en.run_command("", roles=roles["machine"])
cmd17 = en.run_command("", roles=roles["machine"])
cmd17 = en.run_command("", roles=roles["machine"])
cmd17 = en.run_command("", roles=roles["machine"])

# Release all Grid'5000 resources
provider.destroy()

