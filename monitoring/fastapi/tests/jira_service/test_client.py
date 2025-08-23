# tests/test_client.py
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import logging

# Import the classes to test
from jira_service.client import JiraClient, jira_client


class TestJiraClientInitialization:
    
    @patch('jira_service.client.JIRA')
    @patch('jira_service.client.settings')
    def test_successful_initialization(self, mock_settings, mock_jira_class):
        """Test successful Jira client initialization"""
        # Arrange
        mock_settings.JIRA_SERVER = "https://company.atlassian.net"
        mock_settings.JIRA_USERNAME = "user@company.com"
        mock_settings.JIRA_API_TOKEN = "api_token_123"
        
        mock_jira_instance = Mock()
        mock_jira_class.return_value = mock_jira_instance
        
        # Act
        client = JiraClient()
        
        # Assert
        assert client.client is mock_jira_instance
        assert client.is_available is True
        mock_jira_class.assert_called_once_with(
            server="https://company.atlassian.net",
            basic_auth=("user@company.com", "api_token_123")
        )
    
    @patch('jira_service.client.JIRA')
    @patch('jira_service.client.settings')
    @patch('jira_service.client.logger')
    def test_failed_initialization(self, mock_logger, mock_settings, mock_jira_class):
        """Test failed Jira client initialization"""
        # Arrange
        mock_settings.JIRA_SERVER = "https://invalid.server"
        mock_settings.JIRA_USERNAME = "user@company.com"
        mock_settings.JIRA_API_TOKEN = "invalid_token"
        
        mock_jira_class.side_effect = Exception("Authentication failed")
        
        # Act
        client = JiraClient()
        
        # Assert
        assert client.client is None
        assert client.is_available is False
        mock_logger.error.assert_called_once_with("Failed to initialize Jira client: Authentication failed")
    
    def test_is_available_property(self):
        """Test is_available property behavior"""
        # Create client without patching to test property logic
        client = JiraClient()
        
        # Test with successful client
        client.client = Mock()
        assert client.is_available is True
        
        # Test with failed client
        client.client = None
        assert client.is_available is False


class TestJiraClientCreateTicket:
    
    @pytest.fixture
    def mock_client(self):
        """Create a JiraClient with mocked JIRA instance"""
        client = JiraClient()
        client.client = Mock()
        return client
    
    @patch('jira_service.client.settings')
    @patch('jira_service.client.datetime')
    @patch('jira_service.client.logger')
    def test_create_ticket_success(self, mock_logger, mock_datetime, mock_settings, mock_client):
        """Test successful ticket creation"""
        # Arrange
        mock_settings.JIRA_PROJECT_KEY = "NET"
        mock_datetime.utcnow.return_value.strftime.return_value = "2025-01-15 10:30:00"
        
        mock_ticket = Mock()
        mock_ticket.key = "NET-123"
        mock_client.client.create_issue.return_value = mock_ticket
        
        link_id = "router1_eth0--router2_eth1"
        device = "router1"
        interface = "eth0"
        
        # Act
        result = mock_client.create_ticket(link_id, device, interface)
        
        # Assert
        assert result == "NET-123"
        
        # Verify create_issue was called with correct parameters
        call_args = mock_client.client.create_issue.call_args
        fields = call_args.kwargs['fields']
        
        assert fields['project']['key'] == "NET"
        assert "router1_eth0 <-> router2_eth1" in fields['summary']
        assert "router1_eth0 <-> router2_eth1" in fields['description']
        assert "router1:eth0" in fields['description']
        assert "2025-01-15 10:30:00" in fields['description']
        assert fields['issuetype']['name'] == 'Task'
        assert fields['priority']['name'] == 'High'
        
        # Verify logging
        mock_logger.info.assert_called_with("Created ticket NET-123 for link router1_eth0--router2_eth1")
    
    @patch('jira_service.client.logger')
    def test_create_ticket_no_client(self, mock_logger, mock_client):
        """Test ticket creation when Jira client is not available"""
        # Arrange
        mock_client.client = None
        
        # Act
        result = mock_client.create_ticket("link123", "router1", "eth0")
        
        # Assert
        assert result is None
        mock_logger.error.assert_called_once_with("Jira client not available")
    
    @patch('jira_service.client.settings')
    @patch('jira_service.client.logger')
    def test_create_ticket_exception(self, mock_logger, mock_settings, mock_client):
        """Test ticket creation with exception"""
        # Arrange
        mock_settings.JIRA_PROJECT_KEY = "NET"
        mock_client.client.create_issue.side_effect = Exception("API Error")
        
        # Act
        result = mock_client.create_ticket("router1_eth0--router2_eth1", "router1", "eth0")
        
        # Assert
        assert result is None
        mock_logger.error.assert_called_with("Failed to create ticket: API Error")
    
    @patch('jira_service.client.settings')
    def test_create_ticket_link_id_parsing(self, mock_settings, mock_client):
        """Test that link ID is correctly parsed for ticket content"""
        # Arrange
        mock_settings.JIRA_PROJECT_KEY = "NET"
        mock_ticket = Mock()
        mock_ticket.key = "NET-456"
        mock_client.client.create_issue.return_value = mock_ticket
        
        # Act
        mock_client.create_ticket("deviceA_port1--deviceB_port2", "deviceA", "port1")
        
        # Assert
        call_args = mock_client.client.create_issue.call_args
        fields = call_args.kwargs['fields']
        
        # Verify both endpoints are in the content
        assert "deviceA_port1 <-> deviceB_port2" in fields['summary']
        assert "deviceA_port1 <-> deviceB_port2" in fields['description']


