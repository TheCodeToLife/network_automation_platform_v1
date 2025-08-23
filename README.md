# Arista + BGP Everywhere Containerlab Demo Leveraging Prometheus and FastAPI to Turn Link Outage Alerts into Jira Tickets.

This project demonstrates a network topology using Arista EOS (CEOS) devices in Containerlab. It includes BGP Everywhere for routing, SNMP Exporter for metrics collection, Prometheus + Alertmanager for monitoring/hooking, Grafana for visualization, and a custom FastAPI application to automate link down notifications and ticketing -- a simulated production monitoring stack even with asyncio! The program incorporates deduplication to prevent duplicate tickets for the same link issue from remote peers, and some forethought for scalability in production environments: modularity could easily facilitate Kubernetes, Redis caching, and Postgres for scaling (although needs improvement). 

The topology consists of spine switches (spine1, spine2), leaf switches (leaf1, leaf2), ToR switches (tor1, tor2) in a full mesh. The linux hosts (client1, client2) are single-homed to each ToR. Each device runs a customized EOS configuration with features enabled such as SNMP, BGP Everywhere, and VXLAN+EVPN connecting client1 and client2. 

The FastAPI application listens on port 8000 and provides an API endpoint for Alertmanager. Alertmanager calls the FastAPI which in turn calls Jira Free-tier Cloud ticketing's API to make link down tickets. It ensuring no duplicate tickets are created for the same issue and even auto-closes after a set amount of time if the issue was resolved. This application can be extended or integrated with real ticketing systems in production scenarios, but of course some things would need to be reevaluated and made more robust. 

This setup is designed as a 48-hour demo, **leveraging AI assistance** as a force multiplier to enhance efficiency and effectiveness in such a short period. Any code comments, nits, or suggestions are welcome! 

To run this demo:
1. Ensure you have Containerlab installed (`curl -sL https://containerlab.dev/setup | sudo -E bash -s "all"`). Check you have `cEOS-lab-4.34.2F.tar.xz` downloaded (MD5 e364a9b0c1c405a913a027acda6942a5) and prepared for use in clab: `docker image import cEOS64-lab-4.34.2F.tar ceosimage:4.34.2F`.
2. Run `./containerlab/deploy_and_start.sh` to start the containerlab simulation. It will prompt you to run automatic verification steps polling BGP, EVPN, RIBs, and even pings across remote VXLAN clients. 
3. Add your credentials for your cloud project in Jira to `monitoring/fastapi/.env`.
4. Run the docker-compose yml in the monitoring directory: `docker-compose up -d` 
5. Check health:

    **Prometheus web UI and API**

    - `curl -f http://localhost:9090/-/healthy`
    - `curl -f http://localhost:9090/-/ready`

    **Grafana web UI**

    - `curl -f http://localhost:3000/`

    **Alertmanager web UI**

    - Navigate to `http://localhost:9090/alerts` and check "alerts". There should be a "InterfaceDown" alert rule present.

    **FastAPI Webhook endpoint**

    - `curl -f http://localhost:8000` 

6. Trigger a link down and monitor for ticket creation:
    - `$ docker compose logs -f`
    - `$ ssh admin@172.20.20.11`(spine1, admin pw)
    - `# enable`
    - `# configure interface Et1`
    - `# shutdown`
    - Watch docker compose logs for webhook calls (will take 30 seconds as configured)
    - Verify ticket creation. 

7. Visit grafana `http://localhost:3000` and import `grafana/dashboards/network-monitoring-dash.json`, or view `network-monitoring-dash.png` (demo). 

Access the FastAPI application at http://localhost:8000/docs for documentation and testing endpoints.

For more information, refer to the [Containerlab documentation](https://containerlab.io) and the [BGP Everywhere example](https://blog.ipspace.net/2024/10/evpn-designs-ebgp/).