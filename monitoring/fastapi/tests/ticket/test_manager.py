# tests/ticket/test_manager.py
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime, timedelta
from freezegun import freeze_time

# Import the classes to test
from ticket.manager import TicketManager, ticket_manager


class TestTicketManagerInitialization:
    """Test TicketManager initialization"""
    
    def test_initialization(self):
        """Test that TicketManager initializes correctly"""
        # Act
        manager = TicketManager()
        
        # Assert
        assert isinstance(manager.active_tickets, dict)
        assert len(manager.active_tickets) == 0
    
    def test_global_instance_exists(self):
        """Test that global ticket_manager instance exists"""
        # Assert
        assert ticket_manager is not None
        assert isinstance(ticket_manager, TicketManager)


class TestTicketManagerProcessAlert:
    """Test the process_alert method"""
    
    def setup_method(self):
        """Setup fresh manager for each test"""
        self.manager = TicketManager()
        self.mock_background_tasks = Mock()
    
    @pytest.mark.asyncio
    async def test_process_firing_alert(self):
        """Test processing a firing alert"""
        # Arrange
        alert = {
            'status': 'firing',
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            }
        }
        link_id = "router1:eth0--router2:eth1"
        
        with patch.object(self.manager, '_handle_firing_alert') as mock_firing:
            # Act
            await self.manager.process_alert(alert, link_id, self.mock_background_tasks)
            
            # Assert
            mock_firing.assert_called_once_with(link_id, 'router1', 'eth0')
    
    @pytest.mark.asyncio
    async def test_process_resolved_alert(self):
        """Test processing a resolved alert"""
        # Arrange
        alert = {
            'status': 'resolved',
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            }
        }
        link_id = "router1:eth0--router2:eth1"
        
        with patch.object(self.manager, '_handle_resolved_alert') as mock_resolved:
            # Act
            await self.manager.process_alert(alert, link_id, self.mock_background_tasks)
            
            # Assert
            mock_resolved.assert_called_once_with(link_id, 'router1', 'eth0', self.mock_background_tasks)
    
    @pytest.mark.asyncio
    async def test_process_unknown_status_alert(self):
        """Test processing alert with unknown status"""
        # Arrange
        alert = {
            'status': 'unknown',
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            }
        }
        link_id = "router1:eth0--router2:eth1"
        
        with patch.object(self.manager, '_handle_firing_alert') as mock_firing, \
             patch.object(self.manager, '_handle_resolved_alert') as mock_resolved:
            
            # Act
            await self.manager.process_alert(alert, link_id, self.mock_background_tasks)
            
            # Assert - neither handler should be called
            mock_firing.assert_not_called()
            mock_resolved.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_process_alert_missing_labels(self):
        """Test processing alert with missing labels"""
        # Arrange
        alert = {
            'status': 'firing',
            'labels': {}  # Missing instance and interface
        }
        link_id = "router1:eth0--router2:eth1"
        
        with patch.object(self.manager, '_handle_firing_alert') as mock_firing:
            # Act
            await self.manager.process_alert(alert, link_id, self.mock_background_tasks)
            
            # Assert - should still call with 'unknown' values
            mock_firing.assert_called_once_with(link_id, 'unknown', 'unknown')
    
    @pytest.mark.asyncio
    async def test_process_alert_missing_status(self):
        """Test processing alert with missing status"""
        # Arrange
        alert = {
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            }
            # Missing 'status' field
        }
        link_id = "router1:eth0--router2:eth1"
        
        with patch.object(self.manager, '_handle_firing_alert') as mock_firing, \
             patch.object(self.manager, '_handle_resolved_alert') as mock_resolved:
            
            # Act
            await self.manager.process_alert(alert, link_id, self.mock_background_tasks)
            
            # Assert - neither handler should be called (status defaults to 'unknown')
            mock_firing.assert_not_called()
            mock_resolved.assert_not_called()


