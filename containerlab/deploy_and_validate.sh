#!/bin/bash
# deploy_and_verify.sh - Simplified BGP EVPN Lab with Two Linux Clients

echo "Deploying simplified BGP EVPN topology with two Linux clients..."

# Try to deploy normally first
deploy_output=$(sudo containerlab deploy -t topology.clab.yml 2>&1)
deploy_exit_code=$?

# Check if deployment failed due to existing containers
if [ $deploy_exit_code -ne 0 ] && echo "$deploy_output" | grep -q "already exist"; then
    echo ""
    echo "ERROR: Containers already exist!"
    echo "$deploy_output"
    echo ""
    echo "Options:"
    echo "1) Reconfigure and redeploy (destroys existing containers)"
    echo "2) Skip deployment and proceed with verification"
    echo "3) Exit script"
    echo ""
    
    while true; do
        read -p "Please select an option (1/2/3): " choice
        case $choice in
            1)
                echo ""
                echo "Destroying existing containers and redeploying..."
                sudo containerlab destroy -t topology.clab.yml --cleanup
                echo ""
                echo "Deploying with fresh containers..."
                sudo containerlab deploy -t topology.clab.yml
                if [ $? -eq 0 ]; then
                    echo "Deployment successful!"
                    deployment_occurred=true
                else
                    echo "Deployment failed!"
                    exit 1
                fi
                break
                ;;
            2)
                echo ""
                echo "Skipping deployment, proceeding with verification of existing containers..."
                deployment_occurred=false
                break
                ;;
            3)
                echo "Exiting script."
                exit 0
                ;;
            *)
                echo "Invalid option. Please enter 1, 2, or 3."
                ;;
        esac
    done
elif [ $deploy_exit_code -ne 0 ]; then
    # Other deployment error
    echo "Deployment failed with unexpected error:"
    echo "$deploy_output"
    exit 1
else
    # Successful deployment
    echo "Deployment successful!"
    deployment_occurred=true
fi

# Only wait for boot if we just deployed
if [ "$deployment_occurred" = true ]; then
    echo ""
    echo "Waiting for nodes to boot and BGP EVPN to converge (120 seconds)..."
    sleep 120
else
    echo ""
    echo "Using existing containers, waiting 30 seconds for any BGP EVPN settling..."
    sleep 30
fi

echo ""
echo "Verifying simplified BGP EVPN topology with two Linux clients..."

# Function to check if container exists
check_container() {
    local node=$1
    if ! docker ps --format "table {{.Names}}" | grep -q "clab-arista-bgp-evpn-lab-$node"; then
        echo "ERROR: Container clab-arista-bgp-evpn-lab-$node is not running!"
        return 1
    fi
    return 0
}

# Function to execute commands on Arista nodes
exec_arista_cmd() {
    local node=$1
    local cmd=$2
    docker exec clab-arista-bgp-evpn-lab-$node Cli -p 15 -c "$cmd" 2>/dev/null
}

# Function to execute commands on Linux nodes
exec_linux_cmd() {
    local node=$1
    local cmd=$2
    docker exec clab-arista-bgp-evpn-lab-$node $cmd 2>/dev/null
}

# Function to test Linux ping with proper failure detection
test_linux_ping() {
    local source=$1
    local dest_ip=$2
    local desc=$3
    
    echo -n "$desc: "
    
    # Execute ping and capture both stdout and stderr, plus exit code
    ping_output=$(exec_linux_cmd $source "ping -c 3 -W 2 $dest_ip" 2>&1)
    ping_exit_code=$?
    
    # Check for successful ping by looking for 0% packet loss AND exit code 0
    if [ $ping_exit_code -eq 0 ] && echo "$ping_output" | grep -q "0% packet loss"; then
        success_line=$(echo "$ping_output" | grep "packet loss")
        echo "✓ SUCCESS: $success_line"
        return 0
    else
        # Check for specific failure patterns
        if echo "$ping_output" | grep -q "100% packet loss"; then
            echo "✗ FAILED: 100% packet loss"
        elif echo "$ping_output" | grep -q "Network unreachable"; then
            echo "✗ FAILED: Network unreachable"
        elif echo "$ping_output" | grep -q "Host unreachable"; then
            echo "✗ FAILED: Host unreachable"
        elif echo "$ping_output" | grep -q "No route to host"; then
            echo "✗ FAILED: No route to host"
        elif [ $ping_exit_code -ne 0 ]; then
            echo "✗ FAILED: Command failed (exit code: $ping_exit_code)"
        else
            echo "✗ FAILED: Unknown ping failure"
        fi
        return 1
    fi
}

