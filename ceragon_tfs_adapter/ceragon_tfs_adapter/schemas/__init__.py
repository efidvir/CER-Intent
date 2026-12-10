"""
Ceragon YANG Schema Repository & Accessor
==========================================
Reads the YANG 1.1 modules of the Ceragon & Siklu product portfolio from a search path:

1. The directories named in ``CERAGON_YANG_PATH`` (separated by ``os.pathsep``), for
   example a volume mounted into the container. The vendor modules live there; they
   are not part of this package or its repository:
     - MultiHaul TG (N366, T261, T265, T280, TU-260) — radio-bridge-tg-*, the Siklu-extended
       ieee802-dot1q-cfm and ieee802-dot1q-cfm-deviations
     - EtherHaul (EH-500TX .. EH-8010FX)             — radio-bridge-eh-radio + radio-bridge-tg-*
     - FibeAir IP-20, IP-50, IP-100 (CeraOS)         — ceragon-*
2. ``schemas/yang/`` in this package, which bundles the standard modules only: IETF
   (ietf-interfaces, ietf-hardware, ietf-system, ietf-ip, ietf-ptp, RFC 8561
   ietf-microwave-radio-link, NETCONF/RESTCONF, SNMP), IEEE (ieee802-dot1q-sched
   (802.1Qbv), ieee802-dot1ae-macsec (802.1AE), 802.1Q types), IANA, SNMP MIBs and Clixon.

A module found in an earlier directory takes precedence over the same module later
on the path. Without ``CERAGON_YANG_PATH`` only the standard modules are available;
the driver works without the vendor modules, which serve schema inspection and the
offline fallback of ``get-schema``.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

#: Standard modules bundled with the package.
SCHEMAS_DIR = Path(__file__).resolve().parent / "yang"

#: Environment variable naming the directories that hold the vendor modules.
YANG_PATH_ENV = "CERAGON_YANG_PATH"

_MODULE_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.\-]*$")

_COMMENT_AND_STR_RE = re.compile(
    r'/\*.*?\*/|//[^\r\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
    re.DOTALL,
)
_IMPORT_INCLUDE_RE = re.compile(
    r"^\s*(import|include)\s+([A-Za-z0-9_\-\.]+)\s*\{",
    re.MULTILINE,
)
_HEADER_RE = re.compile(
    r"^\s*(module|submodule)\s+([A-Za-z0-9_\-\.]+)\s*\{",
    re.MULTILINE,
)
_NAMESPACE_RE = re.compile(r'\bnamespace\s+"([^"]+)"\s*;')
_PREFIX_RE = re.compile(r'\bprefix\s+"?([A-Za-z0-9_\-\.]+)"?\s*;')
_REVISION_RE = re.compile(r'\brevision\s+"?(\d{4}-\d{2}-\d{2})"?\s*\{')
_RPC_RE = re.compile(r"^\s*rpc\s+([A-Za-z0-9_\-\.]+)\s*(?:\{|;)", re.MULTILINE)
_NOTIFICATION_RE = re.compile(r"^\s*notification\s+([A-Za-z0-9_\-\.]+)\s*(?:\{|;)", re.MULTILINE)
_FEATURE_RE = re.compile(r"^\s*feature\s+([A-Za-z0-9_\-\.]+)\s*(?:\{|;)", re.MULTILINE)


def schema_search_path() -> List[Path]:
    """Return the directories searched for YANG modules: ``CERAGON_YANG_PATH`` entries, then ``SCHEMAS_DIR``."""
    dirs: List[Path] = []
    for entry in os.environ.get(YANG_PATH_ENV, "").split(os.pathsep):
        entry = entry.strip()
        if not entry:
            continue
        path = Path(entry).expanduser().resolve()
        if path.is_dir() and path not in dirs:
            dirs.append(path)
    if SCHEMAS_DIR not in dirs:
        dirs.append(SCHEMAS_DIR)
    return dirs


def list_schemas() -> List[str]:
    """Return a sorted list of the YANG module/submodule names found on the search path."""
    names = set()
    for directory in schema_search_path():
        if directory.is_dir():
            names.update(f.stem.split("@")[0] for f in directory.glob("*.yang"))
    return sorted(names)


def get_schema_path(module_name: str) -> Optional[Path]:
    """Return the absolute Path to a given YANG module file, or None if not found.

    The first directory on the search path that holds the module wins; within a
    directory, ``<name>.yang`` comes before the latest ``<name>@<revision>.yang``.
    """
    clean_name = module_name.removesuffix(".yang").split("@")[0]
    if not _MODULE_NAME_RE.match(clean_name):
        return None
    for directory in schema_search_path():
        path = directory / f"{clean_name}.yang"
        if path.is_file():
            return path
        matches = sorted(directory.glob(f"{clean_name}@*.yang"))
        if matches:
            return matches[-1]
    return None


def get_schema_content(module_name: str) -> Optional[str]:
    """Read and return the raw YANG schema text for a module."""
    path = get_schema_path(module_name)
    if not path:
        return None
    return path.read_text(encoding="utf-8")


def get_all_schemas() -> Dict[str, str]:
    """Return a dictionary mapping module_name -> raw YANG content for every module on the search path."""
    res: Dict[str, str] = {}
    for mod in list_schemas():
        content = get_schema_content(mod)
        if content:
            res[mod] = content
    return res


def _strip_comments_and_strings(yang_text: str) -> str:
    """Remove C-style comments and string literals to safely parse structural YANG keywords."""
    return _COMMENT_AND_STR_RE.sub(" ", yang_text)


def get_schema_metadata(module_name: str) -> Optional[Dict[str, Any]]:
    """Parse structural metadata (kind, namespace, prefix, revisions, imports, includes, RPCs, notifications)."""
    raw = get_schema_content(module_name)
    if not raw:
        return None

    stripped = _strip_comments_and_strings(raw)
    hdr = _HEADER_RE.search(stripped)
    kind = hdr.group(1) if hdr else "module"
    name = hdr.group(2) if hdr else module_name.removesuffix(".yang")

    ns_match = _NAMESPACE_RE.search(raw)
    pfx_match = _PREFIX_RE.search(raw)
    revisions = sorted(set(_REVISION_RE.findall(raw)), reverse=True)

    imports: List[str] = []
    includes: List[str] = []
    for stmt, dep in _IMPORT_INCLUDE_RE.findall(stripped):
        if stmt == "import" and dep not in imports:
            imports.append(dep)
        elif stmt == "include" and dep not in includes:
            includes.append(dep)

    rpcs = _RPC_RE.findall(stripped)
    notifications = _NOTIFICATION_RE.findall(stripped)
    features = _FEATURE_RE.findall(stripped)

    if name.startswith("ceragon-") or name.startswith("ietf-microwave"):
        family_scope = "ceraos"
    elif name.startswith("radio-bridge-eh-"):
        family_scope = "siklu_eh"
    elif name.startswith("radio-bridge-tg-") or name.startswith("clixon-"):
        family_scope = "siklu_tg"
    else:
        family_scope = "standard"

    return {
        "name": name,
        "kind": kind,
        "family_scope": family_scope,
        "namespace": ns_match.group(1) if ns_match else None,
        "prefix": pfx_match.group(1) if pfx_match else None,
        "latest_revision": revisions[0] if revisions else None,
        "revisions": revisions,
        "imports": imports,
        "includes": includes,
        "rpcs": rpcs,
        "notifications": notifications,
        "features": features,
    }


def list_schema_catalog() -> List[Dict[str, Any]]:
    """Return metadata for every YANG module and submodule on the search path."""
    out: List[Dict[str, Any]] = []
    for mod in list_schemas():
        meta = get_schema_metadata(mod)
        if meta:
            out.append(meta)
    return out


def get_schemas_for_family(family_or_flavor: str) -> List[str]:
    """
    Return the list of YANG modules applicable to a portfolio family or API flavor:
      - 'siklu_tg' / 'MultiHaul TG': radio-bridge-tg-* + clixon-* + standard IETF/MIB
      - 'siklu_eh' / 'EtherHaul':    radio-bridge-eh-radio + radio-bridge-tg-* + standard IETF/MIB
      - 'ceraos' / 'IP-20' / 'IP-50' / 'IP-100': ceragon-* + ietf-microwave-* + IEEE + standard IETF
    """
    token = (family_or_flavor or "").strip().lower()
    all_mods = list_schemas()
    if token in ("ceraos", "ip-20", "ip-50", "ip-100"):
        return [
            m for m in all_mods
            if m.startswith(("ceragon-", "ietf-", "iana-", "ieee802-"))
        ]
    if token in ("siklu_eh", "etherhaul"):
        return [
            m for m in all_mods
            if m.startswith(("radio-bridge-eh-", "radio-bridge-tg-", "ietf-", "iana-", "ieee802-", "IF-MIB", "SNMP", "IANA"))
        ]
    if token in ("siklu_tg", "multihaul tg", "terragraph"):
        return [
            m for m in all_mods
            if not m.startswith(("ceragon-", "radio-bridge-eh-"))
        ]
    return all_mods


def validate_schema_closure() -> Tuple[bool, Dict[str, Any]]:
    """
    Verify that:
      1. Every 'import' and 'include' across the YANG files on the search path resolves to a file on it.
      2. Every YANG file has balanced curly braces '{' and '}'.
    ``external_schemas`` counts the modules read from ``CERAGON_YANG_PATH`` rather than the package.
    """
    available = set(list_schemas())
    missing_deps: Dict[str, List[str]] = {}
    unbalanced: List[str] = []
    total_rpcs = 0
    total_notifications = 0
    external = 0

    for mod in sorted(available):
        path = get_schema_path(mod)
        if path is not None and path.parent != SCHEMAS_DIR:
            external += 1
        raw = get_schema_content(mod) or ""
        stripped = _strip_comments_and_strings(raw)
        if stripped.count("{") != stripped.count("}") or stripped.count("{") == 0:
            unbalanced.append(mod)
        meta = get_schema_metadata(mod)
        if not meta:
            continue
        total_rpcs += len(meta["rpcs"])
        total_notifications += len(meta["notifications"])
        for dep in meta["imports"] + meta["includes"]:
            if dep not in available:
                missing_deps.setdefault(dep, []).append(mod)

    ok = (len(missing_deps) == 0) and (len(unbalanced) == 0) and (len(available) > 0)
    return ok, {
        "closure_complete": ok,
        "total_schemas": len(available),
        "external_schemas": external,
        "total_rpcs": total_rpcs,
        "total_notifications": total_notifications,
        "missing_dependencies": missing_deps,
        "unbalanced_modules": unbalanced,
    }
