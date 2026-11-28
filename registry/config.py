# Shared configuration for the Service Discovery System

# Registry settings
REGISTRY_BIND_HOST = "0.0.0.0"
REGISTRY_PORT = 5000

# Service settings
SERVICE_PORT = 6000
DEFAULT_SERVICE = "echo"

# Availability and timeout settings
ADVERTISEMENT_INTERVAL = 2.0
SERVICE_TIMEOUT = 6.0
REGISTRY_SCAN_INTERVAL = 1.0

# Client settings
CLIENT_RETRIES = 3
CLIENT_RETRY_INTERVAL = 1.0
DISCOVERY_RESPONSE_TIMEOUT = 1.0

# SDN controller settings
CONTROLLER_API_URL = "http://127.0.0.1:8080"
CONTROLLER_API_TIMEOUT = 1.0