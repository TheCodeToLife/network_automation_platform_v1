#!/bin/bash
# backup_topology.sh

BACKUP_DIR="./backups/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

# Backup existing topology if it exists
if [ -f "topology.yml" ]; then
    cp topology.yml "$BACKUP_DIR/topology.yml.bak"
    echo "Backed up existing topology to $BACKUP_DIR"
fi

# Save running configs if lab is deployed
if sudo containerlab inspect -t topology.yml &>/dev/null; then
    echo "Backing up running configurations..."
    for node in spine1 spine2 leaf1 leaf2; do
        docker exec clab-arista-bgp-evpn-lab-$node Cli -p 15 -c "show running-config" > "$BACKUP_DIR/$node-running.cfg"
    done
fi

echo "Backup complete in $BACKUP_DIR"
