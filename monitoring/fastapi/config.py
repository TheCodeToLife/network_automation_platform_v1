import os
import logging
from dotenv import load_dotenv

load_dotenv()

class Settings:
    # Jira Configuration
    JIRA_SERVER = os.getenv("JIRA_SERVER")
    JIRA_USERNAME = os.getenv("JIRA_USERNAME")
    JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")
    JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY")
    
    # Application Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    AUTO_CLOSE_HOURS = int(os.getenv("AUTO_CLOSE_HOURS", "24"))
    
    def __init__(self):
        self.validate()
    
    def validate(self):
        """Validate required configuration"""
        required = [
            self.JIRA_SERVER,
            self.JIRA_USERNAME, 
            self.JIRA_API_TOKEN,
            self.JIRA_PROJECT_KEY
        ]
        if not all(required):
            raise ValueError("Missing required Jira configuration")

settings = Settings()