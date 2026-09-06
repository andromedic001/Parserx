"""Console entry point."""
import multiprocessing

if __name__ == '__main__':
    multiprocessing.freeze_support()
    from parserx.cli import run
    run()
