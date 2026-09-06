"""Desktop entry point."""
import multiprocessing

if __name__ == '__main__':
    multiprocessing.freeze_support()
    import sys
    if '--self-test' in sys.argv:
        from parserx.selftest import run
    else:
        from parserx.ui.window import run
    try:
        run()
    except Exception:
        if '--self-test' in sys.argv:
            sys.exit(1)
        raise