# Function to test Arista ping with proper failure detection - FIXED
test_arista_ping() {
    local source=$1
    local dest_ip=$2
    local desc=$3
    
    echo -n "$desc: "
    
    # Execute ping and capture output
    ping_output=$(exec_arista_cmd $source "ping $dest_ip repeat 3" 2>&1)
    ping_exit_code=$?
    
    # Debug: Show actual ping output (remove this line after testing)
    # echo "DEBUG: ping output: $ping_output" >&2
    
    # Arista ping success patterns - check for multiple possible success indicators
    if echo "$ping_output" | grep -E "(Success rate is 100|3 packets transmitted, 3 received|3 received, 0% packet loss)" >/dev/null; then
        # Extract the relevant success line
        if echo "$ping_output" | grep -q "Success rate"; then
            success_line=$(echo "$ping_output" | grep "Success rate")
            echo "✓ SUCCESS: $success_line"
        elif echo "$ping_output" | grep -q "packets transmitted"; then
            success_line=$(echo "$ping_output" | grep -E "(packets transmitted|packet loss)")
            echo "✓ SUCCESS: $success_line"
        else
            echo "✓ SUCCESS: Ping completed successfully"
        fi
        return 0
    elif echo "$ping_output" | grep -E "Success rate is [1-9][0-9]" >/dev/null; then
        # Partial success (not 100% but not 0%)
        success_line=$(echo "$ping_output" | grep "Success rate")
        echo "⚠ PARTIAL: $success_line"
        return 1
    elif echo "$ping_output" | grep -E "(Success rate is 0|100% packet loss|0 received)" >/dev/null; then
        # Complete failure
        echo "✗ FAILED: No packets received"
        return 1
    elif echo "$ping_output" | grep -E "(Destination unreachable|Network unreachable|Host unreachable)" >/dev/null; then
        # Network unreachable
        echo "✗ FAILED: Network/Host unreachable"
        return 1
    elif [ $ping_exit_code -ne 0 ]; then
        # Command failed to execute
        echo "✗ FAILED: Command execution error (exit code: $ping_exit_code)"
        return 1
    elif [ -z "$ping_output" ]; then
        # No output at all
        echo "✗ FAILED: No ping output received"
        return 1
    else
        # Unknown output format - show first line for debugging
        first_line=$(echo "$ping_output" | head -1)
        echo "✗ FAILED: Unknown response format: $first_line"
        return 1
    fi
}

# Function to check BGP on Arista nodes
check_bgp() {
    local node=$1
    echo "=== $node BGP Status ==="
    
    if ! check_container $node; then
        return 1
    fi
    
    # Get BGP summary
    echo "BGP Summary:"
    if ! exec_arista_cmd $node "show ip bgp sum"; then
        echo "ERROR: Failed to get BGP summary for $node"
    fi
    
    echo ""
    echo "BGP IPv4 Routes:"
    if ! exec_arista_cmd $node "show ip bgp"; then
        echo "ERROR: Failed to get BGP routes for $node"
    fi
}

# Function to check EVPN on ToR nodes
check_evpn() {
    local node=$1
    echo "=== $node EVPN Status ==="
    
    if ! check_container $node; then
        return 1
    fi
    
    # Check EVPN summary
    echo "EVPN Summary:"
    if ! exec_arista_cmd $node "show bgp evpn summary"; then
        echo "ERROR: Failed to get EVPN summary for $node"
    fi
    
    echo ""
    echo "EVPN Routes:"
    if ! exec_arista_cmd $node "show bgp evpn"; then
        echo "ERROR: Failed to get EVPN routes for $node"
    fi
    
    echo ""
    echo "VXLAN VTEP Status:"
    if ! exec_arista_cmd $node "show vxlan vtep"; then
        echo "ERROR: Failed to get VXLAN VTEP status for $node"
    fi
    
    echo ""
    echo "VXLAN VNI 10100 Status:"
    if ! exec_arista_cmd $node "show vxlan vni"; then
        echo "ERROR: Failed to get VXLAN VNI status for $node"
    fi
    
    echo ""
    echo "MAC Address Table for VLAN 100:"
    if ! exec_arista_cmd $node "show mac address-table vlan 100"; then
        echo "ERROR: Failed to get MAC address table for $node"
    fi
}

