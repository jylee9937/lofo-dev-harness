"""Tests for templates/figma/font-swap/code.js against a fake Figma API. Needs node; skipped without it.

Run: python3 -m unittest discover -s tests
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "templates" / "figma" / "font-swap" / "code.js"

# A fake `figma` global with just the API the plugin uses. Fonts in AVAILABLE load; others throw.
HARNESS = r"""
const fs = require('fs')
const vm = require('vm')
const [source, command, statePath] = process.argv.slice(2)
const state = JSON.parse(fs.readFileSync(statePath, 'utf8'))
const AVAILABLE = new Set(state.available)
let closed = null

const styles = state.styles.map((s) => {
  const data = Object.assign({}, s.data || {})
  return {
    id: s.id, name: s.name, fontName: s.fontName,
    getPluginData: (k) => data[k] || '', setPluginData: (k, v) => { data[k] = v },
    _data: data,
  }
})
const nodes = state.nodes.map((n) => ({
  name: n.name, hasMissingFont: false, runs: n.runs,
  getStyledTextSegments() { return this.runs.map((r) => ({ start: r.start, end: r.end, fontName: r.fontName, textStyleId: r.textStyleId })) },
  setRangeFontName(start, end, font) { this.runs.find((r) => r.start === start && r.end === end).fontName = font },
}))
const page = { name: 'Screens', loadAsync: async () => {}, findAllWithCriteria: () => nodes }
const figma = {
  command,
  root: { children: [page] },
  getLocalTextStylesAsync: async () => styles,
  loadFontAsync: async (f) => { if (!AVAILABLE.has(f.family + '|' + f.style)) throw new Error('missing ' + f.family + ' ' + f.style) },
  closePlugin: (m) => { closed = m },
}
vm.runInNewContext(source, { figma, console })
setTimeout(() => {
  process.stdout.write(JSON.stringify({
    message: closed,
    styles: styles.map((s) => ({ name: s.name, fontName: s.fontName, data: s._data })),
    runs: nodes.flatMap((n) => n.runs),
  }))
}, 50)
"""


def font(family, style):
    return {"family": family, "style": style}


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class FontSwapPluginTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        (self.dir / "harness.js").write_text(HARNESS, encoding="utf-8")
        # Collapse Medium into Bold, as a project that ships only two weights would.
        self.use_map("Medium: 'Bold',")
        self.state = {
            "available": [f"{f}|{s}" for f in ("Pretendard", "Noto Sans KR") for s in ("Regular", "Medium", "Bold")],
            "styles": [
                {"id": "S:1", "name": "Text/Body", "fontName": font("Noto Sans KR", "Regular")},
                {"id": "S:2", "name": "Text/Label", "fontName": font("Noto Sans KR", "Medium")},
                {"id": "S:3", "name": "Text/Code", "fontName": font("Inter", "Regular")},
            ],
            "nodes": [{"name": "Title", "runs": [
                {"start": 0, "end": 4, "fontName": font("Noto Sans KR", "Medium"), "textStyleId": ""},
                {"start": 4, "end": 9, "fontName": font("Noto Sans KR", "Regular"), "textStyleId": "S:1"},
            ]}],
        }

    def tearDown(self):
        self._tmp.cleanup()

    def use_map(self, entries):
        source = PLUGIN.read_text(encoding="utf-8")
        self.assertEqual(source.count("// Medium: 'Bold',"), 1)
        (self.dir / "code.js").write_text(source.replace("// Medium: 'Bold',", entries), encoding="utf-8")

    def run_plugin(self, command):
        path = self.dir / "state.json"
        path.write_text(json.dumps(self.state), encoding="utf-8")
        proc = subprocess.run(
            ["node", str(self.dir / "harness.js"), (self.dir / "code.js").read_text(encoding="utf-8"), command, str(path)],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        # Carry the file's state into the next run, the way Figma keeps it.
        for style, after in zip(self.state["styles"], result["styles"]):
            style["fontName"] = after["fontName"]
            style["data"] = after["data"]
        self.state["nodes"][0]["runs"] = result["runs"]
        return result

    def test_round_trip_restores_the_original_styles(self):
        result = self.run_plugin("to-design")
        self.assertIn("Switched 2 text styles and 1 other text runs to Pretendard", result["message"])
        names = {s["name"]: s["fontName"] for s in result["styles"]}
        self.assertEqual(names["Text/Body"], font("Pretendard", "Regular"))
        self.assertEqual(names["Text/Label"], font("Pretendard", "Bold"))
        self.assertEqual(names["Text/Code"], font("Inter", "Regular"), "other fonts are left alone")
        loose, bound = result["runs"]
        self.assertEqual(loose["fontName"], font("Pretendard", "Bold"))
        self.assertEqual(bound["fontName"], font("Noto Sans KR", "Regular"), "style-bound runs follow their style")
        self.assertEqual(result["styles"][1]["data"], {"fontSwapAutomationStyle": "Medium"})

        result = self.run_plugin("to-automation")
        names = {s["name"]: s["fontName"] for s in result["styles"]}
        self.assertEqual(names["Text/Body"], font("Noto Sans KR", "Regular"))
        self.assertEqual(names["Text/Label"], font("Noto Sans KR", "Medium"), "the saved style wins over the collapsed one")
        self.assertEqual(result["runs"][0]["fontName"], font("Noto Sans KR", "Medium"))

    def test_saved_style_restores_when_the_map_is_ambiguous(self):
        # Medium and SemiBold both become Bold, so only the saved style can tell them apart.
        self.use_map("Medium: 'Bold', SemiBold: 'Bold',")
        self.state["available"] += ["Noto Sans KR|SemiBold"]
        self.state["styles"][2]["fontName"] = font("Noto Sans KR", "SemiBold")
        result = self.run_plugin("to-design")
        self.assertEqual([s["fontName"]["style"] for s in result["styles"]], ["Regular", "Bold", "Bold"])
        result = self.run_plugin("to-automation")
        self.assertEqual([s["fontName"] for s in result["styles"]], [
            font("Noto Sans KR", "Regular"), font("Noto Sans KR", "Medium"), font("Noto Sans KR", "SemiBold"),
        ])

    def test_missing_font_is_skipped_and_reported(self):
        self.state["available"] = [a for a in self.state["available"] if not a.startswith("Pretendard")]
        result = self.run_plugin("to-design")
        self.assertIn("Switched 0 text styles and 0 other text runs", result["message"])
        self.assertIn("Skipped: Text/Body → Pretendard Regular", result["message"])
        self.assertEqual(result["styles"][0]["fontName"], font("Noto Sans KR", "Regular"))


if __name__ == "__main__":
    unittest.main()
