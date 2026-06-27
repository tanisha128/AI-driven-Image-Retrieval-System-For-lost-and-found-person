import os
import subprocess

print("Restarting docker container...")
result = subprocess.run(["docker", "restart", "hope-backend"], capture_output=True, text=True)
print("STDOUT:", result.stdout)
print("STDERR:", result.stderr)
