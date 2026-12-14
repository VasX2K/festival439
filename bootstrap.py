"""Создает окружение только в папке проекта и запускает локальный сервер."""
import os
from pathlib import Path
import subprocess
import sys
import threading
import venv
import webbrowser

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def run(*args):
    subprocess.run([str(PYTHON), *args], cwd=ROOT, check=True)


def main():
    if not PYTHON.exists():
        print('Создание локального окружения...')
        venv.EnvBuilder(with_pip=True).create(ROOT / '.venv')
    check = subprocess.run([str(PYTHON), '-c', 'import django,debug_toolbar,PIL'], capture_output=True)
    if check.returncode:
        wheels = ROOT / 'wheelhouse'
        if wheels.exists() and list(wheels.glob('*.whl')):
            run('-m', 'pip', '--isolated', 'install', '--no-index', '--find-links', str(wheels),
                '-r', 'requirements-dev.txt')
        else:
            run('-m', 'pip', '--isolated', 'install', '-r', 'requirements-dev.txt')
    run('manage.py', 'migrate', '--noinput')
    run('manage.py', 'demo_admin')
    run('manage.py', 'import_legacy')
    run('manage.py', 'setup_roles')
    run('manage.py', 'check')
    if '--check' in sys.argv:
        run('-m', 'pytest', '-q')
        run('-m', 'flake8', '.')
        return
    print('Открытие http://127.0.0.1:8000/ · остановка: Ctrl+C')
    threading.Timer(2, lambda: webbrowser.open('http://127.0.0.1:8000/')).start()
    run('manage.py', 'runserver', '127.0.0.1:8000', '--noreload')


if __name__ == '__main__':
    main()
