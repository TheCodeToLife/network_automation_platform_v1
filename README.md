# Arista + BGP Everywhere Containerlab Demo Leveraging Prometheus and FastAPI to Turn Link Outage Alerts into Jira Tickets.

This short demo creates a full end-to-end network stack demonstrating the power of generative AI in experienced hands. Containerlab is an emerging technology used to deploy digital twin networks like the one used in this lab. Arista cEOS containers were deployed in a spine-leaf eBGP fabric with client-to-client peerings over VXLAN and EVPN. 

Although not hands-free, this showcases how generative AI can be used to make a digital twin or production network template which can then be revised and molded by experienced engineers in a fraction of the time it used to take. Even mechanisms to scale out in prod and alert deduplication logic have been added. 

The details and jargon: For observability, telemetry was fed to Prometheus by snmp exporter where thresholds were set in alertmanager and PromQL. A Python FastAPI stack ingests alert hooks generating tickets in a free tier Jira Cloud project when something fails.  

The program incorporates deduplication to prevent redundant tickets for the same issue (even when coming from remote peers) as well as auto-closure. These are critical details learned from production experience drastically enhancing signal-to-noise and efficiency. Forethought for scalability in production environments included asyncio for multiple concurrent network devices, and integrated modularity to easily facilitate Kubernetes, Redis caching, and Postgres. Of course, this is a demo... a production environment would dictate a more robust implementation.  

For detailed containerlab and topology information, see `containerlab/README.md`

For detail FastAPI and workflow information, see `monitoring/fastapi/README.md`

Any code comments, nits, or suggestions are welcome! 

To run this demo:
1. Ensure you have Containerlab installed (`curl -sL https://containerlab.dev/setup | sudo -E bash -s "all"`). Check you have `cEOS-lab-4.34.2F.tar.xz` downloaded (MD5 e364a9b0c1c405a913a027acda6942a5) and prepared for use in clab: `docker image import cEOS64-lab-4.34.2F.tar ceosimage:4.34.2F`.
2. Update your `/etc/hosts`:
    ```
    sudo sh -c 'grep -q "^#network-automation-platform in clab$" /etc/hosts || sudo cat >>/etc/hosts <<EOF
    #network-automation-platform in clab
    172.20.20.11 spine1
    172.20.20.22 leaf2
    172.20.20.21 leaf1
    172.20.20.42 client2
    172.20.20.41 client1
    172.20.20.32 tor2
    172.20.20.31 tor1
    172.20.20.12 spine2
    EOF'
    ```
3. Run `./containerlab/deploy_and_start.sh` to start the containerlab simulation. It will prompt you to run automatic verification steps polling BGP, EVPN, RIBs, and even pings across remote VXLAN clients. 
4. Add your credentials for your cloud project in Jira to `monitoring/fastapi/.env`.
5. Run the docker-compose yml in the monitoring directory: `docker-compose up -d` 
6. Check health:

    **Prometheus web UI and API**

    - `curl -f http://localhost:9090/-/healthy`
    - `curl -f http://localhost:9090/-/ready`

    **Grafana web UI**

    - `curl -f http://localhost:3000/`

    **Alertmanager web UI**

    - Navigate to `http://localhost:9090/alerts` and check "alerts". There should be a "InterfaceDown" alert rule present.

    **FastAPI Webhook endpoint**

    - `curl -f http://localhost:8000` 
76. Trigger a link down and monitor for ticket creation:
    - `$ docker compose logs -f`
    - `$ ssh admin@spine1`(admin/admin)
    - `# enable`
    - `# configure interface Et1`
    - `# shutdown`
    - Watch docker compose logs for webhook calls (will take 30 seconds as configured)
    - Verify ticket creation. 

7. Visit grafana `http://localhost:3000` and import `grafana/dashboards/network-monitoring-dash.json`, or view `network-monitoring-dash.png` (demo). 

Access the FastAPI application at http://localhost:8000/docs for documentation and testing endpoints.

For more information, refer to the [Containerlab documentation](https://containerlab.io) and the [BGP Everywhere example](https://blog.ipspace.net/2024/10/evpn-designs-ebgp/).