# Function to check VLAN 100 configuration
check_vlan() {
    local node=$1
    echo "=== $node VLAN 100 Configuration ==="
    
    if ! check_container $node; then
        return 1
    fi
    
    echo "VLAN 100 Status:"
    if ! exec_arista_cmd $node "show vlan 100"; then
        echo "ERROR: Failed to get VLAN 100 info for $node"
    fi
    
    echo ""
    echo "VLAN 100 Interface:"
    if ! exec_arista_cmd $node "show ip interface vlan 100"; then
        echo "ERROR: Failed to get VLAN 100 interface status for $node"
    fi
}

# Function to check Linux client configuration
check_linux_client() {
    local node=$1
    echo "=== $node Linux Client Status ==="
    
    if ! check_container $node; then
        return 1
    fi
    
    echo "IP Configuration:"
    if ! exec_linux_cmd $node "ip addr show eth1"; then
        echo "ERROR: Failed to get IP configuration for $node"
    fi
    
    echo ""
    echo "Routing Table:"
    if ! exec_linux_cmd $node "ip route show"; then
        echo "ERROR: Failed to get routing table for $node"
    fi
    
    echo ""
    echo "ARP Table:"
    if ! exec_linux_cmd $node "ip neigh show"; then
        echo "ERROR: Failed to get ARP table for $node"
    fi
}

echo "=== BGP Underlay Verification ==="
echo ""
# Check BGP on all Arista nodes
for node in spine1 spine2 leaf1 leaf2 tor1 tor2; do
    check_bgp $node
    echo ""
    echo "----------------------------------------"
    echo ""
done

echo "=== EVPN Overlay Verification ==="
echo ""
# Check EVPN specifically on ToR nodes (VTEP endpoints)
for node in tor1 tor2; do
    check_evpn $node
    echo ""
    echo "----------------------------------------"
    echo ""
done

echo "=== VLAN 100 Configuration Verification ==="
echo ""
# Check VLAN 100 configuration on ToR nodes
for node in tor1 tor2; do
    check_vlan $node
    echo ""
    echo "----------------------------------------"
    echo ""
done

echo "=== Linux Client Verification ==="
echo ""
# Check Linux client configuration
for node in client1 client2; do
    check_linux_client $node
    echo ""
    echo "----------------------------------------"
    echo ""
done

echo "BGP EVPN with Linux clients verification complete!"

# Core EVPN functionality test
echo ""
echo "=== Core EVPN Functionality Test ==="
echo ""

# Test cross-EVPN connectivity
evpn_test1_passed=false
evpn_test2_passed=false

if test_linux_ping client1 192.168.100.20 "client1 (192.168.100.10) -> client2 (192.168.100.20)"; then
    evpn_test1_passed=true
fi

echo ""

if test_linux_ping client2 192.168.100.10 "client2 (192.168.100.20) -> client1 (192.168.100.10)"; then
    evpn_test2_passed=true
fi

# Determine if EVPN is working
if [ "$evpn_test1_passed" = true ] && [ "$evpn_test2_passed" = true ]; then
    evpn_working=true
    echo ""
    echo "🎉 EVPN FABRIC IS WORKING! Both directions successful."
elif [ "$evpn_test1_passed" = true ] || [ "$evpn_test2_passed" = true ]; then
    evpn_working=false
    echo ""
    echo "⚠ EVPN PARTIALLY WORKING: Only one direction successful."
else
    evpn_working=false
    echo ""
    echo "❌ EVPN FABRIC FAILED: No connectivity between clients."
fi