class TestTicketManagerHandleFiringAlert:
    """Test the _handle_firing_alert method"""
    
    def setup_method(self):
        """Setup fresh manager for each test"""
        self.manager = TicketManager()
    
    @pytest.mark.asyncio
    @patch('ticket.manager.jira_client')
    async def test_handle_firing_alert_new_ticket(self, mock_jira_client):
        """Test handling firing alert when no existing ticket"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        device = "router1"
        interface = "eth0"
        ticket_key = "NET-123"
        
        mock_jira_client.create_ticket.return_value = ticket_key
        
        with freeze_time("2025-01-01 12:00:00"):
            # Act
            await self.manager._handle_firing_alert(link_id, device, interface)
            
            # Assert
            mock_jira_client.create_ticket.assert_called_once_with(link_id, device, interface)
            assert link_id in self.manager.active_tickets
            assert self.manager.active_tickets[link_id]['ticket_key'] == ticket_key
            assert self.manager.active_tickets[link_id]['status'] == 'firing'
            assert self.manager.active_tickets[link_id]['created'] == datetime(2025, 1, 1, 12, 0, 0)
    
    @pytest.mark.asyncio
    @patch('ticket.manager.jira_client')
    async def test_handle_firing_alert_existing_ticket(self, mock_jira_client):
        """Test handling firing alert when ticket already exists"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        device = "router1"
        interface = "eth0"
        existing_ticket_key = "NET-123"
        
        # Setup existing ticket
        self.manager.active_tickets[link_id] = {
            'ticket_key': existing_ticket_key,
            'status': 'resolved',
            'created': datetime.utcnow()
        }
        
        with freeze_time("2025-01-01 12:00:00"):
            # Act
            await self.manager._handle_firing_alert(link_id, device, interface)
            
            # Assert
            mock_jira_client.create_ticket.assert_not_called()
            mock_jira_client.add_comment.assert_called_once()
            
            # Check comment content
            call_args = mock_jira_client.add_comment.call_args
            assert call_args[0][0] == existing_ticket_key
            assert "Alert firing again" in call_args[0][1]
            assert "router1:eth0" in call_args[0][1]
            
            # Check ticket status updated
            assert self.manager.active_tickets[link_id]['status'] == 'firing'
    
    @pytest.mark.asyncio
    @patch('ticket.manager.jira_client')
    async def test_handle_firing_alert_create_ticket_fails(self, mock_jira_client):
        """Test handling firing alert when ticket creation fails"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        device = "router1"
        interface = "eth0"
        
        mock_jira_client.create_ticket.return_value = None  # Failure
        
        # Act
        await self.manager._handle_firing_alert(link_id, device, interface)
        
        # Assert
        mock_jira_client.create_ticket.assert_called_once_with(link_id, device, interface)
        assert link_id not in self.manager.active_tickets


class TestTicketManagerHandleResolvedAlert:
    """Test the _handle_resolved_alert method"""
    
    def setup_method(self):
        """Setup fresh manager for each test"""
        self.manager = TicketManager()
        self.mock_background_tasks = Mock()
    
    @pytest.mark.asyncio
    @patch('ticket.manager.jira_client')
    @patch('ticket.manager.settings')
    async def test_handle_resolved_alert_existing_ticket(self, mock_settings, mock_jira_client):
        """Test handling resolved alert for existing ticket"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        device = "router1"
        interface = "eth0"
        ticket_key = "NET-123"
        
        mock_settings.AUTO_CLOSE_HOURS = 24
        
        # Setup existing ticket
        self.manager.active_tickets[link_id] = {
            'ticket_key': ticket_key,
            'status': 'firing',
            'created': datetime.utcnow()
        }
        
        with freeze_time("2025-01-01 12:00:00"):
            # Act
            await self.manager._handle_resolved_alert(link_id, device, interface, self.mock_background_tasks)
            
            # Assert
            mock_jira_client.add_comment.assert_called_once()
            
            # Check comment content
            call_args = mock_jira_client.add_comment.call_args
            assert call_args[0][0] == ticket_key
            assert "✅ Link resolved" in call_args[0][1]
            assert "router1:eth0" in call_args[0][1]
            assert "24h" in call_args[0][1]
            
            # Check status updated
            assert self.manager.active_tickets[link_id]['status'] == 'resolved'
            
            # Check background task added
            self.mock_background_tasks.add_task.assert_called_once_with(
                self.manager._auto_close_timer, link_id, ticket_key
            )
    
    @pytest.mark.asyncio
    async def test_handle_resolved_alert_no_existing_ticket(self):
        """Test handling resolved alert when no ticket exists"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        device = "router1"
        interface = "eth0"
        
        with patch('ticket.manager.jira_client') as mock_jira_client:
            # Act
            await self.manager._handle_resolved_alert(link_id, device, interface, self.mock_background_tasks)
            
            # Assert - nothing should happen
            mock_jira_client.add_comment.assert_not_called()
            self.mock_background_tasks.add_task.assert_not_called()
            assert link_id not in self.manager.active_tickets


class TestTicketManagerAutoCloseTimer:
    """Test the _auto_close_timer method"""
    
    def setup_method(self):
        """Setup fresh manager for each test"""
        self.manager = TicketManager()
    
    @pytest.mark.asyncio
    @patch('ticket.manager.jira_client')
    @patch('ticket.manager.settings')
    @patch('asyncio.sleep', new_callable=AsyncMock)
    async def test_auto_close_timer_success(self, mock_sleep, mock_settings, mock_jira_client):
        """Test successful auto-close of resolved ticket"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        ticket_key = "NET-123"
        
        mock_settings.AUTO_CLOSE_HOURS = 2
        mock_jira_client.close_ticket.return_value = True
        
        # Setup resolved ticket
        self.manager.active_tickets[link_id] = {
            'ticket_key': ticket_key,
            'status': 'resolved',
            'created': datetime.utcnow()
        }
        
        # Act
        await self.manager._auto_close_timer(link_id, ticket_key)
        
        # Assert
        mock_sleep.assert_called_once_with(2 * 60 * 60)  # 2 hours in seconds
        mock_jira_client.close_ticket.assert_called_once_with(ticket_key)
        assert link_id not in self.manager.active_tickets
    
    @pytest.mark.asyncio
    @patch('ticket.manager.jira_client')
    @patch('ticket.manager.settings')
    @patch('asyncio.sleep', new_callable=AsyncMock)
    async def test_auto_close_timer_ticket_not_resolved(self, mock_sleep, mock_settings, mock_jira_client):
        """Test auto-close when ticket is no longer resolved"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        ticket_key = "NET-123"
        
        mock_settings.AUTO_CLOSE_HOURS = 2
        
        # Setup ticket that became firing again
        self.manager.active_tickets[link_id] = {
            'ticket_key': ticket_key,
            'status': 'firing',  # Changed back to firing
            'created': datetime.utcnow()
        }
        
        # Act
        await self.manager._auto_close_timer(link_id, ticket_key)
        
        # Assert
        mock_sleep.assert_called_once_with(2 * 60 * 60)
        mock_jira_client.close_ticket.assert_not_called()
        assert link_id in self.manager.active_tickets  # Still exists
    
    @pytest.mark.asyncio
    @patch('ticket.manager.jira_client')
    @patch('ticket.manager.settings')
    @patch('asyncio.sleep', new_callable=AsyncMock)
    async def test_auto_close_timer_ticket_deleted(self, mock_sleep, mock_settings, mock_jira_client):
        """Test auto-close when ticket was already deleted"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        ticket_key = "NET-123"
        
        mock_settings.AUTO_CLOSE_HOURS = 2
        
        # No ticket in active_tickets
        
        # Act
        await self.manager._auto_close_timer(link_id, ticket_key)
        
        # Assert
        mock_sleep.assert_called_once_with(2 * 60 * 60)
        mock_jira_client.close_ticket.assert_not_called()
    
    @pytest.mark.asyncio
    @patch('ticket.manager.jira_client')
    @patch('ticket.manager.settings')
    @patch('asyncio.sleep', new_callable=AsyncMock)
    async def test_auto_close_timer_jira_close_fails(self, mock_sleep, mock_settings, mock_jira_client):
        """Test auto-close when JIRA close operation fails"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        ticket_key = "NET-123"
        
        mock_settings.AUTO_CLOSE_HOURS = 2
        mock_jira_client.close_ticket.return_value = False  # Failure
        
        # Setup resolved ticket
        self.manager.active_tickets[link_id] = {
            'ticket_key': ticket_key,
            'status': 'resolved',
            'created': datetime.utcnow()
        }
        
        # Act
        await self.manager._auto_close_timer(link_id, ticket_key)
        
        # Assert
        mock_jira_client.close_ticket.assert_called_once_with(ticket_key)
        assert link_id in self.manager.active_tickets  # Still exists due to failure


class TestTicketManagerUtilityMethods:
    """Test utility methods"""
    
    def setup_method(self):
        """Setup fresh manager for each test"""
        self.manager = TicketManager()
    
    def test_count_active_tickets_empty(self):
        """Test counting active tickets when none exist"""
        # Act
        count = self.manager.count_active_tickets()
        
        # Assert
        assert count == 0
    
    def test_count_active_tickets_with_tickets(self):
        """Test counting active tickets with existing tickets"""
        # Arrange
        self.manager.active_tickets["link1"] = {"ticket_key": "NET-1", "status": "firing"}
        self.manager.active_tickets["link2"] = {"ticket_key": "NET-2", "status": "resolved"}
        self.manager.active_tickets["link3"] = {"ticket_key": "NET-3", "status": "firing"}
        
        # Act
        count = self.manager.count_active_tickets()
        
        # Assert
        assert count == 3
    
    def test_get_all_tickets_empty(self):
        """Test getting all tickets when none exist"""
        # Act
        result = self.manager.get_all_tickets()
        
        # Assert
        assert result == {}
    
    def test_get_all_tickets_with_data(self):
        """Test getting all tickets with existing data"""
        # Arrange
        created_time = datetime(2025, 1, 1, 12, 0, 0)
        self.manager.active_tickets["link1"] = {
            "ticket_key": "NET-123",
            "status": "firing",
            "created": created_time
        }
        self.manager.active_tickets["link2"] = {
            "ticket_key": "NET-456", 
            "status": "resolved",
            "created": created_time
        }
        
        # Act
        result = self.manager.get_all_tickets()
        
        # Assert
        expected = {
            "link1": {
                "ticket_key": "NET-123",
                "status": "firing", 
                "created": "2025-01-01T12:00:00"
            },
            "link2": {
                "ticket_key": "NET-456",
                "status": "resolved",
                "created": "2025-01-01T12:00:00"
            }
        }
        assert result == expected


class TestTicketManagerLogging:
    """Test logging behavior"""
    
    def setup_method(self):
        """Setup fresh manager for each test"""
        self.manager = TicketManager()
        self.mock_background_tasks = Mock()
    
    @pytest.mark.asyncio
    @patch('ticket.manager.logger')
    async def test_process_alert_logging(self, mock_logger):
        """Test that process_alert logs correctly"""
        # Arrange
        alert = {
            'status': 'firing',
            'labels': {
                'instance': 'router1',
                'interface': 'eth0'
            }
        }
        link_id = "router1:eth0--router2:eth1"
        
        with patch.object(self.manager, '_handle_firing_alert'):
            # Act
            await self.manager.process_alert(alert, link_id, self.mock_background_tasks)
            
            # Assert
            mock_logger.info.assert_called_once_with(
                "Processing router1:eth0--router2:eth1: firing from router1:eth0"
            )
    
    @pytest.mark.asyncio
    @patch('ticket.manager.logger')
    @patch('ticket.manager.jira_client')
    @patch('ticket.manager.settings')
    @patch('asyncio.sleep', new_callable=AsyncMock)
    async def test_auto_close_timer_logging(self, mock_sleep, mock_settings, mock_jira_client, mock_logger):
        """Test that auto_close_timer logs correctly"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        ticket_key = "NET-123"
        
        mock_settings.AUTO_CLOSE_HOURS = 1
        mock_jira_client.close_ticket.return_value = True
        
        # Setup resolved ticket
        self.manager.active_tickets[link_id] = {
            'ticket_key': ticket_key,
            'status': 'resolved',
            'created': datetime.utcnow()
        }
        
        # Act
        await self.manager._auto_close_timer(link_id, ticket_key)
        
        # Assert
        mock_logger.info.assert_called_once_with(
            f"Auto-closed {ticket_key} for link {link_id}"
        )


