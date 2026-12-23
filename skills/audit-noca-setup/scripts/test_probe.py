"""Local regression tests. Fake runner prevents all process and network calls."""
import unittest
from pathlib import Path
from probe import probe


class ProbeTests(unittest.TestCase):
    def test_windows_list_only(self):
        calls = []
        result = probe(osname="Windows", machine="AMD64", release="11",
                       find=lambda _: True, env={}, home=Path("/test"),
                       exists=lambda _: False,
                       runner=lambda argv: (calls.append(argv) or (0, "  Ubuntu Running 2\n")))
        self.assertEqual(calls, [["wsl.exe", "--list", "--verbose"]])
        self.assertEqual(result["checks"]["wsl2"]["status"], "PASS")
        self.assertNotIn("Ubuntu", str(result))
        self.assertFalse(result["noca_ready"])

    def test_windows_missing_wsl(self):
        result = probe(osname="Windows", machine="AMD64", release="11",
                       find=lambda _: False, env={}, home=Path("/test"), exists=lambda _: False,
                       runner=lambda _: self.fail("must not run"))
        self.assertEqual(result["checks"]["wsl2"]["status"], "FAIL")

    def test_unsupported_platform_does_not_run(self):
        result = probe(osname="Darwin", machine="x86_64", release="1",
                       find=lambda _: True, env={}, home=Path("/test"), exists=lambda _: True,
                       runner=lambda _: self.fail("must not run"))
        self.assertEqual(result["checks"]["platform"]["status"], "FAIL")

    def test_linux_success_still_not_installed(self):
        calls = []
        def fake(argv):
            calls.append(argv)
            if argv[0] == "noca":
                return 0, "noca 0.0.1\nDO NOT PRINT SECRET"
            if argv[0] == "docker":
                return 0, "linux\n"
            if argv[0] == "ps":
                return 0, "systemd"
            return 0, "private"
        result = probe(osname="Linux", machine="x86_64", release="microsoft", env={},
                       home=Path("/test"), exists=lambda _: True, find=lambda _: True, runner=fake)
        self.assertEqual(result["host"], "WSL2/Linux")
        self.assertEqual(result["checks"]["cli"], {"status": "PASS", "detail": "0.0.1"})
        self.assertEqual(result["checks"]["docker_engine"]["status"], "PASS")
        self.assertEqual(result["checks"]["lite_smoke"]["status"], "未驗")
        self.assertFalse(result["noca_ready"])
        self.assertNotIn("SECRET", str(result))
        self.assertNotIn("private", str(result))
        self.assertEqual({c[0] for c in calls}, {"noca","docker","ps","systemctl"})
        self.assertEqual([c for c in calls if c[0]=="noca"], [["noca","version"]])

    def test_remote_docker_socket_not_contacted(self):
        calls = []
        result = probe(osname="Linux", machine="aarch64", release="test",
                       env={"DOCKER_HOST":"tcp://outside.invalid:2375"}, home=Path("/test"),
                       exists=lambda _: True, find=lambda _: True,
                       runner=lambda argv: (calls.append(argv) or (1,"")))
        self.assertFalse(any(c[0]=="docker" for c in calls))
        self.assertEqual(result["checks"]["docker_engine"]["status"], "未驗")

    def test_missing_linux_tools(self):
        result = probe(osname="Linux", machine="x86_64", release="linux", env={},
                       home=Path("/test"), exists=lambda _: False, find=lambda _: False,
                       runner=lambda _: self.fail("must not run"))
        self.assertEqual(result["checks"]["cli"]["status"], "FAIL")
        self.assertEqual(result["checks"]["dependency_docker"]["status"], "FAIL")

    def test_nonzero_response_never_pass(self):
        result = probe(osname="Linux", machine="x86_64", release="linux", env={},
                       home=Path("/test"), exists=lambda _: True, find=lambda _: True,
                       runner=lambda _: (1,"noca 0.0.1 linux"))
        self.assertEqual(result["checks"]["cli"]["status"], "FAIL")
        self.assertEqual(result["checks"]["docker_engine"]["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