class TestJiraClientAddComment:
    
    @pytest.fixture
    def mock_client(self):
        """Create a JiraClient with mocked JIRA instance"""
        client = JiraClient()
        client.client = Mock()
        return client
    
    @patch('jira_service.client.logger')
    def test_add_comment_success(self, mock_logger, mock_client):
        """Test successful comment addition"""
        # Arrange
        ticket_key = "NET-123"
        message = "Link status update: Still down"
        
        # Act
        result = mock_client.add_comment(ticket_key, message)
        
        # Assert
        assert result is True
        mock_client.client.add_comment.assert_called_once_with(ticket_key, message)
        mock_logger.info.assert_called_once_with("Added comment to NET-123")
    
    @patch('jira_service.client.logger')
    def test_add_comment_no_client(self, mock_logger, mock_client):
        """Test comment addition when Jira client is not available"""
        # Arrange
        mock_client.client = None
        
        # Act
        result = mock_client.add_comment("NET-123", "test message")
        
        # Assert
        assert result is False
        mock_logger.error.assert_called_once_with("Jira client not available")
    
    @patch('jira_service.client.logger')
    def test_add_comment_exception(self, mock_logger, mock_client):
        """Test comment addition with exception"""
        # Arrange
        mock_client.client.add_comment.side_effect = Exception("Permission denied")
        
        # Act
        result = mock_client.add_comment("NET-123", "test message")
        
        # Assert
        assert result is False
        mock_logger.error.assert_called_with("Failed to add comment to NET-123: Permission denied")


class TestJiraClientCloseTicket:
    
    @pytest.fixture
    def mock_client(self):
        """Create a JiraClient with mocked JIRA instance"""
        client = JiraClient()
        client.client = Mock()
        return client
    
    @patch('jira_service.client.settings')
    @patch('jira_service.client.datetime')
    @patch('jira_service.client.logger')
    def test_close_ticket_success(self, mock_logger, mock_datetime, mock_settings, mock_client):
        """Test successful ticket closure"""
        # Arrange
        mock_settings.AUTO_CLOSE_HOURS = 24
        mock_datetime.utcnow.return_value = datetime(2025, 1, 15, 10, 30, 0)
        
        # Mock transitions response
        transitions = [
            {'id': '11', 'name': 'In Progress'},
            {'id': '21', 'name': 'Done'},
            {'id': '31', 'name': 'Cancelled'}
        ]
        mock_client.client.transitions.return_value = transitions
        
        ticket_key = "NET-123"
        
        # Act
        result = mock_client.close_ticket(ticket_key)
        
        # Assert
        assert result is True
        
        # Verify comment was added
        mock_client.client.add_comment.assert_called_once()
        comment_call = mock_client.client.add_comment.call_args[0]
        assert comment_call[0] == ticket_key
        assert "Auto-closed: No alerts for 24 hours" in comment_call[1]
        assert "2025-01-15 10:30:00" in comment_call[1]
        
        # Verify transition was called
        mock_client.client.transition_issue.assert_called_once_with(ticket_key, '21')
        
        # Verify logging
        mock_logger.info.assert_called_with("Closed ticket NET-123")
    
    @patch('jira_service.client.logger')
    def test_close_ticket_no_client(self, mock_logger, mock_client):
        """Test ticket closure when Jira client is not available"""
        # Arrange
        mock_client.client = None
        
        # Act
        result = mock_client.close_ticket("NET-123")
        
        # Assert
        assert result is False
        mock_logger.error.assert_called_once_with("Jira client not available")
    
    @patch('jira_service.client.logger')
    def test_close_ticket_no_close_transition(self, mock_logger, mock_client):
        """Test ticket closure when no close transition is available"""
        # Arrange
        transitions = [
            {'id': '11', 'name': 'In Progress'},
            {'id': '31', 'name': 'Reopened'}
        ]
        mock_client.client.transitions.return_value = transitions
        
        # Act
        result = mock_client.close_ticket("NET-123")
        
        # Assert
        assert result is False
        mock_logger.warning.assert_called_with("No close transition found for NET-123")
    
    def test_close_ticket_multiple_close_transitions(self, mock_client):
        """Test ticket closure with multiple possible close transitions"""
        # Arrange
        transitions = [
            {'id': '11', 'name': 'In Progress'},
            {'id': '21', 'name': 'closed'},  # lowercase
            {'id': '31', 'name': 'RESOLVED'}, # uppercase
            {'id': '41', 'name': 'Done'}
        ]
        mock_client.client.transitions.return_value = transitions
        
        # Act
        result = mock_client.close_ticket("NET-123")
        
        # Assert
        assert result is True
        # Should use the first matching transition (closed)
        mock_client.client.transition_issue.assert_called_once_with("NET-123", '21')
    
    @patch('jira_service.client.logger')
    def test_close_ticket_exception(self, mock_logger, mock_client):
        """Test ticket closure with exception"""
        # Arrange
        mock_client.client.add_comment.side_effect = Exception("Network error")
        
        # Act
        result = mock_client.close_ticket("NET-123")
        
        # Assert
        assert result is False
        mock_logger.error.assert_called_with("Failed to close ticket NET-123: Network error")


