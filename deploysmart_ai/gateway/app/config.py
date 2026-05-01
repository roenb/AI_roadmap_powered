import os

class Settings:
    ENV = os.getenv("APP_ENV", "development")
    DEV_MODE = ENV == "development"
    
    # Docker Config
    DOCKER_NETWORK = "deploysmart_net" if not DEV_MODE else "bridge"
    POD_IMAGE = "deploysmart/user-pod:latest"
    
    # In Dev, we might map ports to host for easier debugging
    # In Prod, we rely on internal container IP routing
    USE_HOST_NETWORKING = DEV_MODE

settings = Settings()