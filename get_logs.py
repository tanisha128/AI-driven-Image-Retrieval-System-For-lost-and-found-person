import subprocess

result = subprocess.run(["docker", "logs", "hope-backend"], capture_output=True, text=True)
with open("docker_logs.txt", "w", encoding="utf-8") as f:
    f.write(result.stdout)
    f.write("\n--- STDERR ---\n")
    f.write(result.stderr)
