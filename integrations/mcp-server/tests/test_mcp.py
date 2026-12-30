import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zipfile

from demo_client import HERE, SAMPLE, call, connect
from server import TOOLS


def fictional_pack(destination):
    """Build a second fictional fixture with Unicode, private fields and a rule example."""
    with zipfile.ZipFile(SAMPLE) as sample:
        files = {name: sample.read(name) for name in sample.namelist()}
    manifest = json.loads(files["manifest.json"])
    manifest["language"] = {"name": "Fictional Grove", "scripts": ["Latin", "Tamil"]}
    manifest["version"] = "1.2.3"
    vocabulary = json.loads(files["vocabulary.json"])
    vocabulary[0].update(notes="private-note", author="private-author", attribution="private-credit")
    vocabulary[1].update(text="துளி", script="Tamil", meaning="droplet")
    files["vocabulary.json"] = json.dumps(vocabulary).encode()
    grammar = json.loads(files["grammar.json"])
    grammar[0]["examples"] = [{"text": "துளி", "script": "Tamil", "meaning": "droplet"}]
    files["grammar.json"] = json.dumps(grammar).encode()
    for name in manifest["checksums"]:
        manifest["checksums"][name] = hashlib.sha256(files[name]).hexdigest()
    files["manifest.json"] = json.dumps(manifest).encode()
    with zipfile.ZipFile(destination, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)


