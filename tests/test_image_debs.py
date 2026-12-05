"""Packages released as OCI images are indexed from the pinned image, never from committed .debs."""
import hashlib
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "download-image-debs.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "publish-pages.yml"
IMAGE = "harbor.appmana.com/appmana-shared/cpu-power-limit"


def pins():
    text = SCRIPT.read_text()
    return {name: re.search(rf'(?m)^{name}="\$\{{CPU_POWER_LIMIT_{name.upper()}:-([^}}]+)\}}"$', text).group(1)
            for name in ("image", "deb", "deb_sha256")}


def run(out, **env):
    full = dict(os.environ, OUT_DIR=out, **env)
    return subprocess.run(["bash", str(SCRIPT)], env=full, capture_output=True, text=True)


class PinTests(unittest.TestCase):
    def test_the_image_is_pinned_by_digest(self):
        self.assertRegex(pins()["image"], rf"^{re.escape(IMAGE)}@sha256:[0-9a-f]{{64}}$")

    def test_the_deb_is_pinned_by_sha256(self):
        self.assertRegex(pins()["deb_sha256"], r"^[0-9a-f]{64}$")
        self.assertRegex(pins()["deb"], r"^appmana-cpu-power-limit_\d+\.\d+\.\d+_amd64\.deb$")

    def test_no_cpu_power_limit_deb_is_committed(self):
        tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files"], check=True, capture_output=True,
                                 text=True).stdout.split()
        self.assertEqual([f for f in tracked if "appmana-cpu-power-limit" in f and f.endswith(".deb")], [])

    def test_the_workflow_indexes_the_image_debs(self):
        text = WORKFLOW.read_text()
        self.assertIn("scripts/download-image-debs.sh", text)
        self.assertLess(text.index("scripts/download-image-debs.sh"), text.index("scripts/build-apt-repo.sh"))


class DownloadTests(unittest.TestCase):
    def test_stages_the_pinned_deb(self):
        p = pins()
        with tempfile.TemporaryDirectory() as out:
            result = run(out)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(sorted(f.name for f in pathlib.Path(out).iterdir()), [p["deb"]])
            deb = pathlib.Path(out) / p["deb"]
            self.assertEqual(hashlib.sha256(deb.read_bytes()).hexdigest(), p["deb_sha256"])
            version = subprocess.run(["dpkg-deb", "-f", str(deb), "Version"], check=True, capture_output=True,
                                     text=True).stdout.strip()
            self.assertEqual(p["deb"], f"appmana-cpu-power-limit_{version}_amd64.deb")

    def test_refuses_a_deb_that_differs_from_the_pin(self):
        with tempfile.TemporaryDirectory() as out:
            result = run(out, CPU_POWER_LIMIT_DEB_SHA256="0" * 64)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(list(pathlib.Path(out).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
