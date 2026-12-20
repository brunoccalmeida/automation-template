"""Tests for scripts/fetch-source.sh, the mission:researcher's way to read a source's text.

A custom subagent that calls WebFetch gets "an answer to Claude's question",
not the page (Tools reference, "WebFetch tool behavior"), so a quote taken
from it is second-hand (#183). The script downloads one URL with curl into an
empty temporary directory of its own, converts it to text (PDF with pdftotext,
HTML by stripping markup) and prints it between markers that label it as data.

Each test serves fixtures from a local HTTP server, so no test depends on a
live page.

Run: python3 -m unittest discover -s tests -v
"""

import http.server
import os
import shlex
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent / "plugins" / "mission"
SCRIPT = PLUGIN_ROOT / "scripts" / "fetch-source.sh"
SH = shutil.which("sh")
TIMEOUT_SECONDS = 60
BEGIN = "----- BEGIN SOURCE TEXT"
END = "----- END SOURCE TEXT -----"
# What the script runs, besides shell builtins
TOOLS = ("awk", "cat", "curl", "grep", "head", "mktemp", "pdftotext", "rm", "sed", "tr")


def setUpModule() -> None:
    """Fail, never skip, when a tool the script needs is missing."""
    missing = [name for name in ("sh", *TOOLS) if shutil.which(name) is None]
    if missing:
        raise RuntimeError(f"not found on PATH: {', '.join(missing)}; the fetch tests run the script with them")


def make_pdf(lines: list[str]) -> bytes:
    """A one-page PDF whose text layer holds ``lines``, with a valid xref table."""
    text = "BT /F1 12 Tf 72 720 Td 14 TL " + " ".join(f"({line}) '" for line in lines) + " ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(text), text.encode("latin-1")),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


HTML_PAGE = """<!DOCTYPE html>
<html><head><title>Fixture page</title>
<style>body { color: red; } .STYLE_LEAK { }</style>
<script>var SCRIPT_LEAK = "</p>";</script>
</head><body>
<!-- a > COMMENT_LEAK -->
<nav><a href="/">Home</a></nav>
<h1>Fish &amp; chips</h1><p>The shop&rsquo;s rule: &quot;one portion per customer&quot; &lt;always&gt;.</p>
<SCRIPT type="text/javascript">
  SECOND_SCRIPT_LEAK();
</SCRIPT>
<p>Second paragraph, after an upper-case script.</p>
<svg><text>SVG_LEAK</text></svg>
</body></html>
"""
MARKDOWN_PAGE = "# Heading\n\nA *markdown* page, returned as served: `code` & <b>tags</b> stay.\n"
PDF_LINES = ["The sample had 412 respondents.", "Response rate was 38 percent.", "Caf\u00e9 owners answered in Portugu\u00eas."]
ROUTES = {
    "/page.html": ("text/html; charset=utf-8", HTML_PAGE.encode("utf-8")),
    "/doc.md": ("text/markdown; charset=utf-8", MARKDOWN_PAGE.encode("utf-8")),
    "/paper.pdf": ("application/pdf", make_pdf(PDF_LINES)),
    "/download": ("application/octet-stream", make_pdf(PDF_LINES)),
    "/image.png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    "/unclosed.html": (
        "text/html",
        b'<html><body><svg class="icon" viewBox="0 0 1 1"/><p>Text after a self-closed icon.</p>'
        b"<svg><text>LATER_SVG</text></svg><noscript>NOSCRIPT_TEXT<p>Text after an unclosed noscript.</p></body></html>",
    ),
    "/empty.html": ("text/html", b"<html><body><div id=app></div><script>render()</script></body></html>"),
}


class Handler(http.server.BaseHTTPRequestHandler):
    accept_headers: list[str] = []

    def do_GET(self) -> None:  # noqa: N802 (the stdlib's name)
        Handler.accept_headers.append(self.headers.get("Accept", ""))
        if self.path == "/moved":
            self.send_response(302)
            self.send_header("Location", "/doc.md")
            self.end_headers()
            return
        if self.path == "/forbidden":
            self.send_error(403)
            return
        if self.path not in ROUTES:
            self.send_error(404)
            return
        content_type, body = ROUTES[self.path]
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


class FetchSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def fetch(self, url: str, env: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [SH, SCRIPT.as_posix(), url],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env or {**os.environ, "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"},
            timeout=TIMEOUT_SECONDS,
            check=False,
        )

    def source_text(self, run: subprocess.CompletedProcess) -> str:
        """The text between the markers, after checking the run succeeded."""
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(BEGIN, run.stdout)
        self.assertIn(END, run.stdout)
        return run.stdout.split(BEGIN, 1)[1].split("\n", 1)[1].rsplit(END, 1)[0]

    def test_prints_the_text_of_an_html_page_without_markup(self) -> None:
        text = self.source_text(self.fetch(f"{self.base}/page.html"))

        self.assertIn("Fish & chips", text)
        self.assertIn('The shop’s rule: "one portion per customer" <always>.', text)
        self.assertIn("Second paragraph, after an upper-case script.", text)
        for leak in ("SCRIPT_LEAK", "SECOND_SCRIPT_LEAK", "STYLE_LEAK", "COMMENT_LEAK", "SVG_LEAK", "<p>", "<h1>", "<a href", "</a>", "<body", "<nav"):
            with self.subTest(leak=leak):
                self.assertNotIn(leak, text)
        # Block elements end up on lines of their own
        self.assertIn("Fish & chips\n", text)

    def test_keeps_the_text_after_a_block_tag_that_does_not_close(self) -> None:
        # A self-closed <svg/> or a <noscript> left open must not cut the rest
        # of the page: the researcher would take a part for the whole
        text = self.source_text(self.fetch(f"{self.base}/unclosed.html"))

        self.assertIn("Text after a self-closed icon.", text)
        self.assertIn("Text after an unclosed noscript.", text)
        self.assertNotIn("LATER_SVG", text)

    def test_prints_a_markdown_page_as_served(self) -> None:
        self.assertEqual(self.source_text(self.fetch(f"{self.base}/doc.md")).strip(), MARKDOWN_PAGE.strip())

    def test_asks_for_markdown_first(self) -> None:
        # Sites that negotiate content then send Markdown, as WebFetch's own
        # Accept header asks (Tools reference, "Identify WebFetch requests")
        Handler.accept_headers.clear()
        self.fetch(f"{self.base}/doc.md")

        self.assertTrue(Handler.accept_headers[-1].startswith("text/markdown"), Handler.accept_headers)

    def test_converts_a_pdf_to_text(self) -> None:
        for path in ("/paper.pdf", "/download"):
            with self.subTest(path=path):
                text = self.source_text(self.fetch(f"{self.base}{path}"))

                for line in PDF_LINES:
                    self.assertIn(line, text)

    def test_names_the_final_url_after_a_redirect(self) -> None:
        run = self.fetch(f"{self.base}/moved")

        self.assertIn("# Heading", self.source_text(run))
        self.assertIn(f"{self.base}/doc.md", run.stdout.split(BEGIN, 1)[0])

    def test_fails_with_the_http_status_and_prints_no_text(self) -> None:
        for path, status in (("/forbidden", "403"), ("/missing", "404")):
            with self.subTest(path=path):
                run = self.fetch(f"{self.base}{path}")

                self.assertNotEqual(run.returncode, 0)
                self.assertIn(status, run.stderr)
                self.assertNotIn(BEGIN, run.stdout)

    def test_fails_on_a_type_it_cannot_read(self) -> None:
        run = self.fetch(f"{self.base}/image.png")

        self.assertNotEqual(run.returncode, 0)
        self.assertIn("image/png", run.stderr)
        self.assertNotIn(BEGIN, run.stdout)

    def test_fails_when_no_text_comes_out(self) -> None:
        run = self.fetch(f"{self.base}/empty.html")

        self.assertNotEqual(run.returncode, 0)
        self.assertIn("no text", run.stderr)
        self.assertNotIn(BEGIN, run.stdout)

    def test_refuses_anything_but_one_plain_http_url(self) -> None:
        for args in (["file:///etc/passwd"], ["ftp://example.com/f"], ["https://example.com/it's"], ["https://a.example/ b"], [], ["https://a.example/", "https://b.example/"]):
            with self.subTest(args=args):
                # As a command string read by sh, the way the Bash tool runs
                # it: on Windows, arguments in a process command line go
                # through the MSYS runtime's own parsing, which eats quotes
                run = subprocess.run(
                    [SH, "-s"],
                    input=" ".join(["sh", shlex.quote(SCRIPT.as_posix()), *map(shlex.quote, args)]) + "\n",
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=TIMEOUT_SECONDS,
                    check=False,
                )

                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn(BEGIN, run.stdout)

    def test_fails_when_the_html_conversion_fails(self) -> None:
        # An awk that fails must stop the script with the reason, not end as
        # "no text" with the cause hidden
        with tempfile.TemporaryDirectory() as tmp:
            for tool in TOOLS:
                wrapper = Path(tmp) / tool
                real = Path(shutil.which(tool)).as_posix()
                body = "echo 'awk: syntax error' >&2; exit 2" if tool == "awk" else f'exec "{real}" "$@"'
                wrapper.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8", newline="\n")
                wrapper.chmod(0o755)
            env = {**os.environ, "PATH": tmp, "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}

            run = self.fetch(f"{self.base}/page.html", env=env)

        self.assertNotEqual(run.returncode, 0)
        self.assertIn("could not convert", run.stderr)
        self.assertIn("awk: syntax error", run.stderr)
        self.assertNotIn(BEGIN, run.stdout)

    def test_names_pdftotext_when_it_is_missing(self) -> None:
        # A PATH with every tool the script runs except pdftotext, each a
        # wrapper around the real program
        with tempfile.TemporaryDirectory() as tmp:
            for tool in TOOLS:
                if tool == "pdftotext":
                    continue
                wrapper = Path(tmp) / tool
                real = Path(shutil.which(tool)).as_posix()
                wrapper.write_text(f'#!/bin/sh\nexec "{real}" "$@"\n', encoding="utf-8", newline="\n")
                wrapper.chmod(0o755)
            env = {**os.environ, "PATH": tmp, "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}

            run = self.fetch(f"{self.base}/paper.pdf", env=env)
            markdown = self.fetch(f"{self.base}/doc.md", env=env)

        self.assertNotEqual(run.returncode, 0)
        self.assertIn("pdftotext", run.stderr)
        self.assertIn("install", run.stderr)
        self.assertNotIn(BEGIN, run.stdout)
        # Only a PDF needs it
        self.assertIn("# Heading", self.source_text(markdown))


if __name__ == "__main__":
    unittest.main()
