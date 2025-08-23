from fastapi import FastAPI, Request, BackgroundTasks
import logging
from config import settings
from ticket.manager import ticket_manager
from link.analyzer import LinkAnalyzer

# Setup logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL))
logger = logging.getLogger(__name__)

app = FastAPI(title="Network Alert Receiver")

@app.post("/webhook/alertmanager")
async def webhook(request: Request, background_tasks: BackgroundTasks):
    """Handle alertmanager webhooks"""
    try:
        payload = await request.json()
        
        for alert in payload.get('alerts', []):
            link_id = LinkAnalyzer.extract_link_info(alert)
            if not link_id:
                continue  # Not a peering link, ignore
            
            await ticket_manager.process_alert(alert, link_id, background_tasks)
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error", "message": str(e)}

@app.get("/")
async def health():
    """Health check endpoint"""
    return {
        "status": "ok", 
        "active_tickets": ticket_manager.count_active_tickets(),
        "auto_close_hours": settings.AUTO_CLOSE_HOURS
    }

@app.get("/tickets")
async def get_tickets():
    """Show active tickets"""
    return ticket_manager.get_all_tickets()

@app.get("/test/{device}/{interface}")
async def test_link(device: str, interface: str, description: str = ""):
    """Test link ID generation"""
    fake_alert = {
        "labels": {
            "instance": device,
            "interface": interface,
            "ifAlias": description
        }
    }
    link_id = LinkAnalyzer.extract_link_info(fake_alert)
    return {
        "device": device, 
        "interface": interface, 
        "description": description, 
        "link_id": link_id
    }