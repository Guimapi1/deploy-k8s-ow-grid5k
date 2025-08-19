import logging
from pathlib import Path

import enoslib as en

en.init_logging(level=logging.INFO)
en.check()

job_name = Path(__file__).name

conf = (
    en.G5kConf.from_settings(job_name=job_name, walltime="3:30:00")
    .add_machine(roles=["machine", "master"], cluster="ecotype", nodes=1)
    .add_machine(roles=["machine", "node", "openwhiskCore"], cluster="ecotype", nodes=1)
    .add_machine(roles=["machine", "node", "openwhiskInvoker"], cluster="ecotype", nodes=2)
)

provider = en.G5k(conf)

# Get actual resources
roles, networks = provider.init()
# print(f"Roles: {roles}")

# Deactivate swap
en.run_command("sudo-g5k swapoff -a", roles=roles["machine"])

# # Install Docker
# en.run_command("sudo apt-get update", roles=roles["machine"])
# en.run_command("sudo apt-get install ca-certificates curl", roles=roles["machine"])
# en.run_command("sudo install -m 0755 -d /etc/apt/keyrings", roles=roles["machine"])
# en.run_command("sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc", roles=roles["machine"])
# en.run_command("sudo chmod a+r /etc/apt/keyrings/docker.asc", roles=roles["machine"])
# en.run_command('echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null', roles=roles["machine"])
# en.run_command("sudo apt-get update", roles=roles["machine"])
# en.run_command("sudo apt-get install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin --yes", roles=roles["machine"])

# Install docker
registry_opts = dict(type="external", ip="docker-cache.grid5000.fr", port=80)
d = en.Docker(
    agent=roles["machine"], bind_var_docker="/tmp/docker", registry_opts=registry_opts
)
d.deploy()

# # Install cri-dockerd
en.run_command("curl -LO https://github.com/Mirantis/cri-dockerd/releases/download/v0.3.17/cri-dockerd_0.3.17.3-0.debian-bullseye_amd64.deb", roles=roles["machine"])
en.run_command("sudo dpkg -i cri-dockerd_0.3.17.3-0.debian-bullseye_amd64.deb", roles=roles["machine"])
en.run_command("sudo systemctl daemon-reload", roles=roles["machine"])

# Install kubeadm, kubelet and kubectl
en.run_command("sudo apt-get update", roles=roles["machine"])
en.run_command("sudo apt-get install -y apt-transport-https ca-certificates curl gpg", roles=roles["machine"])
en.run_command("curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.33/deb/Release.key | sudo gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg --yes", roles=roles["machine"])
en.run_command("echo 'deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.33/deb/ /' | sudo tee /etc/apt/sources.list.d/kubernetes.list", roles=roles["machine"])
en.run_command("sudo apt-get update", roles=roles["machine"])
en.run_command("sudo apt-get install -y kubelet kubeadm kubectl", roles=roles["machine"])
en.run_command("sudo apt-mark hold kubelet kubeadm kubectl", roles=roles["machine"])
en.run_command("sudo systemctl enable --now kubelet", roles=roles["machine"])

hosts_entries = []

first_part_ip = "172.16.193."
# first_part_ip = "172.16.20."

# -- Master hostname and IP
master = list(roles["master"])[0]
master_num = master.address.split("-")[-1].split(".")[0]  # e.g., "42" from ecotype-42.nantes...
master_ip = f"{first_part_ip}{master_num}"
en.run_command(f"sudo hostnamectl --static set-hostname master.k8s", roles=[master])
hosts_entries.append(("master.k8s", master_ip))

# -- Nodes hostnames and IPs
for idx, node in enumerate(sorted(roles["node"], key=lambda h: h.address)):
    node_num = node.address.split("-")[-1].split(".")[0]
    node_ip = f"{first_part_ip}{node_num}"
    node_hostname = f"node{idx + 1}.k8s"
    en.run_command(f"sudo hostnamectl --static set-hostname {node_hostname}", roles=[node])
    hosts_entries.append((node_hostname, node_ip))

# # -- Create /etc/hosts entry string
hosts_content = "\n".join([f"{ip} {hostname}" for hostname, ip in hosts_entries])
print(f"Hosts content:\n{hosts_content}")

# -- Clean old .k8s lines and prepend new ones
all_hosts = list(roles["machine"])
clean_and_update_cmd = (
    f'(grep -vE "\\s+.*\\.k8s$" /etc/hosts; echo "{hosts_content}") | sudo tee /etc/hosts > /dev/null'
)
en.run_command(clean_and_update_cmd, roles=all_hosts)


# # -- Prepend the new lines to /etc/hosts on all machines
# all_hosts = list(roles["machine"])
# en.run_command(
#     f'echo "{hosts_content}\n$(cat /etc/hosts)" | sudo tee /etc/hosts > /dev/null',
#     roles=all_hosts
# )


# -- Générer le fichier kubeadm-config.yaml avec l'IP du master
kubeadm_config_content = f"""
kind: InitConfiguration
apiVersion: kubeadm.k8s.io/v1beta4
localAPIEndpoint:
  advertiseAddress: {master_ip}
  bindPort: 6443
nodeRegistration:
  criSocket: unix:///var/run/cri-dockerd.sock
---
kind: KubeletConfiguration
apiVersion: kubelet.config.k8s.io/v1beta1
cgroupDriver: systemd
"""

# -- Créer le fichier kubeadm-config.yaml sur le master
en.run_command(
    f'echo "{kubeadm_config_content.strip()}" > $HOME/kubeadm-config.yaml',
    roles=roles["master"]
)