class TestGlobalJiraClientInstance:
    
    @patch('jira_service.client.JIRA')
    def test_global_instance_creation(self, mock_jira_class):
        """Test that global jira_client instance is created"""
        # Import to trigger module loading
        from jira_service.client import jira_client
        
        assert jira_client is not None
        assert isinstance(jira_client, JiraClient)


class TestJiraClientIntegration:
    """Integration-style tests that test multiple methods together"""
    
    @patch('jira_service.client.JIRA')
    @patch('jira_service.client.settings')
    @patch('jira_service.client.datetime')
    def test_full_ticket_lifecycle(self, mock_datetime, mock_settings, mock_jira_class):
        """Test complete ticket lifecycle: create -> comment -> close"""
        # Arrange
        mock_settings.JIRA_SERVER = "https://test.atlassian.net"
        mock_settings.JIRA_USERNAME = "test@company.com"
        mock_settings.JIRA_API_TOKEN = "token123"
        mock_settings.JIRA_PROJECT_KEY = "NET"
        mock_settings.AUTO_CLOSE_HOURS = 24
        
        mock_datetime.utcnow.return_value = datetime(2025, 1, 15, 10, 30, 0)
        
        mock_jira_instance = Mock()
        mock_jira_class.return_value = mock_jira_instance
        
        # Mock ticket creation
        mock_ticket = Mock()
        mock_ticket.key = "NET-999"
        mock_jira_instance.create_issue.return_value = mock_ticket
        
        # Mock transitions
        mock_jira_instance.transitions.return_value = [
            {'id': '21', 'name': 'Done'}
        ]
        
        # Act
        client = JiraClient()
        
        # Create ticket
        ticket_key = client.create_ticket("router1_eth0--router2_eth1", "router1", "eth0")
        assert ticket_key == "NET-999"
        
        # Add comment
        comment_result = client.add_comment(ticket_key, "Link still down after 1 hour")
        assert comment_result is True
        
        # Close ticket
        close_result = client.close_ticket(ticket_key)
        assert close_result is True
        
        # Assert
        assert mock_jira_instance.create_issue.call_count == 1
        assert mock_jira_instance.add_comment.call_count == 2  # One from comment, one from close
        assert mock_jira_instance.transition_issue.call_count == 1


# Test Edge Cases
class TestJiraClientEdgeCases:
    
    @pytest.fixture
    def mock_client(self):
        """Create a JiraClient with mocked JIRA instance"""
        client = JiraClient()
        client.client = Mock()
        return client
    
    def test_create_ticket_malformed_link_id(self, mock_client):
        """Test ticket creation with malformed link ID"""
        # Arrange
        mock_ticket = Mock()
        mock_ticket.key = "NET-123"
        mock_client.client.create_issue.return_value = mock_ticket
        
        # Act with malformed link_id (no '--' separator)
        result = mock_client.create_ticket("malformed_link_id", "router1", "eth0")
        assert result is None
    
    def test_create_ticket_empty_parameters(self, mock_client):
        """Test ticket creation with empty parameters"""
        # Arrange
        mock_ticket = Mock()
        mock_ticket.key = "NET-123"
        mock_client.client.create_issue.return_value = mock_ticket
        
        # Act
        result = mock_client.create_ticket("--", "", "")
        
        # Assert - Should still work but with empty values
        assert result == "NET-123"
    
    def test_close_ticket_empty_transitions(self, mock_client):
        """Test ticket closure with empty transitions list"""
        # Arrange
        mock_client.client.transitions.return_value = []
        
        # Act
        result = mock_client.close_ticket("NET-123")
        
        # Assert
        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])