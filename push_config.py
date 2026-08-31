import subprocess

def run(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=r'D:\ElevateIQ\github project-9')
    print(f"{cmd}:\n  stdout: {p.stdout.strip()[:100]}\n  stderr: {p.stderr.strip()[:100]}")
    return p

run('git add .gitignore')
run('git add .')
run('git commit -m "chore: configure .gitignore and prepare repository for github push"')
run('git remote remove origin')
run('git remote add origin https://github.com/Kumarswamy2002/PropNexus.git')
run('git branch -M main')
run('git remote -v')