class TestTicketManagerIntegration:
    """Integration tests combining multiple methods"""
    
    def setup_method(self):
        """Setup fresh manager for each test"""
        self.manager = TicketManager()
        self.mock_background_tasks = Mock()
    
    @pytest.mark.asyncio
    @patch('ticket.manager.jira_client')
    @patch('ticket.manager.settings')
    async def test_full_ticket_lifecycle(self, mock_settings, mock_jira_client):
        """Test complete ticket lifecycle from firing to resolved to closed"""
        # Arrange
        link_id = "router1:eth0--router2:eth1"
        ticket_key = "NET-123"
        mock_settings.AUTO_CLOSE_HOURS = 1
        
        mock_jira_client.create_ticket.return_value = ticket_key
        mock_jira_client.close_ticket.return_value = True
        
        firing_alert = {
            'status': 'firing',
            'labels': {'instance': 'router1', 'interface': 'eth0'}
        }
        resolved_alert = {
            'status': 'resolved', 
            'labels': {'instance': 'router1', 'interface': 'eth0'}
        }
        
        # Act & Assert - Step 1: Firing alert creates ticket
        await self.manager.process_alert(firing_alert, link_id, self.mock_background_tasks)
        
        assert self.manager.count_active_tickets() == 1
        assert self.manager.active_tickets[link_id]['status'] == 'firing'
        assert self.manager.active_tickets[link_id]['ticket_key'] == ticket_key
        mock_jira_client.create_ticket.assert_called_once()
        
        # Act & Assert - Step 2: Resolved alert updates ticket
        await self.manager.process_alert(resolved_alert, link_id, self.mock_background_tasks)
        
        assert self.manager.active_tickets[link_id]['status'] == 'resolved'
        mock_jira_client.add_comment.assert_called_once()
        self.mock_background_tasks.add_task.assert_called_once()
        
        # Act & Assert - Step 3: Another firing alert updates existing ticket
        await self.manager.process_alert(firing_alert, link_id, self.mock_background_tasks)
        
        assert self.manager.active_tickets[link_id]['status'] == 'firing'
        assert mock_jira_client.add_comment.call_count == 2  # Once for resolved, once for firing again


if __name__ == "__main__":
    pytest.main([__file__, "-v"])