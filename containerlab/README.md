# BGP Everywhere with EVPN Lab with Linux Clients

A simplified Arista EOS containerlab topology demonstrating a BGP Everywhere fabric and EVPN functionality with Linux VXLAN test endpoints. This lab provides a minimal EVPN setup with one shared VLAN across two ToR switches and two Linux clients for testing cross-fabric connectivity. The fabric employs "BGP Everywhere" (eBGP with unique private AS numbers per device), ECMP, and full mesh redundancy. eBGP was chosen over OSPF due to its improved scaling and limited control plane traffic; however, deployment is more intensive due to the scope of configuration required.

## Architecture
<img src="topology.clab.jpg" alt="Lab Topology" width="400">


```
                    [spine1]────────[spine2]
                      │  \           /   |
                      │                  |
                      │  /           \   │
                   [leaf1]────────────[leaf2]
                      │  \             / │
                   [tor1]──────────────[tor2]
                      │                  │
                  [client1]          [client2]
               192.168.100.10    192.168.100.20

```


**Full mesh connectivity:**
- **Spine-Leaf**: All spines connect to all leafs (4 links total)
- **Leaf-ToR**: All leafs connect to all ToRs (4 links total)  
- **Spine-Spine**: Redundant spine interconnect (1 link)
- **Leaf-Leaf**: Redundant leaf interconnect (1 link)

## Key Features

- **Single Shared VLAN**: VLAN 100 (VNI 10100) extended across both ToRs via EVPN
- **Redundant Full-Mesh Underlay**: Multi-path connectivity with ECMP load balancing
- **EVPN Route Reflection**: Spines act as EVPN route reflectors
- **Real Linux Endpoints**: Alpine containers for actual traffic generation/testing

## Network Configuration

### BGP AS Assignments & EVPN Roles
| Device | AS | Loopback | EVPN Role | Management IP |
|--------|----|---------|-----------| ------------- |
| spine1 | 65001 | 1.1.1.1/32 | Route Reflector | 172.20.20.11/24 |
| spine2 | 65002 | 2.2.2.2/32 | Route Reflector | 172.20.20.12/24 |
| leaf1  | 65003 | 3.3.3.3/32 | Transit | 172.20.20.21/24 |
| leaf2  | 65004 | 4.4.4.4/32 | Transit | 172.20.20.22/24 |
| tor1   | 65005 | 5.5.5.5/32 | VTEP | 172.20.20.31/24 |
| tor2   | 65006 | 6.6.6.6/32 | VTEP | 172.20.20.32/24 |

### EVPN VLAN Configuration
| Parameter | Value |
|-----------|-------|
| VLAN | 100 |
| VNI | 10100 |
| Route Target | 65000:100 |
| Network | 192.168.100.0/24 |
| Gateways | 192.168.100.1 (tor1), 192.168.100.2 (tor2) |

### Linux Clients
| Client | IP | Gateway | Connected To | Management IP |
|--------|----|---------| ------------ | ------------- |
| client1 | 192.168.100.10/24 | 192.168.100.1 | tor1:et3 | 172.20.20.41/24 |
| client2 | 192.168.100.20/24 | 192.168.100.2 | tor2:et3 | 172.20.20.42/24 |

## Quick Start

```bash
chmod +x deploy_and_verify.sh
./deploy_and_verify.sh
```

The script will:
1. Deploy the topology (120s convergence wait)
2. Verify BGP underlay and EVPN overlay
3. Test cross-EVPN client connectivity (client1 ↔ client2)
4. Offer optional detailed verification tests

## Key Verification Commands

```bash
# EVPN status
docker exec clab-arista-bgp-evpn-lab-tor1 Cli -c "show bgp evpn summary"

# EVPN routes
docker exec clab-arista-bgp-evpn-lab-tor1 Cli -c "show bgp evpn route-type mac-ip"

# VXLAN tunnels
docker exec clab-arista-bgp-evpn-lab-tor1 Cli -c "show vxlan vtep"

# Cross-EVPN connectivity test
docker exec clab-arista-bgp-evpn-lab-client1 ping -c 3 192.168.100.20

```

## Expected Results

**✓ Successful EVPN Operation:**
- client1 ↔ client2 connectivity with 0% packet loss
- Both clients can reach both gateways (192.168.100.1 and 192.168.100.2)
- EVPN Type 2 (MAC/IP) and Type 3 (IMET) routes present
- Active VXLAN tunnel between tor1 (5.5.5.5) and tor2 (6.6.6.6)

## Files

- `topology.clab.yml` - Containerlab topology definition
- `deploy_and_verify.sh` - Automated deployment and verification script  
- `cleanup.sh` - Forced cleanup script  
- `backup_topology.sh` - Backups any changes
- `README.md` - This documentation

## Prerequisites

- Containerlab, Docker, sudo access
- Arista cEOS image: `ceosimage:4.34.2F`

## Cleanup

```bash
sudo containerlab destroy -t topology.clab.yml --cleanup
```
OR
```
./cleanup.sh
```