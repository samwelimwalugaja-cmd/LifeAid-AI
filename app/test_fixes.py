import sys
sys.path.insert(0, '.')
from app import app

client = app.test_client()

results = []

# Test 1: 'hellow' should return greeting response (Status 200)
resp = client.post('/ask', json={'question': 'hellow'})
data = resp.get_json()
status = resp.status_code
answer = data.get('answer', '')
in_scope = data.get('in_scope', False)
greeting_ok = status == 200 and 'Hello' in answer
results.append(('hellow greeting', status, greeting_ok))

# Test 2: 'what is my name' should return refusal message (Status 200)
resp = client.post('/ask', json={'question': 'what is my name'})
data = resp.get_json()
status = resp.status_code
answer = data.get('answer', '')
in_scope = data.get('in_scope', False)
refusal_ok = status == 200 and 'only handles First Aid' in answer
results.append(('what is my name refusal', status, refusal_ok))

# Test 3: 'Fainting' should return quick prompt guidance (Status 200)
resp = client.post('/ask', json={'question': 'Fainting'})
data = resp.get_json()
status = resp.status_code
answer = data.get('answer', '')
quick_prompt_ok = status == 200 and 'Fainting:' in answer
results.append(('Fainting quick prompt', status, quick_prompt_ok))

# Test 4: 'kichwa' should pass is_in_scope check (Status 200)
resp = client.post('/ask', json={'question': 'kichwa'})
data = resp.get_json()
status = resp.status_code
in_scope_val = data.get('in_scope', False)
in_scope_ok = status == 200 and in_scope_val == True
results.append(('kichwa in_scope', status, in_scope_ok))

# Test 5: 'who are you' should return anti-echo default (Status 200)
resp = client.post('/ask', json={'question': 'who are you'})
data = resp.get_json()
status = resp.status_code
answer = data.get('answer', '')
anti_echo_ok = status == 200 and 'sijaelewa vizuri' in answer.lower()
results.append(('who are you anti-echo', status, anti_echo_ok))

print('=== Test Results ===')
all_pass = True
for name, status, ok in results:
    status_str = 'PASS' if ok else 'FAIL'
    if not ok:
        all_pass = False
    print(f'{name}: Status={status} - {status_str} (answer: {answer[:50] if answer else "N/A"}...)')

print(f'\nAll tests pass: {all_pass}')