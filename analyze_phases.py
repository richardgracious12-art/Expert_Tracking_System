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
    'requirements': []
} for i in range(15)}

# Parse each requirement line
for line in lines:
    # Match lines like: | FR-AUTH-01 | ... | 3 | ... | VERIFIED |
    # The lines start with | but the Req ID column is the first column
    if '| FR-' in line or '| NFR-' in line:
        parts = line.split('|')
        # Filter out empty strings and strip whitespace
        parts = [p.strip() for p in parts]

        if len(parts) >= 7:
            req_id = parts[1]
            phase_str = parts[3]
            status = parts[6]

            # Parse phase
            if '/' in phase_str:
                # Fractional phase (e.g., '2/13' or '3/13')
                phases_str = phase_str.split('/')
                try:
                    phase = int(phases_str[0])
                except:
                    continue
            elif '-' in phase_str:
                # Range (e.g., '3-5')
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
                phases[phase]['requirements'].append((req_id, phase_str, status))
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
print('Phase | Total | NOT_STARTED | IN_PROGRESS | IMPLEMENTED | TESTING | VERIFIED | BLOCKED | Sum')
print('-' * 110)
for i in range(15):
    p = phases[i]
    sum_status = p['NOT_STARTED'] + p['IN_PROGRESS'] + p['IMPLEMENTED'] + p['TESTING'] + p['VERIFIED'] + p['BLOCKED']
    marker = ' <-- SUM MISMATCH!' if sum_status != p['total'] else ''
    print(f'{i:5} | {p["total"]:5} | {p["NOT_STARTED"]:10} | {p["IN_PROGRESS"]:11} | {p["IMPLEMENTED"]:11} | {p["TESTING"]:7} | {p["VERIFIED"]:8} | {p["BLOCKED"]:7} | {sum_status}{marker}')

# Show Phase 3 requirements in detail
print()
print('Phase 3 Requirements:')
for req_id, phase, status in phases[3]['requirements']:
    print(f'  {req_id} | Phase: {phase} | Status: {status}')

print()
print(f'Phase 3 total: {phases[3]["total"]}')
print(f'Phase 3 sum: {phases[3]["NOT_STARTED"] + phases[3]["IN_PROGRESS"] + phases[3]["IMPLEMENTED"] + phases[3]["TESTING"] + phases[3]["VERIFIED"] + phases[3]["BLOCKED"]}')

# Calculate grand total
grand_total = sum(phases[i]['total'] for i in range(15))
print(f'\nGrand total: {grand_total}')