# Restart kubeadm before initializing the cluster
en.run_command("sudo kubeadm reset --cri-socket unix:///var/run/cri-dockerd.sock -f", roles=roles["machine"])
en.run_command("sudo rm -rf /etc/cni/net.d", roles=roles["machine"])
en.run_command('sudo docker run --privileged --rm registry.k8s.io/kube-proxy:v1.33.0 sh -c "kube-proxy --cleanup && echo DONE"', roles=roles["machine"])

# -- Initialize the Kubernetes cluster
en.run_command("sudo kubeadm init --config $HOME/kubeadm-config.yaml", roles=roles["master"])

# -- Copy kubeconfig to the user's home directory
en.run_command("mkdir -p $HOME/.kube", roles=roles["master"])
en.run_command("sudo cp /etc/kubernetes/admin.conf $HOME/.kube/config", roles=roles["master"])
en.run_command("sudo chown $(id -u):$(id -g) $HOME/.kube/config", roles=roles["master"])

# en.run_command("export KUBECONFIG=/etc/kubernetes/admin.conf", roles=roles["master"])

# -- Récupérer la commande kubeadm join complète depuis le master
token_result = en.run_command("sudo kubeadm token create --print-join-command", roles=roles["master"])
join_command_base = token_result[0].payload["stdout"].strip()

# -- Ajouter le cri-socket à la commande
join_command_full = "sudo " + join_command_base + " --cri-socket unix:///var/run/cri-dockerd.sock"

# -- Exécuter la commande join sur chaque nœud
en.run_command(f"sudo {join_command_full}", roles=roles["node"])

# Deploy a CNI
en.run_command("kubectl apply -f https://reweave.azurewebsites.net/k8s/v1.33/net.yaml", roles=roles["master"])

# Install Helm
en.run_command("curl https://baltocdn.com/helm/signing.asc | gpg --dearmor | sudo tee /usr/share/keyrings/helm.gpg > /dev/null", roles=roles["master"])
en.run_command("sudo apt-get install apt-transport-https --yes", roles=roles["master"])
en.run_command('echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/helm.gpg] https://baltocdn.com/helm/stable/debian/ all main" | sudo tee /etc/apt/sources.list.d/helm-stable-debian.list', roles=roles["master"])
en.run_command("sudo apt-get update", roles=roles["master"])
en.run_command("sudo apt-get install helm --yes", roles=roles["master"])

# Install local-path provisioner
en.run_command("kubectl apply -f https://raw.githubusercontent.com/rancher/local-path-provisioner/master/deploy/local-path-storage.yaml", roles=roles["master"])
en.run_command("kubectl patch storageclass local-path -p '{\"metadata\": {\"annotations\":{\"storageclass.kubernetes.io/is-default-class\":\"true\"}}}'", roles=roles["master"])

# Label the nodes
host_name_core = en.run_command("hostname", roles=roles["openwhiskCore"])[0].payload["stdout"].strip()
en.run_command(f"kubectl label node {host_name_core} openwhisk-role=core", roles=roles["master"])

host_names_invoker = [en.run_command("hostname", roles=[node])[0].payload["stdout"].strip() for node in roles["openwhiskInvoker"]]
for host_name in host_names_invoker:
    en.run_command(f"sudo kubectl label node {host_name} openwhisk-role=invoker", roles=roles["master"])

# Install OpenWhisk
my_cluster_content = f"""
whisk:
  ingress:
    type: NodePort
    apiHostName: {hosts_entries[1][1]}
    apiHostPort: 31001
    useInternally: false

persistence:
  enabled: true
  storageClass: "local-path"     # Assure la liaison des PVC

nginx:
  httpsNodePort: 31001

utility:
  imageName: "cguimapi/ow-utils"
  imageTag: "latest"

"""

# -- Créer le fichier de config pour OpenWhisk sur le master
en.run_command(
    f'echo "{my_cluster_content.strip()}" > $HOME/mycluster.yaml',
    roles=roles["master"]
)

# en.run_command("helm uninstall owdev -n openwhisk", roles=roles["master"])

en.run_command("helm repo add openwhisk https://openwhisk.apache.org/charts", roles=roles["master"])
en.run_command("helm repo update", roles=roles["master"])
en.run_command("helm install owdev openwhisk/openwhisk -n openwhisk --create-namespace -f $HOME/mycluster.yaml", roles=roles["master"])

# en.run_command("git clone https://github.com/apache/openwhisk-deploy-kube.git && cd openwhisk-deploy-kube", roles=roles["master"])
# en.run_command("sudo helm install owdev ./helm/openwhisk -n openwhisk --create-namespace -f $HOME/mycluster.yaml && cd ..", roles=roles["master"])

# Install OpenWhisk CLI
en.run_command("curl -L https://github.com/apache/openwhisk-cli/releases/download/1.2.0/OpenWhisk_CLI-1.2.0-linux-amd64.tgz -o wsk.tgz", roles=roles["master"])
en.run_command("tar -xzf wsk.tgz", roles=roles["master"])
en.run_command("sudo mv wsk /usr/local/bin/wsk", roles=roles["master"])
en.run_command(f"wsk property set --apihost {hosts_entries[1][1]}:31001", roles=roles["master"])
en.run_command("wsk property set --auth 23bc46b1-71f6-4ed5-8c54-816aa4f8c502:123zO3xZCLrMN6v2BKK1dXYFpXlPkccOFqm12CdAsMgRU4VrNZ9lyGVCGuMDGIwP", roles=roles["master"])
en.run_command("rm wsk.tgz", roles=roles["master"]) 