# Optional detailed tests
if [ "$evpn_working" = true ]; then
    echo ""
    read -p "Would you like to run detailed verification tests? (y/n): " detailed_tests
    if [[ $detailed_tests =~ ^[Yy]$ ]]; then
        
        echo ""
        echo "=== Gateway Connectivity Tests ==="
        test_linux_ping client1 192.168.100.1 "client1 -> tor1 gateway (192.168.100.1)"
        test_linux_ping client1 192.168.100.2 "client1 -> tor2 gateway (192.168.100.2)"
        test_linux_ping client2 192.168.100.1 "client2 -> tor1 gateway (192.168.100.1)"
        test_linux_ping client2 192.168.100.2 "client2 -> tor2 gateway (192.168.100.2)"
        
        echo ""
        echo "=== Underlay Connectivity Tests ==="
        test_arista_ping tor1 6.6.6.6 "tor1 -> tor2 underlay (6.6.6.6)"
        test_arista_ping tor2 5.5.5.5 "tor2 -> tor1 underlay (5.5.5.5)"
        
        echo ""
        echo "=== EVPN Route Verification ==="
        echo "--- EVPN Type 2 (MAC/IP) Routes ---"
        for node in tor1 tor2; do
            echo "$node EVPN Type 2 routes:"
            exec_arista_cmd $node "show bgp evpn route-type mac-ip" || echo "Failed to get EVPN Type 2 routes for $node"
            echo ""
        done
        
        echo "--- EVPN Type 3 (IMET) Routes ---"
        for node in tor1 tor2; do
            echo "$node EVPN Type 3 routes:"
            exec_arista_cmd $node "show bgp evpn route-type imet" || echo "Failed to get EVPN Type 3 routes for $node"
            echo ""
        done
        
        echo "=== VXLAN Flood Lists ==="
        echo "tor1 flood list:"
        exec_arista_cmd tor1 "show vxlan flood vtep" || echo "Failed to get flood list for tor1"
        echo ""
        echo "tor2 flood list:"
        exec_arista_cmd tor2 "show vxlan flood vtep" || echo "Failed to get flood list for tor2"
        echo ""
    fi
else
    echo ""
    echo "=== EVPN Troubleshooting Information ==="
    echo "EVPN connectivity failed. Checking potential issues..."
    
    echo ""
    echo "--- Client Basic Connectivity ---"
    test_linux_ping client1 192.168.100.1 "client1 -> local gateway (tor1)"
    test_linux_ping client2 192.168.100.2 "client2 -> local gateway (tor2)"
    
    echo ""
    echo "--- BGP EVPN Neighbor States ---"
    for node in tor1 tor2; do
        echo "$node EVPN neighbors:"
        exec_arista_cmd $node "show bgp evpn summary" || echo "Failed to get EVPN summary for $node"
        echo ""
    done
    
    echo "--- VXLAN Interface Status ---"
    for node in tor1 tor2; do
        echo "$node VXLAN interface:"
        exec_arista_cmd $node "show interface vxlan1" || echo "Failed to get VXLAN interface for $node"
        echo ""
    done
    
    echo "--- Underlay Connectivity ---"
    test_arista_ping tor1 6.6.6.6 "tor1 -> tor2 underlay (6.6.6.6)"
    test_arista_ping tor2 5.5.5.5 "tor2 -> tor1 underlay (5.5.5.5)"
    
    echo ""
    echo "--- EVPN Route Check ---"
    echo "tor1 EVPN routes:"
    exec_arista_cmd tor1 "show bgp evpn | include VNI" || echo "Failed to get EVPN routes for tor1"
    echo ""
    echo "tor2 EVPN routes:"
    exec_arista_cmd tor2 "show bgp evpn | include VNI" || echo "Failed to get EVPN routes for tor2"
fi

echo ""
echo "=== Lab Summary ==="
echo "Lab name: arista-bgp-evpn-lab"
echo "Management network: 172.20.20.0/24"
echo ""
echo "BGP AS assignments:"
echo "  spine1: AS 65001 (1.1.1.1) - EVPN Route Reflector"
echo "  spine2: AS 65002 (2.2.2.2) - EVPN Route Reflector"
echo "  leaf1:  AS 65003 (3.3.3.3) - EVPN Transit"
echo "  leaf2:  AS 65004 (4.4.4.4) - EVPN Transit"
echo "  tor1:   AS 65005 (5.5.5.5) - EVPN VTEP"
echo "  tor2:   AS 65006 (6.6.6.6) - EVPN VTEP"
echo ""
echo "EVPN Configuration:"
echo "  VLAN 100: VNI 10100, RT 65000:100"
echo "  Network: 192.168.100.0/24"
echo "  Gateway tor1: 192.168.100.1"
echo "  Gateway tor2: 192.168.100.2"
echo ""
echo "Linux Clients:"
echo "  client1: 192.168.100.10/24 -> tor1:et3"
echo "  client2: 192.168.100.20/24 -> tor2:et3"
echo ""
if [ "$evpn_working" = true ]; then
    echo "✓ EVPN Status: WORKING - Clients can communicate across EVPN fabric"
else
    echo "✗ EVPN Status: FAILED - Review troubleshooting information above"
fi
echo ""
echo "Verification complete!"