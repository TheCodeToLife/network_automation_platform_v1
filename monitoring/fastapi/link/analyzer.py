# link/analyzer.py
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class LinkAnalyzer:
    """Analyze network links and generate canonical IDs"""
    
    @staticmethod
    def extract_link_info(alert) -> Optional[str]:
        """
        Extract link information and return a canonical link ID.
        Returns None if this isn't a peering link.
        """
        labels = alert.get('labels', {})
        annotations = alert.get('annotations', {})
        
        device = labels.get('instance', '').lower()
        interface = labels.get('interface', '').lower()
        
        # Get description from various fields
        description = (
            annotations.get('interface_description', '') or
            annotations.get('description', '') or
            labels.get('description', '') or
            labels.get('ifAlias', '')
        ).lower()
        
        logger.info(f"Analyzing: {device}:{interface} desc='{description}'")
        
        # Look for peering pattern: to_device_interface or to-device-interface
        # Updated regex to include hyphens, dots, and more interface characters
        match = re.search(r'to[_-]([a-z0-9-]+)[_-]([a-z0-9/.-]+)', description)
        if not match:
            logger.info("No peering pattern found")
            return None
        
        peer_device = match.group(1)
        peer_interface = match.group(2)
        
        # Create canonical link ID by sorting the two endpoints
        endpoint1 = f"{device}:{interface}"
        endpoint2 = f"{peer_device}:{peer_interface}"
        
        if endpoint1 < endpoint2:
            link_id = f"{endpoint1}--{endpoint2}"
        else:
            link_id = f"{endpoint2}--{endpoint1}"
        
        logger.info(f"Generated link ID: {link_id}")
        return link_id