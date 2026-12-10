"""
Unit tests for the Ceragon YANG schemas accessor.

The package bundles the standard modules only. The Ceragon and Siklu modules stay
outside the repository and are read from the directories in CERAGON_YANG_PATH, so
these tests use neutral stand-ins for them; the check on the real vendor modules
runs only when CERAGON_YANG_PATH provides them.
"""

import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ceragon_tfs_adapter.schemas import (
    list_schemas,
    get_schema_path,
    get_schema_content,
    get_all_schemas,
    schema_search_path,
    SCHEMAS_DIR,
    YANG_PATH_ENV,
)

VENDOR_SKIP = (
    "Ceragon/Siklu YANG modules are kept outside the repository; "
    "set CERAGON_YANG_PATH to their directory to run this test"
)
VENDOR_MODULES = (
    "radio-bridge-tg-user-bridge",
    "radio-bridge-tg-radio-common",
    "radio-bridge-tg-interfaces",
    "radio-bridge-tg-system",
)
STAND_IN = """module radio-bridge-tg-stand-in {
  yang-version 1.1;
  namespace "urn:example:stand-in";
  prefix si;
  import ietf-yang-types { prefix yang; }
  container stand-in {
    leaf frames { type yang:counter64; }
  }
}
"""


class TestCeragonSchemas(unittest.TestCase):

    def setUp(self):
        patcher = mock.patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop(YANG_PATH_ENV, None)

    def test_schemas_directory_exists(self):
        self.assertTrue(SCHEMAS_DIR.exists())
        self.assertTrue(SCHEMAS_DIR.is_dir())
        self.assertEqual(schema_search_path(), [SCHEMAS_DIR])

    def test_no_vendor_modules_bundled(self):
        names = sorted(p.name for p in SCHEMAS_DIR.glob("*.yang"))
        vendor = [n for n in names if re.match(r"(ceragon-|radio-bridge-|ieee802-dot1q-cfm([.@]|-deviations))", n)]
        self.assertEqual(vendor, [])
        for path in SCHEMAS_DIR.glob("*.yang"):
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r'organization\s+"(Ceragon|Siklu)', text), path.name)
            self.assertNotRegex(text, r"(?i)siklu|ceragon", path.name)

    def test_list_schemas(self):
        schemas = list_schemas()
        self.assertGreaterEqual(len(schemas), 47)
        self.assertIn("ietf-yang-library", schemas)
        self.assertIn("ietf-interfaces", schemas)
        self.assertIn("ietf-microwave-radio-link", schemas)

    def test_get_schema_content(self):
        content = get_schema_content("ietf-interfaces")
        self.assertIsNotNone(content)
        self.assertIn("module ietf-interfaces", content)
        self.assertIn("namespace \"urn:ietf:params:xml:ns:yang:ietf-interfaces\"", content)

    def test_get_nonexistent_schema(self):
        path = get_schema_path("non-existent-module-xyz")
        self.assertIsNone(path)
        content = get_schema_content("non-existent-module-xyz")
        self.assertIsNone(content)
        self.assertIsNone(get_schema_path("../ietf-interfaces"))
        self.assertIsNone(get_schema_path("..\\ietf-interfaces"))

    def test_get_all_schemas(self):
        all_schemas = get_all_schemas()
        self.assertGreaterEqual(len(all_schemas), 47)
        self.assertIn("ietf-system", all_schemas)

    def test_modules_from_yang_path(self):
        with tempfile.TemporaryDirectory() as vendor_dir:
            Path(vendor_dir, "radio-bridge-tg-stand-in.yang").write_text(STAND_IN, encoding="utf-8")
            Path(vendor_dir, "ietf-system.yang").write_text(
                'module ietf-system { namespace "urn:example:override"; prefix o; }\n', encoding="utf-8")
            os.environ[YANG_PATH_ENV] = os.pathsep.join([vendor_dir, str(Path(vendor_dir, "missing"))])
            self.assertEqual(schema_search_path(), [Path(vendor_dir).resolve(), SCHEMAS_DIR])
            self.assertIn("radio-bridge-tg-stand-in", list_schemas())
            self.assertEqual(get_schema_path("radio-bridge-tg-stand-in").parent, Path(vendor_dir).resolve())
            self.assertIn("urn:example:stand-in", get_schema_content("radio-bridge-tg-stand-in"))
            # A module on CERAGON_YANG_PATH takes precedence over the bundled one.
            self.assertIn("urn:example:override", get_schema_content("ietf-system"))
        os.environ.pop(YANG_PATH_ENV)
        self.assertNotIn("radio-bridge-tg-stand-in", list_schemas())
        self.assertIn("urn:ietf:params:xml:ns:yang:ietf-system", get_schema_content("ietf-system"))


class TestVendorSchemas(unittest.TestCase):
    """Runs against the real Ceragon/Siklu modules when CERAGON_YANG_PATH provides them."""

    def setUp(self):
        if not all(get_schema_path(m) for m in VENDOR_MODULES):
            self.skipTest(VENDOR_SKIP)

    def test_vendor_modules(self):
        schemas = list_schemas()
        for name in VENDOR_MODULES:
            self.assertIn(name, schemas)
            self.assertNotEqual(get_schema_path(name).parent, SCHEMAS_DIR)
        content = get_schema_content("radio-bridge-tg-user-bridge")
        self.assertIn("module radio-bridge-tg-user-bridge", content)
        self.assertGreaterEqual(len(get_all_schemas()), 84)


if __name__ == "__main__":
    unittest.main()
