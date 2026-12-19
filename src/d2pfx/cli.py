import sys

USAGE = """usage: lastmatch <command> [options]

commands:
  build   rebuild the menu mod from the game files (see: lastmatch build --help)
  np      run the now-playing feed (daemon on Linux, tray app on Windows)
"""


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(USAGE)
        return
    command, rest = sys.argv[1], sys.argv[2:]
    if command == "build":
        from .build.pipeline import main as run_build

        run_build(rest)
    elif command == "np":
        from .np import main as run_np

        run_np()
    else:
        print(USAGE)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
