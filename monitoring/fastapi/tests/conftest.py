# tests/conftest.py
import pytest
import sys
import os
from unittest.mock import Mock

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

@pytest.fixture(autouse=True)
def mock_settings():
    """Mock settings for all tests"""
    # Import here to avoid circular imports
    try:
        from config import settings
        # Store original values if they exist
        original_attrs = {}
        test_attrs = {
            'JIRA_SERVER': 'https://test.atlassian.net',
            'JIRA_USERNAME': 'test@company.com', 
            'JIRA_API_TOKEN': 'test_token',
            'JIRA_PROJECT_KEY': 'NET',
            'AUTO_CLOSE_HOURS': 24
        }
        
        # Backup original values
        for attr, value in test_attrs.items():
            if hasattr(settings, attr):
                original_attrs[attr] = getattr(settings, attr)
            setattr(settings, attr, value)
        
        yield settings
        
        # Restore original values
        for attr, value in original_attrs.items():
            setattr(settings, attr, value)
            
    except ImportError:
        # If config module doesn't exist, create a mock
        settings_mock = Mock()
        settings_mock.JIRA_SERVER = "https://test.atlassian.net"
        settings_mock.JIRA_USERNAME = "test@company.com"
        settings_mock.JIRA_API_TOKEN = "test_token"
        settings_mock.JIRA_PROJECT_KEY = "NET"
        settings_mock.AUTO_CLOSE_HOURS = 24
        
        yield settings_mock

@pytest.fixture(autouse=True)
def suppress_warnings():
    """Suppress common warnings during testing"""
    import warnings
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    warnings.filterwarnings("ignore", "Use 'content=.*:DeprecationWarning")
    yield