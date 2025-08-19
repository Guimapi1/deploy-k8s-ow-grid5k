# Notes importantes sur le tuto kubernates
## Notes importantes sur docker
* `docker run <image>` : to run an image 
* `docker run <image>:<tag>` : to run a specific version of an image 
* `docker build -t kubia .`: pour build l'image en lui associant le tag/nom **kubia**. Le fichier dockerfile sera trouvé à l'emplacement où on exécute la commande, d'ou le **.**  
Il faut noter que chaque ligne dans le **dockerfile** correspond à une **layer** dans l'image finale.
* `docker run --name kubia-container -p 8080:8080 -d kubia` : pour créer un containeur avec le nom **kubia-container** en utilisant l'image **kubia** et en faisant un mapping entre le port 8080 de la machine hote et du containeur

### Quelques mots sur le mapping de port
Quand on fait une commande docker, celle-ci est envoyée par le client docker au daemon docker, et c'est lui qui se chargera d'effectuer l'action en question.  
Sur Linux, le daemon tourne sur notre machine, mais sur windows ou mac, il tourne au sein d'une VM et pour y accéder, on va utliser dans ce cas l'IP de la VM.  
En faisant **-p 8080:8080**, on fait en réalité un mapping entre le port 8080 de notre machine(accessible de l'extérieur) et le port 8080 de notre conteneur, qui n'est accessible que par le daemon docker. Ainsi, après l'exécution de la commande précédente, pour accéder à notre conteneur on fera :   
>* Sur **Linux** : http://localhost:8080  
>* Sur **Windows ou Mac** : http://@IP-de-la-VM:8080

* `docker inspect kubia-container` : to have a low level informations about container kubia-container
* `docker exec -it kubia-container bash` : This will run bash inside the existing kubia-container container. About the option **-it** : If you leave out the first one, you can’t type any commands, and if you leave out the second one, the com-
mand prompt won’t be displayed and some commands will complain about the TERM variable not being set.

* `ps aux | grep app.js` : `ps aux` affiche tous les processus en cours d'exécution `|` permet de rediriger la sortie de la commande vers une autre commande, et `grep app.js` permet de chercher dans la sortie précédente les lignes contenant **app.js**. La commande **grep** est utile pour faire des recherches.
* `docker stop kubia-container` : to stop the container kubia-container
* `docker ps -a` : print all the container, those running and those that have been stopped
* `docker rm kubia-container` : to delete the container kubia-container
* `docker tag kubia cguimapi/kubia` : to add a new tag on an existing image
* `docker images | head` : lister les 10 dernières images
* `docker login` : pour se connecter à son compte
* `docker push cguimapi/kubia`
* `docker run -p 8080:8080 -d cguimapi/kubia`

## Notes importantes sur kubernates
* `kubectl get nodes` : list all the nodes
* `kubectl get nodes NODE_NAME` : return many informations about a node
* `alias k=kubectl` : pour definir des alias
* `kubectl expose rc kubia --type=LoadBalancer --name kubia-http`
* `kubectl scale rc kubia --replicas=3`
* `kubectl get pods -o wide`
* `kubectl describe pod nom-pod`

* `lsb_release -a` : to check the distribution version
* `hostnamectl --static set-hostname node1.k8s` : to set hostname to node1.k8s
* /etc/hosts  


## Deploy k8s on g5k
Start by reserving some nodes(3 in our case) : `oarsub -p ecotype -l host=3,walltime=4 -I`

### Master

1. disable swap temporaly 
`sudo-g5k swapoff -a`

2. Install Docker  
https://docs.docker.com/engine/install/debian/#install-using-the-repository

3. Install a CRI (cri-dockerd)
* `curl -LO https://github.com/Mirantis/cri-dockerd/releases/download/v0.3.17/cri-dockerd_0.3.17.3-0.debian-bullseye_amd64.deb`  

* `sudo dpkg -i cri-dockerd_0.3.17.3-0.debian-bullseye_amd64.deb`  
* `sudo systemctl daemon-reload`  

4. Install kubeadm, kubelet and kubectl

```bash
sudo apt-get update  

sudo apt-get install -y apt-transport-https ca-certificates curl gpg  

curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.33/deb/Release.key | sudo gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg

echo 'deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.33/deb/ /' | sudo tee /etc/apt/sources.list.d/kubernetes.list

sudo apt-get update

sudo apt-get install -y kubelet kubeadm kubectl

sudo apt-mark hold kubelet kubeadm kubectl

sudo systemctl enable --now kubelet
```

5. Set the hostname   
`sudo hostnamectl --static set-hostname master.k8s`

6. Configure name resolution for all the hosts
`sudo nano /etc/hosts` and add this(replace with correct ip address)  
172.16.193.43 master.k8s  
172.16.193.4 node1.k8s  
172.16.193.7 node2.k8s  

7. Create a config file to chose a cri(assuming that the file does'nt exist before the command)  
```bash
echo "
kind: InitConfiguration
apiVersion: kubeadm.k8s.io/v1beta4
localAPIEndpoint:
  advertiseAddress: 172.16.193.39  # Your desired address
  bindPort: 6443
nodeRegistration:
  criSocket: unix:///var/run/cri-dockerd.sock
--- 
kind: KubeletConfiguration
apiVersion: kubelet.config.k8s.io/v1beta1
cgroupDriver: systemd " >> kubeadm-config.yaml
```

8. Initialise the master  
`sudo kubeadm init --config kubeadm-config.yaml`  

9. Configure kubectl to work with non-root user
```bash
mkdir -p $HOME/.kube
sudo cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
sudo chown $(id -u):$(id -g) $HOME/.kube/config
```

10. Useful commands (reset kubeadm)
```bash
sudo kubeadm reset --cri-socket unix:///var/run/cri-dockerd.sock -f 
sudo rm -rf /etc/cni/net.d
sudo docker run --privileged --rm registry.k8s.io/kube-proxy:v1.33.0 sh -c "kube-proxy --cleanup && echo DONE"


python3 -m venv .venv
. .venv/bin/activate
```

### Add a Node to the cluster
1. Start by redo the step 1 to 6 (master) and replace the name master.k8s by node1.k8s

2. Add the node to the cluster
`sudo kubeadm join 172.16.193.42:6443 --token g9hsz9.d6p8k2neerlugnux 	--discovery-token-ca-cert-hash sha256:7809d9eab2a0f4566b81299e49dc2a3936e3a6625649e8fd8b8ed797f503190e   --cri-socket unix:///var/run/cri-dockerd.sock`

#### Last step : Deploy a Container Network Interface (CNI) based Pod network add-on so that your Pods can communicate with each other(on master node)
`kubectl apply -f https://reweave.azurewebsites.net/k8s/v1.33/net.yaml`

(Optional) Controlling your cluster from machines other than the control-plane node
```bash
scp root@<control-plane-host>:/etc/kubernetes/admin.conf .
kubectl --kubeconfig ./admin.conf get nodes
```

## Deploy Openwhisk on a kubernates cluster(all commands have to be done on a machine that have access to api-server)
1. Install helm
```bash
curl https://baltocdn.com/helm/signing.asc | gpg --dearmor | sudo tee /usr/share/keyrings/helm.gpg > /dev/null
sudo apt-get install apt-transport-https --yes
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/helm.gpg] https://baltocdn.com/helm/stable/debian/ all main" | sudo tee /etc/apt/sources.list.d/helm-stable-debian.list
sudo apt-get update
sudo apt-get install helm
```
2. define who can be invoker  and who can be core(have the core components of OWK)
```bash
kubectl label node node1.k8s openwhisk-role=core
kubectl label node node2.k8s openwhisk-role=invoker
``` 
3. Install local-path-provisioner (local stockage) and define as default 
```bash
kubectl apply -f https://raw.githubusercontent.com/rancher/local-path-provisioner/master/deploy/local-path-storage.yaml
kubectl patch storageclass local-path -p '{"metadata": {"annotations":{"storageclass.kubernetes.io/is-default-class":"true"}}}'
```

3. Deploying Released Charts from Helm Repository
```bash
echo "
whisk:
  ingress:
    type: NodePort
    apiHostName: node1.k8s
    apiHostPort: 31001
    useInternally: false
    apiHostUseSecure: false

persistence:
  enabled: true
  storageClass: "local-path"     # Assure la liaison des PVC

k8s:
  affinity:
    enabled: false               # Évite les erreurs de sélection de node
  toleration:
    enabled: false

nginx:
  httpsNodePort: 31001" >> mycluster.yaml

helm repo add openwhisk https://openwhisk.apache.org/charts
helm repo update
helm install owdev openwhisk/openwhisk -n openwhisk --create-namespace -f mycluster.yaml
```
4. Install wsk and set property
```bash
curl -L https://github.com/apache/openwhisk-cli/releases/download/1.2.0/OpenWhisk_CLI-1.2.0-linux-amd64.tgz -o wsk.tgz
sudo mv wsk /usr/local/bin/
wsk property set --apihost master.k8s:31001
wsk property set --auth 23bc46b1-71f6-4ed5-8c54-816aa4f8c502:123zO3xZCLrMN6v2BKK1dXYFpXlPkccOFqm12CdAsMgRU4VrNZ9lyGVCGuMDGIwP
```