import os
import requests
import time
from dotenv import dotenv_values, set_key
import sys
import yaml
import secrets
import string
import logging
from prometheus_client import Counter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

init_fail_counter = Counter('init_failures', 'SonarQube init failures')

SONAR_HOST_URL = os.getenv('SONAR_HOST_URL')
SONAR_INIT_ADMIN_USERNAME = os.getenv('SONAR_INIT_ADMIN_USERNAME', 'admin')
SONAR_INIT_ADMIN_PASSWORD = os.getenv('SONAR_INIT_ADMIN_PASSWORD', secrets.token_hex(32))
SONAR_NEW_ADMIN_PASSWORD = os.getenv('SONAR_NEW_ADMIN_PASSWORD')
SONAR_PROJECT_KEY = os.getenv('SONAR_PROJECT_KEY')
SONAR_PROJECT_NAME = os.getenv('SONAR_PROJECT_NAME')

FRONTEND_ROOT_IN_CONTAINER = '/app/frontend_root_for_init'
DOTENV_PATH = os.path.join(FRONTEND_ROOT_IN_CONTAINER, '.env.local')
SONAR_PROPERTIES_PATH = os.path.join(FRONTEND_ROOT_IN_CONTAINER, 'sonar-project.properties')

def check_status():
  try:
    response = requests.get(f'{SONAR_HOST_URL}/api/system/status', timeout=10)
    if response.status_code == 200 and response.json().get('status') == 'UP':
      test_response = requests.get(f'{SONAR_HOST_URL}/api/projects/search', auth=(SONAR_INIT_ADMIN_USERNAME, SONAR_INIT_ADMIN_PASSWORD), timeout=10)
      if test_response.status_code == 200:
        return True
    return False
  except Exception as e:
    logger.error(f'[INIT] Error checking status: {e}', exc_info=True)
    return False

def wait_for_sonarqube():
  logger.info(f'[INIT] Waiting for SonarQube at {SONAR_HOST_URL} to be fully ready...')
  retries = 90
  initial_delay = 30
  retry_delay = 10

  time.sleep(initial_delay)
  for i in range(retries - 1):
    if check_status():
      logger.info('[INIT] SonarQube ready.')
      return True
    time.sleep(retry_delay)
  if check_status():
    logger.info('[INIT] SonarQube ready.')
    return True
  init_fail_counter.inc()
  logger.error('[INIT] SonarQube not ready after retries.')
  return False

if not wait_for_sonarqube():
  sys.exit(1)

# Configure SonarQube project
try:
  response = requests.post(
    f'{SONAR_HOST_URL}/api/projects/create',
    auth=(SONAR_INIT_ADMIN_USERNAME, SONAR_INIT_ADMIN_PASSWORD),
    data={'project': SONAR_PROJECT_KEY, 'name': SONAR_PROJECT_NAME}
  )
  if response.status_code != 200:
    logger.error(f'[INIT] Project creation failed: {response.text}')
    sys.exit(1)
except Exception as e:
  logger.error(f'[INIT] Project creation error: {e}', exc_info=True)
  sys.exit(1)
