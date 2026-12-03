#!/usr/bin/env python
import os
os.chdir('v:/Anisha')
from backend.app.main import app
from fastapi.testclient import TestClient
import json

password = os.environ.get('VMH_DEMO_PASSWORD')
if not password:
    raise SystemExit('Set VMH_DEMO_PASSWORD to the current local demo password before running this script.')

client = TestClient(app)

# Login as patient
resp = client.post('/api/v1/auth/login', json={
    'identifier': os.environ.get('VMH_PATIENT_USER', 'patient1'),
    'password': password,
})
print('Login status:', resp.status_code)
token = resp.json()['access_token']

# Send a message
resp = client.post('/api/v1/chatbot/message', headers={'Authorization': f'Bearer {token}'}, json={'message': 'How do I book an appointment?'})
print('Message status:', resp.status_code)
if resp.status_code == 200:
    data = resp.json()
    print('Session ID:', data.get('session_id'))
    print('Full response:', json.dumps(data, indent=2)[:500])