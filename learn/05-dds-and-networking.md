# 5. DDS, domains and networking

## The idea

ROS 2 has no central server. (ROS 1 had `roscore`.) Nodes find each other through **DDS** (Data Distribution Service), an industry standard for publish-subscribe networking. ROS 2 can use several DDS implementations through a plug-in layer called the **RMW** (ROS middleware). We use **CycloneDDS**:

```bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
```

How discovery works:
1. Each ROS process announces itself and its nodes, normally by UDP **multicast** on the local network. (In Humble one process is one DDS "participant", however many nodes it holds.)
2. Nodes that hear each other exchange their lists of topics, types and QoS.
3. A publisher and a subscriber with the same topic, the same type and compatible QoS connect **directly**, peer to peer.

The **domain ID** (`ROS_DOMAIN_ID=42`) separates ROS systems on the same network. Nodes only see nodes in the same domain. The domain also picks the UDP ports DDS uses.

## Why we configure CycloneDDS by hand

Multicast over Wi-Fi is unreliable. Many access points drop or rate-limit it, and a machine with several network interfaces may announce itself on the wrong one. So each side has a `cyclonedds.xml` that:
- **binds one interface:** `wlan0` on the TX2, `enp7s0` on the workstation;
- **lists the other machine as a unicast peer**, so discovery still works where multicast is dropped. CycloneDDS also still multicasts where it can.

```xml
<!-- ugv02/cyclonedds.xml (TX2) -->
<NetworkInterface name="wlan0" .../>
<Peer address="192.168.1.10"/>        <!-- the workstation -->

<!-- workstation/cyclonedds.xml -->
<NetworkInterface name="enp7s0" .../>
<Peer address="192.168.1.107"/>       <!-- the TX2 -->
```

`CYCLONEDDS_URI=file:///.../cyclonedds.xml` tells CycloneDDS where the file is. The run scripts pass all three variables (`RMW_IMPLEMENTATION`, `ROS_DOMAIN_ID`, `CYCLONEDDS_URI`) into the containers with `-e`. If an IP changes, update both files: see root README step 0.

**Host networking** (`--net=host` / `--network host`) matters. A container normally gets its own private network, and DDS traffic would then be stuck behind NAT. With host networking, the container uses the machine's real interfaces.

## Where it is in this repo

`ugv02/cyclonedds.xml`, `workstation/cyclonedds.xml`, `ugv02/run_rover.sh`, `workstation/run_rviz.sh`.

## Try it

```bash
printenv | grep -E "RMW|ROS_DOMAIN|CYCLONE"        # on both machines, inside the containers
ros2 node list                                     # on the workstation: should list the TX2's nodes
ros2 doctor --report | grep -A3 -i "network\|middleware"
```

Experiments to try, then undo:
- **Change the domain:** in a workstation shell, run `export ROS_DOMAIN_ID=43`, then `ros2 node list`. You see nothing, because you're now on another "network". Set it back to 42.
- **Watch the traffic:** on the TX2 host, `sudo tcpdump -i wlan0 -c 20 udp and host 192.168.1.10` shows the DDS packets to the workstation.
- **Compare bandwidth:** `ros2 topic bw /scan` and `ros2 topic bw /odom/wheel`. Wi-Fi bandwidth becomes the limit once cameras arrive.

## Check yourself

- Two people run ROS 2 on the same office Wi-Fi with the default domain 0. What happens? (They see and can command each other's robots. That's one reason to choose a domain ID.)
- The workstation also has Wi-Fi (`wlp4s0`). Why does its `cyclonedds.xml` name `enp7s0`? (Its `192.168.1.10` address is on the wired port, and that's the address the TX2 sends to.)
