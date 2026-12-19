import sys


def main():
    if sys.platform == "win32":
        from .windows import main as run
    else:
        from .linux import main as run
    run()
