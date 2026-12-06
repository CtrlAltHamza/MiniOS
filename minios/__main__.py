import argparse
from .shell import Shell


def main():
    # Lecture 4: single entry point for interactive and scripted command execution.
    parser = argparse.ArgumentParser(description='MiniOS Lab')
    parser.add_argument('--script')
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('command', nargs='*')
    args = parser.parse_args()
    shell = Shell(args.seed)
    try:
        if args.command:
            import shlex
            shell.execute(shlex.join(args.command))
        else:
            shell.run(args.script)
    except OSError as error:
        print(f'ERR FILE: {error}')


if __name__ == '__main__':
    main()
