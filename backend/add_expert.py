import json

# Load existing users
with open('backend/users.json', 'r') as f:
    users = json.load(f)

# Add Radha as EXPERT
radha = {
    "name": "Radha",
    "email": "radha6413@gmail.com",
    "password": "12345",
    "role": "EXPERT",
    "created_at": "2026-03-04 10:30:00"
}

# Check if Radha already exists
exists = False
for user in users:
    if user['email'] == 'radha6413@gmail.com':
        user['role'] = 'EXPERT'  # Update to EXPERT
        user['password'] = '12345'
        exists = True
        print("Updated Radha to EXPERT")
        break

if not exists:
    users.append(radha)
    print("Added Radha as EXPERT")

# Save back
with open('backend/users.json', 'w') as f:
    json.dump(users, f, indent=4)

print("Done! Users.json updated")
print("You can now login with:")
print("Email: radha6413@gmail.com")
print("Password: 12345")