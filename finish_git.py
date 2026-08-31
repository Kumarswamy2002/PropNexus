import subprocess
import os

def run(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=r'D:\ElevateIQ\github project-9')
    print(f"{cmd}:\n  stdout: {p.stdout.strip()[:100]}\n  stderr: {p.stderr.strip()[:100]}")
    return p

# Remove temp file
if os.path.exists(r'D:\ElevateIQ\github project-9\git_setup.py'):
    os.remove(r'D:\ElevateIQ\github project-9\git_setup.py')

run('git checkout master')
run('git add .')
run('git commit -m "feat(frontend): integrate responsive single page application and portals"')
run('git merge --no-ff feature/enterprise-frontend-and-portals -m "Merge pull request #4 from feature/enterprise-frontend-and-portals"')
run('git add .')
run('git commit -m "chore: release v2.0.0 enterprise distribution"')

# Print git log
p = subprocess.run('git log --oneline --graph', shell=True, capture_output=True, text=True, cwd=r'D:\ElevateIQ\github project-9')
print("\n--- GIT COMMIT GRAPH ---")
print(p.stdout)
