"""Generate an explicitly synthetic FIF recording; never overwrite."""

import argparse

from neurophase.data import synthetic

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", help="New .fif path")
    args = parser.parse_args()
    synthetic()[0].save(args.output, overwrite=False)