class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_discovery_and_info(self):
        async with connect(SAMPLE) as (client, init):
            self.assertEqual(init.serverInfo.name, "LinguaSeed")
            tools = (await client.list_tools()).tools
            self.assertEqual([tool.name for tool in tools], list(TOOLS))
            for tool in tools:
                self.assertTrue(tool.annotations.readOnlyHint)
                self.assertFalse(tool.annotations.destructiveHint)
                self.assertFalse(tool.annotations.openWorldHint)
                self.assertTrue(tool.outputSchema)
                self.assertTrue(tool.description)
                self.assertNotIn("path", tool.inputSchema["properties"])
            info = await call(client, "get_language_info")
            self.assertEqual(info["capabilities"], list(TOOLS))
            self.assertEqual(info["language"], "Fictional Meadow")
            self.assertEqual(info["pack_version"], "1.0.0")
            self.assertEqual(info["counts"], {"vocabulary": 2, "sentences": 1, "grammar": 1, "alternative_forms": 1})
            self.assertEqual(info["scripts"], ["Latin"])
            self.assertFalse((await client.list_resources()).resources)

    async def test_bidirectional_words_and_variants(self):
        async with connect(SAMPLE) as (client, _):
            for term in ("tree", "  TREE ", "nóru", "no\u0301ru", "noru", "woodland tree"):
                result = await call(client, "lookup_word", word=term)
                self.assertEqual(result["status"], "confirmed")
                item, = result["results"]
                self.assertEqual((item["text"], item["meaning"], item["source_id"]), ("nóru", "tree", "word-1"))
                self.assertEqual(item["alternative_forms"][0]["text"], "noru")
                self.assertEqual(item["kind"], "vocabulary")
                self.assertEqual(result["pack_version"], "1.0.0")

    async def test_exact_sentences_and_missing(self):
        async with connect(SAMPLE) as (client, _):
            for term in ("ra nóru di", "I see the tree"):
                result = await call(client, "translate_sentence", sentence=term)
                self.assertEqual(result["results"][0]["source_id"], "sentence-1")
            for name, arguments in [
                ("translate_sentence", {"sentence": "I see the sky"}),
                ("lookup_word", {"word": "absent"}),
                ("search_knowledge", {"query": "absent"}),
                ("get_grammar_rules", {"query": "absent"}),
                ("get_examples", {"word": "absent"}),
            ]:
                result = await call(client, name, **arguments)
                self.assertEqual(result["status"], "missing")
                self.assertEqual(result["results"], [])
                self.assertTrue(result["message"])
                self.assertFalse(result["truncated"])

    async def test_search_rules_and_examples(self):
        async with connect(SAMPLE) as (client, _):
            result = await call(client, "search_knowledge", query="tree", limit=1)
            self.assertTrue(result["truncated"])
            self.assertEqual(len(result["results"]), 1)
            result = await call(client, "search_knowledge", query="tree", kind="sentences", limit=1)
            self.assertFalse(result["truncated"])
            self.assertEqual(result["results"][0]["kind"], "sentences")
            rule = await call(client, "get_grammar_rules", query="noun")
            self.assertEqual(rule["results"][0]["pattern"], "ra + [noun] + di")
            for word in ("noru", "tree", "nóru"):
                examples = await call(client, "get_examples", word=word)
                item, = examples["results"]
                self.assertEqual(item["text"], "ra nóru di")
                self.assertEqual(item["kind"], "example")
            self.assertEqual((await call(client, "get_examples", word="ree"))["status"], "missing")

    async def test_validation(self):
        async with connect(SAMPLE) as (client, _):
            for name, args in [
                ("lookup_word", {}), ("lookup_word", {"word": "  "}), ("lookup_word", {"word": 7}),
                ("lookup_word", {"word": "x" * 2001}), ("search_knowledge", {"limit": 21}),
                ("get_grammar_rules", {"limit": 0}), ("get_examples", {"word": "tree", "limit": True}),
                ("search_knowledge", {"kind": "files"}), ("read_file", {"path": "example.txt"}),
            ]:
                with self.subTest(name=name):
                    self.assertTrue((await client.call_tool(name, args)).isError)

    async def test_unicode_examples_and_privacy(self):
        with tempfile.TemporaryDirectory() as folder:
            pack = Path(folder) / "fictional.zip"
            fictional_pack(pack)
            async with connect(pack) as (client, _):
                info = await call(client, "get_language_info")
                self.assertEqual(info["scripts"], ["Latin", "Tamil"])
                self.assertEqual(info["pack_version"], "1.2.3")
                result = await call(client, "lookup_word", word="துளி")
                self.assertEqual(result["results"][0]["meaning"], "droplet")
                rule = await call(client, "get_grammar_rules")
                self.assertEqual(rule["results"][0]["examples"][0]["text"], "துளி")
                rows = await call(client, "search_knowledge")
                self.assertNotIn("private-", json.dumps(rows))
                self.assertNotIn(folder, json.dumps(rows))
                self.assertNotIn("author", json.dumps(info))
                self.assertEqual((await call(client, "search_knowledge", query="private-note"))["status"], "missing")

    async def test_standalone_copy_with_network_and_sqlite_blocked(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copy(HERE / "server.py", root)
            shutil.copy(HERE.parent.parent / "backend/linguaseed_pack.py", root)
            pack = root / "pack.zip"
            shutil.copy(SAMPLE, pack)
            guard = root / "guard.py"
            guard.write_text("""
import socket, sys, runpy
from pathlib import Path
# Windows asyncio uses a private socketpair for its event-loop wakeup.
# Permit only that operation, never an application bind or outbound connection.
original_pair = socket.socketpair
in_pair = False
def pair(*args, **kwargs):
    global in_pair
    in_pair = True
    try:
        return original_pair(*args, **kwargs)
    finally:
        in_pair = False
def check(event, args):
    if event == "sqlite3.connect" or (event in ("socket.bind", "socket.connect") and not in_pair):
        raise AssertionError("Network or database access")
socket.socketpair = pair
sys.addaudithook(check)
runpy.run_path(str(Path(__file__).with_name("server.py")), run_name="__main__")
""", encoding="utf8")
            async with connect(pack, guard) as (client, _):
                self.assertEqual((await call(client, "lookup_word", word="tree"))["status"], "confirmed")


class StartupTests(unittest.TestCase):
    def run_server(self, *args, pack=""):
        return subprocess.run([sys.executable, "-I", HERE / "server.py", *args],
                              env={**os.environ, "LINGUASEED_PACK": str(pack)}, input=b"",
                              capture_output=True, timeout=15)

    def test_invalid_archives_do_not_pollute_stdout(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.zip"
            for data in (b"invalid ZIP", SAMPLE.read_bytes()[:100]):
                path.write_bytes(data)
                result = self.run_server("--pack", str(path))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"Cannot load", result.stderr)
                self.assertNotIn(str(path).encode(), result.stderr)

    def test_checksum_and_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as folder, zipfile.ZipFile(SAMPLE) as sample:
            path = Path(folder) / "invalid.zip"
            for unsafe in (False, True):
                with zipfile.ZipFile(path, "w") as archive:
                    for name in sample.namelist():
                        data = sample.read(name)
                        if name == "README.md" and not unsafe:
                            data += b"changed"
                        archive.writestr(name, data)
                    if unsafe:
                        archive.writestr("../unexpected.txt", "fixture")
                result = self.run_server("--pack", str(path))
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(str(path).encode(), result.stderr)

    def test_startup_configuration(self):
        self.assertNotEqual(self.run_server().returncode, 0)
        self.assertEqual(self.run_server(pack=SAMPLE).returncode, 0)
        self.assertEqual(self.run_server("--pack", str(SAMPLE), pack="missing.zip").returncode, 0)

    def test_codex_template(self):
        config = tomllib.loads((HERE / "codex.example.toml").read_text(encoding="utf8"))
        entry = config["mcp_servers"]["linguaseed"]
        self.assertTrue(entry["command"].endswith("python.exe"))
        self.assertEqual(entry["args"][2], "--pack")
        self.assertTrue(entry["args"][3].endswith("fictional-meadow.zip"))
