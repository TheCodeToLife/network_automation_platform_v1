import logging
from jira import JIRA  # This now works since no naming conflict
from datetime import datetime
from typing import Optional
from config import settings

logger = logging.getLogger(__name__)

class JiraClient:
    def __init__(self):
        self.client: Optional[JIRA] = None
        self._initialize()
    
    def _initialize(self):
        """Initialize Jira client"""
        try:
            self.client = JIRA(
                server=settings.JIRA_SERVER,
                basic_auth=(settings.JIRA_USERNAME, settings.JIRA_API_TOKEN)
            )
            logger.info("Jira client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Jira client: {e}")
            self.client = None
    
    @property
    def is_available(self) -> bool:
        """Check if Jira client is available"""
        return self.client is not None
    
    def create_ticket(self, link_id: str, device: str, interface: str) -> Optional[str]:
        """Create a new Jira ticket for the link"""
        if not self.client:
            logger.error("Jira client not available")
            return None
        
        try:
            # Parse link ID back to get both endpoints
            parts = link_id.split('--')
            endpoint1 = parts[0]
            endpoint2 = parts[1]
            
            summary = f"Peering Link Down: {endpoint1} <-> {endpoint2}"
            description = f"""
Peering Link Alert

Link: {endpoint1} <-> {endpoint2}
Status: DOWN
Reported by: {device}:{interface}
Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC

This ticket tracks the entire peering link.
"""
            
            issue = {
                'project': {'key': settings.JIRA_PROJECT_KEY},
                'summary': summary,
                'description': description,
                'issuetype': {'name': 'Task'},
                'priority': {'name': 'High'}
            }
            
            ticket = self.client.create_issue(fields=issue)
            logger.info(f"Created ticket {ticket.key} for link {link_id}")
            return ticket.key
            
        except Exception as e:
            logger.error(f"Failed to create ticket: {e}")
            return None
    
    def add_comment(self, ticket_key: str, message: str) -> bool:
        """Add comment to ticket"""
        if not self.client:
            logger.error("Jira client not available")
            return False
        
        try:
            self.client.add_comment(ticket_key, message)
            logger.info(f"Added comment to {ticket_key}")
            return True
        except Exception as e:
            logger.error(f"Failed to add comment to {ticket_key}: {e}")
            return False
    
    def close_ticket(self, ticket_key: str) -> bool:
        """Close the ticket"""
        if not self.client:
            logger.error("Jira client not available")
            return False
        
        try:
            # Add final comment
            close_message = f"Auto-closed: No alerts for {settings.AUTO_CLOSE_HOURS} hours. Closed at {datetime.utcnow()}"
            self.client.add_comment(ticket_key, close_message)
            
            # Find close transition
            transitions = self.client.transitions(ticket_key)
            for transition in transitions:
                if transition['name'].lower() in ['done', 'closed', 'resolved']:
                    self.client.transition_issue(ticket_key, transition['id'])
                    logger.info(f"Closed ticket {ticket_key}")
                    return True
            
            logger.warning(f"No close transition found for {ticket_key}")
            return False
                    
        except Exception as e:
            logger.error(f"Failed to close ticket {ticket_key}: {e}")
            return False

# Global instance
jira_client = JiraClient()