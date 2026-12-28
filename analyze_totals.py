import re

# Read the file
with open('REQUIREMENT_TRACEABILITY_MATRIX.md', 'r') as f:
    content = f.read()

# Find all requirement lines (FR-* or NFR-*)
lines = content.split('\n')

phases = {i: {
    'total': 0,
    'NOT_STARTED': 0,
    'IN_PROGRESS': 0,
    'IMPLEMENTED': 0,
    'TESTING': 0,
    'VERIFIED': 0,
    'BLOCKED': 0,
} for i in range(15)}

# Parse each requirement line
for line in lines:
    if '| FR-' in line or '| NFR-' in line:
        parts = line.split('|')
        parts = [p.strip() for p in parts]

        if len(parts) >= 7:
            req_id = parts[1]
            phase_str = parts[3]
            status = parts[6]

            # Parse phase
            if '/' in phase_str:
                phases_str = phase_str.split('/')
                try:
                    phase = int(phases_str[0])
                except:
                    continue
            elif '-' in phase_str:
                try:
                    phase = int(phase_str.split('-')[0])
                except:
                    continue
            else:
                try:
                    phase = int(phase_str)
                except:
                    continue

            if 0 <= phase <= 13:
                phases[phase]['total'] += 1
                if status == 'NOT_STARTED':
                    phases[phase]['NOT_STARTED'] += 1
                elif status == 'IN_PROGRESS':
                    phases[phase]['IN_PROGRESS'] += 1
                elif status == 'IMPLEMENTED':
                    phases[phase]['IMPLEMENTED'] += 1
                elif status == 'TESTING':
                    phases[phase]['TESTING'] += 1
                elif status == 'VERIFIED':
                    phases[phase]['VERIFIED'] += 1
                elif status == 'BLOCKED':
                    phases[phase]['BLOCKED'] += 1

# Print results
print('Phase Summary:')
print()
total_not_started = 0
total_in_progress = 0
total_implemented = 0
total_testing = 0
total_verified = 0
total_blocked = 0

for i in range(15):
    p = phases[i]
    total_not_started += p['NOT_STARTED']
    total_in_progress += p['IN_PROGRESS']
    total_implemented += p['IMPLEMENTED']
    total_testing += p['TESTING']
    total_verified += p['VERIFIED']
    total_blocked += p['BLOCKED']
    print(f'Phase {i}: NOT_STARTED={p["NOT_STARTED"]}, IN_PROGRESS={p["IN_PROGRESS"]}, IMPLEMENTED={p["IMPLEMENTED"]}, TESTING={p["TESTING"]}, VERIFIED={p["VERIFIED"]}, BLOCKED={p["BLOCKED"]}')

print()
print(f'Total: NOT_STARTED={total_not_started}, IN_PROGRESS={total_in_progress}, IMPLEMENTED={total_implemented}, TESTING={total_testing}, VERIFIED={total_verified}, BLOCKED={total_blocked}')
print(f'Grand total requirements: {total_not_started + total_in_progress + total_implemented + total_testing + total_verified + total_blocked}')