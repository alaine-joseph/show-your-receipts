import argparse

from . import Index, ask, load

parser = argparse.ArgumentParser(prog="receipts", description="Ask a folder of markdown files a question.")
parser.add_argument("question")
parser.add_argument("--docs", default="handbook")
args = parser.parse_args()
print(ask(args.question, Index(load(args.docs))).receipt())
