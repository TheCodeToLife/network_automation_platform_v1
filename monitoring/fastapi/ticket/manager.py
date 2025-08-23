# This was made as its own module such that it could easily modified with PostgreSQL + Redis for a bonafide scalable deployment. 
import logging
import asyncio
from datetime import datetime
from typing import Dict, Any
from jira_service.client import jira_client
from config import settings

logger = logging.getLogger(__name__)

class TicketManager:
    """Manage tickets and their lifecycle"""
    
    def __init__(self):
        # Simple alert tracking: link_id -> ticket info
        self.active_tickets: Dict[str, Dict] = {}
    
    async def process_alert(self, alert: Dict[str, Any], link_id: str, background_tasks):
        """Process a single alert for a specific link"""
        status = alert.get('status', 'unknown')
        labels = alert.get('labels', {})
        device = labels.get('instance', 'unknown')
        interface = labels.get('interface', 'unknown')
        
        logger.info(f"Processing {link_id}: {status} from {device}:{interface}")
        
        if status == 'firing':
            await self._handle_firing_alert(link_id, device, interface)
        elif status == 'resolved':
            await self._handle_resolved_alert(link_id, device, interface, background_tasks)
    
    async def _handle_firing_alert(self, link_id: str, device: str, interface: str):
        """Handle a firing alert"""
        if link_id in self.active_tickets:
            # Update existing ticket
            ticket_key = self.active_tickets[link_id]['ticket_key']
            message = f"Alert firing again from {device}:{interface} at {datetime.utcnow()}"
            jira_client.add_comment(ticket_key, message)
            self.active_tickets[link_id]['status'] = 'firing'
        else:
            # Create new ticket
            ticket_key = jira_client.create_ticket(link_id, device, interface)
            if ticket_key:
                self.active_tickets[link_id] = {
                    'ticket_key': ticket_key,
                    'status': 'firing',
                    'created': datetime.utcnow()
                }
    
    async def _handle_resolved_alert(self, link_id: str, device: str, interface: str, background_tasks):
        """Handle a resolved alert"""
        if link_id in self.active_tickets:
            ticket_key = self.active_tickets[link_id]['ticket_key']
            message = f"✅ Link resolved from {device}:{interface} at {datetime.utcnow()}. Will auto-close in {settings.AUTO_CLOSE_HOURS}h if no new alerts."
            jira_client.add_comment(ticket_key, message)
            self.active_tickets[link_id]['status'] = 'resolved'
            
            # Start auto-close timer
            background_tasks.add_task(self._auto_close_timer, link_id, ticket_key)
    
    async def _auto_close_timer(self, link_id: str, ticket_key: str):
        """Wait and auto-close ticket if still resolved"""
        await asyncio.sleep(settings.AUTO_CLOSE_HOURS * 60 * 60)
        
        if link_id in self.active_tickets and self.active_tickets[link_id]['status'] == 'resolved':
            if jira_client.close_ticket(ticket_key):
                del self.active_tickets[link_id]
                logger.info(f"Auto-closed {ticket_key} for link {link_id}")
    
    def count_active_tickets(self) -> int:
        """Get count of active tickets"""
        return len(self.active_tickets)
    
    def get_all_tickets(self) -> Dict[str, Dict]:
        """Get all active tickets with formatted output"""
        result = {}
        for link_id, info in self.active_tickets.items():
            result[link_id] = {
                "ticket_key": info["ticket_key"],
                "status": info["status"],
                "created": info["created"].isoformat()
            }
        return result

# Global instance
ticket_manager = TicketManager()