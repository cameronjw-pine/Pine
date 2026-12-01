"""Brief T parser hunt, timing: parse-only (no AST build), SLL vs LL prediction, CRLF vs LF.
Usage: python3 -I scratch/T_parser_probe2.py <site-dir> <pine-file> <mode: sll|ll> <eol: raw|lf>"""
import sys, time
site, f, mode, eol = sys.argv[1:5]
sys.path.insert(0, site)
from antlr4 import CommonTokenStream, InputStream
from antlr4.atn.PredictionMode import PredictionMode
from pynescript.ast.grammar.antlr4.error_listener import PinescriptErrorListener
from pynescript.ast.grammar.antlr4.lexer import PinescriptLexer
from pynescript.ast.grammar.antlr4.parser import PinescriptParser
src = open(f, "rb").read().decode("utf-8")
if eol == "lf":
    src = src.replace("\r\n", "\n")
t0 = time.time()
lexer = PinescriptLexer(InputStream(src))
ts = CommonTokenStream(lexer)
parser = PinescriptParser(ts)
lexer.removeErrorListeners(); parser.removeErrorListeners()
el = PinescriptErrorListener.INSTANCE
lexer.addErrorListener(el); parser.addErrorListener(el)
parser._interp.predictionMode = PredictionMode.SLL if mode == "sll" else PredictionMode.LL
try:
    tree = parser.start_script()
    print(f"{mode} {eol}: PARSED in {time.time()-t0:.1f}s; tokens {len(ts.tokens)}")
except BaseException as e:
    print(f"{mode} {eol}: FAIL in {time.time()-t0:.1f}s ->", type(e).__name__, "|", " / ".join(str(e).strip().splitlines()[:5])[:600])
